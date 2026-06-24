from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import close_mongo_connection, connect_to_mongo
from app.routers import auth, students, admin


# ──────────────────────────────────────────────────────────────
#  Lifespan — startup / shutdown
# ──────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manages the MongoDB connection lifecycle."""
    mongo_client = await connect_to_mongo()
    print("[OK] Connected to MongoDB")
    yield
    await close_mongo_connection(mongo_client)
    print("[CLOSED] MongoDB connection closed")


# ──────────────────────────────────────────────────────────────
#  FastAPI application
# ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="College Management API",
    description=(
        "## 🎓 College Management Backend API\n\n"
        "A secure, role-based REST API for managing student information in a college.\n\n"
        "### Authentication\n"
        "All protected endpoints require a JWT Bearer token in the `Authorization` header:\n"
        "```\nAuthorization: Bearer <access_token>\n```\n\n"
        "### Role Tiers\n"
        "| Role | Tier | Student Data Visible |\n"
        "|------|------|---------------------|\n"
        "| professor, assistant | Tier 1 | id, name, subject, result |\n"
        "| principal, hod, chairman, dean | Tier 2 | Full profile (no bank details) |\n\n"
        "### Token Expiry\n"
        "- **Access Token**: 5 minutes — used in API calls\n"
        "- **Refresh Token**: 60 minutes — used to get new access token\n\n"
        "### Base URL\n"
        "`https://api.syncrivo.ai` (local: `http://localhost:8000`)"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ──────────────────────────────────────────────────────────────
#  CORS
# ──────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────────────
#  Routers
# ──────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(admin.router)


# ──────────────────────────────────────────────────────────────
#  Root
# ──────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return JSONResponse(
        content={
            "service": "College Management API",
            "version": "1.0.0",
            "status": "running",
            "docs": "/docs",
            "redoc": "/redoc",
        }
    )


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}
