from typing import List, Union

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.models.exception import AccessException
from app.models.student import Student
from app.models.user import TIER_1_ROLES, TIER_2_ROLES, User
from app.schemas.student import (
    StudentTier1ListResponse,
    StudentTier1Response,
    StudentTier2ListResponse,
    StudentTier2Response,
)

router = APIRouter(prefix="/v1/student", tags=["Students"])


# ──────────────────────────────────────────────────────────────
#  Helper: build Tier 1 response for a single student
# ──────────────────────────────────────────────────────────────
def _build_tier1(student: Student, matched_subject: str) -> StudentTier1Response:
    return StudentTier1Response(
        student_id=student.student_id,
        name=student.name,
        matched_subject=matched_subject,
        result=student.result,
    )


# ──────────────────────────────────────────────────────────────
#  Helper: build Tier 2 response for a single student
# ──────────────────────────────────────────────────────────────
def _build_tier2(student: Student) -> StudentTier2Response:
    return StudentTier2Response(
        student_id=student.student_id,
        name=student.name,
        gender=student.gender,
        blood_group=student.blood_group,
        course=student.course,
        result=student.result,
        subjects=student.subjects,
        marks=f"{student.marks_obtained}/{student.marks_total}",
        fee=student.fee,
        discount_percent=student.discount_percent,
        year=student.year,
    )


# ──────────────────────────────────────────────────────────────
#  Helper: check access exception for Tier 1 users
# ──────────────────────────────────────────────────────────────
async def _has_exception(user: User, student: Student) -> bool:
    """Returns True if an AccessException record exists for (user, student)."""
    exception = await AccessException.find_one(
        AccessException.user.id == user.id,   # type: ignore[attr-defined]
        AccessException.student.id == student.id,  # type: ignore[attr-defined]
    )
    return exception is not None


# ══════════════════════════════════════════════════════════════
#  GET /v1/student  —  List all students (role-filtered)
# ══════════════════════════════════════════════════════════════
@router.get(
    "",
    summary="List all students (role-filtered)",
    description=(
        "Returns student list filtered by the caller's role:\n\n"
        "- **professor/assistant** → only students they teach (subject overlap) + exceptions. "
        "  Each record shows: id, name, matched_subject, result.\n"
        "- **principal/hod/chairman/dean** → all students with full profile (no bank details).\n\n"
        "Requires: `Authorization: Bearer <access_token>`"
    ),
)
async def list_students(
    current_user: User = Depends(get_current_user),
) -> Union[StudentTier1ListResponse, StudentTier2ListResponse]:

    all_students = await Student.find_all().to_list()

    # ── Tier 2: full access, no subject filtering ──────────────
    if current_user.role in TIER_2_ROLES:
        results = [_build_tier2(s) for s in all_students]
        return StudentTier2ListResponse(total=len(results), students=results)

    # ── Tier 1: filter by subjects + exceptions ────────────────
    professor_subjects = set(s.lower() for s in current_user.subjects)
    results: List[StudentTier1Response] = []

    for student in all_students:
        student_subjects = set(s.lower() for s in student.subjects)
        overlap = professor_subjects & student_subjects

        if overlap:
            # Show the first matching subject
            results.append(_build_tier1(student, next(iter(overlap))))
        else:
            # Check for an access exception
            if await _has_exception(current_user, student):
                # Exception grants Tier 1 view — show the first subject of the student
                results.append(
                    _build_tier1(student, student.subjects[0] if student.subjects else "N/A")
                )

    return StudentTier1ListResponse(total=len(results), students=results)


# ══════════════════════════════════════════════════════════════
#  GET /v1/student/{student_id}  —  Get specific student
# ══════════════════════════════════════════════════════════════
@router.get(
    "/{student_id}",
    summary="Get a specific student by ID (role-filtered)",
    description=(
        "Returns student data for the given numeric student ID, filtered by the caller's role:\n\n"
        "- **professor/assistant** → returns `id | name | subject | result` **only if** they "
        "  teach a subject this student is enrolled in, OR an access exception exists.\n"
        "  If not authorized → **403** with a clear message.\n"
        "- **principal/hod/chairman/dean** → full profile (no bank details).\n\n"
        "Requires: `Authorization: Bearer <access_token>`"
    ),
    responses={
        403: {
            "description": "Unauthorized — professor does not teach this student's subjects",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "You are not authorized to view student id 1. Contact admin to get the access."
                    }
                }
            },
        },
        404: {"description": "Student not found"},
    },
)
async def get_student(
    student_id: int,
    current_user: User = Depends(get_current_user),
) -> Union[StudentTier1Response, StudentTier2Response]:

    student = await Student.find_one(Student.student_id == student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {student_id} not found.",
        )

    # ── Tier 2: unrestricted access ────────────────────────────
    if current_user.role in TIER_2_ROLES:
        return _build_tier2(student)

    # ── Tier 1: subject check + exception check ────────────────
    professor_subjects = set(s.lower() for s in current_user.subjects)
    student_subjects = set(s.lower() for s in student.subjects)
    overlap = professor_subjects & student_subjects

    if overlap:
        return _build_tier1(student, next(iter(overlap)))

    # No subject overlap — check for an access exception
    if await _has_exception(current_user, student):
        matched = student.subjects[0] if student.subjects else "N/A"
        return _build_tier1(student, matched)

    # No access at all — 403 with your exact message format
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            f"You are not authorized to view student id {student_id}. "
            f"Contact admin to get the access."
        ),
    )
