-- ============================================================================
-- 20261111000002_row_level_security.sql
-- Community-Based Lost & Found Management System
-- Phase 2: Row Level Security (RLS) Policies & Helper Functions
-- ============================================================================

-- ============================================================================
-- HELPER FUNCTIONS FOR ROLE & COMMUNITY CHECKS
-- ============================================================================

-- Get the role of the current authenticated user
CREATE OR REPLACE FUNCTION public.current_user_role()
RETURNS user_role AS $$
    SELECT role FROM public.profiles WHERE id = auth.uid();
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Check if current user is an ADMINISTRATOR
CREATE OR REPLACE FUNCTION public.is_admin()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles 
        WHERE id = auth.uid() AND role::text = 'ADMINISTRATOR'
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Check if current user is SECURITY PERSONNEL
CREATE OR REPLACE FUNCTION public.is_security()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles 
        WHERE id = auth.uid() AND role::text = 'SECURITY'
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Check if current user is either ADMIN or SECURITY
CREATE OR REPLACE FUNCTION public.is_admin_or_security()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles 
        WHERE id = auth.uid() AND role::text IN ('ADMINISTRATOR', 'SECURITY')
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Get the community ID of the current authenticated user
CREATE OR REPLACE FUNCTION public.current_user_community_id()
RETURNS UUID AS $$
    SELECT community_id FROM public.profiles WHERE id = auth.uid();
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- ============================================================================
-- ENABLE ROW LEVEL SECURITY ACROSS ALL TABLES
-- ============================================================================
ALTER TABLE public.communities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.claims ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recoveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.match_feedback ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- POLICIES: communities
-- ============================================================================

-- Any authenticated user can view active communities
DROP POLICY IF EXISTS "Allow authenticated read active communities" ON public.communities;
CREATE POLICY "Allow authenticated read active communities"
    ON public.communities FOR SELECT
    TO authenticated
    USING (is_active = true);

-- Only administrators can modify communities
DROP POLICY IF EXISTS "Allow admin manage communities" ON public.communities;
CREATE POLICY "Allow admin manage communities"
    ON public.communities FOR ALL
    TO authenticated
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

-- ============================================================================
-- POLICIES: profiles
-- ============================================================================

-- Users can view profiles in the same community (needed for displaying reporter/claimant names)
DROP POLICY IF EXISTS "Allow view profiles in same community" ON public.profiles;
CREATE POLICY "Allow view profiles in same community"
    ON public.profiles FOR SELECT
    TO authenticated
    USING (
        id = auth.uid() 
        OR community_id = public.current_user_community_id() 
        OR public.is_admin()
    );

-- Users can update only their own profile (cannot escalate their own role or verified status)
DROP POLICY IF EXISTS "Allow user update own profile" ON public.profiles;
CREATE POLICY "Allow user update own profile"
    ON public.profiles FOR UPDATE
    TO authenticated
    USING (id = auth.uid())
    WITH CHECK (
        id = auth.uid()
        -- Ensure role and is_verified cannot be tampered with via RLS
        AND role = (SELECT role FROM public.profiles WHERE id = auth.uid())
        AND is_verified = (SELECT is_verified FROM public.profiles WHERE id = auth.uid())
    );

-- Admins can update any profile within their community
DROP POLICY IF EXISTS "Allow admin manage profiles in community" ON public.profiles;
CREATE POLICY "Allow admin manage profiles in community"
    ON public.profiles FOR UPDATE
    TO authenticated
    USING (
        public.is_admin() 
        AND community_id = public.current_user_community_id()
    )
    WITH CHECK (
        public.is_admin() 
        AND community_id = public.current_user_community_id()
    );

-- ============================================================================
-- POLICIES: item_reports
-- ============================================================================

-- Users can view reports belonging to their community
DROP POLICY IF EXISTS "Allow view reports in same community" ON public.item_reports;
CREATE POLICY "Allow view reports in same community"
    ON public.item_reports FOR SELECT
    TO authenticated
    USING (
        community_id = public.current_user_community_id() 
        OR public.is_admin()
    );

-- Members can insert reports into their own community
DROP POLICY IF EXISTS "Allow insert own report" ON public.item_reports;
CREATE POLICY "Allow insert own report"
    ON public.item_reports FOR INSERT
    TO authenticated
    WITH CHECK (
        reporter_id = auth.uid()
        AND community_id = public.current_user_community_id()
    );

-- Reporters can update their own open report, or Admins can update any report
DROP POLICY IF EXISTS "Allow update own open report or admin update" ON public.item_reports;
CREATE POLICY "Allow update own open report or admin update"
    ON public.item_reports FOR UPDATE
    TO authenticated
    USING (
        (reporter_id = auth.uid() AND status = 'OPEN') 
        OR public.is_admin()
        OR public.is_security()
    )
    WITH CHECK (
        (reporter_id = auth.uid() AND status = 'OPEN') 
        OR public.is_admin()
        OR public.is_security()
    );

-- Only Admins can hard-delete reports
DROP POLICY IF EXISTS "Allow admin delete reports" ON public.item_reports;
CREATE POLICY "Allow admin delete reports"
    ON public.item_reports FOR DELETE
    TO authenticated
    USING (public.is_admin());

-- ============================================================================
-- POLICIES: claims
-- ============================================================================

-- Claimants can view their own claims; Reporters can view claims on their found items; Admins/Security can view all
DROP POLICY IF EXISTS "Allow view claims" ON public.claims;
CREATE POLICY "Allow view claims"
    ON public.claims FOR SELECT
    TO authenticated
    USING (
        claimant_id = auth.uid()
        OR EXISTS (
            SELECT 1 FROM public.item_reports
            WHERE item_reports.id = claims.report_id
              AND item_reports.reporter_id = auth.uid()
        )
        OR public.is_admin_or_security()
    );

-- Members can submit claims on reports
DROP POLICY IF EXISTS "Allow submit claim" ON public.claims;
CREATE POLICY "Allow submit claim"
    ON public.claims FOR INSERT
    TO authenticated
    WITH CHECK (
        claimant_id = auth.uid()
        AND status = 'SUBMITTED'
    );

-- Claimants can withdraw their own claims; Admins can update claim status (approve/reject)
DROP POLICY IF EXISTS "Allow update claims" ON public.claims;
CREATE POLICY "Allow update claims"
    ON public.claims FOR UPDATE
    TO authenticated
    USING (
        claimant_id = auth.uid()
        OR public.is_admin()
    )
    WITH CHECK (
        (claimant_id = auth.uid() AND status = 'WITHDRAWN')
        OR public.is_admin()
    );

-- ============================================================================
-- POLICIES: recoveries
-- ============================================================================

-- Security, Admins, and the recipient can view recovery records
DROP POLICY IF EXISTS "Allow view recoveries" ON public.recoveries;
CREATE POLICY "Allow view recoveries"
    ON public.recoveries FOR SELECT
    TO authenticated
    USING (
        recipient_id = auth.uid()
        OR public.is_admin_or_security()
    );

-- Only Security or Admins can record handovers
DROP POLICY IF EXISTS "Allow security and admin insert recoveries" ON public.recoveries;
CREATE POLICY "Allow security and admin insert recoveries"
    ON public.recoveries FOR INSERT
    TO authenticated
    WITH CHECK (
        public.is_admin_or_security()
        AND security_officer_id = auth.uid()
    );

-- Only Security or Admins can update recoveries
DROP POLICY IF EXISTS "Allow security and admin update recoveries" ON public.recoveries;
CREATE POLICY "Allow security and admin update recoveries"
    ON public.recoveries FOR UPDATE
    TO authenticated
    USING (public.is_admin_or_security())
    WITH CHECK (public.is_admin_or_security());

-- ============================================================================
-- POLICIES: notifications
-- ============================================================================

DROP POLICY IF EXISTS "Allow user manage own notifications" ON public.notifications;
CREATE POLICY "Allow user manage own notifications"
    ON public.notifications FOR ALL
    TO authenticated
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- ============================================================================
-- POLICIES: chat_sessions & chat_messages
-- ============================================================================

DROP POLICY IF EXISTS "Allow user manage own chat sessions" ON public.chat_sessions;
CREATE POLICY "Allow user manage own chat sessions"
    ON public.chat_sessions FOR ALL
    TO authenticated
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

DROP POLICY IF EXISTS "Allow user manage own chat messages" ON public.chat_messages;
CREATE POLICY "Allow user manage own chat messages"
    ON public.chat_messages FOR ALL
    TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.chat_sessions 
            WHERE chat_sessions.id = chat_messages.session_id 
              AND chat_sessions.user_id = auth.uid()
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.chat_sessions 
            WHERE chat_sessions.id = chat_messages.session_id 
              AND chat_sessions.user_id = auth.uid()
        )
    );

-- ============================================================================
-- POLICIES: audit_logs
-- ============================================================================

-- Only administrators can view audit logs
DROP POLICY IF EXISTS "Allow admin view audit logs" ON public.audit_logs;
CREATE POLICY "Allow admin view audit logs"
    ON public.audit_logs FOR SELECT
    TO authenticated
    USING (public.is_admin());

-- Backend service role inserts audit logs, or users can insert logs of their own actions
DROP POLICY IF EXISTS "Allow insert audit logs" ON public.audit_logs;
CREATE POLICY "Allow insert audit logs"
    ON public.audit_logs FOR INSERT
    TO authenticated
    WITH CHECK (actor_id = auth.uid() OR actor_id IS NULL);

-- ============================================================================
-- POLICIES: match_feedback
-- ============================================================================

DROP POLICY IF EXISTS "Allow user manage own feedback" ON public.match_feedback;
CREATE POLICY "Allow user manage own feedback"
    ON public.match_feedback FOR ALL
    TO authenticated
    USING (user_id = auth.uid() OR public.is_admin())
    WITH CHECK (user_id = auth.uid());
