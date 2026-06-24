from datetime import datetime, timezone

from beanie import Document, Link

from app.models.user import User


class RefreshToken(Document):
    """
    Stored refresh tokens — allows server-side revocation on logout.
    Only the hashed token is stored (never the raw JWT string).
    """

    user: Link[User]
    token_hash: str      # sha256 hash of the raw refresh JWT string
    expires_at: datetime
    revoked: bool = False
    created_at: datetime = datetime.now(timezone.utc)

    class Settings:
        name = "refresh_tokens"
