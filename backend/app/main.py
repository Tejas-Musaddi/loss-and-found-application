"""
Lost & Found Management System — FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.reports import router as reports_router
from app.api.matches import router as matches_router
from app.api.claims import router as claims_router
from app.api.recoveries import router as recoveries_router
from app.api.chat import router as chat_router
from app.api.admin import router as admin_router
from app.api.security import router as security_router
from app.api.storage import router as storage_router
from app.api.institutions import router as institutions_router
from app.api.support import router as support_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "A community-based Lost & Found platform connecting people who lose "
        "items with people who find them. Designed for college communities."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    root_path="",
)

# CORS — allow the configured frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(matches_router, prefix="/api")
app.include_router(claims_router, prefix="/api")
app.include_router(recoveries_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(security_router, prefix="/api")
app.include_router(storage_router, prefix="/api")
app.include_router(institutions_router, prefix="/api")
app.include_router(support_router, prefix="/api")


# ── Root redirect ────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to API docs during development."""
    from fastapi.responses import RedirectResponse

    return RedirectResponse(url="/docs")
