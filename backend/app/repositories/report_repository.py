"""
Report repository for database operations on public.item_reports.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import ItemStatus, ReportType
from app.models.tables import ItemReport


class ReportRepository:
    """Data access layer for item reports."""

    def __init__(self):
        self._table = "item_reports"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create(self, report_data: dict[str, Any]) -> ItemReport:
        """Insert a new item report."""
        clean_data = {}
        for k, v in report_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            else:
                clean_data[k] = v

        res = self.client.table(self._table).insert(clean_data).execute()
        return ItemReport.model_validate(res.data[0])

    def get_by_id(self, report_id: UUID | str) -> Optional[ItemReport]:
        """Fetch a single report by ID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(report_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ItemReport.model_validate(res.data[0])
        return None

    def list_reports(
        self,
        community_id: Optional[UUID | str] = None,
        report_type: Optional[ReportType] = None,
        category: Optional[str] = None,
        status: Optional[ItemStatus] = None,
        query: Optional[str] = None,
        location: Optional[str] = None,
        color: Optional[str] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ItemReport], int]:
        """Query reports with multi-attribute filtering and pagination."""
        builder = self.client.table(self._table).select("*", count="exact")

        if community_id:
            builder = builder.eq("community_id", str(community_id))
        if report_type:
            builder = builder.eq("report_type", report_type.value)
        if category:
            builder = builder.eq("category", category)
        if status:
            builder = builder.eq("status", status.value)
        if location:
            builder = builder.ilike("location_name", f"%{location}%")
        if color:
            builder = builder.ilike("color", f"%{color}%")
        if start_date:
            iso_start = start_date.isoformat() if hasattr(start_date, "isoformat") else str(start_date)
            builder = builder.gte("incident_date", iso_start)
        if end_date:
            iso_end = end_date.isoformat() if hasattr(end_date, "isoformat") else str(end_date)
            builder = builder.lte("incident_date", iso_end)
        if query:
            # Multi-attribute search across title, description, brand, location
            q = query.strip()
            builder = builder.or_(
                f"title.ilike.%{q}%,description.ilike.%{q}%,brand.ilike.%{q}%,location_name.ilike.%{q}%"
            )

        offset = (page - 1) * page_size
        builder = (
            builder.order("incident_date", desc=True)
            .range(offset, offset + page_size - 1)
        )

        res = builder.execute()
        items = [ItemReport.model_validate(row) for row in (res.data or [])]
        total = res.count if res.count is not None else len(items)
        return items, total

    def list_by_reporter(
        self,
        reporter_id: UUID | str,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ItemReport], int]:
        """Fetch all reports created by a specific user."""
        offset = (page - 1) * page_size
        builder = (
            self.client.table(self._table)
            .select("*", count="exact")
            .eq("reporter_id", str(reporter_id))
            .order("created_at", desc=True)
            .range(offset, offset + page_size - 1)
        )
        res = builder.execute()
        items = [ItemReport.model_validate(row) for row in (res.data or [])]
        total = res.count if res.count is not None else len(items)
        return items, total

    def update(
        self, report_id: UUID | str, update_data: dict[str, Any]
    ) -> Optional[ItemReport]:
        """Update an existing report."""
        clean_data = {}
        for k, v in update_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            else:
                clean_data[k] = v

        res = (
            self.client.table(self._table)
            .update(clean_data)
            .eq("id", str(report_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ItemReport.model_validate(res.data[0])
        return None

    def delete(self, report_id: UUID | str) -> bool:
        """Delete a report by ID."""
        res = (
            self.client.table(self._table)
            .delete()
            .eq("id", str(report_id))
            .execute()
        )
        return bool(res.data)

    def has_active_claims(self, report_id: UUID | str) -> bool:
        """Check if any claims exist against this report."""
        res = (
            self.client.table("claims")
            .select("id", count="exact")
            .eq("report_id", str(report_id))
            .limit(1)
            .execute()
        )
        count = res.count if res.count is not None else len(res.data or [])
        return count > 0
