from datetime import datetime, timezone

from beanie import Document, Link

from app.models.student import Student
from app.models.user import User


class AccessException(Document):
    """
    Grants a specific professor/assistant access to a student
    outside their assigned subjects.

    When this record exists for (user, student), the API returns
    the Tier 1 response even if the user doesn't teach that student's subjects.
    """

    user: Link[User]        # the professor/assistant getting the exception
    student: Link[Student]  # the student they are allowed to view
    granted_by: Link[User]  # the principal/HOD/admin who approved
    note: str = ""          # optional reason / note
    created_at: datetime = datetime.now(timezone.utc)

    class Settings:
        name = "access_exceptions"
