from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import require_roles
from app.models.exception import AccessException
from app.models.student import Student
from app.models.user import TIER_2_ROLES, User
from app.schemas.user import ExceptionGrantRequest, ExceptionResponse

router = APIRouter(prefix="/v1/admin", tags=["Admin — Exception Management"])

# Only Tier 2 roles + admin can manage exceptions
_ADMIN_ROLES = list(TIER_2_ROLES) + ["admin"]


# ══════════════════════════════════════════════════════════════
#  POST /v1/admin/exceptions  —  Grant exception access
# ══════════════════════════════════════════════════════════════
@router.post(
    "/exceptions",
    response_model=ExceptionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Grant a professor exception access to a student",
    description=(
        "Allows a **principal/hod/chairman/dean/admin** to grant a professor or assistant "
        "access to a specific student whose subjects don't match the professor's subjects.\n\n"
        "Once granted, the professor will receive the Tier 1 response (id, name, subject, result) "
        "when querying that student.\n\n"
        "Requires: `Authorization: Bearer <access_token>` (Tier 2 role)"
    ),
)
async def grant_exception(
    payload: ExceptionGrantRequest,
    granter: User = Depends(require_roles(_ADMIN_ROLES)),
) -> ExceptionResponse:
    # Validate target user (the professor)
    target_user = await User.get(payload.user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id '{payload.user_id}' not found.",
        )

    # Validate student
    student = await Student.find_one(Student.student_id == payload.student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {payload.student_id} not found.",
        )

    # Check if exception already exists
    existing = await AccessException.find_one(
        AccessException.user.id == target_user.id,   # type: ignore[attr-defined]
        AccessException.student.id == student.id,    # type: ignore[attr-defined]
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An exception for user '{target_user.name}' → student '{student.name}' already exists.",
        )

    exc = AccessException(
        user=target_user,
        student=student,
        granted_by=granter,
        note=payload.note or "",
    )
    await exc.insert()

    return ExceptionResponse(
        id=str(exc.id),
        user_id=str(target_user.id),
        user_name=target_user.name,
        student_id=student.student_id,
        student_name=student.name,
        granted_by_name=granter.name,
        note=exc.note,
        created_at=exc.created_at.isoformat(),
    )


# ══════════════════════════════════════════════════════════════
#  GET /v1/admin/exceptions  —  List all exceptions
# ══════════════════════════════════════════════════════════════
@router.get(
    "/exceptions",
    response_model=List[ExceptionResponse],
    summary="List all access exceptions",
    description=(
        "Returns all currently active access exceptions. "
        "Only accessible to Tier 2 roles and admins."
    ),
)
async def list_exceptions(
    _: User = Depends(require_roles(_ADMIN_ROLES)),
) -> List[ExceptionResponse]:
    exceptions = await AccessException.find_all().to_list()
    results = []
    for exc in exceptions:
        await exc.fetch_all_links()
        results.append(
            ExceptionResponse(
                id=str(exc.id),
                user_id=str(exc.user.id),        # type: ignore[union-attr]
                user_name=exc.user.name,         # type: ignore[union-attr]
                student_id=exc.student.student_id,   # type: ignore[union-attr]
                student_name=exc.student.name,       # type: ignore[union-attr]
                granted_by_name=exc.granted_by.name, # type: ignore[union-attr]
                note=exc.note,
                created_at=exc.created_at.isoformat(),
            )
        )
    return results


# ══════════════════════════════════════════════════════════════
#  DELETE /v1/admin/exceptions/{exception_id}  —  Revoke
# ══════════════════════════════════════════════════════════════
@router.delete(
    "/exceptions/{exception_id}",
    status_code=status.HTTP_200_OK,
    summary="Revoke an access exception",
    description="Deletes an access exception, removing the professor's special access to that student.",
)
async def revoke_exception(
    exception_id: str,
    _: User = Depends(require_roles(_ADMIN_ROLES)),
) -> dict:
    exc = await AccessException.get(exception_id)
    if not exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exception with id '{exception_id}' not found.",
        )

    await exc.delete()
    return {"message": f"Access exception '{exception_id}' has been revoked successfully."}
