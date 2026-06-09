"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime


# ── Base Config ──────────────────────────────────────────────────────────────

class KairosBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        validate_assignment=True,
        str_strip_whitespace=True,
        json_encoders={datetime: lambda v: v.isoformat()},
    )


# ── Shared validators ─────────────────────────────────────────────────────────

def _validate_password_bytes(v: str) -> str:
    """Validate password doesn't exceed bcrypt's 72-byte UTF-8 limit."""
    byte_length = len(v.encode("utf-8"))
    if byte_length > 72:
        raise ValueError(
            f"password is {byte_length} bytes when UTF-8 encoded, "
            f"but bcrypt has a 72-byte limit. "
            f"Use a shorter password or fewer non-ASCII characters."
        )
    return v


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserSignup(KairosBase):
    name: str = Field(..., min_length=2, max_length=100,
                      pattern=r'^[\w\s\-]+$',
                      description="User's display name")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=6, max_length=128,
                          description="Min 6 chars, max 72 bytes when UTF-8 encoded")

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, v: str) -> str:
        return _validate_password_bytes(v)


class UserLogin(KairosBase):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, v: str) -> str:
        return _validate_password_bytes(v)


class TokenResponse(KairosBase):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ── User ──────────────────────────────────────────────────────────────────────

class UserUpdate(KairosBase):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    goal: Optional[str] = Field(None, max_length=500)
    study_time: Optional[float] = Field(None, ge=0.5, le=10)
    energy_level: Optional[int] = Field(None, ge=1, le=10)


# ── Onboarding ────────────────────────────────────────────────────────────────

class OnboardingData(KairosBase):
    goal: str = Field(..., min_length=5, max_length=500)
    roadmap_type: str = Field(..., pattern=r'^[\w\-]+$')
    time: float = Field(..., ge=0.5, le=10)
    energy: int = Field(..., ge=1, le=10)


# ── Roadmap ───────────────────────────────────────────────────────────────────

class Topic(KairosBase):
    id: str
    name: str
    desc: str


class City(KairosBase):
    id: int
    name: str
    state: str
    pos: Dict[str, float]
    color: str
    emoji: str
    topics: List[Topic]


class Roadmap(KairosBase):
    id: str
    name: str
    icon: str
    desc: str
    color: str
    source: Optional[str] = None
    custom_note: Optional[str] = None
    cities: List[City]


class RoadmapListItem(KairosBase):
    id: str
    name: str
    icon: str
    desc: str
    color: str
    source: Optional[str] = None
    city_count: int
    topic_count: int
    is_active: bool = False


# ── Progress ──────────────────────────────────────────────────────────────────

class TopicToggle(KairosBase):
    topic_id: str = Field(..., min_length=1)
    city_id: int = Field(..., ge=1)


class CityComplete(KairosBase):
    city_id: int = Field(..., ge=1)


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatMessageResponse(KairosBase):
    id: int
    role: str
    content: str
    created_at: datetime


class ChatAIRequest(KairosBase):
    message: str = Field(..., min_length=1, max_length=2000)
    history: List[Dict[str, str]] = []


# ── Quiz ──────────────────────────────────────────────────────────────────────

class QuizSubmit(KairosBase):
    attempt_id: int
    answers: List[int]


class QuizResult(KairosBase):
    score_pct: int
    passed: bool
    correct: int
    total: int
    xp_earned: int


# ── Schedule ──────────────────────────────────────────────────────────────────

class BurnoutRequest(KairosBase):
    message: str = Field(default="I'm feeling burnt out today", max_length=500)


class BurnoutAssessment(KairosBase):
    """Daily burnout check on login"""
    energy: int = Field(..., ge=1, le=10, description="Energy level 1-10")
    motivation: int = Field(..., ge=1, le=10, description="Motivation level 1-10")
    stress: int = Field(..., ge=1, le=10, description="Stress level 1-10 (1=low, 10=high)")
    sleep: int = Field(..., ge=1, le=10, description="Sleep quality 1-10")

