-- ============================================================================
-- 20261111000001_initial_schema.sql
-- Community-Based Lost & Found Management System
-- Phase 2: Core PostgreSQL Schema, Tables, Constraints, and Triggers
-- ============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

-- Roles within the community platform
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('MEMBER', 'ADMINISTRATOR', 'SECURITY');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Type of report: Lost by user or Found by user
DO $$ BEGIN
    CREATE TYPE report_type AS ENUM ('LOST', 'FOUND');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Operational status of an item report
DO $$ BEGIN
    CREATE TYPE item_status AS ENUM (
        'OPEN',          -- Active and actively searching / available
        'CLAIMED',       -- Under claim verification or claim approved
        'RECOVERED',     -- Returned to owner / physical handover complete
        'CLOSED'         -- Cancelled, expired, or withdrawn
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Workflow status for ownership claims
DO $$ BEGIN
    CREATE TYPE claim_status AS ENUM (
        'SUBMITTED',
        'UNDER_REVIEW',
        'APPROVED',
        'REJECTED',
        'WITHDRAWN'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Feedback provided by users on potential matches
DO $$ BEGIN
    CREATE TYPE feedback_rating AS ENUM ('RELEVANT', 'IRRELEVANT');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Notification categories
DO $$ BEGIN
    CREATE TYPE notification_type AS ENUM (
        'MATCH_FOUND',
        'CLAIM_SUBMITTED',
        'CLAIM_UPDATED',
        'HANDOVER_SCHEDULED',
        'SYSTEM_ALERT'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- ============================================================================
-- UTILITY FUNCTION: Auto-update updated_at timestamp
-- ============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = TIMEZONE('utc'::text, NOW());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- TABLE 1: communities
-- Supports multi-tenant campus/institution isolation
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.communities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    location VARCHAR(255),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_communities_modtime
    BEFORE UPDATE ON public.communities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 2: profiles
-- User profiles linked directly to Supabase Auth (auth.users)
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    community_id UUID REFERENCES public.communities(id) ON DELETE RESTRICT,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(30),
    avatar_url TEXT,
    role user_role NOT NULL DEFAULT 'MEMBER',
    student_or_staff_id VARCHAR(60),
    department VARCHAR(100),
    is_verified BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_profiles_modtime
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 3: item_reports
-- Lost & Found item reports
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.item_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_id UUID NOT NULL REFERENCES public.communities(id) ON DELETE RESTRICT,
    reporter_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    report_type report_type NOT NULL,
    title VARCHAR(150) NOT NULL,
    category VARCHAR(60) NOT NULL,
    color VARCHAR(50),
    brand VARCHAR(80),
    description TEXT NOT NULL,
    location_name VARCHAR(150) NOT NULL,
    location_details TEXT,
    incident_date TIMESTAMPTZ NOT NULL,
    image_url TEXT,
    -- Sensitive evidence only accessible by reporter and verified Admins/Security
    private_details TEXT,
    status item_status NOT NULL DEFAULT 'OPEN',
    -- Counter for potential matches identified
    match_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_item_reports_modtime
    BEFORE UPDATE ON public.item_reports
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 4: claims
-- Ownership claims submitted by members on found item reports
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.claims (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE CASCADE,
    claimant_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    claim_reason TEXT NOT NULL,
    proof_description TEXT NOT NULL,
    proof_image_url TEXT,
    status claim_status NOT NULL DEFAULT 'SUBMITTED',
    reviewed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    review_notes TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_claims_modtime
    BEFORE UPDATE ON public.claims
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 5: recoveries
-- Physical custody and handover tracking by Security / Admin personnel
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.recoveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_id UUID NOT NULL REFERENCES public.claims(id) ON DELETE RESTRICT UNIQUE,
    report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE RESTRICT,
    custody_location VARCHAR(150) NOT NULL,
    storage_bin_or_shelf VARCHAR(80),
    security_officer_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    recipient_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    verification_method VARCHAR(100) NOT NULL,
    handover_notes TEXT,
    handover_completed_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_recoveries_modtime
    BEFORE UPDATE ON public.recoveries
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 6: notifications
-- Real-time & in-app alerts for users
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    community_id UUID NOT NULL REFERENCES public.communities(id) ON DELETE CASCADE,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    type notification_type NOT NULL DEFAULT 'SYSTEM_ALERT',
    reference_id UUID,
    reference_type VARCHAR(50),
    is_read BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

-- ============================================================================
-- TABLE 7: chat_sessions
-- FindMate conversational AI sessions
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    community_id UUID NOT NULL REFERENCES public.communities(id) ON DELETE RESTRICT,
    title VARCHAR(150) NOT NULL DEFAULT 'Chat with FindMate',
    context JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

CREATE TRIGGER update_chat_sessions_modtime
    BEFORE UPDATE ON public.chat_sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TABLE 8: chat_messages
-- Messages within FindMate chat sessions
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES public.chat_sessions(id) ON DELETE CASCADE,
    sender_role VARCHAR(20) NOT NULL CHECK (sender_role IN ('user', 'assistant', 'system', 'tool')),
    content TEXT NOT NULL,
    tool_calls JSONB,
    tool_call_id VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

-- ============================================================================
-- TABLE 9: audit_logs
-- Immutable compliance and security action logs
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_id UUID REFERENCES public.communities(id) ON DELETE SET NULL,
    actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    action VARCHAR(80) NOT NULL,
    target_type VARCHAR(60) NOT NULL,
    target_id UUID,
    details JSONB DEFAULT '{}'::jsonb,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW())
);

-- ============================================================================
-- TABLE 10: match_feedback
-- User feedback on potential match accuracy for ranking calibration
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.match_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lost_report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE CASCADE,
    found_report_id UUID NOT NULL REFERENCES public.item_reports(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    rating feedback_rating NOT NULL,
    match_score NUMERIC(5, 2) NOT NULL,
    comments TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT TIMEZONE('utc'::text, NOW()),
    CONSTRAINT unique_feedback_pair UNIQUE (lost_report_id, found_report_id, user_id)
);

-- ============================================================================
-- PERFORMANCE & SEARCH INDEXES
-- ============================================================================

-- Item reports: filters & search
CREATE INDEX IF NOT EXISTS idx_item_reports_community_status 
    ON public.item_reports (community_id, status);

CREATE INDEX IF NOT EXISTS idx_item_reports_type_status 
    ON public.item_reports (report_type, status);

CREATE INDEX IF NOT EXISTS idx_item_reports_category 
    ON public.item_reports (category);

CREATE INDEX IF NOT EXISTS idx_item_reports_reporter 
    ON public.item_reports (reporter_id);

CREATE INDEX IF NOT EXISTS idx_item_reports_incident_date 
    ON public.item_reports (incident_date DESC);

-- Full-text search index on item title and description
CREATE INDEX IF NOT EXISTS idx_item_reports_fts 
    ON public.item_reports USING gin(to_tsvector('english', title || ' ' || description));

-- Claims: indexing by report and claimant
CREATE INDEX IF NOT EXISTS idx_claims_report_id 
    ON public.claims (report_id);

CREATE INDEX IF NOT EXISTS idx_claims_claimant_id 
    ON public.claims (claimant_id);

CREATE INDEX IF NOT EXISTS idx_claims_status 
    ON public.claims (status);

-- Recoveries: indexing
CREATE INDEX IF NOT EXISTS idx_recoveries_claim_id 
    ON public.recoveries (claim_id);

CREATE INDEX IF NOT EXISTS idx_recoveries_recipient_id 
    ON public.recoveries (recipient_id);

-- Notifications
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread 
    ON public.notifications (user_id, is_read);

-- Chat messages
CREATE INDEX IF NOT EXISTS idx_chat_messages_session 
    ON public.chat_messages (session_id, created_at ASC);

-- Audit logs
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor_action 
    ON public.audit_logs (actor_id, action);

CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at 
    ON public.audit_logs (created_at DESC);

-- ============================================================================
-- AUTOMATIC PROFILE CREATION TRIGGER (auth.users -> public.profiles)
-- ============================================================================
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
DECLARE
    default_community_id UUID;
BEGIN
    -- Select the first active community as default fallback
    SELECT id INTO default_community_id FROM public.communities WHERE is_active = true ORDER BY created_at LIMIT 1;

    INSERT INTO public.profiles (
        id,
        community_id,
        full_name,
        email,
        role,
        is_verified
    )
    VALUES (
        NEW.id,
        COALESCE((NEW.raw_user_meta_data->>'community_id')::uuid, default_community_id),
        COALESCE(NEW.raw_user_meta_data->>'full_name', split_part(NEW.email, '@', 1)),
        NEW.email,
        'MEMBER', -- Force default role to MEMBER (never trust client-supplied role)
        false
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger listening to Supabase Auth sign-ups
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
