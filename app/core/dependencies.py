from typing import List

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import ExpiredSignatureError, JWTError

from app.core.security import decode_token
from app.models.user import User

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    """
    Dependency — validates the Bearer JWT and returns the current User document.
    Raises:
        401 — missing / malformed token
        401 — token expired (with specific message so frontend can trigger refresh)
        401 — user no longer exists in DB
    """
    token = credentials.credentials

    try:
        payload = decode_token(token)
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired. Please use your refresh token to get a new access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Expected access token.",
        )

    user_id: str = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing user identifier.",
        )

    user = await User.get(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token no longer exists.",
        )

    return user


def require_roles(allowed_roles: List[str]):
    """
    Dependency factory — raises 403 if current user's role is not in allowed_roles.

    Usage:
        @router.get("/admin/only")
        async def admin_route(user=Depends(require_roles(["principal", "hod"]))):
            ...
    """

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        # Extract string values for cleaner presentation
        allowed_str = [r.value if hasattr(r, "value") else str(r) for r in allowed_roles]
        user_role_str = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {allowed_str}. Your role: {user_role_str}",
            )
        return current_user

    return _check
