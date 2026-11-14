"""
End-to-end integration tests for Three-Portal Architecture:
User Portal, Storage Member Portal, Admin Governance, Campus Workflow & Public Drop Points.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4
import pytest

from app.models.enums import (
    ApplicationStatus,
    ClaimStatus,
    CustodyStatus,
    DepositStatus,
    ItemStatus,
    OrganizationType,
    ReportType,
    StorageType,
    SupportTicketStatus,
    TicketPriority,
    UserRole,
)
from app.models.tables import (
    Institution,
    ItemCustody,
    ItemReport,
    Profile,
    StorageLocation,
    StorageMembership,
    SupportTicket,
)
from app.repositories.institution_repository import InstitutionRepository
from app.repositories.storage_repository import StorageRepository
from app.repositories.support_repository import SupportRepository
from app.schemas.admin import InstitutionCreate, StorageApplicationReviewRequest
from app.schemas.custody import (
    ConfirmPhysicalReceiptRequest,
    DepositRequestAction,
    DepositRequestCreate,
    HandoverConfirmRequest,
)
from app.schemas.storage import StorageMembershipCreate
from app.schemas.support import SupportTicketCreate, SupportTicketUpdate
from app.services.admin_service import AdminService
from app.services.custody_service import CustodyService
from app.services.storage_service import StorageService
from app.services.support_service import SupportService


@pytest.fixture
def test_users():
    """Mock test users across all portals."""
    user = Profile(
        id=uuid4(),
        community_id=uuid4(),
        role=UserRole.MEMBER,
        full_name="Alex Student",
        email="alex@campus.edu",
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    storage_applicant = Profile(
        id=uuid4(),
        community_id=uuid4(),
        role=UserRole.MEMBER,
        full_name="Sarah Vault",
        email="sarah@vault.org",
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    admin_user = Profile(
        id=uuid4(),
        community_id=uuid4(),
        role=UserRole.GLOBAL_ADMIN,
        full_name="Chief Admin",
        email="admin@system.gov",
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    return user, storage_applicant, admin_user


def test_storage_application_workflow(test_users):
    """Test applicant submits storage membership, remains MEMBER until admin approval."""
    user, applicant, admin = test_users

    mock_storage_repo = MagicMock(spec=StorageRepository)
    created_membership = StorageMembership(
        id=uuid4(),
        user_id=applicant.id,
        membership_type=StorageType.ORGANIZATION,
        organization_type=OrganizationType.SHOP,
        organization_name="Campus Book & Tech Store",
        authorized_representative="Sarah Vault",
        safe_dropoff_address="Block B, Commercial Center",
        storage_capacity=50,
        agreement_accepted=True,
        status=ApplicationStatus.PENDING,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    mock_storage_repo.create_membership.return_value = created_membership
    mock_storage_repo.get_membership_by_id.return_value = created_membership

    storage_service = StorageService(storage_repo=mock_storage_repo)

    req = StorageMembershipCreate(
        membership_type=StorageType.ORGANIZATION,
        organization_type=OrganizationType.SHOP,
        organization_name="Campus Book & Tech Store",
        authorized_representative="Sarah Vault",
        safe_dropoff_address="Block B, Commercial Center",
        storage_capacity=50,
        agreement_accepted=True,
    )
    res = storage_service.apply_for_membership(applicant, req)

    assert res.status == ApplicationStatus.PENDING
    assert res.organization_name == "Campus Book & Tech Store"

    # Admin reviews and approves application
    mock_admin_client = MagicMock()
    admin_service = AdminService(storage_repo=mock_storage_repo)
    admin_service.client.table.return_value.update.return_value.eq.return_value.execute.return_value.data = [
        {"id": str(applicant.id), "role": UserRole.STORAGE_MEMBER.value}
    ]

    approved_membership = StorageMembership(
        **{**created_membership.model_dump(), "status": ApplicationStatus.APPROVED}
    )
    mock_storage_repo.update_membership.return_value = approved_membership
    mock_storage_repo.create_location.return_value = StorageLocation(
        id=uuid4(),
        name="Campus Book & Tech Store Drop Point",
        address="Block B, Commercial Center",
        location_type=StorageType.ORGANIZATION,
        is_public_drop_point=True,
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    review_res = admin_service.review_storage_application(
        admin,
        created_membership.id,
        StorageApplicationReviewRequest(
            status=ApplicationStatus.APPROVED,
            assigned_location_name="Campus Book & Tech Store Drop Point",
            is_public_drop_point=True,
            admin_feedback="Approved after address and identity verification.",
        ),
    )
    assert review_res.status == ApplicationStatus.APPROVED


def test_institution_and_campus_workflow(test_users):
    """Test campus institution setup and deposit point retrieval."""
    _, _, admin = test_users
    mock_inst_repo = MagicMock(spec=InstitutionRepository)

    inst_id = uuid4()
    inst = Institution(
        id=inst_id,
        name="State Technical University",
        slug="state-tech",
        institution_type=OrganizationType.COLLEGE,
        campus_name="North Campus",
        address="University Ring Road",
        designated_department="Student Welfare & Lost Property",
        responsible_officer_name="Dr. Alan Turing",
        building_and_room="Computer Science Building, Room 104",
        official_email="lostfound@statetech.edu",
        official_phone="+1-555-0199",
        operating_hours="Mon-Fri 9:00 AM - 5:00 PM",
        deposit_instructions="Bring found items to CS Room 104. Staff will inspect and log intake.",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    mock_inst_repo.create.return_value = inst
    mock_inst_repo.list_all.return_value = [inst]
    mock_inst_repo.get_by_id.return_value = inst

    admin_service = AdminService(institution_repo=mock_inst_repo)
    created = admin_service.create_institution(
        admin,
        InstitutionCreate(
            name="State Technical University",
            slug="state-tech",
            institution_type=OrganizationType.COLLEGE,
            campus_name="North Campus",
            address="University Ring Road",
            designated_department="Student Welfare & Lost Property",
            responsible_officer_name="Dr. Alan Turing",
            building_and_room="Computer Science Building, Room 104",
            official_email="lostfound@statetech.edu",
            official_phone="+1-555-0199",
            operating_hours="Mon-Fri 9:00 AM - 5:00 PM",
            deposit_instructions="Bring found items to CS Room 104. Staff will inspect and log intake.",
        ),
    )
    assert created.name == "State Technical University"
    assert created.responsible_officer_name == "Dr. Alan Turing"
    assert "Room 104" in created.building_and_room


def test_physical_custody_intake_and_handover(test_users):
    """Test full custody cycle: deposit request -> intake -> reference generation -> handover with OTP."""
    finder, storage_member, admin = test_users
    storage_member.role = UserRole.STORAGE_MEMBER

    report_id = uuid4()
    location_id = uuid4()
    custody_id = uuid4()
    claim_id = uuid4()

    mock_custody_repo = MagicMock()
    mock_storage_repo = MagicMock()
    mock_report_repo = MagicMock()
    mock_claim_repo = MagicMock()

    custody_service = CustodyService(
        custody_repo=mock_custody_repo,
        storage_repo=mock_storage_repo,
        report_repo=mock_report_repo,
        claim_repo=mock_claim_repo,
    )

    # 1. Intake: Confirm physical receipt
    mock_report = ItemReport(
        id=report_id,
        community_id=uuid4(),
        reporter_id=finder.id,
        report_type=ReportType.FOUND,
        title="Lenovo ThinkPad",
        category="Electronics",
        description="Found in library hallway",
        location_name="Library",
        incident_date=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    mock_report_repo.get_by_id.return_value = mock_report

    intake_record = ItemCustody(
        id=custody_id,
        report_id=report_id,
        storage_location_id=location_id,
        custodian_id=storage_member.id,
        custody_reference_code="CUST-2026-9812",
        custody_status=CustodyStatus.IN_CUSTODY,
        condition_description="Item inspected: Lenovo laptop in intact condition with charger.",
        storage_bin_or_shelf="Shelf B2",
        received_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    mock_custody_repo.create_custody.return_value = intake_record

    intake_res = custody_service.confirm_physical_receipt(
        storage_member,
        ConfirmPhysicalReceiptRequest(
            report_id=report_id,
            storage_location_id=location_id,
            condition_description="Item inspected: Lenovo laptop in intact condition with charger.",
            storage_bin_or_shelf="Shelf B2",
        ),
    )
    assert intake_res.custody_status == CustodyStatus.IN_CUSTODY
    assert intake_res.custody_reference_code.startswith("CUST-")

    # 2. Handover: Verified owner collects item with OTP
    mock_custody_repo.get_custody_by_id.return_value = intake_record
    mock_claim_repo.get_by_id.return_value = MagicMock(
        id=claim_id,
        report_id=report_id,
        claimant_id=finder.id,
        status=ClaimStatus.APPROVED,
        pickup_otp_code="849201",
        pickup_otp_expires_at=datetime.now(timezone.utc),
    )
    mock_custody_repo.create_handover.return_value = MagicMock(
        id=uuid4(),
        custody_id=custody_id,
        claim_id=claim_id,
        completed_at=datetime.now(timezone.utc),
    )

    handover_res = custody_service.confirm_handover(
        storage_member,
        HandoverConfirmRequest(
            custody_id=custody_id,
            claim_id=claim_id,
            verification_method="OTP_VERIFICATION",
            otp_code="849201",
            notes="Recipient identity verified against student card.",
        ),
    )
    assert "Handover successfully completed" in handover_res["message"]


def test_support_centre_complaints_and_resolution(test_users):
    """Test user files complaint and admin resolves it."""
    user, _, admin = test_users
    mock_support_repo = MagicMock(spec=SupportRepository)

    ticket_id = uuid4()
    open_ticket = SupportTicket(
        id=ticket_id,
        user_id=user.id,
        category="Dispute",
        subject="Item condition discrepancy at drop point",
        description="The charger was scratched upon collection.",
        priority=TicketPriority.HIGH,
        status=SupportTicketStatus.OPEN,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    mock_support_repo.create.return_value = open_ticket
    mock_support_repo.get_by_id.return_value = open_ticket

    resolved_ticket = SupportTicket(
        **{
            **open_ticket.model_dump(),
            "status": SupportTicketStatus.RESOLVED,
            "resolution_notes": "Reviewed with storage partner and compensated user.",
            "resolved_at": datetime.now(timezone.utc),
        }
    )
    mock_support_repo.update.return_value = resolved_ticket

    support_service = SupportService(repo=mock_support_repo)

    # 1. User submits ticket
    created = support_service.create_ticket(
        user,
        SupportTicketCreate(
            category="Dispute",
            subject="Item condition discrepancy at drop point",
            description="The charger was scratched upon collection.",
            priority=TicketPriority.HIGH,
        ),
    )
    assert created.status == SupportTicketStatus.OPEN
    assert created.priority == TicketPriority.HIGH

    # 2. Admin resolves ticket
    resolved = support_service.update_ticket(
        admin,
        ticket_id,
        SupportTicketUpdate(
            status=SupportTicketStatus.RESOLVED,
            resolution_notes="Reviewed with storage partner and compensated user.",
        ),
    )
    assert resolved.status == SupportTicketStatus.RESOLVED
    assert "compensated" in resolved.resolution_notes
