"""Authentication, password hashing, and JWT handling."""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import get_settings
from database import get_db
from models import User
from schemas import TokenResponse

settings = get_settings()

# Used by API routes that send Authorization: Bearer <token>
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

# Cookie name used for SSR page authentication
AUTH_COOKIE = "kairos_token"

# bcrypt work factor — 12 is the current recommended minimum for production.
_BCRYPT_ROUNDS = 12


def verify_password(plain: str, hashed: str) -> bool:
    """Constant-time bcrypt verification."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def hash_password(password: str) -> str:
    """
    Hash password using bcrypt.
    Raises ValueError if the password exceeds bcrypt's 72-byte UTF-8 limit.
    """
    encoded = password.encode("utf-8")
    byte_length = len(encoded)
    if byte_length > 72:
        raise ValueError(
            f"password is {byte_length} bytes when UTF-8 encoded, "
            f"but bcrypt has a 72-byte limit."
        )
    salt = bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    return bcrypt.hashpw(encoded, salt).decode("utf-8")


def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + expires_delta
    payload = {"sub": str(user_id), "exp": expire, "iat": datetime.now(timezone.utc)}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Optional[int]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return int(user_id)
    except JWTError:
        return None


def _extract_token(request: Request, bearer_token: Optional[str]) -> Optional[str]:
    """
    Resolve a token from two sources in priority order:
      1. Authorization: Bearer <token>  — used by JS fetch() calls
      2. kairos_token cookie            — set by the browser after login,
                                          sent automatically on every page request
    This dual-source approach lets the same auth dependency work for both
    API routes (fetch with header) and SSR page routes (browser navigation).
    """
    if bearer_token:
        return bearer_token
    return request.cookies.get(AUTH_COOKIE)


async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    resolved = _extract_token(request, token)
    if not resolved:
        return None
    user_id = decode_token(resolved)
    if user_id is None:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def require_user(
    user: Optional[User] = Depends(get_current_user),
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def create_token_response(user_id: int) -> TokenResponse:
    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def set_auth_cookie(response: Response, token: str) -> None:
    """
    Set the auth cookie on a response.
    httponly=False so JS can also read it for API calls if needed,
    but samesite=lax prevents CSRF on cross-site navigations.
    """
    response.set_cookie(
        key=AUTH_COOKIE,
        value=token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=False,   # JS needs to read it for fetch() Authorization header
        samesite="lax",
        secure=False,     # set True in production behind HTTPS
    )


def clear_auth_cookie(response: Response) -> None:
    """Remove the auth cookie (used on logout)."""
    response.delete_cookie(key=AUTH_COOKIE, samesite="lax")
