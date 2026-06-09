# ✦ KAIROS

**AI-powered learning roadmaps mapped across India.**

KAIROS turns [roadmap.sh](https://roadmap.sh) learning paths into a gamified journey from Kashmir to Kanyakumari. Each Indian city is a skill checkpoint. Gemini AI generates a personalised roadmap based on your goal, study time, and energy level — then schedules your daily topics, quizzes you after each one, and adapts when life gets in the way.

The app also includes a standalone **AI Learning Chatbot** (`/learn`) powered by a 530-topic knowledge base from roadmap.sh, with a full state machine, energy-aware session modes, burnout detection, and quiz generation — all without requiring a login.

---

## What it does

### Roadmap & Map
- **Gemini-powered onboarding** — tell KAIROS your goal, roadmap type, daily study hours, and energy level. Gemini 2.0 Flash generates a fully personalised roadmap: topic selection, depth, and city count all adapt to your inputs. Falls back to a smart mock if the API is unavailable.
- **Study-time-aware roadmap** — 0.5h/day → 10 cities × 2 topics (maximum checkpoints, tiny bites); 8h/day → 4 cities × 5 topics (deep dives). The difference is real and reflected in the map.
- **India Journey Map** — your roadmap is laid out as a north-to-south SVG route across India. Cities unlock as you complete the previous one.
- **Multiple roadmaps** — Full Stack Web Dev, Backend Developer, DevOps & Cloud. Switch at any time (resets all progress).

### Scheduling
- **Daily schedule** — after onboarding, every topic is assigned to a specific calendar day. The dashboard shows today's plan at a glance.
- **Missed day rebalancing** — if you skip a day, unfinished topics are automatically queued forward on your next login. Completion dates shift accordingly.
- **Full schedule timeline** — `/schedule` shows every day from Day 1 to Day N with dates, topics, completion status, missed days highlighted in red, and a "Study Now →" button for today.
- **Burnout mode** — click "Feeling burnt out today?" on the dashboard. Gemini reads your message and decides how many topics to keep today, moving the rest to tomorrow with an encouraging note.
- **No cap on extra topics** — complete more than scheduled any day. The schedule rebalances automatically: future days compress so you're never left with nothing to do.

### Quiz & Progress
- **Quiz gate** — before marking a topic done, you must take a 5-question Gemini-generated quiz and score ≥ 80%. Passing awards +25 XP. Failing means you review and retry.
- **Streak & levelling** — log in daily to keep your streak alive. Every 500 XP = 1 level. Grace day: one missed day is forgiven without breaking the streak.
- **Achievements** — 10 badges awarded automatically.
- **Stats dashboard** — per-city progress bars, overall completion %, XP-to-next-level, achievement grid, and today's schedule summary.

### AI Learning Chatbot (`/learn`)
- **Standalone chatbot** — works without login. All state lives in `localStorage`.
- **530-topic knowledge base** — sourced from `roadmapsh_knowledge_base.json` covering frontend (120), backend (156), devops (137), full-stack (37), react (80).
- **5-step onboarding** — roadmap picker → experience check (with topic checklist) → goal → daily time → name.
- **Energy-aware session modes** — 9 modes (DEEP_WORK, FOCUSED, SPRINT, BALANCED, LIGHT_LEARN, MICRO_NEW, REVISION, MICRO_REVISION, REST) resolved from exhaustion level + available time.
- **Topic cards** — show title, description, resource links (articles/videos/courses only if they exist), estimated time, and "why today" message.
- **MCQ + flashcard quizzes** — Gemini generates contextual questions. MICRO modes get flashcards; all others get 4-option MCQs. Answers never sent to the browser.
- **Burnout detection** — 4 conditions trigger burnout check (3+ consecutive high-exhaustion days, burnout keywords, 4 skipped quizzes in a row, 10+ day gap with prior streak). 4 follow-up paths with no guilt.
- **Session wrap** — topics covered, quiz results, streak, next topic preview, closing quote.
- **Intent-aware chat fallback** — when Gemini is rate-limited, the coach responds based on what you actually said (burnout, explain, study plan, what's next, progress, motivation, hello) — never a random generic line.

### General
- **AI Coach chat** (`/chat`) — ask anything about your current topics. Intent-aware responses even when Gemini is rate-limited.
- **Guest browsing** — `/roadmaps` and `/learn` are publicly accessible without login.
- **API key rotation** — up to 3 Gemini API keys. On 429 from key 1, automatically tries key 2, then key 3.
- **Logout fix** — logout clears both `localStorage` and the auth cookie via a JS intermediate page, preventing the auto-login loop.

---

## Tech stack

| Layer | Technology | Version |
|---|---|---|
| Web framework | FastAPI | 0.115.0 |
| ASGI server | Uvicorn (with standard extras) | 0.32.0 |
| ORM | SQLAlchemy (async) | 2.0.36 |
| Database | SQLite via aiosqlite | — |
| Data validation | Pydantic v2 + pydantic-settings | 2.9.2 / 2.6.1 |
| Templating | Jinja2 | 3.1.4 |
| Password hashing | bcrypt (direct — passlib removed) | 5.0.0 |
| JWT auth | python-jose[cryptography] | 3.3.0 |
| HTTP client (AI) | httpx (async, shared client) | 0.27.2 |
| Static files | aiofiles | 24.1.0 |
| AI provider | Google Gemini 2.0 Flash (primary) | — |
| Frontend | Vanilla JS ES modules + CSS custom properties | — |

> Anthropic Claude support was removed. Gemini is the sole AI provider. All AI features fall back to intent-aware mocks when the API is unavailable or rate-limited.

---

## Project structure

```
kairos_kiro/
│
├── main.py              # FastAPI app, all SSR page routes, CORS, error handlers
├── routes.py            # All /api/* JSON endpoints (auth, progress, quiz, schedule, chat)
├── learn_routes.py      # /api/learn/* endpoints (quiz generation, AI coach for /learn)
├── services.py          # All business logic: auth, schedule, quiz, AI, achievements, chat
├── models.py            # SQLAlchemy ORM models (4 tables)
├── schemas.py           # Pydantic request/response schemas (16 active)
├── security.py          # bcrypt, JWT, dual-source cookie+header auth
├── database.py          # Async SQLAlchemy engine + session factory
├── config.py            # Pydantic-settings config (lru_cache, SECRET_KEY validation)
├── roadmap_data.py      # Static roadmap definitions + O(1) lookup index
├── run.py               # Quick-start script
│
├── templates/
│   ├── base.html        # Shared nav (Map, Schedule, Learn, Stats, Roadmaps, AI Coach)
│   ├── landing.html     # Public home page
│   ├── auth.html        # Login + signup
│   ├── onboarding.html  # 4-step wizard: goal → roadmap → time → energy → generate
│   ├── dashboard.html   # SVG India map + sidebar (today's plan, burnout button)
│   ├── city.html        # Topic list with quiz buttons and quiz modal
│   ├── schedule.html    # Full Day 1→N timeline with missed/done/today highlighting
│   ├── stats.html       # XP, streak, level, city progress, achievements
│   ├── roadmaps.html    # Browse roadmaps (public) + switch (authenticated)
│   ├── chat.html        # AI coach chat (intent-aware fallback)
│   ├── learn.html       # Standalone AI learning chatbot (no login required)
│   ├── profile.html     # Edit profile
│   └── error.html       # HTTP error page
│
├── static/
│   ├── kairos.css       # Main stylesheet (dark theme, quiz modal, schedule, burnout)
│   ├── learn.css        # Chatbot-specific stylesheet
│   ├── kairos.js        # Shared JS: authHeaders(), toast, cookie sync, mobile menu
│   ├── data/
│   │   └── kb.json      # 530-topic knowledge base (served statically for /learn)
│   └── js/
│       ├── kb.js          # KB utilities: getTopicsForRoadmap, getNextTopic, estimateTime
│       ├── storage.js     # localStorage layer: profile, progress, session
│       ├── modeEngine.js  # resolveMode(), getWhyToday(), getTopicCountForMode()
│       ├── energyParser.js# parseEnergy() (9 rules), parseTime()
│       ├── burnoutDetector.js # checkBurnout() (4 conditions), getBurnoutFollowup()
│       ├── stateMachine.js    # Full chat state machine (GREET→ENERGY→TIME→SUGGEST→QUIZ→WRAP)
│       └── onboarding.js      # 5-step onboarding flow with checklist picker
│
├── roadmapsh_knowledge_base.json  # Source KB (530 topics across 5 roadmaps)
├── .env                 # Local environment variables (not committed)
├── .env.example         # Template
├── requirements.txt     # Pinned dependencies
└── kairos.db            # SQLite DB (auto-created on first run)
```

---

## Component responsibilities

### `main.py` — App entry point & page routes

Initialises FastAPI, mounts static files, configures CORS and error handlers. Defines all SSR page routes including `/learn` (no auth required) and `/schedule`. The `/roadmaps` route uses optional auth so guests can browse.

### `routes.py` — REST API (`/api/*`)

| Method | Path | What it does |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/auth/signup` | Register, set auth cookie |
| POST | `/api/auth/login` | Authenticate, rebalance schedule, set auth cookie |
| GET | `/api/auth/me` | Current user profile + today's schedule |
| PATCH | `/api/auth/me` | Update name / goal / study time / energy |
| POST | `/api/onboarding` | Generate roadmap, build daily schedule |
| GET | `/api/roadmaps` | List roadmaps (public) |
| GET | `/api/roadmaps/current` | Active roadmap for current user |
| POST | `/api/roadmaps/switch/{id}` | Switch roadmap, reset all progress |
| POST | `/api/progress/topic` | Mark topic done (requires quiz pass) or unmark |
| POST | `/api/progress/city` | Complete city (all topics + quizzes required) |
| GET | `/api/schedule/today` | Today's topics with full details |
| POST | `/api/schedule/burnout` | Lighten today's schedule via Gemini |
| POST | `/api/quiz/start` | Generate quiz for a topic (answers hidden from client) |
| POST | `/api/quiz/submit` | Score quiz, award XP if passed |
| GET | `/api/stats` | Full stats including today's schedule |
| POST | `/api/chat` | Send message, get intent-aware AI response |
| GET | `/api/chat/history` | Last 100 messages |

### `learn_routes.py` — AI Chatbot API (`/api/learn/*`)

Server-side endpoints for the `/learn` chatbot. Keeps API keys secret.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/learn/quiz` | Generate MCQ or flashcard quiz for a topic via Gemini |
| POST | `/api/learn/chat` | Intent-aware AI coach response |

### `services.py` — Business logic

**Auth:** `signup_user`, `login_user`, `update_user_streak`

**Scheduling:** `_topics_per_day_from_study_time`, `_build_schedule`, `rebalance_schedule`, `get_today_schedule`, `apply_burnout_mode`

**Roadmap:** `generate_roadmap` — Gemini prompt with city count + depth scaled to study_time/energy. Mock fallback redistributes base topics across correct city count.

**Quiz:** `generate_quiz` (Gemini MCQs, fallback to generic), `submit_quiz` (scores, awards XP, marks quiz_passed)

**Progress:** `toggle_topic` (quiz gate + schedule rebalance), `complete_city` (all topics + quizzes required)

**Chat:** `chat_with_ai` — Gemini multi-turn format. Intent-aware fallback handles: burnout, explain, study plan, what's next, progress, motivation, hello, default.

**Achievements:** `check_achievements` — 10 badge conditions, idempotent

**Gemini:** `_call_gemini`, `_call_gemini_chat` — both support automatic key rotation across up to 3 keys on 429. `_get_gemini_keys()` reads `GEMINI_API_KEY`, `GEMINI_API_KEY_2`, `GEMINI_API_KEY_3`.

### `models.py` — Database schema (4 tables)

| Model | Table | Key fields |
|---|---|---|
| `User` | `users` | email, goal, study_time, energy_level, xp, streak, level, roadmap_id, custom_roadmap, completed_topics, completed_cities, daily_schedule, roadmap_start_date, topics_per_day, quiz_passed |
| `ChatMessage` | `chat_messages` | user_id, role, content |
| `Achievement` | `achievements` | user_id, badge_id (unique per user) |
| `QuizAttempt` | `quiz_attempts` | user_id, topic_id, city_id, questions (JSON), user_answers, score_pct, passed, submitted_at |

### `schemas.py` — Validation contracts (16 active schemas)

`UserSignup`, `UserLogin`, `TokenResponse`, `UserUpdate`, `OnboardingData`, `Topic`, `City`, `Roadmap`, `RoadmapListItem`, `TopicToggle`, `CityComplete`, `ChatMessageResponse`, `ChatAIRequest`, `QuizSubmit`, `QuizResult`, `BurnoutRequest`

### `security.py` — Auth

- `hash_password` / `verify_password` — direct `bcrypt` calls
- `create_access_token` / `decode_token` — HS256 JWT, 7-day expiry
- `get_current_user` — reads token from **both** `Authorization: Bearer` header (API calls) and `kairos_token` **cookie** (browser page navigation)
- `set_auth_cookie` / `clear_auth_cookie` — set/remove cookie on login/logout

### `static/js/` — Chatbot modules (ES modules, browser-side)

| File | Purpose |
|---|---|
| `kb.js` | `getTopicsForRoadmap`, `getNextTopic`, `getRevisionTopics`, `estimateTime`, `getRoadmapList` — all read from `/static/data/kb.json` |
| `storage.js` | `loadProfile/saveProfile`, `loadProgress/saveProgress`, `loadSession/saveSession`, `clearAll` — localStorage layer |
| `modeEngine.js` | `resolveMode(exhaustion, time)` → 9 modes, `getWhyToday(mode)`, `getTopicCountForMode(mode)` |
| `energyParser.js` | `parseEnergy(text)` → 1-10 (9 rules), `parseTime(text)` → minutes |
| `burnoutDetector.js` | `checkBurnout(session, progress, msg)` → 4 conditions, `getBurnoutResponse()`, `getBurnoutFollowup(choice)` |
| `stateMachine.js` | `processMessage(msg, state, profile, progress, session)` → full state machine |
| `onboarding.js` | 5-step onboarding: roadmap → experience → goal → time → name |

---

## How the AI Learning Chatbot works (`/learn`)

The chatbot is a **state machine** with these states:

```
GREET → ONBOARDING (first visit) or ENERGY_CHECK (returning)
ENERGY_CHECK → TIME_CHECK
TIME_CHECK → MODE_RESOLVE (internal) → SUGGEST or REST/SKIP
SUGGEST → COMPLETION_CHECK
COMPLETION_CHECK → QUIZ (on done) or SNOOZE_OPTIONS (on snooze)
QUIZ → WRAP (after answer)
WRAP → GREET
BURNOUT_CHECK → GREET (after choice)
```

**Session modes** (resolved from exhaustion 1-10 + time in minutes):

| Mode | Condition | Topics |
|---|---|---|
| DEEP_WORK | exhaustion ≤3, time ≥90 | 2 new |
| FOCUSED | exhaustion ≤3, time 45-89 | 1 new |
| SPRINT | exhaustion ≤3, time 20-44 | 1 new |
| BALANCED | exhaustion 4-6, time ≥60 | 2 (1 new + 1 revision) |
| LIGHT_LEARN | exhaustion 4-6, time 30-59 | 1 new |
| MICRO_NEW | exhaustion 4-6, time <30 | 1 new |
| REVISION | exhaustion 7-8, time ≥30 | 3 revision |
| MICRO_REVISION | exhaustion 7-8, time <30 | 1 revision |
| REST | exhaustion ≥9 | 0 |
| SKIP | any, time <15 | 0 |

**All topic data comes from `kb.json` only** — nothing is hardcoded in JS.

---

## How the quiz flow works (city page)

1. Each topic shows **"Take Quiz 📝"** — no checkbox until quiz is passed
2. `POST /api/quiz/start` — Gemini generates 5 MCQs (answers never sent to browser)
3. Modal: one question at a time with progress bar
4. `POST /api/quiz/submit` scores answers
5. **≥ 80%** → +25 XP, "Mark Topic Done ✓" button appears
6. **< 80%** → "Review & Retry" — new attempt each time
7. After passing → `POST /api/progress/topic` → +50 XP
8. All topics done + all quizzes passed → "Complete City" button

---

## How the daily schedule works

```
Onboarding
  └─ study_time + energy → topics_per_day
  └─ Gemini generates roadmap (city count + depth scaled to study_time)
  └─ All topic IDs distributed across calendar days → stored in daily_schedule

Every login
  └─ rebalance_schedule() runs
       ├─ Past days with unfinished topics → overdue list
       ├─ Overdue topics prepended to today and future days
       └─ If user is ahead → future days compressed

Dashboard sidebar
  └─ Shows today's topics with done/pending status
  └─ "Burnt out?" → POST /api/schedule/burnout → Gemini lightens today

/schedule page
  └─ Full timeline: Day 1 → Day N
  └─ Past days: ✅ done or ⚠️ missed
  └─ Today: highlighted, "Study Now →" button
  └─ Future: dimmed
  └─ Stats: total days, days left, days done, days missed
```

---

## How authentication works

KAIROS uses **dual-source JWT**:

1. `localStorage` as `kairos_token` — used by JS `fetch()` calls via `authHeaders()`
2. `kairos_token` **cookie** — set by the server on login/signup, sent automatically on every page navigation

This solves the SSR auth problem: browser page navigations carry no `Authorization` header, but the cookie is sent automatically. `get_current_user` checks both sources.

**Logout** returns a JS page that clears both `localStorage` and the cookie before redirecting — preventing the auto-login loop where a stale `localStorage` token would re-set the cookie.

---

## Setup & running

### Prerequisites

- Python 3.10 or higher
- pip

### 1. Clone and install

```bash
git clone <repo-url>
cd kairos_kiro
pip install -r requirements.txt
```

### 2. Configure environment

```bash
copy .env.example .env
```

Open `.env` and set:

```env
DEBUG=true
ENV=development
SECRET_KEY=<generate — see below>
GEMINI_API_KEY=<your primary Gemini API key>
GEMINI_API_KEY_2=<optional second key for rotation>
GEMINI_API_KEY_3=<optional third key for rotation>
```

Generate a secure key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Get Gemini API keys at [aistudio.google.com](https://aistudio.google.com). Without them, the app works fully — all AI features use intent-aware fallbacks.

### 3. Run

```bash
python run.py
```

Or directly:

```bash
uvicorn main:app --reload --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

The SQLite database (`kairos.db`) is created automatically on first run.

> If you have an existing `kairos.db` from before the quiz/schedule features were added, delete it and let it recreate — the schema has new columns.

---

## Environment variables

| Variable | Default | Required | Description |
|---|---|---|---|
| `ENV` | `production` | Yes | `development` or `production` |
| `DEBUG` | `false` | No | Enables SQL echo and `/docs` endpoint |
| `SECRET_KEY` | — | **Yes in production** | Min 32 chars. Auto-generated (ephemeral) in development if not set |
| `DATABASE_URL` | `sqlite+aiosqlite:///./kairos.db` | No | Any SQLAlchemy async URL |
| `GEMINI_API_KEY` | — | No | Primary Gemini key. Falls back to intent-aware mocks if not set |
| `GEMINI_API_KEY_2` | — | No | Second key for automatic rotation on 429 |
| `GEMINI_API_KEY_3` | — | No | Third key for automatic rotation on 429 |
| `GEMINI_MODEL` | `gemini-2.0-flash` | No | Gemini model ID |
| `AI_MAX_TOKENS` | `2000` | No | Max tokens per AI response |
| `AI_TIMEOUT` | `45` | No | HTTP timeout (seconds) for AI calls |
| `ALLOWED_ORIGINS` | `*` | No | Comma-separated CORS origins. Use explicit origins in production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` (7 days) | No | JWT lifetime |

---

## Available roadmaps

### Map roadmaps (onboarding)

| ID | Name | Base cities | Base topics |
|---|---|---|---|
| `web-dev` | Full Stack Web Dev | 7 | 21 |
| `backend` | Backend Developer | 5 | 15 |
| `devops` | DevOps & Cloud | 4 | 12 |

Gemini generates a personalised version — actual city and topic counts vary based on `study_time` and `energy`.

### Chatbot knowledge base (`/learn`)

| Roadmap | Topics |
|---|---|
| frontend | 120 |
| backend | 156 |
| devops | 137 |
| full-stack | 37 |
| react | 80 |
| **Total** | **530** |

---

## XP & levelling

| Action | XP |
|---|---|
| Pass a topic quiz (≥ 80%) | +25 |
| Complete a topic | +50 |
| Undo a topic | −50 |
| Complete city N | +(N × 100) |
| Level up | Every 500 XP |

---

## Achievements

| Badge | Condition |
|---|---|
| 🏆 First Blood | Complete 1 topic |
| 🔥 On Fire | 3-day streak |
| 🌟 Explorer | Complete 1 city |
| 💎 Dedicated | Reach 500 XP |
| ⚡ Power User | Complete 10 topics |
| 🗺️ Cartographer | Complete all cities |
| 🤖 AI Addict | Use the AI coach |
| 🎯 Goal Setter | Set a learning goal |
| 🎓 Quiz Ace | Pass 5 quizzes |
| 📅 On Schedule | Complete all of today's topics |

---

## API docs

Available at [http://localhost:8000/docs](http://localhost:8000/docs) when `DEBUG=true`.

---

## Production checklist

- [ ] Set `ENV=production` and `DEBUG=false`
- [ ] Set a strong `SECRET_KEY` (min 32 chars, ideally 64)
- [ ] Set `ALLOWED_ORIGINS` to your actual domain(s), not `*`
- [ ] Switch `DATABASE_URL` to PostgreSQL for multi-worker deployments
- [ ] Set `GEMINI_API_KEY` (and optionally `_2`, `_3`) for real AI responses
- [ ] Set `secure=True` in `set_auth_cookie()` in `security.py` (requires HTTPS)
- [ ] Run behind a reverse proxy (Nginx / Caddy) with HTTPS
- [ ] Set `ACCESS_TOKEN_EXPIRE_MINUTES` to match your security policy
