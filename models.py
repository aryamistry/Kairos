"""Database models for KAIROS learning platform."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean,
    ForeignKey, JSON, Float, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


def _utcnow() -> datetime:
    """Python-side UTC timestamp — works correctly with ORM flush."""
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)

    # Profile
    goal = Column(String(500), nullable=True)
    study_time = Column(Float, default=2.0)       # hours/day
    energy_level = Column(Integer, default=5)      # 1-10
    
    # Burnout tracking
    last_burnout_check = Column(String(10), nullable=True)  # "YYYY-MM-DD"
    burnout_energy = Column(Integer, default=5)     # 1-10 (daily energy assessment)
    burnout_motivation = Column(Integer, default=5)  # 1-10
    burnout_stress = Column(Integer, default=5)      # 1-10
    burnout_sleep = Column(Integer, default=5)       # 1-10

    # Gamification
    xp = Column(Integer, default=0)
    streak = Column(Integer, default=1)
    last_active = Column(DateTime(timezone=True), server_default=func.now())
    level = Column(Integer, default=1)

    # State
    roadmap_id = Column(String(50), default="web-dev")
    custom_roadmap = Column(JSON, nullable=True)
    current_city_id = Column(Integer, default=1)
    completed_cities = Column(JSON, default=list)   # [city_id, ...]
    completed_topics = Column(JSON, default=list)   # [topic_id, ...]

    # ── Scheduling ──────────────────────────────────────────────────────────
    # daily_schedule: { "YYYY-MM-DD": ["topic_id", ...], ... }
    # Populated by Gemini at onboarding and rebalanced on missed days / ahead days.
    daily_schedule = Column(JSON, nullable=True)
    roadmap_start_date = Column(String(10), nullable=True)   # "YYYY-MM-DD"
    topics_per_day = Column(Integer, default=3)              # baseline from study_time

    # ── Quiz tracking ────────────────────────────────────────────────────────
    # quiz_passed: ["topic_id", ...]  — topics whose quiz was passed (≥80%)
    quiz_passed = Column(JSON, default=list)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=_utcnow)

    # Relationships
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")
    achievements = relationship("Achievement", back_populates="user", cascade="all, delete-orphan")
    quizzes = relationship("QuizAttempt", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_user_xp", "xp"),
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)   # 'user' | 'assistant'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="chat_messages")

    __table_args__ = (
        Index("idx_chat_user", "user_id", "created_at"),
    )


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    badge_id = Column(String(50), nullable=False)
    badge_name = Column(String(100), nullable=False)
    badge_icon = Column(String(10), nullable=False)
    description = Column(String(255), nullable=False)
    earned_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="achievements")

    __table_args__ = (
        UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),
        Index("idx_ach_user", "user_id"),
    )


class QuizAttempt(Base):
    """Stores every quiz attempt so we can show history and enforce 80% gate."""
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(String(50), nullable=False)
    city_id = Column(Integer, nullable=False)
    # questions: [{"q": "...", "options": ["a","b","c","d"], "answer": 0}, ...]
    questions = Column(JSON, nullable=False)
    # user_answers: [0, 2, 1, ...]  — index of chosen option per question
    user_answers = Column(JSON, nullable=True)
    score_pct = Column(Integer, nullable=True)   # 0-100, null = not submitted yet
    passed = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    submitted_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="quizzes")

    __table_args__ = (
        Index("idx_quiz_user_topic", "user_id", "topic_id"),
    )

