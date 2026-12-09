import hashlib
import json
import random
from datetime import date, datetime
import httpx
from sqlalchemy.orm import Session
from app.models import UserProfile, Habit, HabitLog, NewsFeedback, FunActionLog

AVAILABLE_INTERESTS = [
    "Технологии",
    "Наука",
    "Бизнес",
    "Спорт",
    "Культура",
    "Здоровье",
]
NEWS_SOURCES = [
    {
        "name": "Spaceflight News (Наука)",
        "url": "https://api.spaceflightnewsapi.net/v4/articles/?limit=8",
        "type": "spaceflight",
        "default_cat": "Наука",
    },
    {
        "name": "DEV Community (Технологии)",
        "url": "https://dev.to/api/articles?per_page=8&top=1",
        "type": "devto",
        "default_cat": "Технологии",
    },
    {
        "name": "Hacker News (Бизнес и IT)",
        "url": "https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=8",
        "type": "hn",
        "default_cat": "Бизнес",
    },
    {
        "name": "ESPN (Спорт)",
        "url": "https://www.espn.com/espn/rss/news",
        "type": "rss",
        "default_cat": "Спорт",
    },
   
    {
        "name": "BBC Culture",
        "url": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
        "type": "rss",
        "default_cat": "Культура",
    },
    {
        "name": "BBC Health",
        "url": "https://feeds.bbci.co.uk/news/health/rss.xml",
        "type": "rss",
        "default_cat": "Здоровье",
    },
]

CATEGORY_KEYWORDS = {
    "Технологии": [
        "ии",
        "нейросет",
        "python",
        "код",
        "программ",
        "смартфон",
        "технолог",
        "робот",
        "данн",
        "api",
        "ai",
        "linux",
        "игр",
        "software",
        "computer",
    ],
    "Наука": [
        "учен",
        "космос",
        "физик",
        "исследован",
        "биол",
        "планет",
        "мозг",
        "открыт",
        "астроном",
        "климат",
        "квантов",
        "science",
        "nasa",
        "space",
    ],
    "Бизнес": [
        "рынок",
        "экономик",
        "банк",
        "финанс",
        "рубл",
        "доллар",
        "компан",
        "инвестиц",
        "бизнес",
        "стартап",
        "налог",
        "market",
        "business",
        "finance",
    ],
    "Спорт": [
        "football",
        "soccer",
        "sport",
        "match",
        "league",
        "champion",
        "championship",
        "team",
        "player",
        "coach",
        "tournament",
        "game",
        "basketball",
        "hockey",
        "теннис",
        "футбол",
        "хоккей",
        "матч",
        "чемпион",
        "олимпи",
    ],
    "Культура": [
        "кино",
        "фильм",
        "музык",
        "книг",
        "театр",
        "искусств",
        "музей",
        "выставк",
        "фестивал",
        "сериал",
        "movie",
        "music",
        "culture",
    ],
    "Здоровье": [
        "здоров",
        "врач",
        "медицин",
        "сон",
        "питан",
        "витамин",
        "организм",
        "болезн",
        "профилактик",
        "health",
        "medical",
    ],
}
TAROT_DECK = [
    ("0. Шут", "Время лёгкого старта и смелых экспериментов. Отличный день, чтобы попробовать новую привычку без страха ошибиться."),
    ("I. Маг", "Все инструменты уже в ваших руках. Фокус на одной главной задаче даст быстрый и заметный результат."),
    ("III. Императрица", "День роста, созидания и заботы о себе. Хорошо пойдёт обучение и наведение порядка в делах."),
    ("VI. Влюблённые", "Важный выбор по сердцу. Прислушайтесь к своим истинным приоритетам, а не к чужой суете."),
    ("VII. Колесница", "Движение вперёд и победа дисциплины. Закройте давно отложенный шаг — энергия на вашей стороне."),
    ("IX. Отшельник", "Полезно замедлиться, подвести итоги недели и отсечь информационный шум."),
    ("X. Колесо Фортуны", "Неожиданный поворот или удачное совпадение. Будьте готовы вовремя поймать шанс."),
    ("XVII. Звезда", "Вдохновение и ясный горизонт. Планы, начатые сегодня, принесут плоды в долгую."),
    ("XIX. Солнце", "Ясность, энергия и уверенность. Прекрасный момент для общения и завершения важных дел."),
    ("XXI. Мир", "Гармония и завершение цикла. Отметьте свои маленькие победы — вы движетесь в верном направлении."),
]

DAILY_AFFIRMATIONS = [
    "Маленький шаг каждый день сильнее редкого рывка раз в месяц.",
    "Сегодня я выбираю ясность, спокойный темп и фокус на главном.",
    "Порядок в привычках освобождает энергию для больших идей.",
    "Любая сложная задача решается, если разбить её на 15-минутные шаги.",
    "Я замечаю прогресс, даже когда он кажется небольшим.",
    "Лучшее время укрепить полезную привычку — прямо в выбранный день.",
]

HOROSCOPE_TEMPLATES = [
    "День благоприятен для структурирования планов и закрытия мелких хвостов. Вечером полезно уделить время отдыху без экранов.",
    "Хороший момент для свежих идей и общения с единомышленниками. Ваша наблюдательность поможет найти простое решение.",
    "Звёзды советуют держать ровный ритм: не берите на себя лишнего и обязательно отметьте выполненные привычки.",
    "Отличный день для обучения и анализа информации. Новости дня могут подсказать неожиданную идею для проекта.",
    "Фокус на здоровье и режиме дня принесёт максимум пользы. Доверяйте фактам и спокойному расчёту.",
]


def parse_and_validate_birth_date(birth_date_str: str) -> date:
    try:
        dt = datetime.strptime(birth_date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Неверный формат даты рождения. Используйте ГГГГ-ММ-ДД.")
    today = date.today()
    if dt > today:
        raise ValueError("Дата рождения не может быть в будущем.")
    if dt.year < 1900:
        raise ValueError("Укажите год рождения не ранее 1900.")
    return dt


def calculate_age_and_zodiac(birth_date_str: str) -> tuple[int, str]:
    bd = parse_and_validate_birth_date(birth_date_str)
    today = date.today()
    age = today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))

    m, d = bd.month, bd.day
    if (m == 3 and d >= 21) or (m == 4 and d <= 19):
        zodiac = "Овен ♈"
    elif (m == 4 and d >= 20) or (m == 5 and d <= 20):
        zodiac = "Телец ♉"
    elif (m == 5 and d >= 21) or (m == 6 and d <= 20):
        zodiac = "Близнецы ♊"
    elif (m == 6 and d >= 21) or (m == 7 and d <= 22):
        zodiac = "Рак ♋"
    elif (m == 7 and d >= 23) or (m == 8 and d <= 22):
        zodiac = "Лев ♌"
    elif (m == 8 and d >= 23) or (m == 9 and d <= 22):
        zodiac = "Дева ♍"
    elif (m == 9 and d >= 23) or (m == 10 and d <= 22):
        zodiac = "Весы ♎"
    elif (m == 10 and d >= 23) or (m == 11 and d <= 21):
        zodiac = "Скорпион ♏"
    elif (m == 11 and d >= 22) or (m == 12 and d <= 21):
        zodiac = "Стрелец ♐"
    elif (m == 12 and d >= 22) or (m == 1 and d <= 19):
        zodiac = "Козерог ♑"
    elif (m == 1 and d >= 20) or (m == 2 and d <= 18):
        zodiac = "Водолей ♒"
    else:
        zodiac = "Рыбы ♓"
    return age, zodiac


def ensure_profile(db: Session) -> UserProfile:
    prof = db.query(UserProfile).first()
    if not prof:
        prof = UserProfile(
            name="Пользователь",
            birth_date="1995-05-15",
            interests_json=json.dumps(["Технологии", "Наука", "Бизнес"], ensure_ascii=False),
            tag_weights_json="{}",
        )
        db.add(prof)
        db.flush()

        # Стартовые привычки для наглядности при первом открытии
        if db.query(Habit).count() == 0:
            today_str = date.today().isoformat()
            h1 = Habit(title="Утренняя зарядка 15 минут", category="Здоровье")
            h2 = Habit(title="Чтение профессиональной статьи", category="Развитие")
            db.add_all([h1, h2])
            db.flush()
            db.add(HabitLog(habit_id=h1.id, log_date=today_str, completed=True))

        db.commit()
        db.refresh(prof)
    return prof


def get_daily_entertainment(selected_date: str, zodiac: str) -> dict:
    seed_str = f"{selected_date}:{zodiac}"
    idx = int(hashlib.sha256(seed_str.encode("utf-8")).hexdigest(), 16)
    affirmation = DAILY_AFFIRMATIONS[idx % len(DAILY_AFFIRMATIONS)]
    horoscope = HOROSCOPE_TEMPLATES[(idx // 7) % len(HOROSCOPE_TEMPLATES)]
    return {
        "disclaimer": "Развлекательный блок: установка дня, гороскоп, Таро и кубик носят исключительно развлекательный характер.",
        "selected_date": selected_date,
        "zodiac": zodiac,
        "affirmation": affirmation,
        "horoscope": f"Для знака {zodiac} на {selected_date}: {horoscope}",
        "rules": {
            "tarot": "Правило Таро: вытягивается 1 карта дня на выбранную дату. Повторное нажатие в эту же дату покажет вашу карту дня; для новой карты выберите другой день.",
            "dice": "Правило кубика: бросать виртуальный кубик (1–6) можно неограниченное число раз для принятия бытовых решений или мини-игр.",
        },
    }
def draw_tarot_card(db: Session, selected_date: str) -> dict:
    existing = (
        db.query(FunActionLog)
        .filter(FunActionLog.action_type == "tarot", FunActionLog.action_date == selected_date)
        .first()
    )
    if existing:
        return {
            "already_drawn": True,
            "title": existing.result_title,
            "text": existing.result_text,
            "note": f"Карта дня на {selected_date} уже была вытянута ранее (правило: 1 карта на выбранную дату).",
        }
    card_title, card_text = random.choice(TAROT_DECK)
    log = FunActionLog(
        action_type="tarot",
        action_date=selected_date,
        result_title=card_title,
        result_text=card_text,
    )
    db.add(log)
    db.commit()
    return {
        "already_drawn": False,
        "title": card_title,
        "text": card_text,
        "note": f"Новая карта дня на {selected_date} вытянута!",
    }


def roll_virtual_dice(db: Session, selected_date: str) -> dict:
    val = random.randint(1, 6)
    hints = {
        1: "1 — Фокус на самой простой задаче прямо сейчас.",
        2: "2 — Отличный знак сделать небольшой перерыв и выпить воды.",
        3: "3 — Сделайте 3 полезных шага по списку привычек.",
        4: "4 — Удачный момент разобраться с текущими делами.",
        5: "5 — Высокий импульс: беритесь за интересную идею!",
        6: "6 — Максимальный бросок! Удача на вашей стороне.",
    }
    log = FunActionLog(
        action_type="dice",
        action_date=selected_date,
        result_title=f"Выпало: {val}",
        result_text=hints[val],
    )
    db.add(log)
    db.commit()
    return {"value": val, "title": log.result_title, "text": log.result_text}


def _classify_category(title: str, default_cat: str) -> str:
    low = title.lower()
    best_cat = default_cat
    best_hits = 0
    for cat, words in CATEGORY_KEYWORDS.items():
        hits = sum(1 for w in words if w in low)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def fetch_real_news_items() -> tuple[list[dict], list[str]]:
    import xml.etree.ElementTree as ET

    items: list[dict] = []
    errors: list[str] = []

    headers = {
        "User-Agent": "Mozilla/5.0 PersonalPortal/1.0",
        "Accept": "application/json, application/rss+xml, application/xml, text/xml",
    }

    with httpx.Client(
        timeout=7.0,
        follow_redirects=True,
        headers=headers,
    ) as client:
        for src in NEWS_SOURCES:
            try:
                response = client.get(src["url"])
                response.raise_for_status()

                source_type = src["type"]

                if source_type == "rss":
                    root = ET.fromstring(response.content)

                    for article in root.findall(".//item")[:15]:
                        title = (article.findtext("title") or "").strip()
                        link = (article.findtext("link") or "").strip()
                        published = (
                            article.findtext("pubDate") or ""
                        ).strip()[:16]

                        if title and link:
                            items.append({
                                "article_key": hashlib.md5(
                                    link.encode("utf-8")
                                ).hexdigest()[:16],
                                "title": title,
                                "link": link,
                                "source": src["name"],
                                "published": published or "Свежий выпуск",
                                "category": src.get("default_cat", "Спорт"),
                            })

                elif source_type == "spaceflight":
                    data = response.json()

                    for article in data.get("results", []):
                        title = (article.get("title") or "").strip()
                        link = (article.get("url") or "").strip()

                        if title and link:
                            items.append({
                                "article_key": hashlib.md5(
                                    link.encode("utf-8")
                                ).hexdigest()[:16],
                                "title": title,
                                "link": link,
                                "source": (
                                    article.get("news_site") or src["name"]
                                ),
                                "published": (
                                    article.get("published_at") or ""
                                )[:10] or "Свежий выпуск",
                                "category": _classify_category(
                                    title,
                                    src["default_cat"],
                                ),
                            })

                elif source_type == "devto":
                    data = response.json()

                    for article in data:
                        title = (article.get("title") or "").strip()
                        link = (article.get("url") or "").strip()

                        if title and link:
                            items.append({
                                "article_key": hashlib.md5(
                                    link.encode("utf-8")
                                ).hexdigest()[:16],
                                "title": title,
                                "link": link,
                                "source": "DEV.to",
                                "published": (
                                    article.get("readable_publish_date")
                                    or "Свежий выпуск"
                                ),
                                "category": _classify_category(
                                    title,
                                    src["default_cat"],
                                ),
                            })

                elif source_type == "hn":
                    data = response.json()

                    for hit in data.get("hits", []):
                        title = (hit.get("title") or "").strip()
                        link = (hit.get("url") or "").strip()

                        if title and link:
                            items.append({
                                "article_key": hashlib.md5(
                                    link.encode("utf-8")
                                ).hexdigest()[:16],
                                "title": title,
                                "link": link,
                                "source": "Hacker News",
                                "published": (
                                    hit.get("created_at") or ""
                                )[:10] or "Свежий выпуск",
                                "category": _classify_category(
                                    title,
                                    src["default_cat"],
                                ),
                            })

                elif source_type == "sports":
                    data = response.json()

                    for event in data.get("events") or []:
                        title = (event.get("strEvent") or "").strip()
                        link = (
                            event.get("strVideo")
                            or "https://www.thesportsdb.com/"
                        ).strip()

                        if title and link:
                            items.append({
                                "article_key": hashlib.md5(
                                    link.encode("utf-8")
                                ).hexdigest()[:16],
                                "title": title,
                                "link": link,
                                "source": src["name"],
                                "published": (
                                    event.get("dateEvent")
                                    or "Свежий выпуск"
                                ),
                                "category": "Спорт",
                            })

            except httpx.HTTPStatusError as exc:
                  errors.append(
                  f"Источник «{src['name']}» вернул HTTP "
                  f"{exc.response.status_code}."
            )
            except Exception as exc:
                  errors.append(
                  f"Источник «{src['name']}» временно недоступен "
                  f"({type(exc).__name__}: {exc})."
            )

    return items, errors

def rank_news_for_user(db: Session, prof: UserProfile) -> dict:
    raw_items, source_errors = fetch_real_news_items()

    interests = json.loads(prof.interests_json or "[]")
    weights = json.loads(prof.tag_weights_json or "{}")
    age, _ = calculate_age_and_zodiac(prof.birth_date)

    votes = {
        vote.article_key: vote.vote
        for vote in db.query(NewsFeedback).all()
    }

    ranked = []

    for item in raw_items:
        category = item["category"]

        # В ленте остаются только выбранные пользователем категории.
        if category not in interests:
            continue

        score = 100.0
        reasons = [
            f"совпадает с выбранным интересом «{category}» (+100)"
        ]

        learned_weight = float(weights.get(category, 0.0))
        score += learned_weight * 10.0

        if learned_weight > 0:
            reasons.append(
                f"адаптация рубрики «{category}»: "
                f"+{learned_weight * 10:.1f}"
            )
        elif learned_weight < 0:
            reasons.append(
                f"адаптация рубрики «{category}»: "
                f"{learned_weight * 10:.1f}"
            )

        if age < 30 and category in ("Технологии", "Наука"):
            score += 5.0
            reasons.append("возрастной профиль: технологии и наука (+5)")
        elif age >= 30 and category in ("Бизнес", "Здоровье"):
            score += 5.0
            reasons.append("возрастной профиль: бизнес и здоровье (+5)")

        vote = votes.get(item["article_key"])

        if vote == "like":
            score += 50.0
            reasons.append("отмечено как «Интересно» (+50)")
        elif vote == "dislike":
            score -= 50.0
            reasons.append("отмечено как «Не интересно» (-50)")

        ranked.append({
            **item,
            "score": round(score, 2),
            "reason": "; ".join(reasons),
            "user_vote": vote,
        })

    ranked.sort(
        key=lambda item: (
            -interests.index(item["category"]),
            item["score"],
        ),
        reverse=True,
    )

    return {
        "items": ranked[:15],
        "source_errors": source_errors,
        "all_sources_failed": len(ranked) == 0,
        "adaptation_weights": weights,
        "active_interests": interests,
    }


def apply_news_vote(db: Session, prof: UserProfile, article_key: str, title: str, category: str, vote: str) -> None:
    if vote not in ("like", "dislike"):
        raise ValueError("Допустимые значения оценки: like или dislike.")
    existing = db.query(NewsFeedback).filter(NewsFeedback.article_key == article_key).first()
    if existing:
        existing.vote = vote
    else:
        db.add(NewsFeedback(article_key=article_key, title=title, category=category, vote=vote))

    weights: dict[str, float] = json.loads(prof.tag_weights_json or "{}")
    cur = float(weights.get(category, 0.0))
    if vote == "like":
        weights[category] = round(min(6.0, cur + 1.0), 1)
    else:
        weights[category] = round(max(-6.0, cur - 1.0), 1)
    prof.tag_weights_json = json.dumps(weights, ensure_ascii=False)
    db.commit()


def reset_news_adaptation(db: Session, prof: UserProfile) -> None:
    db.query(NewsFeedback).delete()
    prof.tag_weights_json = "{}"
    db.commit()
