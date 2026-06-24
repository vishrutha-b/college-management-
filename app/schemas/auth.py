from typing import List, Optional

from pydantic import EmailStr, Field, model_validator

from app.models.user import Role
from app.schemas.base import BaseSchema


# ──────────────────────────────────────────────────────────────
#  Registration
# ──────────────────────────────────────────────────────────────
class RegisterRequest(BaseSchema):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, description="Min 8 chars, must contain uppercase, digit, and special char")
    confirm_password: str
    role: Role = Role.professor
    subjects: List[str] = Field(
        default_factory=list,
        description="Subjects taught — required for professor/assistant roles",
    )

    @model_validator(mode="after")
    def passwords_must_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("password and confirm_password do not match")
        return self

    @model_validator(mode="after")
    def validate_password_strength(self) -> "RegisterRequest":
        pw = self.password
        if not any(c.isupper() for c in pw):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in pw):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in pw):
            raise ValueError("Password must contain at least one special character")
        return self


class RegisterResponse(BaseSchema):
    message: str = "Registration successful"
    user_id: str
    email: EmailStr
    role: Role


# ──────────────────────────────────────────────────────────────
#  Login
# ──────────────────────────────────────────────────────────────
class LoginRequest(BaseSchema):
    email: EmailStr
    password: str


class TokenResponse(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    access_expires_in_seconds: int
    refresh_expires_in_seconds: int


# ──────────────────────────────────────────────────────────────
#  Token refresh
# ──────────────────────────────────────────────────────────────
class RefreshRequest(BaseSchema):
    refresh_token: str


# ──────────────────────────────────────────────────────────────
#  Logout
# ──────────────────────────────────────────────────────────────
class LogoutRequest(BaseSchema):
    refresh_token: str
