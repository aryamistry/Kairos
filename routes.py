"""API route handlers — JSON endpoints for the multi-page app."""
import logging
import traceback
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models import User, ChatMessage
from security import get_current_user, require_user, set_auth_cookie
from schemas import (
    UserSignup, UserLogin, UserUpdate,
    OnboardingData, TopicToggle, CityComplete,
    ChatAIRequest, QuizSubmit, BurnoutRequest, BurnoutAssessment,
)
from services import (
    signup_user, login_user,
    toggle_topic, complete_city,
    get_user_stats, generate_roadmap, chat_with_ai, check_achievements,
    generate_quiz, submit_quiz, apply_burnout_mode, submit_burnout_assessment,
    get_today_schedule,
)
from roadmap_data import get_roadmap_data, list_roadmaps
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api")
_CHAT_HISTORY_LIMIT = 100


# ── HEALTH ──────────────────────────────────────────────────────────────────

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ── AUTH ─────────────────────────────────────────────────────────────────────

@router.post("/auth/signup", status_code=status.HTTP_201_CREATED)
async def api_signup(data: UserSignup, response: Response, db: AsyncSession = Depends(get_db)):
    try:
        result = await signup_user(data, db)
        await db.commit()
        set_auth_cookie(response, result["token"].access_token)
        return {
            "success": True,
            "token": result["token"].model_dump(),
            "user": {"id": result["user"].id, "name": result["user"].name, "email": result["user"].email},
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.error("Signup error:\n%s", traceback.format_exc())
        raise HTTPException(status_code=500, detail="An error occurred during signup. Please try again.")


@router.post("/auth/login")
async def api_login(data: UserLogin, response: Response, db: AsyncSession = Depends(get_db)):
    try:
        result = await login_user(data, db)
        await db.commit()
        set_auth_cookie(response, result["token"].access_token)
        return {
            "success": True,
            "token": result["token"].model_dump(),
            "user": {"id": result["user"].id, "name": result["user"].name, "email": result["user"].email},
        }
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception:
        logger.error("Login error:\n%s", traceback.format_exc())
        raise HTTPException(status_code=500, detail="An error occurred during login. Please try again.")


@router.get("/auth/me")
async def api_me(user: User = Depends(require_user)):
    from datetime import date
    today = date.today().isoformat()
    needs_burnout_check = user.last_burnout_check != today
    
    return {
        "id": user.id, "name": user.name, "email": user.email,
        "goal": user.goal, "study_time": user.study_time, "energy_level": user.energy_level,
        "xp": user.xp, "streak": user.streak, "level": user.level,
        "roadmap_id": user.roadmap_id, "current_city_id": user.current_city_id,
        "completed_cities": user.completed_cities or [],
        "completed_topics": user.completed_topics or [],
        "quiz_passed": user.quiz_passed or [],
        "today_schedule": get_today_schedule(user),
        "needs_burnout_check": needs_burnout_check,
        "last_burnout_check": user.last_burnout_check,
    }


@router.patch("/auth/me")
async def api_update_me(data: UserUpdate, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    if data.name is not None:
        user.name = data.name
    if data.goal is not None:
        user.goal = data.goal
    if data.study_time is not None:
        user.study_time = data.study_time
    if data.energy_level is not None:
        user.energy_level = data.energy_level
    await db.flush()
    await db.commit()
    return {"success": True, "user": {"name": user.name, "goal": user.goal}}


# ── ONBOARDING ───────────────────────────────────────────────────────────────

@router.post("/onboarding")
async def api_onboarding(data: OnboardingData, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    """Generate AI roadmap and build daily schedule."""
    from datetime import date as date_type
    result = await generate_roadmap(data)
    roadmap = result["roadmap"]
    topics_per_day = result.get("topics_per_day", 3)

    # Collect all topic IDs in order
    all_topic_ids = [t["id"] for city in roadmap["cities"] for t in city["topics"]]

    # Build schedule starting today
    from services import _build_schedule
    today = datetime.now(timezone.utc).date()
    schedule = _build_schedule(all_topic_ids, topics_per_day, today)

    user.custom_roadmap = roadmap
    user.roadmap_id = data.roadmap_type
    user.goal = data.goal
    user.study_time = data.time
    user.energy_level = data.energy
    user.topics_per_day = topics_per_day
    user.daily_schedule = schedule
    user.roadmap_start_date = today.isoformat()
    user.completed_topics = []
    user.completed_cities = []
    user.quiz_passed = []
    user.current_city_id = roadmap["cities"][0]["id"]

    await db.flush()
    await db.commit()
    return {"success": True, "redirect": "/dashboard", "topics_per_day": topics_per_day}


# ── ROADMAPS ─────────────────────────────────────────────────────────────────

@router.get("/roadmaps")
async def api_roadmaps(user: Optional[User] = Depends(get_current_user)):
    roadmap_id = user.roadmap_id if user else "web-dev"
    return {"roadmaps": list_roadmaps(roadmap_id)}


@router.get("/roadmaps/current")
async def api_current_roadmap(user: User = Depends(require_user)):
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    return {"roadmap": rm}


@router.post("/roadmaps/switch/{roadmap_id}")
async def api_switch_roadmap(roadmap_id: str, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    user.roadmap_id = roadmap_id
    user.custom_roadmap = None
    user.completed_cities = []
    user.completed_topics = []
    user.quiz_passed = []
    user.current_city_id = 1
    user.xp = 0
    user.daily_schedule = None
    await db.flush()
    await db.commit()
    return {"success": True, "redirect": "/dashboard"}


# ── PROGRESS ─────────────────────────────────────────────────────────────────

@router.post("/progress/topic")
async def api_toggle_topic(data: TopicToggle, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    try:
        result = await toggle_topic(user, data, db)
        await db.commit()
        if result.get("requires_quiz"):
            return {"success": True, **result}
        await check_achievements(user, db)
        await db.commit()
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/progress/city")
async def api_complete_city(data: CityComplete, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    try:
        result = await complete_city(user, data, db)
        await db.commit()
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


class ChatbotTopicComplete(BaseModel):
    topic_title: str
    topic_slug: str


def find_topic_by_chatbot_info(roadmap: dict, title: str, slug: str):
    t_clean = title.lower().replace(" ", "").replace("&", "and").replace("-", "")
    s_clean = slug.lower().replace("-", "").replace("_", "")
    
    # Try title/slug match
    for city in roadmap["cities"]:
        for topic in city["topics"]:
            name_clean = topic["name"].lower().replace(" ", "").replace("&", "and").replace("-", "")
            id_clean = topic["id"].lower()
            
            if name_clean in t_clean or t_clean in name_clean or id_clean in s_clean or s_clean in id_clean:
                return topic["id"], city["id"]
                
    # Fallback to word match
    for city in roadmap["cities"]:
        for topic in city["topics"]:
            words = [w for w in topic["name"].lower().split() if len(w) > 3]
            if any(w in title.lower() for w in words):
                return topic["id"], city["id"]
                
    return None, None


@router.post("/progress/chatbot/complete")
async def api_chatbot_complete(data: ChatbotTopicComplete, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    topic_id, city_id = find_topic_by_chatbot_info(rm, data.topic_title, data.topic_slug)
    
    if not topic_id or not city_id:
        logger.warning(f"Could not map chatbot topic: title={data.topic_title}, slug={data.topic_slug}")
        return {"success": False, "detail": "Could not map topic to current roadmap"}
        
    # Mark quiz as passed
    quiz_passed_set = set(user.quiz_passed or [])
    if topic_id not in quiz_passed_set:
        quiz_passed_set.add(topic_id)
        user.quiz_passed = list(quiz_passed_set)
        
    # Mark topic as completed
    completed = set(user.completed_topics or [])
    if topic_id not in completed:
        completed.add(topic_id)
        user.xp += 50
        user.completed_topics = list(completed)
        user.level = (user.xp // 500) + 1
        await db.flush()
        from services import rebalance_schedule
        await rebalance_schedule(user)
        await check_achievements(user, db)
        await db.commit()
        return {"success": True, "topic_id": topic_id, "city_id": city_id, "xp": user.xp}
        
    return {"success": True, "topic_id": topic_id, "city_id": city_id, "detail": "Already completed"}


# ── SCHEDULE ─────────────────────────────────────────────────────────────────

@router.get("/schedule/today")
async def api_today_schedule(user: User = Depends(require_user)):
    """Return today's scheduled topics with full topic details."""
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    topic_map = {t["id"]: {**t, "city_id": c["id"], "city_name": c["name"], "city_color": c["color"]}
                 for c in rm["cities"] for t in c["topics"]}
    sched = get_today_schedule(user)
    sched["topics"] = [topic_map[tid] for tid in sched["topic_ids"] if tid in topic_map]
    return sched


@router.post("/schedule/burnout")
async def api_burnout(data: BurnoutRequest, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    """Lighten today's schedule when user is burnt out."""
    result = await apply_burnout_mode(user, data.message)
    await db.flush()
    await db.commit()
    return {"success": True, **result}


@router.post("/assessment/burnout")
async def api_burnout_assessment(data: BurnoutAssessment, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    """Submit daily burnout assessment on login."""
    result = await submit_burnout_assessment(user, data, db)
    return {"success": True, **result}


# ── QUIZ ─────────────────────────────────────────────────────────────────────

@router.post("/quiz/start")
async def api_quiz_start(data: TopicToggle, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    """Generate a quiz for a topic. Returns questions (without answers)."""
    try:
        attempt = await generate_quiz(user, data.topic_id, data.city_id, db)
        await db.commit()
        # Return questions WITHOUT the answer field
        questions_safe = [{"q": q["q"], "options": q["options"]} for q in attempt.questions]
        return {
            "success": True,
            "attempt_id": attempt.id,
            "topic_id": attempt.topic_id,
            "questions": questions_safe,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/quiz/submit")
async def api_quiz_submit(data: QuizSubmit, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    """Submit quiz answers. If passed (≥80%), topic can be marked done."""
    try:
        result = await submit_quiz(user, data, db)
        if result["passed"]:
            await check_achievements(user, db)
        await db.commit()
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── STATS ─────────────────────────────────────────────────────────────────────

@router.get("/stats")
async def api_stats(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    return await get_user_stats(user, db)


# ── CHAT ──────────────────────────────────────────────────────────────────────

@router.get("/chat/history")
async def api_chat_history(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.user_id == user.id)
        .order_by(ChatMessage.created_at.desc()).limit(_CHAT_HISTORY_LIMIT)
    )
    messages = list(reversed(result.scalars().all()))
    return {
        "messages": [
            {"id": m.id, "role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}
            for m in messages
        ]
    }


@router.post("/chat")
async def api_chat(data: ChatAIRequest, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    user_msg = ChatMessage(user_id=user.id, role="user", content=data.message)
    db.add(user_msg)
    await db.flush()
    response = await chat_with_ai(user, data)
    ai_msg = ChatMessage(user_id=user.id, role="assistant", content=response)
    db.add(ai_msg)
    await db.flush()
    await check_achievements(user, db)
    await db.commit()
    return {"response": response}
