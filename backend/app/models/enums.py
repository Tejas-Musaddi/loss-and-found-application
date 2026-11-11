"""
Enumeration types for Lost & Found Management System.
Matches PostgreSQL ENUM definitions in Supabase.
"""

from enum import Enum


class UserRole(str, Enum):
    MEMBER = "MEMBER"
    ADMINISTRATOR = "ADMINISTRATOR"
    SECURITY = "SECURITY"


class ReportType(str, Enum):
    LOST = "LOST"
    FOUND = "FOUND"


class ItemStatus(str, Enum):
    OPEN = "OPEN"
    CLAIMED = "CLAIMED"
    RECOVERED = "RECOVERED"
    CLOSED = "CLOSED"


class ClaimStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class FeedbackRating(str, Enum):
    RELEVANT = "RELEVANT"
    IRRELEVANT = "IRRELEVANT"


class NotificationType(str, Enum):
    MATCH_FOUND = "MATCH_FOUND"
    CLAIM_SUBMITTED = "CLAIM_SUBMITTED"
    CLAIM_UPDATED = "CLAIM_UPDATED"
    HANDOVER_SCHEDULED = "HANDOVER_SCHEDULED"
    SYSTEM_ALERT = "SYSTEM_ALERT"
