# 🔧 GEMINI API FIX GUIDE

## Problem
Your Gemini API keys are **completely rate-limited** (HTTP 429 errors). This prevents the AI Coach from generating responses.

### Why?
- Keys might be shared/heavily used
- Keys might have very low rate limits
- Keys might be demo/test keys
- Rate limit window hasn't reset yet

---

## ✅ Immediate Fix (Already Applied)

I've implemented:

1. **Retry logic with exponential backoff** (1s → 2s → 4s delays)
   - Attempts multiple retries before giving up
   - Better chance of success if rate limit resets mid-attempt

2. **Intelligent fallback system** (from _intent_response)
   - When Gemini is unavailable, AI Coach detects your intent
   - Provides helpful, context-aware responses
   - NOT a generic "trouble connecting" message anymore
   - References your actual schedule, progress, and city

3. **Better error reporting**
   - Logs clearly show what's happening
   - Makes debugging easier

**Result**: Chat will show intelligent fallback responses while you fix the API keys.

---

## 🔑 PERMANENT FIX: Get Fresh API Keys

### Option 1: Get a Brand New Gemini API Key (Recommended)

1. **Open Google AI Studio**
   - Go to https://aistudio.google.com/app/apikey
   - Sign in with your Google account

2. **Create a new API key**
   - Click "Get API key"
   - Click "Create API key in new project"
   - Copy the key

3. **Update .env file**
   - Open `c:\Users\Admin\Downloads\Kairos-main\Kairos-main\.env`
   - Replace the `GEMINI_API_KEY` value with your new key
   - **Keep GEMINI_API_KEY_2 as backup**

4. **Optional: Get a 3rd Key for Better Rotation**
   - Repeat steps 1-2 in an incognito window or different account
   - Add as `GEMINI_API_KEY_3` in .env

5. **Save and restart**
   - Restart your Python app
   - Test chat again - should work!

### Option 2: Use Multiple Keys for Key Rotation

You can use up to 3 different keys. If one is rate-limited, KAIROS automatically tries the next one.

**In .env:**
```
GEMINI_API_KEY=key1-here
GEMINI_API_KEY_2=key2-here  
GEMINI_API_KEY_3=key3-here
```

**How it works:**
- Tries key 1 first
- If 429 (rate limit), tries key 2
- If 429, tries key 3
- If all 429, uses intelligent fallback

### Option 3: Use Claude API as Backup (If you have Anthropic key)

Add to `.env`:
```
ANTHROPIC_API_KEY=your-claude-key-here
```

_(Claude integration not yet implemented, but config supports it)_

---

## 📊 Check API Status

Run diagnostic to see current status:

```bash
python test_gemini_api.py
```

**Expected output after fix:**
```
✅ All API tests PASSED
```

---

## 🆘 Troubleshooting

### "Still seeing rate limit errors"
- Wait 15-60 minutes for rate window to reset
- Check API key is correct (copy from Google AI Studio exactly)
- Verify .env file has no extra spaces: `GEMINI_API_KEY=key` (not `= key`)

### "Getting different error now"
- Check .env file syntax is valid
- Ensure no quotes around the key value
- Restart Python app after changing .env

### "Getting 'invalid API key' error"
- Copy the key from https://aistudio.google.com/app/apikey again
- Make sure you didn't accidentally paste extra characters
- Try a brand new key from a different account

---

## 📝 Current Status

| Component | Status | Details |
|-----------|--------|---------|
| Gemini API Keys | ❌ RATE LIMITED | Both keys at 429 (quota exceeded) |
| Retry Logic | ✅ ADDED | Exponential backoff 1s→2s→4s |
| Fallback System | ✅ IMPROVED | Intent-based, not generic error |
| Chat UI | ✅ WORKING | Shows fallback responses |
| Intent Matching | ✅ WORKING | Handles: burnout, lessons, quizzes, etc |

---

## 🎯 What Happens in Each Scenario

### When API keys work:
```
User: "What's DNS?"
↓
API call to Gemini
↓
"DNS is the Domain Name System..." [Full AI response]
```

### When API keys are rate-limited:
```
User: "What's DNS?"
↓
API call fails (429)
↓
Intent matching detects "asking about a topic"
↓
"Great question! DNS (Domain Name System)..." [Fallback response]
```

### With multiple keys:
```
User: "What's DNS?"
↓
Try Key 1 → Rate limited
↓
Try Key 2 → Success! ✅
↓
Full Gemini response
```

---

## 🚀 Next Steps

1. **Quick**: Use intelligent fallbacks while working
   - Chat still responds with helpful info
   - Not the full AI, but functional

2. **Today**: Get fresh API key from Google AI Studio
   - Takes 2 minutes
   - Full AI Coach features restored

3. **Optional**: Get multiple keys
   - Better reliability
   - Automatic fallback if one is rate-limited

---

## 📚 Resources

- **Google AI Studio**: https://aistudio.google.com/app/apikey
- **Gemini API Docs**: https://ai.google.dev/
- **KAIROS Documentation**: See FIXES_APPLIED.md

---

**Status**: ✅ Working with intelligent fallbacks
**Action Required**: Get fresh API key (2 min task)
**Impact**: Full AI Coach features will be restored

Need help? Check logs at app startup:
```bash
python run.py  # Look for "Gemini key" log messages
```
