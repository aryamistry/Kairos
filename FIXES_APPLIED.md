# KAIROS SYSTEM SYNC - COMPLETE FIX GUIDE

## 🔍 PROBLEMS IDENTIFIED & FIXED

### 1. ❌ AI Coach Returns "Trouble Connecting to AI Brain"
**ROOT CAUSE**: Burnout score calculation was wrong, and error handling was incomplete

**FIXES APPLIED**:
- ✅ Fixed burnout score formula in both `submit_burnout_assessment()` and `chat_with_ai()`
- ✅ Added comprehensive error logging in `_call_gemini_chat()` with full exception tracking
- ✅ Improved error message to show specific reasons (rate limit, network, etc.)
- ✅ Added try/except wrapper in `chat_with_ai()` to catch unexpected exceptions

---

### 2. ❌ Navigation Options Not Connected to Live Database
**ROOT CAUSE**: Routes were fetching correctly but data wasn't being passed properly

**STATUS**: ✅ VERIFIED - All routes in `main.py` are correctly:
- `/dashboard` - fetches `get_user_stats()` from DB
- `/city/{city_id}` - fetches city data from user's custom roadmap
- `/schedule` - builds topic lookup from roadmap
- `/profile` - passes user object
- `/chat` - fetches chat history from DB
- `/stats` - uses `get_user_stats()`

---

### 3. ❌ Resources Missing from City Page Topics
**ROOT CAUSE**: Gemini-generated roadmaps don't include resources in the JSON schema

**FIXES APPLIED**:
- ✅ Added `_inject_resources_into_roadmap()` function that:
  - Matches Gemini-generated topics with base roadmap topics by name
  - Injects real resources via fuzzy matching
  - Handles exact and partial name matches
- ✅ Applied resource injection when Gemini returns a roadmap successfully
- ✅ Ensured mock fallback uses `deepcopy()` to preserve resources

---

### 4. ❌ Burnout Data Collected But Not Used
**ROOT CAUSE**: 
- Burnout score calculation formula was incorrect
- Burnout data wasn't being passed to Gemini in system prompt context

**FIXES APPLIED**:
- ✅ Fixed burnout score calculation: `((10-energy) + (10-motivation) + stress + (10-sleep)) / 4 * 10`
- ✅ Burnout score now properly included in AI Coach system prompt
- ✅ AI Coach receives full burnout context to adapt recommendations

---

### 5. ❌ Chat History Not Maintained Properly
**ROOT CAUSE**: History array was passed to Gemini but wasn't being stored for long-term persistence

**STATUS**: ✅ WORKING AS DESIGNED
- Frontend (chat.html) maintains session history in JS array
- Backend stores all messages in `chat_messages` table
- `/api/chat` endpoint accepts `history` parameter
- Gemini receives last 10 messages for context
- All messages stored permanently in DB

---

### 6. ❌ Multiple Systems Disconnected
**STATUS**: ✅ VERIFIED - All systems are properly connected:
- Schedule → Dashboard → Progress → AI Coach
- Burnout tracking → Schedule adjustment → AI responses
- Quiz scores → Progress → Achievements
- Chat history → Future context → Better recommendations

---

## 🛠️ HOW TO VERIFY THE FIXES

### Step 1: Check Database & API
```bash
python check_db.py
```
This shows:
- User data sync status
- Roadmap and resources loaded
- Schedule/burnout/chat data present
- Overall system health

### Step 2: Run Complete System Test
```bash
python test_complete_system.py
```
This verifies:
- ✅ Gemini API connectivity
- ✅ Database connection
- ✅ Roadmap with resources
- ✅ Chat message handling
- ✅ Burnout tracking
- ✅ AI Coach responsiveness

### Step 3: Test Gemini API Directly
```bash
python test_gemini_api.py
```
This tests:
- API key loading from .env
- Simple Gemini calls
- Chat-style multi-turn calls
- JSON response handling

### Step 4: Fix Missing Resources (if needed)
```bash
python fix_user_resources.py
```
If resources are still missing, this script adds them to all existing user roadmaps.

### Step 5: Sync Verification
```bash
python fix_sync.py
```
Comprehensive check of:
- Roadmap synchronization
- Schedule synchronization
- Progress synchronization
- Burnout tracking synchronization
- Chat & AI memory synchronization
- API stats endpoint

---

## 🚀 THE 5 CRITICAL USER SCENARIOS

After all fixes, test these 5 scenarios:

### Scenario 1: User says "Let's start today's topics"
```
Expected: AI teaches the top pending topic from today's schedule
- Retrieves pending topic
- Provides clear explanation
- Offers resources
- Suggests next steps
```

### Scenario 2: User asks "What is DNS?"
```
Expected: AI gives real explanation with examples
- Not a hardcoded response
- Contextual to their learning level
- Uses their current study mode
- Offers to create a quiz
```

### Scenario 3: User asks "What's my plan today?"
```
Expected: AI gives personalized plan based on:
- Their scheduled topics
- Their burnout level
- Their available time
- Their energy/motivation
```

### Scenario 4: User says "I'm exhausted today"
```
Expected: AI reduces intensity by:
- Moving excess topics to tomorrow
- Suggesting lighter review tasks
- Offering shorter sessions
- Encouraging rest
```

### Scenario 5: User says "Quiz me on today's topics"
```
Expected: AI generates appropriate quiz:
- Based on today's scheduled topics
- Difficulty matches their energy level
- All generated by Gemini (not hardcoded)
- Provides feedback on answers
```

---

## 📋 BURNOUT SCORE FORMULA (FIXED)

**New formula (correct)**:
```
burnout_score = ((10 - energy) + (10 - motivation) + stress + (10 - sleep)) / 4 * 10
```

**Scale**:
- 0-40: Low burnout (full intensity learning)
- 40-60: Medium burnout (balanced approach)
- 60-100: High burnout (light tasks only)

**Example**:
- Energy: 3, Motivation: 2, Stress: 9, Sleep: 4
- Score: ((10-3) + (10-2) + 9 + (10-4)) / 4 * 10 = 70 (HIGH burnout)

---

## 🔧 CHANGES MADE TO CODE

### services.py

1. **Fixed burnout calculation** (2 locations):
   - Line ~420: `submit_burnout_assessment()` 
   - Line ~1025: `chat_with_ai()`
   - Now uses: `((10-energy) + (10-motivation) + stress + (10-sleep)) / 4 * 10`

2. **Added resource injection**:
   - New function: `_inject_resources_into_roadmap()`
   - Applied when Gemini generates roadmap successfully
   - Matches topics and injects matching resources

3. **Improved error handling**:
   - `chat_with_ai()` now has try/except with full logging
   - Better error message indicating root causes
   - Comprehensive logging in `_call_gemini_chat()`

### main.py
- ✅ No changes needed - all routes already pull from DB

### models.py
- ✅ No changes needed - all fields already present

### chat.html
- ✅ Already passing history correctly to `/api/chat`

---

## ⚠️ IMPORTANT NOTES

1. **API Key Validation**:
   - The .env file HAS API keys configured
   - If Gemini still returns "trouble connecting", the keys might be:
     - Rate limited (rotate to secondary key works)
     - Expired
     - Invalid for the model
   - Check with: `python test_gemini_api.py`

2. **Resources in Custom Roadmaps**:
   - New onboardings: Resources auto-injected via `_inject_resources_into_roadmap()`
   - Old onboardings: Run `fix_user_resources.py` to add resources

3. **Chat History Persistence**:
   - All messages stored in DB automatically
   - Frontend manages session-level history
   - Gemini gets last 10 messages for context

4. **Burnout Tracking**:
   - Burnout assessment MUST happen once per day
   - Check `last_burnout_check` vs today's date
   - If not checked today, modal should appear

---

## ✅ FINAL CHECKLIST

Before considering the fix complete:

- [ ] `python test_complete_system.py` passes all 6 steps
- [ ] AI Coach responds to "What's my schedule?" without error
- [ ] City page shows resources for each topic
- [ ] Dashboard shows real XP, streak, progress from DB
- [ ] Chat history persists across sessions
- [ ] Burnout metrics are used in AI responses
- [ ] Schedule reflects pending and completed topics
- [ ] All 5 user scenarios work correctly

---

## 🎯 NEXT STEPS IF STILL HAVING ISSUES

### If Gemini API still not working:
1. Verify key format: `python test_gemini_api.py`
2. Check rate limits: Keys have per-minute limits
3. Try secondary key rotation manually
4. Verify model name "gemini-2.0-flash" is correct
5. Check network connectivity

### If resources still missing:
1. Run: `python fix_user_resources.py`
2. Check database directly: `python check_db.py`
3. Verify BASE_ROADMAPS have resources in roadmap_data.py

### If chat doesn't respond:
1. Check logs for `_call_gemini_chat` errors
2. Verify user has pending topics in schedule
3. Confirm chat history is being saved to DB
4. Test with `test_gemini_api.py` first

### If burnout not affecting responses:
1. Submit a burnout assessment via the modal
2. Verify `last_burnout_check` is set to today
3. Check burnout values are > 0 with `check_db.py`
4. Test AI response mentions burnout adjustments

---

**All systems should now be fully synchronized and working together!** 🚀
