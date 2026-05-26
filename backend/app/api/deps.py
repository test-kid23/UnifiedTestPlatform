from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.db import get_db
from app.core.security import decode_access_token
from app.models.user import User

TOKEN_COOKIE = "utp_access_token"
COOKIE_MAX_AGE = 28800

bearer_scheme = HTTPBearer(auto_error=False)


class CookieAuthMiddleware(BaseHTTPMiddleware):
    """Convert httpOnly cookie token to Authorization header for downstream deps."""

    async def dispatch(self, request: Request, call_next):
        if "authorization" not in {k.lower() for k in request.headers}:
            token = request.cookies.get(TOKEN_COOKIE)
            if token:
                request.headers.__dict__["_list"].append(
                    (b"authorization", f"Bearer {token}".encode())
                )
        return await call_next(request)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )
    return user
