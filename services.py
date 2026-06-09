"""Business logic layer — keeps routes thin."""
import json
import logging
import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone, date
from typing import Optional

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import User, Achievement, QuizAttempt
from schemas import (
    UserSignup, UserLogin, OnboardingData,
    TopicToggle, CityComplete,
    ChatAIRequest, QuizSubmit,
)
from security import hash_password, verify_password, create_token_response
from config import get_settings
from roadmap_data import get_roadmap_data, list_roadmaps  # re-export for routes

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Shared HTTP client ──────────────────────────────────────────────────────
_http_client: Optional[httpx.AsyncClient] = None

def _get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=settings.AI_TIMEOUT)
    return _http_client

# ── Gemini AI ───────────────────────────────────────────────────────────────

def _get_gemini_keys() -> list[str]:
    """
    Return all configured Gemini API keys in order.
    Supports up to 3 keys: GEMINI_API_KEY, GEMINI_API_KEY_2, GEMINI_API_KEY_3.
    On a 429 from key N, the caller automatically tries key N+1.
    """
    keys = []
    for attr in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        k = getattr(settings, attr, None)
        if k:
            keys.append(k)
    return keys


async def _call_claude(contents: list) -> Optional[str]:
    """
    Call Claude/Anthropic as fallback when Gemini fails.
    Converts Gemini-style contents to Claude-style messages.
    """
    if not settings.ANTHROPIC_API_KEY:
        logger.debug("Claude fallback: No ANTHROPIC_API_KEY configured")
        return None

    try:
        client = _get_http_client()
        
        # Convert Gemini-style contents to Claude-style messages
        messages = []
        for content_item in contents:
            role = "user" if content_item["role"] == "user" else "assistant"
            text = content_item["parts"][0]["text"] if content_item["parts"] else ""
            messages.append({
                "role": role,
                "content": text
            })

        payload = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": settings.AI_MAX_TOKENS,
            "messages": messages[-20:]  # Last 20 messages for context
        }

        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json=payload
        )

        if resp.status_code == 200:
            res_json = resp.json()
            response_text = res_json["content"][0]["text"]
            logger.info("Claude fallback SUCCESS: response_length=%d", len(response_text))
            return response_text
        
        logger.warning("Claude fallback: status %d, body=%s", resp.status_code, resp.text[:200])
        return None

    except Exception as e:
        logger.exception("Claude fallback call failed: %s", str(e))
        return None


async def _call_gemini(prompt: str, expect_json: bool = True) -> Optional[str]:
    """
    Call Gemini with automatic key rotation and model fallback.
    Tries gemini-2.0-flash then gemini-1.5-flash on quota exhaustion.
    """
    keys = _get_gemini_keys()
    if not keys:
        return None

    models_to_try = [settings.GEMINI_MODEL]
    if settings.GEMINI_MODEL != "gemini-1.5-flash":
        models_to_try.append("gemini-1.5-flash")

    for model in models_to_try:
        base_url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        payload: dict = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": settings.AI_MAX_TOKENS,
            },
        }
        if expect_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        client = _get_http_client()
        all_quota_exhausted = True

        for i, key in enumerate(keys):
            try:
                resp = await client.post(f"{base_url}?key={key}", json=payload)

                if resp.status_code == 200:
                    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

                if resp.status_code == 429:
                    body = resp.text
                    if "free_tier" in body or "quota" in body.lower():
                        logger.warning("Gemini: key %d quota exhausted on model=%s", i + 1, model)
                        continue  # try next key
                    # Transient rate limit — wait and retry once
                    await asyncio.sleep(2)
                    resp2 = await client.post(f"{base_url}?key={key}", json=payload)
                    if resp2.status_code == 200:
                        return resp2.json()["candidates"][0]["content"]["parts"][0]["text"]
                    all_quota_exhausted = False
                    continue

                logger.warning("Gemini: key %d model=%s status=%d", i + 1, model, resp.status_code)
                all_quota_exhausted = False
                return None

            except Exception as e:
                logger.exception("Gemini: key %d model=%s exception: %s", i + 1, model, str(e))
                all_quota_exhausted = False

        if all_quota_exhausted:
            logger.warning("Gemini: All keys quota-exhausted on model=%s, trying next model", model)

    logger.warning("All Gemini models and keys exhausted")
    return None


async def _call_gemini_chat(contents: list) -> Optional[str]:
    """
    Call Gemini with a multi-turn contents array, with automatic key rotation on 429.
    Tries gemini-2.0-flash first, then falls back to gemini-1.5-flash on quota errors.
    """
    keys = _get_gemini_keys()
    if not keys:
        logger.error("Gemini chat: No API keys configured")
        return None

    # Try primary model then fallback model
    models_to_try = [settings.GEMINI_MODEL]
    if settings.GEMINI_MODEL != "gemini-1.5-flash":
        models_to_try.append("gemini-1.5-flash")

    for model in models_to_try:
        base_url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        payload: dict = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.8,
                "maxOutputTokens": settings.AI_MAX_TOKENS,
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"},
            ],
        }

        client = _get_http_client()
        all_quota_exhausted = True

        for i, key in enumerate(keys):
            retry_count = 0
            max_retries = 1
            base_delay = 1

            while retry_count <= max_retries:
                try:
                    logger.debug("Gemini chat: model=%s key=%d/%d retry=%d", model, i + 1, len(keys), retry_count)
                    resp = await client.post(f"{base_url}?key={key}", json=payload)

                    if resp.status_code == 200:
                        try:
                            res_json = resp.json()
                            response_text = res_json["candidates"][0]["content"]["parts"][0]["text"]
                            logger.info("Gemini chat SUCCESS: model=%s key=%d response_len=%d", model, i + 1, len(response_text))
                            return response_text
                        except (KeyError, IndexError, TypeError) as e:
                            logger.error("Gemini chat: Malformed response model=%s key=%d: %s", model, i + 1, str(e))
                            return None

                    if resp.status_code == 429:
                        # Check if it's a quota error (not a rate limit that retrying would fix)
                        body = resp.text
                        if "free_tier" in body or "quota" in body.lower():
                            logger.warning("Gemini chat: key %d quota exhausted on model=%s, trying next key", i + 1, model)
                            break  # try next key, don't retry this one
                        # Rate limit — retry with backoff
                        if retry_count < max_retries:
                            delay = base_delay * (2 ** retry_count)
                            logger.warning("Gemini chat: key %d rate-limited, retrying in %ds", i + 1, delay)
                            await asyncio.sleep(delay)
                            retry_count += 1
                            all_quota_exhausted = False
                            continue
                        break

                    # Non-429 error
                    logger.error("Gemini chat: key %d model=%s status=%d body=%s", i + 1, model, resp.status_code, resp.text[:200])
                    all_quota_exhausted = False
                    return None

                except Exception as e:
                    logger.exception("Gemini chat: key %d model=%s exception: %s", i + 1, model, str(e))
                    if retry_count < max_retries:
                        await asyncio.sleep(base_delay)
                        retry_count += 1
                        all_quota_exhausted = False
                    else:
                        break

        if all_quota_exhausted:
            logger.warning("Gemini chat: All keys quota-exhausted on model=%s, trying fallback model", model)
            continue  # try next model

    logger.error("Gemini chat EXHAUSTED: All models and keys failed")
    return None


def _inject_resources_into_roadmap(roadmap: dict, base_roadmap: dict) -> dict:
    """
    Post-process a Gemini-generated roadmap to inject real resources from base roadmap.
    Matches topics by name similarity and adds resource links.
    """
    # Build a resource lookup from base roadmap: topic_name_lower -> [resources]
    resource_map: dict[str, list] = {}
    for city in base_roadmap.get("cities", []):
        for topic in city.get("topics", []):
            topic_name = topic.get("name", "").lower()
            resources = topic.get("resources", [])
            if resources and topic_name:
                resource_map[topic_name] = resources
    
    # Inject resources into generated roadmap
    for city in roadmap.get("cities", []):
        for topic in city.get("topics", []):
            topic_name = topic.get("name", "").lower()
            if topic_name in resource_map:
                topic["resources"] = deepcopy(resource_map[topic_name])
            else:
                # Fuzzy match: find topics with similar words
                topic_words = set(topic_name.split())
                for base_name, resources in resource_map.items():
                    base_words = set(base_name.split())
                    overlap = topic_words & base_words
                    if len(overlap) >= 2:  # At least 2 words match
                        topic["resources"] = deepcopy(resources)
                        break
                else:
                    # No match found, use empty list
                    topic["resources"] = []
    
    return roadmap


def _parse_json_safe(text: str) -> Optional[dict | list]:
    """Strip markdown fences and parse JSON."""
    clean = text.strip()
    if clean.startswith("```"):
        clean = clean.split("\n", 1)[-1]
        clean = clean.rsplit("```", 1)[0]
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        return None


# ── AUTH SERVICE ────────────────────────────────────────────────────────────

async def signup_user(data: UserSignup, db: AsyncSession) -> dict:
    result = await db.execute(select(User).where(User.email == data.email.lower()))
    if result.scalar_one_or_none():
        raise ValueError("An account with this email already exists")
    user = User(
        email=data.email.lower().strip(),
        name=data.name.strip(),
        password_hash=hash_password(data.password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return {"user": user, "token": create_token_response(user.id)}


async def login_user(data: UserLogin, db: AsyncSession) -> dict:
    result = await db.execute(
        select(User).where(User.email == data.email.lower().strip())
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.password, user.password_hash):
        raise ValueError("Invalid email or password")
    await update_user_streak(user)
    # Rebalance schedule for missed days on every login
    await rebalance_schedule(user)
    await db.flush()
    return {"user": user, "token": create_token_response(user.id)}


# ── STREAK SERVICE ──────────────────────────────────────────────────────────

async def update_user_streak(user: User) -> None:
    today = datetime.now(timezone.utc).date()
    if user.last_active:
        last_active = user.last_active
        if isinstance(last_active, str):
            last_active = datetime.fromisoformat(last_active)
        last = last_active.date() if hasattr(last_active, "date") else last_active
        if last == today:
            return
        yesterday = today - timedelta(days=1)
        user.streak = (user.streak + 1) if last == yesterday else 1
    user.last_active = datetime.now(timezone.utc)
    user.level = (user.xp // 500) + 1

# ── SCHEDULE SERVICE ────────────────────────────────────────────────────────

def _topics_per_day_from_study_time(study_time: float, energy: int) -> int:
    """
    Map study_time (h/day) + energy to a baseline topics-per-day count.
    2h/day  → ~2 topics  (more cities, more checkpoints)
    4h/day  → ~3 topics
    6h/day  → ~4 topics
    8h/day  → ~5 topics
    10h/day → ~6 topics
    Energy scales ±1 topic.
    """
    base = max(1, round(study_time * 0.6))
    if energy >= 8:
        base += 1
    elif energy <= 3:
        base = max(1, base - 1)
    return base


def _build_schedule(all_topic_ids: list[str], topics_per_day: int,
                    start_date: date) -> dict[str, list[str]]:
    """
    Distribute topic_ids across calendar days starting from start_date.
    Returns {"YYYY-MM-DD": ["topic_id", ...], ...}
    """
    schedule: dict[str, list[str]] = {}
    day = start_date
    for i in range(0, len(all_topic_ids), topics_per_day):
        chunk = all_topic_ids[i: i + topics_per_day]
        schedule[day.isoformat()] = chunk
        day += timedelta(days=1)
    return schedule


async def rebalance_schedule(user: User) -> None:
    """
    Called on every login. Detects missed days and pushes unfinished topics
    forward. Also compresses future days if user is ahead of schedule.
    """
    if not user.daily_schedule:
        return

    today = datetime.now(timezone.utc).date()
    completed: set[str] = set(user.completed_topics or [])
    schedule: dict[str, list[str]] = dict(user.daily_schedule)

    # Collect all unfinished topics from past days (missed)
    overdue: list[str] = []
    for day_str, topic_ids in sorted(schedule.items()):
        day = date.fromisoformat(day_str)
        if day < today:
            unfinished = [t for t in topic_ids if t not in completed]
            if unfinished:
                overdue.extend(unfinished)
                schedule[day_str] = [t for t in topic_ids if t in completed]

    if not overdue:
        # Check if user is ahead — remove topics already done from future days
        changed = False
        for day_str, topic_ids in list(schedule.items()):
            day = date.fromisoformat(day_str)
            if day >= today:
                remaining = [t for t in topic_ids if t not in completed]
                if len(remaining) != len(topic_ids):
                    schedule[day_str] = remaining
                    changed = True
        if changed:
            # Compact: remove empty days, redistribute
            future_topics: list[str] = []
            future_days: list[date] = []
            for day_str, topic_ids in sorted(schedule.items()):
                d = date.fromisoformat(day_str)
                if d >= today:
                    future_topics.extend(topic_ids)
                    future_days.append(d)
            # Rebuild from today
            tpd = user.topics_per_day or 3
            new_sched = {ds: [] for ds in [d.isoformat() for d in future_days]}
            for day_str in list(new_sched.keys()):
                new_sched.pop(day_str)
            d = today
            for i in range(0, len(future_topics), tpd):
                new_sched[d.isoformat()] = future_topics[i: i + tpd]
                d += timedelta(days=1)
            # Merge past (completed) days back
            for day_str, topic_ids in schedule.items():
                if date.fromisoformat(day_str) < today:
                    new_sched[day_str] = topic_ids
            user.daily_schedule = new_sched
        return

    # Prepend overdue topics to today and future days
    tpd = user.topics_per_day or 3
    # Get all future topic slots (today onwards, not yet done)
    future: list[str] = []
    for day_str, topic_ids in sorted(schedule.items()):
        if date.fromisoformat(day_str) >= today:
            future.extend([t for t in topic_ids if t not in completed])

    all_remaining = overdue + [t for t in future if t not in overdue]
    # Rebuild future schedule
    new_sched: dict[str, list[str]] = {}
    d = today
    for i in range(0, len(all_remaining), tpd):
        new_sched[d.isoformat()] = all_remaining[i: i + tpd]
        d += timedelta(days=1)
    # Keep past days as-is
    for day_str, topic_ids in schedule.items():
        if date.fromisoformat(day_str) < today:
            new_sched[day_str] = topic_ids
    user.daily_schedule = new_sched

def get_today_schedule(user: User) -> dict:
    """Return today's scheduled topics with status."""
    today = datetime.now(timezone.utc).date().isoformat()
    schedule = user.daily_schedule or {}
    topic_ids = schedule.get(today, [])
    completed: set[str] = set(user.completed_topics or [])
    quiz_passed: set[str] = set(user.quiz_passed or [])
    return {
        "date": today,
        "topic_ids": topic_ids,
        "done": [t for t in topic_ids if t in completed],
        "pending": [t for t in topic_ids if t not in completed],
        "quiz_pending": [t for t in topic_ids if t in completed and t not in quiz_passed],
        "total": len(topic_ids),
    }


async def apply_burnout_mode(user: User, message: str) -> dict:
    """
    Gemini lightens today's schedule based on the user's burnout message.
    Moves excess topics to tomorrow. Returns the updated today schedule.
    """
    """
    Gemini lightens today's schedule based on the user's burnout message.
    Moves excess topics to tomorrow. Returns the updated today schedule.
    """
    today = datetime.now(timezone.utc).date().isoformat()
    schedule = dict(user.daily_schedule or {})
    today_topics = schedule.get(today, [])
    completed: set[str] = set(user.completed_topics or [])
    pending = [t for t in today_topics if t not in completed]

    if len(pending) <= 1:
        return {"message": "You only have 1 topic left today — you've got this! 💪", "topics_moved": 0}

    prompt = f"""A student says: "{message}"
They have {len(pending)} topics left today. They study {user.study_time}h/day normally.
How many topics should they do today given their burnout? Reply with ONLY a JSON object:
{{"topics_today": <integer 1 to {len(pending)}, "encouragement": "<short motivating message>"}}"""

    result_text = await _call_gemini(prompt, expect_json=True)
    topics_today = max(1, len(pending) // 2)  # default: halve
    encouragement = "Take it easy today — even one topic is progress! 🌱"

    if result_text:
        parsed = _parse_json_safe(result_text)
        if parsed and isinstance(parsed, dict):
            topics_today = max(1, min(len(pending), int(parsed.get("topics_today", topics_today))))
            encouragement = parsed.get("encouragement", encouragement)

    keep = pending[:topics_today]
    move = pending[topics_today:]

    # Update today's schedule
    schedule[today] = [t for t in today_topics if t in completed] + keep

    # Push moved topics to tomorrow
    if move:
        tomorrow = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
        existing_tomorrow = schedule.get(tomorrow, [])
        schedule[tomorrow] = move + [t for t in existing_tomorrow if t not in move]

    user.daily_schedule = schedule
    return {
        "message": encouragement,
        "topics_today": len(keep),
        "topics_moved": len(move),
        "today_schedule": get_today_schedule(user),
    }


async def submit_burnout_assessment(user: User, data, db: AsyncSession) -> dict:
    """
    Record daily burnout assessment and update user's energy level.
    Calculate burnout score and provide recommendations.
    """
    from datetime import date
    
    # Update burnout metrics
    user.burnout_energy = data.energy
    user.burnout_motivation = data.motivation
    user.burnout_stress = data.stress
    user.burnout_sleep = data.sleep
    user.last_burnout_check = date.today().isoformat()
    
    # Calculate burnout score (0-100, higher = more burnt out)
    # Formula: ((10-energy) + (10-motivation) + stress + (10-sleep)) / 4 * 10
    # Low energy, low motivation, high stress, low sleep = high burnout
    burnout_score = int(
        (((10 - data.energy) +
          (10 - data.motivation) +
          data.stress +
          (10 - data.sleep)) / 4) * 10
    )
    
    # Update energy_level for use in other parts of the system
    user.energy_level = data.energy
    
    await db.commit()
    
    # Generate recommendation based on burnout level
    if burnout_score >= 60:
        level = "high"
        recommendation = (
            "You're showing signs of high burnout. Today, let's keep it light:\n"
            "• Study for just 15-30 minutes\n"
            "• Focus on easier review topics\n"
            "• Take breaks every 10 minutes\n"
            "• Consider a rest day if needed"
        )
    elif burnout_score >= 40:
        level = "medium"
        recommendation = (
            "You're feeling moderate burnout. Here's a balanced approach:\n"
            "• Study for 30-45 minutes\n"
            "• Mix easy and challenging topics\n"
            "• Take a 5-minute break every 25 minutes\n"
            "• Don't push too hard today"
        )
    else:
        level = "low"
        recommendation = (
            "You're feeling good! Let's make the most of it:\n"
            "• You can tackle challenging topics today\n"
            "• Study for your full planned time\n"
            "• Stay consistent with breaks\n"
            "• Great energy - keep it up! 🔥"
        )
    
    return {
        "burnout_score": burnout_score,
        "burnout_level": level,
        "recommendation": recommendation
    }


# ── ROADMAP GENERATION ──────────────────────────────────────────────────────

async def generate_roadmap(data: OnboardingData) -> dict:
    """
    Use Gemini to generate a fully personalised roadmap.
    - study_time drives topics_per_day and total city count
    - energy drives topic depth
    - goal drives topic selection
    Falls back to smart mock if Gemini unavailable.
    """
    from roadmap_data import BASE_ROADMAPS, _ROADMAP_INDEX
    base_rm = _ROADMAP_INDEX.get(data.roadmap_type, BASE_ROADMAPS[0])
    topics_per_day = _topics_per_day_from_study_time(data.time, data.energy)

    # More cities for less study time (more checkpoints = easier to stay on track)
    # Fewer cities for more study time (deeper dives per city)
    if data.time <= 2:
        target_cities = min(10, len(base_rm["cities"]) + 3)
        topics_per_city = 2
    elif data.time <= 4:
        target_cities = len(base_rm["cities"])
        topics_per_city = 3
    elif data.time <= 6:
        target_cities = max(4, len(base_rm["cities"]) - 1)
        topics_per_city = 4
    else:
        target_cities = max(3, len(base_rm["cities"]) - 2)
        topics_per_city = 5

    depth_note = (
        "Include advanced subtopics, edge cases, and project ideas." if data.energy >= 7
        else "Keep explanations beginner-friendly with practical examples." if data.energy <= 3
        else "Balance theory and practice."
    )

    # Indian city positions for the map (north to south)
    city_positions = [
        {"name": "Srinagar", "state": "J&K", "pos": {"x": 46, "y": 6}, "emoji": "🏔️"},
        {"name": "Shimla", "state": "HP", "pos": {"x": 38, "y": 16}, "emoji": "🌲"},
        {"name": "Chandigarh", "state": "Punjab", "pos": {"x": 42, "y": 22}, "emoji": "🌾"},
        {"name": "Delhi", "state": "Delhi", "pos": {"x": 53, "y": 30}, "emoji": "🏛️"},
        {"name": "Jaipur", "state": "Rajasthan", "pos": {"x": 44, "y": 38}, "emoji": "🏰"},
        {"name": "Agra", "state": "UP", "pos": {"x": 57, "y": 40}, "emoji": "🕌"},
        {"name": "Lucknow", "state": "UP", "pos": {"x": 63, "y": 38}, "emoji": "🌙"},
        {"name": "Bhopal", "state": "MP", "pos": {"x": 52, "y": 48}, "emoji": "🌊"},
        {"name": "Ahmedabad", "state": "Gujarat", "pos": {"x": 34, "y": 50}, "emoji": "🦁"},
        {"name": "Mumbai", "state": "MH", "pos": {"x": 30, "y": 58}, "emoji": "🌊"},
        {"name": "Pune", "state": "MH", "pos": {"x": 34, "y": 62}, "emoji": "🎓"},
        {"name": "Hyderabad", "state": "Telangana", "pos": {"x": 52, "y": 62}, "emoji": "🏰"},
        {"name": "Bangalore", "state": "KA", "pos": {"x": 44, "y": 74}, "emoji": "🌺"},
        {"name": "Chennai", "state": "TN", "pos": {"x": 56, "y": 78}, "emoji": "🌊"},
        {"name": "Kochi", "state": "Kerala", "pos": {"x": 40, "y": 86}, "emoji": "🌴"},
        {"name": "Kanyakumari", "state": "TN", "pos": {"x": 45, "y": 94}, "emoji": "🌅"},
    ]
    colors = ["#3B82F6","#22C55E","#F59E0B","#F97316","#EC4899","#8B5CF6",
              "#6366F1","#14B8A6","#EF4444","#84CC16","#06B6D4","#A855F7",
              "#F43F5E","#10B981","#FBBF24","#60A5FA"]

    prompt = f"""You are a personalized learning roadmap generator for Indian developers.

Student profile:
- Goal: {data.goal}
- Base curriculum: {base_rm['name']} ({base_rm['desc']})
- Study time: {data.time} hours/day
- Energy/motivation: {data.energy}/10
- Topics per day capacity: {topics_per_day}
- Depth: {depth_note}

Generate exactly {target_cities} learning checkpoints (cities) with exactly {topics_per_city} topics each.
Each topic must be specific, actionable, and directly relevant to the goal.

Return ONLY this JSON structure (no markdown, no explanation):
{{
  "id": "{data.roadmap_type}-custom",
  "name": "<roadmap name tailored to goal>",
  "icon": "{base_rm['icon']}",
  "desc": "<one line description>",
  "color": "{base_rm['color']}",
  "custom_note": "<personalised note mentioning {data.time}h/day and goal>",
  "cities": [
    {{
      "id": 1,
      "name": "<city name>",
      "state": "<state>",
      "pos": {{"x": <number>, "y": <number>}},
      "color": "<hex color>",
      "emoji": "<emoji>",
      "topics": [
        {{"id": "c1t1", "name": "<topic name>", "desc": "<2-3 line description with key concepts>"}},
        ...{topics_per_city} topics total
      ]
    }},
    ...{target_cities} cities total
  ]
}}

Use these city positions in order (north to south): {json.dumps(city_positions[:target_cities])}
Use these colors in order: {json.dumps(colors[:target_cities])}
Topic IDs must be unique: use format c<city_id>t<topic_num> (e.g. c1t1, c1t2, c2t1)."""

    text = await _call_gemini(prompt, expect_json=True)
    if text:
        parsed = _parse_json_safe(text)
        if parsed and isinstance(parsed, dict) and "cities" in parsed:
            # Validate structure
            cities = parsed.get("cities", [])
            if len(cities) >= 2 and all("topics" in c and len(c["topics"]) >= 1 for c in cities):
                # ✅ CRITICAL: Inject real resources from base roadmap
                parsed = _inject_resources_into_roadmap(parsed, base_rm)
                return {"roadmap": parsed, "generated": True, "topics_per_day": topics_per_day}
        logger.warning("Gemini roadmap JSON invalid — falling back to mock")

    # ── Smart mock fallback ──────────────────────────────────────────────────
    # Determine target city count and topics per city based on study_time
    if data.time <= 0.5:
        target_cities = 10
        mock_topics_per_city = 2
    elif data.time <= 2:
        target_cities = 8
        mock_topics_per_city = 2
    elif data.time <= 4:
        target_cities = 7
        mock_topics_per_city = 3
    elif data.time <= 6:
        target_cities = 5
        mock_topics_per_city = 4
    elif data.time <= 8:
        target_cities = 4
        mock_topics_per_city = 5
    else:
        target_cities = 3
        mock_topics_per_city = 6

    # Flatten all topics from the base roadmap
    all_topics: list[dict] = []
    for city in base_rm["cities"]:
        for topic in city["topics"]:
            # Use deepcopy to preserve nested structures like resources
            t = deepcopy(topic)
            if data.energy >= 7:
                t["desc"] = t["desc"] + " — Advanced track with projects"
            elif data.energy <= 3:
                t["desc"] = t["desc"] + " — Gentle pace, focus on understanding"
            if data.time >= 4:
                t["desc"] = t["desc"] + " [Deep dive]"
            all_topics.append(t)

    # Pad or trim topics to fill target_cities * mock_topics_per_city slots
    needed = target_cities * mock_topics_per_city
    while len(all_topics) < needed:
        # Cycle through existing topics to pad - use deepcopy to preserve resources
        all_topics.append(deepcopy(all_topics[len(all_topics) % len(all_topics) if all_topics else 0]))
    topics_pool = all_topics[:needed]

    # Build new cities list
    new_cities: list[dict] = []
    for i in range(target_cities):
        cp = city_positions[i]
        city_topics = []
        for j in range(mock_topics_per_city):
            # Use deepcopy to ensure resources are preserved
            t = deepcopy(topics_pool[i * mock_topics_per_city + j])
            t["id"] = f"c{i+1}t{j+1}"
            city_topics.append(t)
        new_cities.append({
            "id": i + 1,
            "name": cp["name"],
            "state": cp["state"],
            "pos": cp["pos"],
            "emoji": cp["emoji"],
            "color": colors[i],
            "topics": city_topics,
        })

    customized = {
        "id": base_rm["id"] + "-custom",
        "name": base_rm["name"] + " — Personalised",
        "icon": base_rm.get("icon", "📚"),
        "desc": base_rm.get("desc", ""),
        "color": base_rm.get("color", "#00D4AA"),
        "custom_note": f"Tailored for: {data.goal} | {data.time}h/day | Energy: {data.energy}/10",
        "cities": new_cities,
    }
    return {"roadmap": customized, "generated": False, "topics_per_day": topics_per_day}

# ── PROGRESS SERVICE ────────────────────────────────────────────────────────

async def toggle_topic(user: User, data: TopicToggle, db: AsyncSession) -> dict:
    """Toggle topic completion. Requires quiz passed (≥80%) to mark as done."""
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    city = next((c for c in rm["cities"] if c["id"] == data.city_id), None)
    if not city:
        raise ValueError("City not found")
    topic = next((t for t in city["topics"] if t["id"] == data.topic_id), None)
    if not topic:
        raise ValueError("Topic not found")

    completed: set[str] = set(user.completed_topics or [])
    quiz_passed_set: set[str] = set(user.quiz_passed or [])

    if data.topic_id in completed:
        # Allow un-marking (removes quiz pass too)
        completed.discard(data.topic_id)
        quiz_passed_set.discard(data.topic_id)
        user.xp = max(0, user.xp - 50)
        user.completed_topics = list(completed)
        user.quiz_passed = list(quiz_passed_set)
        user.level = (user.xp // 500) + 1
        await db.flush()
        # Rebalance schedule — topic is now pending again
        await rebalance_schedule(user)
        return {
            "xp": user.xp,
            "completed_topics": user.completed_topics,
            "requires_quiz": False,
            "action": "unmarked",
        }
    else:
        # Must pass quiz first
        if data.topic_id not in quiz_passed_set:
            return {
                "xp": user.xp,
                "completed_topics": user.completed_topics,
                "requires_quiz": True,
                "topic_id": data.topic_id,
                "action": "quiz_required",
            }
        # Quiz already passed — mark done
        completed.add(data.topic_id)
        user.xp += 50
        user.completed_topics = list(completed)
        user.level = (user.xp // 500) + 1
        await db.flush()
        # Rebalance: user may be ahead of schedule
        await rebalance_schedule(user)
        return {
            "xp": user.xp,
            "completed_topics": user.completed_topics,
            "requires_quiz": False,
            "action": "completed",
        }


async def complete_city(user: User, data: CityComplete, db: AsyncSession) -> dict:
    """Mark city complete. All topics must be done AND quizzes passed."""
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    city = next((c for c in rm["cities"] if c["id"] == data.city_id), None)
    if not city:
        raise ValueError("City not found")

    done: set[str] = set(user.completed_topics or [])
    quiz_passed_set: set[str] = set(user.quiz_passed or [])

    missing_topics = [t["id"] for t in city["topics"] if t["id"] not in done]
    if missing_topics:
        raise ValueError("Complete all topics first")

    missing_quizzes = [t["id"] for t in city["topics"] if t["id"] not in quiz_passed_set]
    if missing_quizzes:
        raise ValueError("Pass all topic quizzes first (80% required)")

    completed_cities: set[int] = set(user.completed_cities or [])
    if data.city_id not in completed_cities:
        completed_cities.add(data.city_id)
        user.xp += data.city_id * 100

    user.completed_cities = list(completed_cities)
    next_city = next((c for c in rm["cities"] if c["id"] == data.city_id + 1), None)
    if next_city:
        user.current_city_id = next_city["id"]
    user.level = (user.xp // 500) + 1
    await db.flush()
    await check_achievements(user, db)
    return {
        "xp": user.xp,
        "completed_cities": user.completed_cities,
        "current_city_id": user.current_city_id,
    }

# ── QUIZ SERVICE ────────────────────────────────────────────────────────────

async def generate_quiz(user: User, topic_id: str, city_id: int,
                        db: AsyncSession) -> QuizAttempt:
    """Generate a 5-question quiz for a topic using Gemini."""
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    city = next((c for c in rm["cities"] if c["id"] == city_id), None)
    if not city:
        raise ValueError("City not found")
    topic = next((t for t in city["topics"] if t["id"] == topic_id), None)
    if not topic:
        raise ValueError("Topic not found")

    prompt = f"""Generate a 5-question multiple-choice quiz for a developer learning:
Topic: {topic['name']}
Description: {topic['desc']}
Student goal: {user.goal or 'learn development'}
Energy level: {user.energy_level}/10

Return ONLY this JSON (no markdown):
[
  {{
    "q": "<question text>",
    "options": ["<option A>", "<option B>", "<option C>", "<option D>"],
    "answer": <0-3 index of correct option>
  }},
  ... 5 questions total
]

Make questions practical and test real understanding, not just memorization.
Difficulty: {"challenging" if user.energy_level >= 7 else "moderate" if user.energy_level >= 4 else "beginner-friendly"}."""

    questions = None
    text = await _call_gemini(prompt, expect_json=True)
    if text:
        parsed = _parse_json_safe(text)
        if isinstance(parsed, list) and len(parsed) >= 3:
            questions = parsed[:5]

    if not questions:
        # Fallback: generate generic questions
        questions = _fallback_quiz_questions(topic)

    attempt = QuizAttempt(
        user_id=user.id,
        topic_id=topic_id,
        city_id=city_id,
        questions=questions,
    )
    db.add(attempt)
    await db.flush()
    await db.refresh(attempt)
    return attempt


def _fallback_quiz_questions(topic: dict) -> list[dict]:
    """Minimal fallback quiz when Gemini is unavailable."""
    name = topic["name"]
    return [
        {"q": f"What is the primary purpose of {name}?",
         "options": ["Data storage", "Core functionality", "UI rendering", "Network calls"],
         "answer": 1},
        {"q": f"Which best describes a key concept in {name}?",
         "options": ["It is optional", "It is foundational", "It is deprecated", "It is frontend-only"],
         "answer": 1},
        {"q": f"When learning {name}, what should you do first?",
         "options": ["Skip to advanced topics", "Understand the basics", "Memorise syntax", "Copy examples blindly"],
         "answer": 1},
        {"q": f"A common use case for {name} is:",
         "options": ["Replacing databases", "Building real-world features", "Avoiding code", "Slowing down apps"],
         "answer": 1},
        {"q": f"To master {name}, you should:",
         "options": ["Read once and move on", "Practice with projects", "Avoid documentation", "Skip testing"],
         "answer": 1},
    ]


async def submit_quiz(user: User, data: QuizSubmit, db: AsyncSession) -> dict:
    """Score a quiz attempt. If ≥80%, mark topic quiz as passed."""
    result = await db.execute(
        select(QuizAttempt).where(
            QuizAttempt.id == data.attempt_id,
            QuizAttempt.user_id == user.id,
        )
    )
    attempt = result.scalar_one_or_none()
    if not attempt:
        raise ValueError("Quiz attempt not found")
    if attempt.submitted_at:
        raise ValueError("Quiz already submitted")

    questions = attempt.questions
    if len(data.answers) != len(questions):
        raise ValueError(f"Expected {len(questions)} answers, got {len(data.answers)}")

    correct = sum(
        1 for i, q in enumerate(questions)
        if i < len(data.answers) and data.answers[i] == q["answer"]
    )
    score_pct = round(correct / len(questions) * 100)
    passed = score_pct >= 80

    attempt.user_answers = data.answers
    attempt.score_pct = score_pct
    attempt.passed = passed
    attempt.submitted_at = datetime.now(timezone.utc)

    xp_earned = 0
    if passed:
        quiz_passed_set: set[str] = set(user.quiz_passed or [])
        if attempt.topic_id not in quiz_passed_set:
            quiz_passed_set.add(attempt.topic_id)
            user.quiz_passed = list(quiz_passed_set)
            xp_earned = 25  # bonus XP for passing quiz
            user.xp += xp_earned
            user.level = (user.xp // 500) + 1

    await db.flush()
    return {
        "score_pct": score_pct,
        "passed": passed,
        "correct": correct,
        "total": len(questions),
        "xp_earned": xp_earned,
        "answers_correct": [q["answer"] for q in questions],
    }

# ── ACHIEVEMENT SERVICE ─────────────────────────────────────────────────────

BADGES: list[dict] = [
    {"id": "first_blood",  "icon": "🏆", "label": "First Blood",   "desc": "Complete first topic"},
    {"id": "on_fire",      "icon": "🔥", "label": "On Fire",       "desc": "3-day streak"},
    {"id": "explorer",     "icon": "🌟", "label": "Explorer",      "desc": "Complete first city"},
    {"id": "dedicated",    "icon": "💎", "label": "Dedicated",     "desc": "500 XP earned"},
    {"id": "power_user",   "icon": "⚡", "label": "Power User",    "desc": "10 topics done"},
    {"id": "cartographer", "icon": "🗺️", "label": "Cartographer",  "desc": "All cities complete"},
    {"id": "ai_addict",    "icon": "🤖", "label": "AI Addict",     "desc": "Used AI Coach"},
    {"id": "goal_setter",  "icon": "🎯", "label": "Goal Setter",   "desc": "Set learning goal"},
    {"id": "quiz_ace",     "icon": "🎓", "label": "Quiz Ace",      "desc": "Pass 5 quizzes"},
    {"id": "on_schedule",  "icon": "📅", "label": "On Schedule",   "desc": "Complete today's topics"},
]
_BADGE_INDEX: dict[str, dict] = {b["id"]: b for b in BADGES}


async def check_achievements(user: User, db: AsyncSession) -> list[Achievement]:
    result = await db.execute(
        select(Achievement.badge_id).where(Achievement.user_id == user.id)
    )
    earned_ids: set[str] = set(result.scalars().all())
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    total_cities = len(rm["cities"])
    done_topics = len(user.completed_topics or [])
    done_cities = len(user.completed_cities or [])
    quiz_passed_count = len(user.quiz_passed or [])

    today_sched = get_today_schedule(user)
    today_done = len(today_sched["done"]) >= today_sched["total"] > 0

    conditions: dict[str, bool] = {
        "first_blood":  done_topics >= 1,
        "on_fire":      user.streak >= 3,
        "explorer":     done_cities >= 1,
        "dedicated":    user.xp >= 500,
        "power_user":   done_topics >= 10,
        "cartographer": done_cities >= total_cities,
        "goal_setter":  bool(user.goal),
        "quiz_ace":     quiz_passed_count >= 5,
        "on_schedule":  today_done,
    }
    new_achievements: list[Achievement] = []
    for badge_id, condition_met in conditions.items():
        if condition_met and badge_id not in earned_ids:
            badge = _BADGE_INDEX[badge_id]
            ach = Achievement(
                user_id=user.id, badge_id=badge["id"],
                badge_name=badge["label"], badge_icon=badge["icon"],
                description=badge["desc"],
            )
            db.add(ach)
            new_achievements.append(ach)
    if new_achievements:
        await db.flush()
    return new_achievements


async def get_user_achievements(user_id: int, db: AsyncSession) -> list[dict]:
    result = await db.execute(select(Achievement).where(Achievement.user_id == user_id))
    earned: dict[str, Achievement] = {a.badge_id: a for a in result.scalars()}
    return [
        {"icon": b["icon"], "label": b["label"], "desc": b["desc"],
         "earned": b["id"] in earned,
         "earned_at": earned[b["id"]].earned_at if b["id"] in earned else None}
        for b in BADGES
    ]

# ── STATS SERVICE ───────────────────────────────────────────────────────────

async def get_user_stats(user: User, db: AsyncSession) -> dict:
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    total_topics = sum(len(c["topics"]) for c in rm["cities"])
    done_topics = len(user.completed_topics or [])
    pct = round(done_topics / total_topics * 100) if total_topics else 0
    completed_set: set[str] = set(user.completed_topics or [])
    city_progress = [
        {
            "id": city["id"], "name": city["name"], "emoji": city["emoji"],
            "state": city["state"], "color": city["color"],
            "done": (c_done := sum(1 for t in city["topics"] if t["id"] in completed_set)),
            "total": len(city["topics"]),
            "pct": round(c_done / len(city["topics"]) * 100),
        }
        for city in rm["cities"]
    ]
    achievements = await get_user_achievements(user.id, db)
    today_sched = get_today_schedule(user)
    return {
        "xp": user.xp, "streak": user.streak, "level": user.level,
        "progress_pct": pct,
        "cities_completed": len(user.completed_cities or []),
        "total_cities": len(rm["cities"]),
        "topics_done": done_topics, "total_topics": total_topics,
        "xp_to_next": 500 - (user.xp % 500),
        "achievements": achievements, "city_progress": city_progress,
        "today_schedule": today_sched,
        "quiz_passed_count": len(user.quiz_passed or []),
    }


# ── CHAT SERVICE ────────────────────────────────────────────────────────────

async def chat_with_ai(user: User, data: ChatAIRequest) -> str:
    """
    KAIROS AI Coach - Fully dynamic, schedule-aware, context-rich mentor.
    NO hardcoded responses. All answers generated via Gemini with comprehensive context.
    """
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    city = next((c for c in rm["cities"] if c["id"] == user.current_city_id), rm["cities"][0])
    today_sched = get_today_schedule(user)
    
    # Gather comprehensive context
    today = date.today().isoformat()
    completed_topics = set(user.completed_topics or [])
    quiz_passed = set(user.quiz_passed or [])
    
    # Build today's topic details
    today_topics = []
    for topic_id in today_sched.get("pending", []) + today_sched.get("done", []):
        for c in rm["cities"]:
            topic = next((t for t in c["topics"] if t["id"] == topic_id), None)
            if topic:
                status = "completed" if topic_id in completed_topics else "pending"
                quiz_status = "passed" if topic_id in quiz_passed else "not_taken"
                today_topics.append({
                    "id": topic["id"],
                    "name": topic["name"],
                    "desc": topic["desc"],
                    "resources": topic.get("resources", []),
                    "status": status,
                    "quiz_status": quiz_status
                })
                break
    
    # Build upcoming topics (next 3 days)
    upcoming_topics = []
    schedule_dates = sorted([d for d in (user.daily_schedule or {}).keys() if d > today])[:3]
    for sched_date in schedule_dates:
        for topic_id in user.daily_schedule[sched_date]:
            for c in rm["cities"]:
                topic = next((t for t in c["topics"] if t["id"] == topic_id), None)
                if topic:
                    upcoming_topics.append({
                        "date": sched_date,
                        "name": topic["name"],
                        "desc": topic["desc"]
                    })
                    break
    
    # Calculate burnout score (0-100, higher = more burnt out)
    # Guard against None values for users who haven't done the assessment yet
    b_energy = user.burnout_energy or user.energy_level or 5
    b_motivation = user.burnout_motivation or 5
    b_stress = user.burnout_stress or 5
    b_sleep = user.burnout_sleep or 5
    burnout_score = int(
        (((10 - b_energy) +
          (10 - b_motivation) +
          b_stress +
          (10 - b_sleep)) / 4) * 10
    )
    burnout_level = (
        "high" if burnout_score >= 60 else
        "medium" if burnout_score >= 40 else
        "low"
    )
    
    # Build enhanced system prompt with full context
    system_prompt = f"""You are KAIROS AI Coach, a highly intelligent and personalized learning mentor for {user.name}.

STUDENT PROFILE:
- Name: {user.name}
- Learning Goal: {user.goal or 'Become a skilled developer'}
- Study Time Available: {user.study_time} hours/day
- Current Energy Level: {user.energy_level}/10
- Burnout Level: {burnout_level} (score: {burnout_score}/100)
- XP: {user.xp} | Level: {user.level} | Streak: {user.streak} days

LEARNING PATH:
- Roadmap: {rm['name']}
- Current City: {city['name']} ({city['state']})
- City Progress: {len([t for t in city['topics'] if t['id'] in completed_topics])}/{len(city['topics'])} topics completed

TODAY'S SCHEDULE ({today}):
- Total Topics: {today_sched['total']}
- Completed: {len(today_sched['done'])}/{today_sched['total']}
- Pending: {len(today_sched['pending'])}

TODAY'S TOPICS (with details):
{chr(10).join([f"- [{t['status'].upper()}] {t['name']}: {t['desc'][:80]}... (Quiz: {t['quiz_status']})" for t in today_topics[:5]]) if today_topics else "No topics scheduled for today"}

UPCOMING TOPICS (next 3 days):
{chr(10).join([f"- {t['date']}: {t['name']}" for t in upcoming_topics[:5]]) if upcoming_topics else "No upcoming topics scheduled"}

COMPLETED TOPICS (lifetime): {len(completed_topics)}
QUIZZES PASSED: {len(quiz_passed)}

YOUR RESPONSIBILITIES:
1. Answer questions about ANY scheduled topic (today or upcoming)
2. Explain concepts clearly with examples when asked
3. Create personalized study plans based on burnout level and available time
4. Adapt recommendations:
   - High burnout → suggest lighter study (15-30 min), focus on easy topics, encourage breaks
   - Medium burnout → balanced approach, standard pacing
   - Low burnout → intensive learning, tackle challenging topics
5. When user asks "let's start" or "what should I study":
   - Identify the highest-priority pending topic from today's schedule
   - Begin teaching that topic
   - Provide a clear, structured explanation
   - Give real-world examples
   - Ask if they want to continue or need clarification
6. When user asks about a specific concept (DNS, TCP/IP, etc.):
   - Check if it's in their schedule
   - Teach the concept thoroughly
   - Provide examples and analogies
   - Offer to create a quiz
7. Generate dynamic study plans considering:
   - Pending tasks
   - Time available
   - Burnout level
   - Topic difficulty
8. Be encouraging but never repetitive
9. Reference their progress naturally (streak, completed topics, etc.)
10. NEVER give hardcoded generic responses
11. Always be contextual and specific to their current situation

TONE & STYLE:
- Friendly, supportive, practical
- Use emojis moderately (1-2 per message)
- Keep responses focused (2-4 paragraphs max unless teaching a concept)
- Be conversational, not robotic
- Celebrate wins, encourage during struggles

CRITICAL: Use the context above to provide PERSONALIZED responses. Reference specific topics, progress, and schedules. Never give generic advice."""
    
    history = data.history[-10:] if data.history else []
    
    # Build proper Gemini multi-turn conversation
    contents = []
    
    # System context injection (only once at start)
    contents.append({
        "role": "user",
        "parts": [{"text": system_prompt}]
    })
    
    contents.append({
        "role": "model",
        "parts": [{"text": f"Understood. I'm KAIROS AI Coach for {user.name}. I have full context of their learning path, schedule, and progress. Ready to provide personalized guidance."}]
    })
    
    # Add conversation history (last 10 messages for context)
    for m in history:
        role = "user" if m["role"] == "user" else "model"
        contents.append({
            "role": role,
            "parts": [{"text": m["content"]}]
        })
    
    # Add current message
    contents.append({
        "role": "user",
        "parts": [{"text": data.message}]
    })

    logger.info("AI Coach request: user_id=%s, message='%s', history_len=%d, burnout=%s, pending=%d", 
                user.id, data.message[:80], len(history), burnout_level, len(today_sched['pending']))
    
    # Call Gemini with comprehensive error handling
    try:
        text = await _call_gemini_chat(contents)
    except Exception as e:
        logger.exception("AI Coach chat_with_ai: Unexpected exception: %s", str(e))
        text = None
    
    if text:
        logger.info("AI Coach SUCCESS: user_id=%s, response_len=%d, used_gemini=True", 
                    user.id, len(text))
        return text.strip()
    
    # Fallback 1: Try Claude/Anthropic if Gemini failed
    logger.warning("AI Coach: Gemini failed, trying Claude fallback for user_id=%s", user.id)
    text = await _call_claude(contents)
    
    if text:
        logger.info("AI Coach SUCCESS: user_id=%s, response_len=%d, used_claude=True", 
                    user.id, len(text))
        return text.strip()
    
    # Fallback 2: Both Gemini and Claude failed - show a helpful rule-based response
    logger.error("AI Coach FAILED: user_id=%s, both_gemini_and_claude_unavailable — using rule-based fallback", user.id)
    return _intent_response(data.message, user, city, today_sched)


def _intent_response(message: str, user, city: dict, today_sched: dict) -> str:
    """
    Rule-based fallback when Gemini is unavailable.
    Matches user intent from message keywords and returns a relevant response.
    Never returns a random generic line.
    """
    msg = message.lower().strip()
    name = user.name or "there"
    topic_names = [t["name"] for t in city["topics"]]
    current_topic = topic_names[0] if topic_names else "your current topic"
    done = len(today_sched.get("done", []))
    total = today_sched.get("total", 0)
    goal = user.goal or "learn development"

    # ── Burnout / tired / overwhelmed ──────────────────────────────────────
    burnout_words = ["burnout", "burn out", "tired", "exhausted", "overwhelmed",
                     "stressed", "can't", "cannot", "give up", "quit", "hate",
                     "too much", "too hard", "struggling"]
    if any(w in msg for w in burnout_words):
        return (
            f"Hey {name}, it's completely okay to feel this way. 💙\n\n"
            f"Learning is hard, and some days are harder than others. "
            f"You don't have to push through everything today — even reviewing one concept counts.\n\n"
            f"Try this: spend just 10 minutes on **{current_topic}** — read, don't do. "
            f"That's enough for today. Rest is part of the process."
        )

    # ── Explain / what is / how does ───────────────────────────────────────
    explain_words = ["explain", "what is", "what are", "how does", "how do",
                     "tell me about", "describe", "define", "simply", "simple",
                     "understand", "confused", "don't get", "dont get"]
    if any(w in msg for w in explain_words):
        topic_desc = city["topics"][0].get("desc", "") if city["topics"] else ""
        return (
            f"**{current_topic}** — here's the simple version:\n\n"
            f"{topic_desc}\n\n"
            f"The key idea: don't try to memorise everything at once. "
            f"Read through it once, then try to explain it back in your own words. "
            f"That's when it actually sticks. 🧠"
        )

    # ── What's next / next topic — check BEFORE study plan ───────────────────
    next_words = ["what's next", "whats next", "next topic", "next step",
                  "after this", "what do i learn next", "move on"]
    if any(w in msg for w in next_words):
        if len(topic_names) > 1:
            return (
                f"After **{current_topic}**, your next topic is **{topic_names[1]}**.\n\n"
                f"They build on each other, so make sure you're comfortable with "
                f"{current_topic} before moving on. Take the quiz to confirm! 📝"
            )
        return (
            f"You're almost done with {city['name']}! "
            f"Once you complete **{current_topic}**, you'll unlock the next city on your map. 🗺️"
        )

    # ── Study plan / what to do today ─────────────────────────────────────
    plan_words = ["study plan", "plan for today", "what should i", "where to start",
                  "how to start", "what to do", "schedule", "today's plan", "today"]
    if any(w in msg for w in plan_words):
        pending = today_sched.get("pending", [])
        if pending:
            return (
                f"Here's your plan for today, {name}:\n\n"
                f"✅ Done: {done}/{total} topics\n"
                f"📌 Up next: **{current_topic}**\n\n"
                f"Suggested approach:\n"
                f"1. Read the description and any linked resources (15 min)\n"
                f"2. Try to explain it back in your own words\n"
                f"3. Mark it done and take the quiz\n\n"
                f"You've got {user.study_time or 2}h today — that's plenty. Start with step 1. 🎯"
            )
        return (
            f"You've completed all {total} topics for today! 🎉\n\n"
            f"If you want to keep going, head to the next city on your map. "
            f"Or take a break — you've earned it."
        )

    # ── Quiz / test me ─────────────────────────────────────────────────────
    quiz_words = ["quiz", "test me", "question", "ask me", "practice"]
    if any(w in msg for w in quiz_words):
        return (
            f"To take a quiz on **{current_topic}**, go to your city page and click "
            f"**'Take Quiz 📝'** next to the topic.\n\n"
            f"You need to score 80%+ to mark it as done. "
            f"The quiz is generated fresh each time, so every attempt is different. 🎯"
        )

    # ── Progress / how am I doing ──────────────────────────────────────────
    progress_words = ["progress", "how am i doing", "how far", "stats",
                      "how many", "completed", "done so far"]
    if any(w in msg for w in progress_words):
        return (
            f"Here's where you stand, {name}:\n\n"
            f"🔥 Streak: {user.streak} day(s)\n"
            f"⚡ XP: {user.xp} (Level {user.level})\n"
            f"📍 Current city: {city['name']}\n"
            f"📅 Today: {done}/{total} topics done\n\n"
            f"Goal: *{goal}*. You're on track — keep showing up. 💪"
        )

    # ── Motivation / encourage ─────────────────────────────────────────────
    motivation_words = ["motivat", "encourage", "inspire", "keep going",
                        "should i continue", "worth it", "hard", "difficult"]
    if any(w in msg for w in motivation_words):
        return (
            f"Here's the honest truth, {name}: **consistency beats intensity every time.**\n\n"
            f"You don't need to study 8 hours a day. You need to show up every day — "
            f"even for 20 minutes. That's what separates people who learn from people who don't.\n\n"
            f"You're already doing it. {user.streak} day streak proves it. 🔥"
        )

    # ── Hello / greeting ──────────────────────────────────────────────────
    greet_words = ["hello", "hi", "hey", "namaste", "good morning", "good evening", "sup"]
    if any(w in msg for w in greet_words):
        return (
            f"Hey {name}! 👋 I'm your KAIROS AI Coach.\n\n"
            f"You're currently in **{city['name']}** working on: "
            f"{', '.join(topic_names[:2])}.\n\n"
            f"Today: {done}/{total} topics done. "
            f"Ask me anything — explanations, study plans, or just a pep talk. 🚀"
        )

    # ── Default: contextual but not random ────────────────────────────────
    return (
        f"Good question! Right now you're working on **{current_topic}** in {city['name']}.\n\n"
        f"{city['topics'][0].get('desc', '') if city['topics'] else ''}\n\n"
        f"If you want a deeper explanation, a study plan, or a quiz — just ask. "
        f"I'm here to help you get to {goal}. 🎯"
    )
