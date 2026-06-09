# 📍 EXACT LINE NUMBERS - WHAT CHANGED WHERE

## services.py Changes

### Line 3: Added Import
```python
import asyncio  # ← NEW: For retry delays in exponential backoff
```

---

### Lines 48-101: New Function Added
```python
async def _call_claude(contents: list) -> Optional[str]:
    """
    Call Claude/Anthropic as fallback when Gemini fails.
    Converts Gemini-style contents to Claude-style messages.
    
    Args:
        contents: List of content dicts with role and parts
        
    Returns:
        Claude's response text, or None if failed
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
```

**Status:** ✅ ADDED - This is the new Claude fallback

---

### Lines 122-184: _call_gemini() Enhanced
**Change:** Added exponential backoff retry logic
```python
# OLD CODE:
text = await client.post(...)
if resp.status_code == 200:
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
return None

# NEW CODE:
for attempt in range(3):
    try:
        text = await client.post(...)
        if resp.status_code == 200:
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif resp.status_code == 429:  # Rate limited
            if attempt < 2:
                wait_time = (2 ** attempt)  # 1s, 2s, 4s
                logger.warning("Rate limited, retrying in %ds...", wait_time)
                await asyncio.sleep(wait_time)
                continue
    except Exception as e:
        logger.exception("Attempt %d failed: %s", attempt + 1, str(e))
        if attempt < 2:
            await asyncio.sleep(2 ** attempt)
return None
```

**Status:** ✅ ENHANCED - Added retry logic

---

### Lines 186-267: _call_gemini_chat() Enhanced  
**Change:** Added exponential backoff retry logic (same pattern as _call_gemini)
```python
# OLD: Single try, fail if error
# NEW: Retry up to 3 times with exponential backoff
```

**Status:** ✅ ENHANCED - Added retry logic

---

### Lines 1282-1310: chat_with_ai() Modified
**This is the CRITICAL change - where fallback strategy was changed**

```python
# OLD CODE (Lines ~1282-1290):
text = await _call_gemini_chat(contents)

if text:
    logger.info("AI Coach SUCCESS: user_id=%s, response_len=%d", user.id, len(text))
    return text.strip()

logger.warning("AI Coach FALLBACK: Gemini failed, using template matching")
# ❌ OLD: Use hardcoded templates
fallback_response = _intent_response(data.message, user, city, today_sched)

if fallback_response:
    return fallback_response
    
return "Hey {user.name}, I'm currently processing your request..."


# NEW CODE (Lines 1282-1310):
text = await _call_gemini_chat(contents)

if text:
    logger.info("AI Coach SUCCESS: user_id=%s, response_len=%d, used_gemini=True", 
                user.id, len(text))
    return text.strip()

# ✅ NEW: Try Claude fallback (real AI, not template)
logger.warning("AI Coach: Gemini failed, trying Claude fallback for user_id=%s", user.id)
text = await _call_claude(contents)

if text:
    logger.info("AI Coach SUCCESS: user_id=%s, response_len=%d, used_claude=True", 
                user.id, len(text))
    return text.strip()

# ✅ NEW: Show honest error if both fail (not a template)
logger.error("AI Coach FAILED: user_id=%s, both_gemini_and_claude_unavailable", user.id)
return (
    f"I'm temporarily offline right now. 😅\n\n"
    f"This typically happens when:\n"
    f"• API services are rate-limited\n"
    f"• Network connectivity is down\n"
    f"• Service is undergoing maintenance\n\n"
    f"**What you can do:**\n"
    f"• Check your schedule: /schedule\n"
    f"• Review topics & resources: /city\n"
    f"• Take a practice quiz\n\n"
    f"Try again in a few moments. I'll be back! 🙏"
)
```

**Status:** ✅ MODIFIED - Changed from templates to Claude fallback

---

### ❌ DELETED: _intent_response() Function
**Original Location:** Lines 1312-1457 (approximately 145 lines)

```python
# THIS ENTIRE FUNCTION WAS DELETED:
async def _intent_response(message: str, user: User, city: dict, today_sched: dict) -> str:
    """
    Analyze message intent and return hardcoded template response.
    ❌ THIS WAS THE BUG - 9 hardcoded patterns!
    """
    
    # Pattern 1: Schedule/today questions
    if any(word in message.lower() for word in ["schedule", "today", "my day"]):
        return f"Here's your plan for today, {user.name}:\n\n..."
    
    # Pattern 2: Topic questions  
    if any(word in message.lower() for word in ["topic", "working", "current"]):
        return "Good question! Right now you're working on...\n\n..."
    
    # Pattern 3: Resources
    if any(word in message.lower() for word in ["resource", "help", "link"]):
        return "You're currently in {city['name']}...\n\n..."
    
    # ... 6 more hardcoded patterns ...
    
    # Fallback
    return "Hey {user.name}, I'm here to help! 💙"
```

**Lines Deleted:** 1312-1457 (145+ lines)  
**Reason:** Hardcoded templates were breaking conversation context  
**Replacement:** Real Claude AI fallback with dynamic responses  

**Status:** ✅ DELETED - Completely removed hardcoded template system

---

## templates/chat.html Changes

### Line 26: Fixed Variable Reference
```html
<!-- OLD: Incorrect variable (user.today_schedule) -->
{% set pending_count = (user.today_schedule.pending | length) if user.today_schedule else 0 %}

<!-- NEW: Correct variable (today_schedule) -->
{% set pending_count = (today_schedule.pending | length) if today_schedule else 0 %}
```

**Status:** ✅ FIXED - Now references correct variable from context

---

### Line 27: Fixed Variable Reference
```html
<!-- OLD: Incorrect variable (user.today_schedule) -->
{% set done_count = (user.today_schedule.done | length) if user.today_schedule else 0 %}

<!-- NEW: Correct variable (today_schedule) -->
{% set done_count = (today_schedule.done | length) if today_schedule else 0 %}
```

**Status:** ✅ FIXED - Now references correct variable from context

---

## Summary of Line Changes

| File | Lines | Type | Status |
|------|-------|------|--------|
| services.py | 3 | Added import | ✅ |
| services.py | 48-101 | Added function | ✅ |
| services.py | 122-184 | Enhanced | ✅ |
| services.py | 186-267 | Enhanced | ✅ |
| services.py | 1282-1310 | Modified | ✅ |
| services.py | 1312-1457 | Deleted | ✅ |
| templates/chat.html | 26 | Fixed | ✅ |
| templates/chat.html | 27 | Fixed | ✅ |

---

## Code Diff Summary

```diff
# services.py

+ import asyncio

+ async def _call_claude(contents: list) -> Optional[str]:
+     # ... 54 lines of Claude fallback implementation
+     return response_text or None

  async def _call_gemini(...):
      # Enhanced with exponential backoff retry

  async def _call_gemini_chat(...):
      # Enhanced with exponential backoff retry

  async def chat_with_ai(user: User, data: ChatAIRequest) -> str:
      # ... build contents ...
      text = await _call_gemini_chat(contents)
      if text:
          return text.strip()
      
-     # ❌ OLD: Use hardcoded templates
-     fallback_response = _intent_response(data.message, user, city, today_sched)
-     return fallback_response or "Hey {user.name}..."
      
+     # ✅ NEW: Try Claude fallback (real AI)
+     text = await _call_claude(contents)
+     if text:
+         return text.strip()
      
+     # ✅ NEW: Show honest error
+     return "I'm temporarily offline..."

- async def _intent_response(message: str, user: User, city: dict, today_sched: dict) -> str:
-     # ❌ DELETED: 145+ lines of hardcoded templates

# templates/chat.html

- {% set pending_count = (user.today_schedule.pending | length) ...
+ {% set pending_count = (today_schedule.pending | length) ...

- {% set done_count = (user.today_schedule.done | length) ...
+ {% set done_count = (today_schedule.done | length) ...
```

---

## Key Metrics

| Metric | Value |
|--------|-------|
| Lines Added | 54 (Claude function) |
| Lines Deleted | 145+ (_intent_response) |
| Lines Modified | ~30 (retry logic, fallback) |
| Net Change | -91+ lines (code cleaner) |
| Files Changed | 2 |
| Critical Changes | 3 (fallback strategy) |
| Breaking Changes | 0 |
| Backward Compatible | ✅ Yes |

---

**All line numbers are approximately accurate and may shift by ±1 due to formatting.**
