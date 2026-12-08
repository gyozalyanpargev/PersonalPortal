import json
import uvicorn
from pathlib import Path
from datetime import date, datetime
from fastapi import FastAPI, Depends, HTTPException, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Habit, HabitLog, FunActionLog
from app.schemas import (
    ProfileUpdateRequest,
    HabitCreateRequest,
    HabitToggleRequest,
    NewsVoteRequest,
    FunDrawRequest,
)
from app.services import (
    AVAILABLE_INTERESTS,
    ensure_profile,
    calculate_age_and_zodiac,
    get_daily_entertainment,
    draw_tarot_card,
    roll_virtual_dice,
    rank_news_for_user,
    apply_news_vote,
    reset_news_adaptation,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Личный календарь и новости")
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))



def _validate_iso_date(date_str: str) -> str:
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Ожидается ГГГГ-ММ-ДД.")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/dashboard")
def get_dashboard(
    selected_date: str | None = Query(default=None),
    include_news: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    day_str = _validate_iso_date(selected_date) if selected_date else date.today().isoformat()
    prof = ensure_profile(db)
    age, zodiac = calculate_age_and_zodiac(prof.birth_date)
    interests = json.loads(prof.interests_json or "[]")
    weights = json.loads(prof.tag_weights_json or "{}")

    habits = db.query(Habit).order_by(Habit.id.asc()).all()
    logs_for_day = {
        lg.habit_id: lg.completed
        for lg in db.query(HabitLog).filter(HabitLog.log_date == day_str).all()
    }
    all_completed_logs = db.query(HabitLog).filter(HabitLog.completed.is_(True)).all()

    habits_data = []
    for h in habits:
        total_done = sum(1 for lg in all_completed_logs if lg.habit_id == h.id)
        recent_dates = sorted(
            [lg.log_date for lg in all_completed_logs if lg.habit_id == h.id],
            reverse=True,
        )[:7]
        habits_data.append({
            "id": h.id,
            "title": h.title,
            "category": h.category,
            "completed_on_selected_date": bool(logs_for_day.get(h.id, False)),
            "total_completed_days": total_done,
            "recent_dates": recent_dates,
        })

    # Сводка по дням для подсветки календаря
    calendar_marks: dict[str, int] = {}
    for lg in all_completed_logs:
        calendar_marks[lg.log_date] = calendar_marks.get(lg.log_date, 0) + 1

    entertainment = get_daily_entertainment(day_str, zodiac)
    saved_tarot = (
        db.query(FunActionLog)
        .filter(FunActionLog.action_type == "tarot", FunActionLog.action_date == day_str)
        .first()
    )
    recent_fun = (
        db.query(FunActionLog)
        .order_by(FunActionLog.id.desc())
        .limit(8)
        .all()
    )

    news_block = rank_news_for_user(db, prof) if include_news else None

    return {
        "selected_date": day_str,
        "profile": {
            "name": prof.name,
            "birth_date": prof.birth_date,
            "age": age,
            "zodiac": zodiac,
            "interests": interests,
            "available_interests": AVAILABLE_INTERESTS,
            "adaptation_weights": weights,
        },
        "habits": habits_data,
        "calendar_marks": calendar_marks,
        "entertainment": {
            **entertainment,
            "saved_tarot": {
                "title": saved_tarot.result_title,
                "text": saved_tarot.result_text,
            } if saved_tarot else None,
            "history": [
                {
                    "id": f.id,
                    "type": f.action_type,
                    "date": f.action_date,
                    "title": f.result_title,
                    "text": f.result_text,
                }
                for f in recent_fun
            ],
        },
        "news": news_block,
    }


@app.post("/api/profile")
def update_profile(payload: ProfileUpdateRequest, db: Session = Depends(get_db)):
    prof = ensure_profile(db)
    try:
        age, zodiac = calculate_age_and_zodiac(payload.birth_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    clean_interests = [i for i in payload.interests if i in AVAILABLE_INTERESTS]
    prof.name = payload.name.strip()
    prof.birth_date = payload.birth_date.strip()
    prof.interests_json = json.dumps(clean_interests, ensure_ascii=False)
    prof.updated_at = datetime.utcnow()
    db.commit()
    return {
        "ok": True,
        "age": age,
        "zodiac": zodiac,
        "message": f"Профиль сохранён: {age} лет, знак зодиака — {zodiac}. Подборка новостей пересчитана.",
    }


@app.post("/api/habits")
def create_habit(payload: HabitCreateRequest, db: Session = Depends(get_db)):
    ensure_profile(db)
    h = Habit(title=payload.title.strip(), category=payload.category.strip() or "Общее")
    db.add(h)
    db.commit()
    db.refresh(h)
    return {"ok": True, "id": h.id, "message": f"Привычка «{h.title}» добавлена."}


@app.post("/api/habits/toggle")
def toggle_habit(payload: HabitToggleRequest, db: Session = Depends(get_db)):
    day_str = _validate_iso_date(payload.log_date)
    habit = db.query(Habit).filter(Habit.id == payload.habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Привычка не найдена.")

    log = (
        db.query(HabitLog)
        .filter(HabitLog.habit_id == habit.id, HabitLog.log_date == day_str)
        .first()
    )
    if log:
        log.completed = not log.completed
        state = log.completed
    else:
        log = HabitLog(habit_id=habit.id, log_date=day_str, completed=True)
        db.add(log)
        state = True
    db.commit()
    return {
        "ok": True,
        "completed": state,
        "message": f"Привычка «{habit.title}» на {day_str}: {'выполнена' if state else 'отметка снята'}.",
    }


@app.delete("/api/habits/{habit_id}")
def delete_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(Habit).filter(Habit.id == habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Привычка не найдена.")
    db.delete(habit)
    db.commit()
    return {"ok": True, "message": "Привычка удалена."}


@app.post("/api/entertainment/tarot")
def api_draw_tarot(payload: FunDrawRequest, db: Session = Depends(get_db)):
    day_str = _validate_iso_date(payload.selected_date)
    res = draw_tarot_card(db, day_str)
    return {"ok": True, **res}


@app.post("/api/entertainment/dice")
def api_roll_dice(payload: FunDrawRequest, db: Session = Depends(get_db)):
    day_str = _validate_iso_date(payload.selected_date)
    res = roll_virtual_dice(db, day_str)
    return {"ok": True, **res}


@app.post("/api/news/vote")
def api_vote_news(payload: NewsVoteRequest, db: Session = Depends(get_db)):
    prof = ensure_profile(db)
    try:
        apply_news_vote(db, prof, payload.article_key, payload.title, payload.category, payload.vote)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"ok": True, "message": f"Оценка учтена для рубрики «{payload.category}»."}


@app.post("/api/news/reset-adaptation")
def api_reset_news(db: Session = Depends(get_db)):
    prof = ensure_profile(db)
    reset_news_adaptation(db, prof)
    return {"ok": True, "message": "Параметры адаптации новостей сброшены."}
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
