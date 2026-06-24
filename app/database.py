from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.core.config import settings
from app.models.user import User
from app.models.student import Student
from app.models.token import RefreshToken
from app.models.exception import AccessException


async def connect_to_mongo() -> AsyncIOMotorClient:
    """
    Initialize Motor async client and Beanie ODM.
    Called once at application startup via lifespan.
    """
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=client[settings.DATABASE_NAME],
        document_models=[User, Student, RefreshToken, AccessException],
    )
    return client


async def close_mongo_connection(client: AsyncIOMotorClient) -> None:
    """Cleanly close the MongoDB connection on shutdown."""
    client.close()
