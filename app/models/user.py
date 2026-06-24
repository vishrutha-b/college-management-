from enum import Enum
from typing import List, Optional

from beanie import Document
from pydantic import EmailStr, Field


class Role(str, Enum):
    professor = "professor"
    assistant = "assistant"
    principal = "principal"
    hod = "hod"
    chairman = "chairman"
    dean = "dean"
    admin = "admin"  # superuser for managing exceptions


# Role tiers used across the application
TIER_1_ROLES = {Role.professor, Role.assistant}
TIER_2_ROLES = {Role.principal, Role.hod, Role.chairman, Role.dean}


class User(Document):
    """
    Staff user document stored in MongoDB `users` collection.
    """

    name: str
    email: EmailStr
    hashed_password: str
    role: Role
    # Subjects this user teaches — relevant for professor/assistant.
    # Stored as lowercase list e.g. ["maths", "physics"]
    subjects: List[str] = Field(default_factory=list)
    is_active: bool = True

    class Settings:
        name = "users"
        use_state_management = True

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Dr. Sharma",
                "email": "sharma@college.edu",
                "role": "professor",
                "subjects": ["maths", "physics"],
            }
        }
