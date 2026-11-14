"""
Public & Student API routes for educational institutions and campus deposit locations.
"""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException, status

from app.models.tables import Institution, StorageLocation
from app.repositories.institution_repository import InstitutionRepository
from app.repositories.storage_repository import StorageRepository

router = APIRouter(prefix="/institutions", tags=["Institutions & Campus Hubs"])
_inst_repo = InstitutionRepository()
_storage_repo = StorageRepository()


@router.get(
    "",
    response_model=list[Institution],
    status_code=status.HTTP_200_OK,
    summary="List active colleges and schools",
)
async def list_institutions() -> list[Institution]:
    """Get active educational institutions for campus report filing."""
    return _inst_repo.list_all(active_only=True)


@router.get(
    "/{id}",
    response_model=Institution,
    status_code=status.HTTP_200_OK,
    summary="Get campus institution details",
)
async def get_institution_detail(id: UUID) -> Institution:
    """Get institution details including designated department, contact officer, and room."""
    inst = _inst_repo.get_by_id(id)
    if not inst or not inst.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Institution '{id}' not found.",
        )
    return inst


@router.get(
    "/{id}/locations",
    response_model=list[StorageLocation],
    status_code=status.HTTP_200_OK,
    summary="List campus drop points for an institution",
)
async def list_institution_locations(id: UUID) -> list[StorageLocation]:
    """List approved physical deposit points within this institution's campus."""
    res = (
        _storage_repo.client.table("storage_locations")
        .select("*")
        .eq("institution_id", str(id))
        .eq("is_active", True)
        .execute()
    )
    return [StorageLocation.model_validate(r) for r in (res.data or [])]
