from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Пользователь")
    birth_date = Column(String, default="1995-05-15")
    interests_json = Column(String, default='["Технологии", "Наука", "Бизнес"]')
    tag_weights_json = Column(String, default="{}")
    updated_at = Column(DateTime, default=datetime.utcnow)


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, default="Здоровье")
    created_at = Column(DateTime, default=datetime.utcnow)

    logs = relationship("HabitLog", back_populates="habit", cascade="all, delete-orphan")


class HabitLog(Base):
    __tablename__ = "habit_logs"
    __table_args__ = (UniqueConstraint("habit_id", "log_date", name="uq_habit_date"),)

    id = Column(Integer, primary_key=True, index=True)
    habit_id = Column(Integer, ForeignKey("habits.id"), nullable=False)
    log_date = Column(String, nullable=False, index=True)
    completed = Column(Boolean, default=True)

    habit = relationship("Habit", back_populates="logs")


class NewsFeedback(Base):
    __tablename__ = "news_feedback"

    id = Column(Integer, primary_key=True, index=True)
    article_key = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    vote = Column(String, nullable=False)  # "like" or "dislike"
    created_at = Column(DateTime, default=datetime.utcnow)


class FunActionLog(Base):
    __tablename__ = "fun_action_logs"

    id = Column(Integer, primary_key=True, index=True)
    action_type = Column(String, nullable=False)  # "tarot" or "dice"
    action_date = Column(String, nullable=False, index=True)
    result_title = Column(String, nullable=False)
    result_text = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
