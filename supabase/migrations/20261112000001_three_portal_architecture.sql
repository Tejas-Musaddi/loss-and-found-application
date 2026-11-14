-- ============================================================================
-- 20261112000001_three_portal_architecture.sql
-- Community-Based Lost & Found Management System
-- Phase 1 Upgrade: Three-Portal Architecture, Storage Memberships,
-- Custody Management, Institutional Campus Workflows & Public Drop Points
-- ============================================================================

-- ============================================================================
-- 1. EXTEND EXISTING ENUMS & CREATE NEW ENUM TYPES
-- ============================================================================

-- Extend user_role with Three-Portal architectural roles
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'STORAGE_MEMBER';
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'INSTITUTION_ADMIN';
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'GLOBAL_ADMIN';

-- Storage member classification: Individual citizen vs. Organization establishment
DO $$ BEGIN
    CREATE TYPE storage_type AS ENUM ('INDIVIDUAL', 'ORGANIZATION');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Organization category classification
DO $$ BEGIN
    CREATE TYPE organization_type AS ENUM (
        'COLLEGE',
        'SCHOOL',
        'UNIVERSITY',
        'SHOP',
        'OFFICE',
        'OTHER'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Storage membership application lifecycle status
DO $$ BEGIN
    CREATE TYPE application_status AS ENUM (
        'PENDING',
        'MORE_INFO_REQUESTED',
        'APPROVED',
        'REJECTED',
        'SUSPENDED'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Deposit request status for item drop-offs
DO $$ BEGIN
    CREATE TYPE deposit_status AS ENUM (
        'AWAITING_DEPOSIT',
        'REQUESTED',
        'ACCEPTED',
        'REJECTED',
        'EXPIRED'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Physical custody status independent of report operational status
DO $$ BEGIN
    CREATE TYPE custody_status AS ENUM (
        'NOT_IN_CUSTODY',
        'IN_CUSTODY',
        'TRANSFERRED',
        'RELEASED',
        'DISPUTED'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Support ticket priority
DO $$ BEGIN
    CREATE TYPE ticket_priority AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'URGENT');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Support ticket status
DO $$ BEGIN
    CREATE TYPE support_ticket_status AS ENUM ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- ============================================================================
-- 2. TABLE: institutions (Schools, Colleges, Universities)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_id UUID REFERENCES public.communities(id) ON DELETE RESTRICT,
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE,
    institution_type organization_type NOT NULL DEFAULT 'COLLEGE',
    campus_name VARCHAR(150),
    address TEXT,
    latitude NUMERIC(10, 7),
    longitude NUMERIC(10, 7),
    designated_department VARCHAR(150),
    responsible_officer_name VARCHAR(120),
    building_and_room VARCHAR(100),
    official_email VARCHAR(255),
    official_phone VARCHAR(30),
    backup_contact VARCHAR(150),
    operating_hours VARCHAR(150),
    deposit_instructions TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_institutions_modtime
    BEFORE UPDATE ON public.institutions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 3. TABLE: partner_agreements (Versioned legal & operational agreements)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.partner_agreements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(150) NOT NULL,
    version VARCHAR(20) NOT NULL UNIQUE,
    agreement_text TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

-- ============================================================================
-- 4. TABLE: storage_memberships (Applications & Verified Storage Members)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.storage_memberships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    membership_type storage_type NOT NULL,
    organization_type organization_type,
    organization_name VARCHAR(150),
    authorized_representative VARCHAR(120),
    institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
    official_email VARCHAR(255),
    official_phone VARCHAR(30),
    id_verification_url TEXT,
    proof_of_authorization_url TEXT,
    safe_dropoff_address TEXT NOT NULL,
    latitude NUMERIC(10, 7),
    longitude NUMERIC(10, 7),
    operating_hours VARCHAR(150),
    storage_capacity INTEGER NOT NULL DEFAULT 20,
    emergency_contact VARCHAR(150),
    agreement_accepted BOOLEAN NOT NULL DEFAULT false,
    agreement_version VARCHAR(20) DEFAULT 'v1.0',
    status application_status NOT NULL DEFAULT 'PENDING',
    admin_feedback TEXT,
    reviewed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_storage_memberships_modtime
    BEFORE UPDATE ON public.storage_memberships
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 5. TABLE: storage_locations (Campus Desks & Public Partner Drop Points)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.storage_locations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
    primary_member_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    location_type storage_type NOT NULL DEFAULT 'INDIVIDUAL',
    address TEXT NOT NULL,
    latitude NUMERIC(10, 7),
    longitude NUMERIC(10, 7),
    operating_hours VARCHAR(150),
    max_capacity INTEGER NOT NULL DEFAULT 50,
    current_inventory_count INTEGER NOT NULL DEFAULT 0,
    is_public_drop_point BOOLEAN NOT NULL DEFAULT false,
    is_active BOOLEAN NOT NULL DEFAULT true,
    contact_phone VARCHAR(30),
    instructions TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_storage_locations_modtime
    BEFORE UPDATE ON public.storage_locations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 6. ALTER EXISTING TABLES: profiles, item_reports, claims
-- ============================================================================

-- Profiles: add institutional link and membership pointers
ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS storage_membership_id UUID REFERENCES public.storage_memberships(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true;

-- Item Reports: decouple custody & deposit states, attach location & institution
ALTER TABLE public.item_reports
    ADD COLUMN IF NOT EXISTS institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS storage_location_id UUID REFERENCES public.storage_locations(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS deposit_status deposit_status NOT NULL DEFAULT 'AWAITING_DEPOSIT',
    ADD COLUMN IF NOT EXISTS custody_status custody_status NOT NULL DEFAULT 'NOT_IN_CUSTODY';

-- Claims: add secure collection OTP verification fields
ALTER TABLE public.claims
    ADD COLUMN IF NOT EXISTS pickup_otp_code VARCHAR(10),
    ADD COLUMN IF NOT EXISTS pickup_otp_expires_at TIMESTAMPTZ;

-- ============================================================================
-- 7. TABLE: deposit_requests (Finder -> Storage Location drop-off tracking)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.deposit_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE CASCADE,
    depositor_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    storage_location_id UUID NOT NULL REFERENCES public.storage_locations(id) ON DELETE RESTRICT,
    assigned_member_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    status deposit_status NOT NULL DEFAULT 'REQUESTED',
    rejection_reason TEXT,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_deposit_requests_modtime
    BEFORE UPDATE ON public.deposit_requests
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 8. TABLE: item_custody (Confirmed Physical Custody Records)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.item_custody (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE CASCADE,
    storage_location_id UUID NOT NULL REFERENCES public.storage_locations(id) ON DELETE RESTRICT,
    custodian_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    custody_reference_code VARCHAR(30) NOT NULL UNIQUE,
    custody_status custody_status NOT NULL DEFAULT 'IN_CUSTODY',
    condition_description TEXT,
    condition_photo_url TEXT,
    storage_bin_or_shelf VARCHAR(80),
    received_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    released_at TIMESTAMPTZ,
    dispute_details TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_item_custody_modtime
    BEFORE UPDATE ON public.item_custody
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 9. TABLE: handover_records (OTP/QR Verified Item Releases)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.handover_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    custody_id UUID NOT NULL REFERENCES public.item_custody(id) ON DELETE RESTRICT,
    claim_id UUID NOT NULL REFERENCES public.claims(id) ON DELETE RESTRICT,
    recipient_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    released_by_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    verification_method VARCHAR(100) NOT NULL DEFAULT 'OTP_VERIFICATION',
    otp_code_hash VARCHAR(128),
    notes TEXT,
    completed_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

-- ============================================================================
-- 10. TABLE: support_tickets (Support & Grievance Centre)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.support_tickets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
    category VARCHAR(80) NOT NULL,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    priority ticket_priority NOT NULL DEFAULT 'MEDIUM',
    status support_ticket_status NOT NULL DEFAULT 'OPEN',
    assigned_admin_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    resolution_notes TEXT,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_support_tickets_modtime
    BEFORE UPDATE ON public.support_tickets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 11. INDEXES FOR THREE-PORTAL QUERIES
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_institutions_slug ON public.institutions (slug);
CREATE INDEX IF NOT EXISTS idx_institutions_active ON public.institutions (is_active);

CREATE INDEX IF NOT EXISTS idx_storage_memberships_user ON public.storage_memberships (user_id);
CREATE INDEX IF NOT EXISTS idx_storage_memberships_status ON public.storage_memberships (status);
CREATE INDEX IF NOT EXISTS idx_storage_memberships_inst ON public.storage_memberships (institution_id);

CREATE INDEX IF NOT EXISTS idx_storage_locations_drop_points ON public.storage_locations (is_public_drop_point, is_active);
CREATE INDEX IF NOT EXISTS idx_storage_locations_inst ON public.storage_locations (institution_id);
CREATE INDEX IF NOT EXISTS idx_storage_locations_member ON public.storage_locations (primary_member_id);

CREATE INDEX IF NOT EXISTS idx_deposit_requests_depositor ON public.deposit_requests (depositor_id);
CREATE INDEX IF NOT EXISTS idx_deposit_requests_location ON public.deposit_requests (storage_location_id);
CREATE INDEX IF NOT EXISTS idx_deposit_requests_status ON public.deposit_requests (status);

CREATE INDEX IF NOT EXISTS idx_item_custody_report ON public.item_custody (report_id);
CREATE INDEX IF NOT EXISTS idx_item_custody_ref ON public.item_custody (custody_reference_code);
CREATE INDEX IF NOT EXISTS idx_item_custody_custodian ON public.item_custody (custodian_id);
CREATE INDEX IF NOT EXISTS idx_item_custody_status ON public.item_custody (custody_status);

CREATE INDEX IF NOT EXISTS idx_support_tickets_user ON public.support_tickets (user_id);
CREATE INDEX IF NOT EXISTS idx_support_tickets_status ON public.support_tickets (status);

-- ============================================================================
-- 12. ROW LEVEL SECURITY (RLS) POLICIES
-- ============================================================================

-- Enable RLS on all new tables
ALTER TABLE public.institutions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partner_agreements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.storage_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.storage_locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.deposit_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_custody ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.handover_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_tickets ENABLE ROW LEVEL SECURITY;

-- Helper function: Check if current user is GLOBAL_ADMIN or ADMINISTRATOR
CREATE OR REPLACE FUNCTION public.is_any_admin()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles
        WHERE id = auth.uid() AND role::text IN ('ADMINISTRATOR', 'GLOBAL_ADMIN', 'INSTITUTION_ADMIN')
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Helper function: Check if user is an approved storage member
CREATE OR REPLACE FUNCTION public.is_storage_member()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles
        WHERE id = auth.uid() AND role::text IN ('STORAGE_MEMBER', 'ADMINISTRATOR', 'GLOBAL_ADMIN')
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Institutions Policies
DROP POLICY IF EXISTS "Allow public read active institutions" ON public.institutions;
CREATE POLICY "Allow public read active institutions"
    ON public.institutions FOR SELECT
    TO authenticated
    USING (is_active = true);

DROP POLICY IF EXISTS "Allow admin manage institutions" ON public.institutions;
CREATE POLICY "Allow admin manage institutions"
    ON public.institutions FOR ALL
    TO authenticated
    USING (public.is_any_admin())
    WITH CHECK (public.is_any_admin());

-- Partner Agreements Policies
DROP POLICY IF EXISTS "Allow authenticated read agreements" ON public.partner_agreements;
CREATE POLICY "Allow authenticated read agreements"
    ON public.partner_agreements FOR SELECT
    TO authenticated
    USING (is_active = true);

DROP POLICY IF EXISTS "Allow admin manage agreements" ON public.partner_agreements;
CREATE POLICY "Allow admin manage agreements"
    ON public.partner_agreements FOR ALL
    TO authenticated
    USING (public.is_any_admin())
    WITH CHECK (public.is_any_admin());

-- Storage Memberships Policies
DROP POLICY IF EXISTS "Allow users view own membership application" ON public.storage_memberships;
CREATE POLICY "Allow users view own membership application"
    ON public.storage_memberships FOR SELECT
    TO authenticated
    USING (user_id = auth.uid() OR public.is_any_admin());

DROP POLICY IF EXISTS "Allow users create membership application" ON public.storage_memberships;
CREATE POLICY "Allow users create membership application"
    ON public.storage_memberships FOR INSERT
    TO authenticated
    WITH CHECK (user_id = auth.uid());

DROP POLICY IF EXISTS "Allow admin update storage memberships" ON public.storage_memberships;
CREATE POLICY "Allow admin update storage memberships"
    ON public.storage_memberships FOR UPDATE
    TO authenticated
    USING (public.is_any_admin())
    WITH CHECK (public.is_any_admin());

-- Storage Locations Policies (Privacy-Preserving: safe public drop points exposed, private residential hidden)
DROP POLICY IF EXISTS "Allow read active public drop points or assigned locations" ON public.storage_locations;
CREATE POLICY "Allow read active public drop points or assigned locations"
    ON public.storage_locations FOR SELECT
    TO authenticated
    USING (
        (is_public_drop_point = true AND is_active = true)
        OR primary_member_id = auth.uid()
        OR public.is_any_admin()
    );

DROP POLICY IF EXISTS "Allow admin manage storage locations" ON public.storage_locations;
CREATE POLICY "Allow admin manage storage locations"
    ON public.storage_locations FOR ALL
    TO authenticated
    USING (public.is_any_admin())
    WITH CHECK (public.is_any_admin());

-- Deposit Requests Policies
DROP POLICY IF EXISTS "Allow view deposit requests" ON public.deposit_requests;
CREATE POLICY "Allow view deposit requests"
    ON public.deposit_requests FOR SELECT
    TO authenticated
    USING (
        depositor_id = auth.uid()
        OR assigned_member_id = auth.uid()
        OR EXISTS (
            SELECT 1 FROM public.storage_locations sl
            WHERE sl.id = deposit_requests.storage_location_id AND sl.primary_member_id = auth.uid()
        )
        OR public.is_any_admin()
    );

DROP POLICY IF EXISTS "Allow create deposit request" ON public.deposit_requests;
CREATE POLICY "Allow create deposit request"
    ON public.deposit_requests FOR INSERT
    TO authenticated
    WITH CHECK (depositor_id = auth.uid());

DROP POLICY IF EXISTS "Allow update deposit request" ON public.deposit_requests;
CREATE POLICY "Allow update deposit request"
    ON public.deposit_requests FOR UPDATE
    TO authenticated
    USING (
        assigned_member_id = auth.uid()
        OR EXISTS (
            SELECT 1 FROM public.storage_locations sl
            WHERE sl.id = deposit_requests.storage_location_id AND sl.primary_member_id = auth.uid()
        )
        OR public.is_any_admin()
    );

-- Item Custody Policies
DROP POLICY IF EXISTS "Allow view custody records" ON public.item_custody;
CREATE POLICY "Allow view custody records"
    ON public.item_custody FOR SELECT
    TO authenticated
    USING (
        custodian_id = auth.uid()
        OR EXISTS (
            SELECT 1 FROM public.item_reports ir
            WHERE ir.id = item_custody.report_id AND ir.reporter_id = auth.uid()
        )
        OR public.is_any_admin()
    );

DROP POLICY IF EXISTS "Allow storage member manage item custody" ON public.item_custody;
CREATE POLICY "Allow storage member manage item custody"
    ON public.item_custody FOR ALL
    TO authenticated
    USING (custodian_id = auth.uid() OR public.is_any_admin())
    WITH CHECK (custodian_id = auth.uid() OR public.is_any_admin());

-- Handover Records Policies
DROP POLICY IF EXISTS "Allow view handover records" ON public.handover_records;
CREATE POLICY "Allow view handover records"
    ON public.handover_records FOR SELECT
    TO authenticated
    USING (
        recipient_id = auth.uid()
        OR released_by_id = auth.uid()
        OR public.is_any_admin()
    );

DROP POLICY IF EXISTS "Allow authorized release handover record" ON public.handover_records;
CREATE POLICY "Allow authorized release handover record"
    ON public.handover_records FOR INSERT
    TO authenticated
    WITH CHECK (released_by_id = auth.uid() OR public.is_any_admin());

-- Support Tickets Policies
DROP POLICY IF EXISTS "Allow users view own tickets" ON public.support_tickets;
CREATE POLICY "Allow users view own tickets"
    ON public.support_tickets FOR SELECT
    TO authenticated
    USING (user_id = auth.uid() OR public.is_any_admin());

DROP POLICY IF EXISTS "Allow users submit support tickets" ON public.support_tickets;
CREATE POLICY "Allow users submit support tickets"
    ON public.support_tickets FOR INSERT
    TO authenticated
    WITH CHECK (user_id = auth.uid());

DROP POLICY IF EXISTS "Allow admin manage support tickets" ON public.support_tickets;
CREATE POLICY "Allow admin manage support tickets"
    ON public.support_tickets FOR UPDATE
    TO authenticated
    USING (public.is_any_admin())
    WITH CHECK (public.is_any_admin());

-- ============================================================================
-- 13. SEED INITIAL PARTNER AGREEMENT & DEFAULT CAMPUS INSTITUTION
-- ============================================================================
INSERT INTO public.partner_agreements (title, version, agreement_text, is_active)
VALUES (
    'Campus & Community Storage Partner Agreement',
    'v1.0',
    'Storage members agree to maintain custody of deposited items securely, confirm physical receipts accurately, never claim ownership of stored items, report damaged or disputed items immediately, and release items only upon verified owner identification and OTP/QR handover confirmation.',
    true
)
ON CONFLICT (version) DO NOTHING;

INSERT INTO public.institutions (
    name,
    slug,
    institution_type,
    campus_name,
    address,
    designated_department,
    responsible_officer_name,
    building_and_room,
    official_email,
    official_phone,
    operating_hours,
    deposit_instructions,
    is_active
)
VALUES (
    'Apex Institute of Technology & Science',
    'apex-tech',
    'COLLEGE',
    'Main North Campus',
    'Plot 42, Knowledge Park, Institutional Area',
    'Student Welfare & Security Lost-Property Office',
    'Prof. K. Sharma / Officer R. Varma',
    'Administrative Block, Room 104 (Ground Floor)',
    'lostandfound@apex-tech.edu',
    '+91-11-2890-4100',
    'Monday – Friday, 09:00 AM – 05:00 PM',
    'Hand over found items at Room 104. Security or Student Welfare staff will verify item condition, log digital custody, and issue a physical receipt token.',
    true
)
ON CONFLICT (slug) DO NOTHING;
