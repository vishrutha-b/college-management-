from typing import List, Optional

from pydantic import EmailStr

from app.models.user import Role
from app.schemas.base import BaseSchema


class UserResponse(BaseSchema):
    id: str
    name: str
    email: EmailStr
    role: Role
    subjects: List[str]
    is_active: bool


class ExceptionGrantRequest(BaseSchema):
    """Request body to grant a professor exception access to a student."""
    user_id: str          # The professor/assistant's MongoDB _id
    student_id: int       # The student's numeric student_id
    note: Optional[str] = ""


class ExceptionResponse(BaseSchema):
    id: str
    user_id: str
    user_name: str
    student_id: int
    student_name: str
    granted_by_name: str
    note: str
    created_at: str
