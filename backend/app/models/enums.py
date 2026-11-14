"""
Enumeration types for Lost & Found Management System.
Matches PostgreSQL ENUM definitions in Supabase.
"""

from enum import Enum


class UserRole(str, Enum):
    MEMBER = "MEMBER"
    ADMINISTRATOR = "ADMINISTRATOR"
    SECURITY = "SECURITY"
    STORAGE_MEMBER = "STORAGE_MEMBER"
    INSTITUTION_ADMIN = "INSTITUTION_ADMIN"
    GLOBAL_ADMIN = "GLOBAL_ADMIN"


class StorageType(str, Enum):
    INDIVIDUAL = "INDIVIDUAL"
    ORGANIZATION = "ORGANIZATION"


class OrganizationType(str, Enum):
    COLLEGE = "COLLEGE"
    SCHOOL = "SCHOOL"
    UNIVERSITY = "UNIVERSITY"
    SHOP = "SHOP"
    OFFICE = "OFFICE"
    OTHER = "OTHER"


class ApplicationStatus(str, Enum):
    PENDING = "PENDING"
    MORE_INFO_REQUESTED = "MORE_INFO_REQUESTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUSPENDED = "SUSPENDED"


class DepositStatus(str, Enum):
    AWAITING_DEPOSIT = "AWAITING_DEPOSIT"
    REQUESTED = "REQUESTED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class CustodyStatus(str, Enum):
    NOT_IN_CUSTODY = "NOT_IN_CUSTODY"
    IN_CUSTODY = "IN_CUSTODY"
    TRANSFERRED = "TRANSFERRED"
    RELEASED = "RELEASED"
    DISPUTED = "DISPUTED"


class TicketPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class SupportTicketStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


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
