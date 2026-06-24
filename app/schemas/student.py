from typing import List, Optional

from app.schemas.base import BaseSchema


# ──────────────────────────────────────────────────────────────
#  Tier 1 Response  —  professor / assistant
#  Only shown when the professor teaches the student's subject
# ──────────────────────────────────────────────────────────────
class StudentTier1Response(BaseSchema):
    """
    Restricted view for professor / assistant.
    Returned only when the requester teaches a subject the student is enrolled in,
    or when an AccessException exists for this (user, student) pair.
    """

    student_id: int
    name: str
    matched_subject: str   # the specific subject this professor teaches
    result: str            # "Pass" | "Fail"


# ──────────────────────────────────────────────────────────────
#  Tier 2 Response  —  principal / hod / chairman / dean
#  Full profile, no bank details
# ──────────────────────────────────────────────────────────────
class StudentTier2Response(BaseSchema):
    """
    Expanded view for principal / hod / chairman / dean.
    Excludes sensitive bank account information.
    """

    student_id: int
    name: str
    gender: str
    blood_group: str
    course: str
    result: str
    subjects: List[str]
    marks: str             # formatted as "410/450"
    fee: int
    discount_percent: float
    year: int


# ──────────────────────────────────────────────────────────────
#  List wrappers
# ──────────────────────────────────────────────────────────────
class StudentTier1ListResponse(BaseSchema):
    total: int
    students: List[StudentTier1Response]


class StudentTier2ListResponse(BaseSchema):
    total: int
    students: List[StudentTier2Response]
