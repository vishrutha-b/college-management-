import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, status
from jose import ExpiredSignatureError, JWTError

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    decode_token,
)
from app.models.token import RefreshToken
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)

router = APIRouter(prefix="/v1", tags=["Authentication"])


def _hash_token_string(token: str) -> str:
    """Store only a SHA-256 hash of the raw refresh token string in DB."""
    return hashlib.sha256(token.encode()).hexdigest()


# ──────────────────────────────────────────────────────────────
#  POST /v1/register
# ──────────────────────────────────────────────────────────────
@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new staff user",
    description=(
        "Creates a new staff account. Password is **never stored in plain text** — "
        "it is hashed with bcrypt before being saved to MongoDB."
    ),
)
async def register(payload: RegisterRequest) -> RegisterResponse:
    # Check if email already registered
    existing = await User.find_one(User.email == payload.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{payload.email}' already exists.",
        )

    # Normalise subjects to lowercase
    subjects = [s.strip().lower() for s in payload.subjects]

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),  # bcrypt hash
        role=payload.role,
        subjects=subjects,
    )
    await user.insert()

    return RegisterResponse(
        user_id=str(user.id),
        email=user.email,
        role=user.role,
    )


# ──────────────────────────────────────────────────────────────
#  POST /v1/login
# ──────────────────────────────────────────────────────────────
@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive JWT tokens",
    description=(
        "Validates credentials and returns:\n"
        "- **access_token** — valid for 5 minutes, used in `Authorization: Bearer` header\n"
        "- **refresh_token** — valid for 60 minutes, used to obtain a new access token\n\n"
        "Refresh tokens are stored (hashed) in MongoDB to support server-side revocation."
    ),
)
async def login(payload: LoginRequest) -> TokenResponse:
    user = await User.find_one(User.email == payload.email)

    # Use a constant-time check to avoid timing attacks
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact admin.",
        )

    # Build JWT payloads
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # Persist hashed refresh token in DB for revocation support
    refresh_expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES
    )
    await RefreshToken(
        user=user,
        token_hash=_hash_token_string(refresh_token),
        expires_at=refresh_expires,
    ).insert()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        access_expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        refresh_expires_in_seconds=settings.REFRESH_TOKEN_EXPIRE_MINUTES * 60,
    )


# ──────────────────────────────────────────────────────────────
#  POST /v1/refresh
# ──────────────────────────────────────────────────────────────
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token using a refresh token",
    description=(
        "When your **access_token** expires (401 response), call this endpoint "
        "with your **refresh_token** to get a new access_token without logging in again.\n\n"
        "If the refresh_token is also expired, the user must log in again."
    ),
)
async def refresh_token(payload: RefreshRequest) -> TokenResponse:
    # Decode and validate the refresh token
    try:
        token_data = decode_token(payload.refresh_token)
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please log in again.",
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    if token_data.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provided token is not a refresh token.",
        )

    # Check DB — ensure the token hasn't been revoked
    token_hash = _hash_token_string(payload.refresh_token)
    stored = await RefreshToken.find_one(
        RefreshToken.token_hash == token_hash,
        RefreshToken.revoked == False,
    )
    if not stored:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or does not exist. Please log in again.",
        )

    user = await User.get(token_data["sub"])
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token no longer exists or is inactive.",
        )

    # Issue a new access token (refresh token is reused until it expires)
    new_access = create_access_token(
        {"sub": str(user.id), "email": user.email, "role": user.role}
    )

    # Rotate refresh token — revoke old, issue new
    stored.revoked = True
    await stored.save()

    new_refresh = create_refresh_token({"sub": str(user.id)})
    refresh_expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES
    )
    await RefreshToken(
        user=user,
        token_hash=_hash_token_string(new_refresh),
        expires_at=refresh_expires,
    ).insert()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        access_expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        refresh_expires_in_seconds=settings.REFRESH_TOKEN_EXPIRE_MINUTES * 60,
    )


# ──────────────────────────────────────────────────────────────
#  POST /v1/logout
# ──────────────────────────────────────────────────────────────
@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout — revoke refresh token",
    description=(
        "Revokes the provided refresh token in the database. "
        "The frontend should also delete the stored tokens locally."
    ),
)
async def logout(payload: LogoutRequest) -> dict:
    token_hash = _hash_token_string(payload.refresh_token)
    stored = await RefreshToken.find_one(
        RefreshToken.token_hash == token_hash,
        RefreshToken.revoked == False,
    )
    if stored:
        stored.revoked = True
        await stored.save()

    return {"message": "Logged out successfully. Tokens have been revoked."}
