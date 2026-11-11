"""
Repository for match feedback operations on public.match_feedback.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import MatchFeedback


class FeedbackRepository:
    """Handles match feedback database operations."""

    def __init__(self):
        self._table = "match_feedback"

    @property
    def client(self):
        return get_supabase_admin_client()

    def upsert_feedback(self, feedback_data: dict[str, Any]) -> MatchFeedback:
        """Insert or update user feedback on match relevance."""
        clean_data = {}
        for k, v in feedback_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            else:
                clean_data[k] = v

        res = (
            self.client.table(self._table)
            .upsert(clean_data, on_conflict="lost_report_id,found_report_id,user_id")
            .execute()
        )
        return MatchFeedback.model_validate(res.data[0])

    def get_by_pair(
        self, lost_report_id: UUID | str, found_report_id: UUID | str, user_id: UUID | str
    ) -> Optional[MatchFeedback]:
        """Check if user has already rated this pair."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("lost_report_id", str(lost_report_id))
            .eq("found_report_id", str(found_report_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return MatchFeedback.model_validate(res.data[0])
        return None
