"""
Security Personnel API routes for custody and verification queue.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, status

from app.core.security import require_admin_or_security
from app.models.tables import Profile
from app.schemas.admin import SecurityCustodyItem
from app.services.security_service import SecurityService

router = APIRouter(prefix="/security", tags=["Security Operations"])
_security_service = SecurityService()


@router.get(
    "/custody",
    response_model=list[SecurityCustodyItem],
    status_code=status.HTTP_200_OK,
    summary="Get approved items awaiting physical handover",
    description="List of verified, approved claims ready for campus security identity check and item handover.",
)
async def get_custody_queue(
    officer: Annotated[Profile, Depends(require_admin_or_security)],
) -> list[SecurityCustodyItem]:
    """Retrieve custody handover queue."""
    return _security_service.list_approved_custody_queue(officer)
