"""
Custody repository for physical items, deposit requests, and handover confirmations.
"""

from typing import Any, Optional
from uuid import UUID

from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import DepositRequest, HandoverRecord, ItemCustody


class CustodyRepository:
    """Data access for physical custody logs and deposit requests."""

    def __init__(self):
        self._deposit_requests_table = "deposit_requests"
        self._custody_table = "item_custody"
        self._handover_table = "handover_records"

    @property
    def client(self):
        return get_supabase_admin_client()

    # ── Deposit Requests ──────────────────────────────────────────────────
    def create_deposit_request(self, data: dict[str, Any]) -> DepositRequest:
        clean_data = {k: v for k, v in data.items() if v is not None}
        res = self.client.table(self._deposit_requests_table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return DepositRequest.model_validate(res.data[0])
        raise RuntimeError("Failed to create deposit request.")

    def get_deposit_request(self, request_id: UUID | str) -> Optional[DepositRequest]:
        res = (
            self.client.table(self._deposit_requests_table)
            .select("*")
            .eq("id", str(request_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return DepositRequest.model_validate(res.data[0])
        return None

    def update_deposit_request(self, request_id: UUID | str, update_data: dict[str, Any]) -> Optional[DepositRequest]:
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        res = (
            self.client.table(self._deposit_requests_table)
            .update(clean_data)
            .eq("id", str(request_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return DepositRequest.model_validate(res.data[0])
        return None

    def list_deposit_requests_by_location(
        self, location_id: UUID | str, status: Optional[str] = None
    ) -> list[DepositRequest]:
        query = (
            self.client.table(self._deposit_requests_table)
            .select("*")
            .eq("storage_location_id", str(location_id))
        )
        if status:
            query = query.eq("status", status)
        res = query.order("created_at", desc=True).execute()
        return [DepositRequest.model_validate(r) for r in (res.data or [])]

    # ── Item Custody ──────────────────────────────────────────────────────
    def create_custody(self, data: dict[str, Any]) -> ItemCustody:
        clean_data = {k: v for k, v in data.items() if v is not None}
        res = self.client.table(self._custody_table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return ItemCustody.model_validate(res.data[0])
        raise RuntimeError("Failed to create item custody record.")

    def get_custody_by_id(self, custody_id: UUID | str) -> Optional[ItemCustody]:
        res = (
            self.client.table(self._custody_table)
            .select("*")
            .eq("id", str(custody_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ItemCustody.model_validate(res.data[0])
        return None

    def get_custody_by_report_id(self, report_id: UUID | str) -> Optional[ItemCustody]:
        res = (
            self.client.table(self._custody_table)
            .select("*")
            .eq("report_id", str(report_id))
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ItemCustody.model_validate(res.data[0])
        return None

    def update_custody(self, custody_id: UUID | str, update_data: dict[str, Any]) -> Optional[ItemCustody]:
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        res = (
            self.client.table(self._custody_table)
            .update(clean_data)
            .eq("id", str(custody_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ItemCustody.model_validate(res.data[0])
        return None

    def list_custody_by_custodian(
        self, custodian_id: UUID | str, status: Optional[str] = None
    ) -> list[ItemCustody]:
        query = (
            self.client.table(self._custody_table)
            .select("*")
            .eq("custodian_id", str(custodian_id))
        )
        if status:
            query = query.eq("custody_status", status)
        res = query.order("received_at", desc=True).execute()
        return [ItemCustody.model_validate(r) for r in (res.data or [])]

    # ── Handover Records ──────────────────────────────────────────────────
    def create_handover(self, data: dict[str, Any]) -> HandoverRecord:
        clean_data = {k: v for k, v in data.items() if v is not None}
        res = self.client.table(self._handover_table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return HandoverRecord.model_validate(res.data[0])
        raise RuntimeError("Failed to create handover record.")
