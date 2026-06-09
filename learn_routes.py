"""
learn_routes.py — API endpoints for the Kairos AI learning chatbot.
Handles quiz generation (server-side so API keys stay secret).
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from security import get_current_user
from models import User
from services import _call_gemini, _call_gemini_chat, _parse_json_safe
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

learn_router = APIRouter(prefix="/api/learn")


# ── Schemas ──────────────────────────────────────────────────────────────────

class QuizRequest(BaseModel):
    topic_slug: str = Field(..., min_length=1)
    topic_title: str = Field(..., min_length=1)
    topic_description: str = Field(default="")
    mode: str = Field(default="FOCUSED")
    previous_result: Optional[str] = None   # "correct" | "wrong" | None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: dict = Field(default_factory=dict)


# ── Quiz generation ───────────────────────────────────────────────────────────

@learn_router.post("/quiz")
async def generate_quiz(
    req: QuizRequest,
    user: Optional[User] = Depends(get_current_user),
):
    """
    Generate a quiz question for a topic using Gemini.
    Falls back to a safe static question if AI is unavailable.
    """
    micro_modes = {"MICRO_NEW", "MICRO_REVISION"}
    quiz_type = "flashcard" if req.mode in micro_modes else "mcq"

    harder_note = ""
    if req.previous_result == "wrong":
        harder_note = "The student got this wrong before. Make it a harder follow-up question."

    system = (
        "Return only valid JSON with no markdown, no code blocks, no preamble. "
        "The JSON must have these exact keys: "
        "question (string), "
        "options (array of 4 strings — omit this key entirely if flashcard), "
        "correct (string), "
        "explanation (string, 1 sentence)."
    )

    user_prompt = (
        f"Generate a {quiz_type} quiz question for this topic.\n"
        f"Title: {req.topic_title}\n"
        f"Description: {req.topic_description}\n"
        f"{harder_note}"
    )

    full_prompt = f"{system}\n\n{user_prompt}"

    text = await _call_gemini(full_prompt, expect_json=True)

    if text:
        parsed = _parse_json_safe(text)
        if parsed and isinstance(parsed, dict) and "question" in parsed:
            return {
                "success": True,
                "type": quiz_type,
                "question": parsed.get("question", ""),
                "options": parsed.get("options", []) if quiz_type == "mcq" else [],
                "correct": parsed.get("correct", ""),
                "explanation": parsed.get("explanation", ""),
            }

    # Fallback quiz
    return _fallback_quiz(req.topic_title, req.topic_description, quiz_type)


def _fallback_quiz(title: str, description: str, quiz_type: str) -> dict:
    """Safe static fallback when AI is unavailable."""
    if quiz_type == "flashcard":
        return {
            "success": True,
            "type": "flashcard",
            "question": f"In your own words, explain: {title}",
            "options": [],
            "correct": description[:200] if description else f"Core concept of {title}",
            "explanation": f"{title} is a fundamental concept worth understanding deeply.",
        }
    return {
        "success": True,
        "type": "mcq",
        "question": f"Which statement best describes {title}?",
        "options": [
            f"{title} is a core concept in web development",
            f"{title} is only used in backend systems",
            f"{title} is an optional advanced topic",
            f"{title} is deprecated and no longer used",
        ],
        "correct": f"{title} is a core concept in web development",
        "explanation": f"{title} is an important foundational topic every developer should understand.",
    }


# ── AI Coach chat ─────────────────────────────────────────────────────────────

@learn_router.post("/chat")
async def learn_chat(
    req: ChatRequest,
    user: Optional[User] = Depends(get_current_user),
):
    """
    AI coach response for the learning chatbot.
    Context includes current topic, mode, progress summary.
    """
    ctx = req.context
    topic_title = ctx.get("topic_title", "")
    mode = ctx.get("mode", "FOCUSED")
    roadmap = ctx.get("roadmap", "frontend")
    streak = ctx.get("streak", 0)
    name = ctx.get("name", "")

    system = (
        f"You are Kairos, a supportive and practical learning coach. "
        f"Student: {name or 'the student'}. "
        f"Roadmap: {roadmap}. "
        f"Current topic: {topic_title or 'general learning'}. "
        f"Mode: {mode}. Streak: {streak} days. "
        f"Be concise (max 3 sentences), warm, and practical. "
        f"Never use the words: fail, missed, wrong streak, you should have. "
        f"Use emojis sparingly."
    )

    contents = [
        {"role": "user", "parts": [{"text": system + "\n\nStudent asks: " + req.message}]}
    ]

    text = await _call_gemini_chat(contents)
    if text:
        return {"success": True, "response": text.strip()}

    # Intent-aware fallback — no random responses
    response = _intent_fallback(req.message, name, topic_title, roadmap, streak, mode)
    return {"success": True, "response": response}


def _intent_fallback(message: str, name: str, topic_title: str,
                     roadmap: str, streak: int, mode: str) -> str:
    """
    Intent-aware fallback for the /learn chat endpoint.
    Reads the user's message and returns a relevant response.
    Zero API calls. Never random.
    """
    msg = message.lower().strip()
    n = name or "there"
    topic = topic_title or "your current topic"

    # Burnout / tired
    if any(w in msg for w in ["burnout", "burn out", "tired", "exhausted",
                               "overwhelmed", "give up", "quit", "hate", "too hard"]):
        return (
            f"Hey {n}, feeling burnt out is real and valid. 💙\n\n"
            f"You don't have to push through everything today. "
            f"Even spending 10 minutes just reading about **{topic}** — not doing, just reading — counts.\n\n"
            f"Rest is part of learning. Come back when you're ready."
        )

    # Explain / what is
    if any(w in msg for w in ["explain", "what is", "how does", "how do",
                               "tell me", "describe", "simply", "confused", "don't get"]):
        return (
            f"**{topic}** is a core concept in {roadmap} development.\n\n"
            f"The best way to understand it: read the description once, then try to explain it "
            f"back in your own words without looking. If you can do that, you've got it. 🧠\n\n"
            f"Check the resource links on the topic card for articles and videos."
        )

    # What's next — check BEFORE study plan (both match "what should")
    if any(w in msg for w in ["next", "after this", "move on", "what's next", "whats next"]):
        return (
            f"Once you complete **{topic}**, the next topic will unlock automatically.\n\n"
            f"Take the quiz first (80%+ to pass) — it confirms you've actually understood it, "
            f"not just read it. 📝"
        )

    # Study plan / today
    if any(w in msg for w in ["study plan", "plan", "today", "what should", "where to start"]):
        return (
            f"Here's a simple plan for today, {n}:\n\n"
            f"1. Read about **{topic}** (15 min)\n"
            f"2. Check one article or video from the resources\n"
            f"3. Mark it done and take the quiz\n\n"
            f"That's it. One topic done is a win. 🎯"
        )

    # Progress
    if any(w in msg for w in ["progress", "how am i", "stats", "how far", "streak"]):
        streak_msg = f"🔥 {streak} day streak" if streak > 0 else "Start your streak today!"
        return (
            f"You're working on **{topic}** in the {roadmap} roadmap.\n\n"
            f"{streak_msg}\n\n"
            f"Keep showing up — consistency is the only thing that matters. 💪"
        )

    # Motivation
    if any(w in msg for w in ["motivat", "hard", "difficult", "worth it", "should i"]):
        return (
            f"**Consistency beats intensity every time.**\n\n"
            f"You don't need perfect sessions. You need to show up. "
            f"Even 20 minutes on **{topic}** today puts you ahead of where you were yesterday.\n\n"
            f"{'🔥 ' + str(streak) + ' day streak — keep it going!' if streak > 0 else 'Start today. One topic. That is enough.'}"
        )

    # Hello
    if any(w in msg for w in ["hello", "hi", "hey", "namaste"]):
        return (
            f"Hey {n}! 👋 I'm your Kairos AI Coach.\n\n"
            f"You're working on **{topic}** in the {roadmap} roadmap. "
            f"Ask me anything — explanations, study plans, or just a pep talk. 🚀"
        )

    # Default: contextual
    return (
        f"You're working on **{topic}** right now.\n\n"
        f"If you want an explanation, a study plan, or a quiz — just ask. "
        f"I'm here to help you get through the {roadmap} roadmap. 🎯"
    )
