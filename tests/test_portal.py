from unittest.mock import patch
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app

client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_profile_age_zodiac_and_validation():
    bad = client.post("/api/profile", json={"name": "Тест", "birth_date": "2099-01-01", "interests": ["Наука"]})
    assert bad.status_code == 400

    ok = client.post(
        "/api/profile",
        json={"name": "Паргев", "birth_date": "1995-05-15", "interests": ["Технологии", "Наука"]},
    )
    assert ok.status_code == 200
    data = ok.json()
    assert "Телец" in data["zodiac"]
    assert data["age"] >= 30


def test_habits_bound_to_selected_date_and_persistence():
    h = client.post("/api/habits", json={"title": "Пить 2 литра воды", "category": "Здоровье"}).json()
    hid = h["id"]

    client.post("/api/habits/toggle", json={"habit_id": hid, "log_date": "2026-12-08"})
    d1 = client.get("/api/dashboard?selected_date=2026-12-08&include_news=false").json()
    d2 = client.get("/api/dashboard?selected_date=2026-12-09&include_news=false").json()

    h_day1 = next(item for item in d1["habits"] if item["id"] == hid)
    h_day2 = next(item for item in d2["habits"] if item["id"] == hid)
    assert h_day1["completed_on_selected_date"] is True
    assert h_day2["completed_on_selected_date"] is False


def test_tarot_daily_rule_and_dice_unlimited():
    t1 = client.post("/api/entertainment/tarot", json={"selected_date": "2026-12-08"}).json()
    t2 = client.post("/api/entertainment/tarot", json={"selected_date": "2026-12-08"}).json()
    assert t1["already_drawn"] is False
    assert t2["already_drawn"] is True
    assert t1["title"] == t2["title"]

    r1 = client.post("/api/entertainment/dice", json={"selected_date": "2026-12-08"}).json()
    r2 = client.post("/api/entertainment/dice", json={"selected_date": "2026-12-08"}).json()
    assert 1 <= r1["value"] <= 6
    assert 1 <= r2["value"] <= 6


@patch("app.services.fetch_real_news_items")
def test_news_personalization_adaptation_and_reset(mock_fetch):
    mock_fetch.return_value = (
        [
            {"article_key": "a1", "title": "Новый прорыв в ИИ", "link": "https://example.com", "source": "Хабр", "published": "Сегодня", "category": "Технологии"},
            {"article_key": "a2", "title": "Финал чемпионата по футболу", "link": "https://example.com", "source": "Спорт", "published": "Сегодня", "category": "Спорт"},
        ],
        [],
    )
    client.post("/api/profile", json={"name": "Тест", "birth_date": "1998-04-10", "interests": ["Спорт"]})
    dash = client.get("/api/dashboard").json()
    assert dash["news"]["items"][0]["article_key"] == "a2"
    assert "Спорт" in dash["news"]["items"][0]["reason"]

    # Ставим лайк новости по технологиям — её рейтинг растёт
    client.post("/api/news/vote", json={"article_key": "a1", "title": "Новый прорыв в ИИ", "category": "Технологии", "vote": "like"})
    client.post("/api/news/vote", json={"article_key": "a1", "title": "Новый прорыв в ИИ", "category": "Технологии", "vote": "like"})
    client.post("/api/news/vote", json={"article_key": "a1", "title": "Новый прорыв в ИИ", "category": "Технологии", "vote": "like"})

    dash_after = client.get("/api/dashboard").json()
    assert dash_after["news"]["items"][0]["article_key"] == "a1"

    # Сброс адаптации
    client.post("/api/news/reset-adaptation")
    dash_reset = client.get("/api/dashboard").json()
    assert dash_reset["profile"]["adaptation_weights"] == {}
