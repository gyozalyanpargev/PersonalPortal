from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    name: str = Field(default="Пользователь", min_length=1, max_length=60)
    birth_date: str = Field(..., description="YYYY-MM-DD")
    interests: list[str] = Field(default_factory=list)


class HabitCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    category: str = Field(default="Общее", max_length=40)


class HabitToggleRequest(BaseModel):
    habit_id: int
    log_date: str


class NewsVoteRequest(BaseModel):
    article_key: str
    title: str
    category: str
    vote: str  # "like" | "dislike"


class FunDrawRequest(BaseModel):
    selected_date: str
