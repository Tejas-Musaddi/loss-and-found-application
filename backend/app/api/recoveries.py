"""
Recovery and physical item handover API routes.
"""

from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import require_admin_or_security
from app.models.tables import Profile
from app.schemas.claim import HandoverCreate, RecoveryResponse
from app.services.recovery_service import RecoveryService

router = APIRouter(tags=["Recoveries"])
_recovery_service = RecoveryService()


@router.post(
    "/claims/{id}/handover",
    response_model=RecoveryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record physical item handover",
    description="Logged by Campus Security or Administrators when an approved item is physically collected.",
)
async def record_handover(
    id: UUID,
    handover_in: HandoverCreate,
    officer: Annotated[Profile, Depends(require_admin_or_security)],
) -> RecoveryResponse:
    """Record physical custody handover."""
    return _recovery_service.record_handover(id, officer, handover_in)


@router.get(
    "/admin/recoveries",
    response_model=list[RecoveryResponse],
    status_code=status.HTTP_200_OK,
    summary="List recovery and handover audit records",
    description="Retrieve all physical handover logs. Requires Security Personnel or Administrator privileges.",
)
async def list_admin_recoveries(
    officer: Annotated[Profile, Depends(require_admin_or_security)],
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[RecoveryResponse]:
    """Audit list of item recoveries."""
    items, _ = _recovery_service.list_recoveries(officer, limit=limit, offset=offset)
    return items
