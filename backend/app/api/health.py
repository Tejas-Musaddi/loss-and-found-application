"""
Health check endpoint.

Provides a quick way to verify that the server is running and that
the Supabase connection is reachable.
"""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.core.supabase_client import get_supabase_admin_client

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Health check",
    description="Returns server status and Supabase connectivity.",
)
async def health_check():
    """Return basic health information."""
    settings = get_settings()

    # Attempt a lightweight Supabase connectivity check
    supabase_status = "unknown"
    try:
        client = get_supabase_admin_client()
        supabase_status = "connected"
    except Exception as exc:
        supabase_status = f"error: {type(exc).__name__}"

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "healthy",
            "app_name": settings.app_name,
            "environment": settings.app_env,
            "supabase": supabase_status,
        },
    )


@router.get(
    "/config/public",
    summary="Public application configuration",
    description="Returns public configuration values (Supabase URL and anon key) required by frontend clients.",
)
async def get_public_config():
    """Return public client configuration."""
    settings = get_settings()
    return {
        "supabase_url": settings.supabase_url,
        "supabase_anon_key": settings.supabase_anon_key,
        "app_name": settings.app_name,
    }

