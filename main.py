"""KAIROS — Multi-page FastAPI application with server-side rendering."""
import os
from pathlib import Path
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Depends, HTTPException, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from config import get_settings
from database import init_db, get_db
from security import get_current_user, require_user, clear_auth_cookie
from models import User
from routes import router
from learn_routes import learn_router

settings = get_settings()

# Resolve paths relative to THIS file (works on all platforms)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# Parse ALLOWED_ORIGINS from comma-separated string.
# "*" is only valid when credentials are NOT included; for credentialed requests
# the browser requires an explicit origin. We keep "*" for development convenience
# but the CORS middleware is configured to not send credentials with wildcard.
_raw_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
_allow_all = _raw_origins == ["*"]

# ── LIFESPAN ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

# ── APP INIT ──
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered learning roadmaps mapped across India",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url=None,
    # openapi_url must be set when docs_url is set, otherwise the docs page
    # loads but has no schema to render.
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)

# ── MIDDLEWARE ──
# IMPORTANT: allow_origins="*" is incompatible with allow_credentials=True.
# Browsers reject credentialed cross-origin requests when the server responds
# with Access-Control-Allow-Origin: *.  We resolve this by:
#   - If origins are explicit (not "*"): enable credentials normally.
#   - If origins are "*" (dev/open): disable credentials in CORS headers so the
#     wildcard is valid. The app uses localStorage tokens (not cookies) so this
#     does not break authentication.
app.add_middleware(
    CORSMiddleware,
    allow_origins=_raw_origins,
    allow_credentials=not _allow_all,  # credentials require explicit origins
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── STATIC & TEMPLATES ──
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
else:
    print(f"WARNING: Static directory not found at {STATIC_DIR}")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# ── CONTEXT PROCESSOR ──
def get_page_context(request: Request, user=None, **extra):
    ctx = {
        "request": request,
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "year": datetime.now(timezone.utc).year,
        "user": user,
        "is_authenticated": user is not None,
    }
    ctx.update(extra)
    return ctx

# ═══════════════════════════════════════
# PAGE ROUTES (Server-Side Rendered)
# ═══════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
async def page_landing(request: Request):
    return templates.TemplateResponse("landing.html", get_page_context(request))

@app.get("/login", response_class=HTMLResponse)
async def page_login(request: Request, user: User = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("auth.html", get_page_context(request, mode="login"))

@app.get("/signup", response_class=HTMLResponse)
async def page_signup(request: Request, user: User = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/onboarding", status_code=302)
    return templates.TemplateResponse("auth.html", get_page_context(request, mode="signup"))

@app.get("/onboarding", response_class=HTMLResponse)
async def page_onboarding(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    await db.refresh(user)
    if user.goal and user.roadmap_id:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("onboarding.html", get_page_context(request, user))

@app.get("/dashboard", response_class=HTMLResponse)
async def page_dashboard(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    from services import get_roadmap_data, get_user_stats
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    stats = await get_user_stats(user, db)
    return templates.TemplateResponse(
        "dashboard.html",
        get_page_context(request, user, roadmap=rm, stats=stats)
    )

@app.get("/city/{city_id}", response_class=HTMLResponse)
async def page_city(
    request: Request,
    city_id: int,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    from roadmap_data import get_roadmap_data
    from services import get_today_schedule
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    city = next((c for c in rm["cities"] if c["id"] == city_id), None)
    if not city:
        raise HTTPException(status_code=404, detail="City not found")

    unlocked = (city_id == 1
                or (user.completed_cities and city_id - 1 in user.completed_cities)
                or user.current_city_id >= city_id)
    if not unlocked:
        raise HTTPException(status_code=403, detail="City locked — complete previous cities first")

    today_sched = get_today_schedule(user)
    today_topics = today_sched.get("topic_ids", [])

    return templates.TemplateResponse(
        "city.html",
        get_page_context(request, user, city=city, roadmap=rm, unlocked=unlocked,
                         today_topics=today_topics)
    )

@app.get("/stats", response_class=HTMLResponse)
async def page_stats(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    from services import get_user_stats
    stats = await get_user_stats(user, db)
    return templates.TemplateResponse(
        "stats.html",
        get_page_context(request, user, stats=stats)
    )

@app.get("/roadmaps", response_class=HTMLResponse)
async def page_roadmaps(
    request: Request,
    user: Optional[User] = Depends(get_current_user),
):
    from roadmap_data import list_roadmaps
    roadmap_id = user.roadmap_id if user else "web-dev"
    roadmaps = list_roadmaps(roadmap_id)
    return templates.TemplateResponse(
        "roadmaps.html",
        get_page_context(request, user, roadmaps=roadmaps, has_custom=bool(user.custom_roadmap if user else False))
    )

@app.get("/chat", response_class=HTMLResponse)
async def page_chat(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    from models import ChatMessage
    from services import get_today_schedule
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == user.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(50)
    )
    messages = list(reversed(result.scalars().all()))
    today_schedule = get_today_schedule(user)
    return templates.TemplateResponse(
        "chat.html",
        get_page_context(request, user, messages=messages, today_schedule=today_schedule)
    )

@app.get("/profile", response_class=HTMLResponse)
async def page_profile(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    return templates.TemplateResponse(
        "profile.html",
        get_page_context(request, user)
    )

@app.get("/schedule", response_class=HTMLResponse)
async def page_schedule(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db)
):
    from services import get_roadmap_data
    rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
    # Build topic lookup: topic_id -> topic info with city context
    topic_map = {
        t["id"]: {**t, "city_id": c["id"], "city_name": c["name"], "city_color": c["color"]}
        for c in rm["cities"]
        for t in c["topics"]
    }
    return templates.TemplateResponse(
        "schedule.html",
        get_page_context(request, user, topic_map=topic_map)
    )

@app.get("/learn", response_class=HTMLResponse)
async def page_learn(request: Request, user: Optional[User] = Depends(get_current_user)):
    """
    Kairos AI Learning Chatbot — standalone page, no server auth required.
    All state lives in localStorage. Works for both guests and logged-in users.
    """
    return templates.TemplateResponse("learn.html", get_page_context(request, user))


@app.get("/logout")
async def page_logout():
    """
    Logout: return a tiny HTML page that clears localStorage + cookie via JS,
    then redirects home. Using a JS page (not a server redirect) ensures
    localStorage is wiped — the server cannot touch localStorage.
    """
    html = """<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<meta http-equiv="refresh" content="1;url=/">
<title>Logging out…</title>
</head><body>
<script>
  localStorage.removeItem('kairos_token');
  document.cookie = 'kairos_token=; Max-Age=0; path=/; SameSite=Lax';
  window.location.replace('/');
</script>
<p style="font-family:sans-serif;color:#888;text-align:center;margin-top:40px">Logging out…</p>
</body></html>"""
    response = HTMLResponse(content=html, status_code=200)
    clear_auth_cookie(response)
    return response

# ═══════════════════════════════════════
# API ROUTES
# ═══════════════════════════════════════

app.include_router(router)
app.include_router(learn_router)

# ═══════════════════════════════════════
# ERROR HANDLERS
# ═══════════════════════════════════════

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with proper JSON for API routes."""
    # CRITICAL FIX: Always return JSON for /api/* routes, regardless of Accept header
    # This prevents HTML error pages from breaking API clients
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            {"detail": exc.detail if isinstance(exc.detail, str) else str(exc.detail)},
            status_code=exc.status_code
        )
    
    # For non-API routes, handle based on Accept header
    if exc.status_code == 401:
        if request.headers.get("accept", "").startswith("application/json"):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return RedirectResponse(url="/login?next=" + str(request.url.path), status_code=302)

    if request.headers.get("accept", "").startswith("application/json"):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

    return templates.TemplateResponse(
        "error.html",
        get_page_context(request, error_code=exc.status_code, error_message=exc.detail),
        status_code=exc.status_code
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors with clear, structured error messages."""
    # Always return JSON for /api/* routes to maintain API contract
    if request.url.path.startswith("/api/"):
        errors = []
        for error in exc.errors():
            # Build field path from location tuple
            field = ".".join(str(x) for x in error["loc"][1:]) if len(error["loc"]) > 1 else str(error["loc"][0])
            errors.append({
                "field": field,
                "message": error["msg"],
                "type": error["type"]
            })
        return JSONResponse(
            {
                "detail": "Validation error",
                "errors": errors
            },
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
        )
    
    # For non-API routes, return HTML error page
    return templates.TemplateResponse(
        "error.html",
        get_page_context(
            request,
            error_code=422,
            error_message="Invalid input. Please check your form and try again."
        ),
        status_code=422
    )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=settings.DEBUG)
