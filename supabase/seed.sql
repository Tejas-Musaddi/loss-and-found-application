-- ============================================================================
-- seed.sql
-- Development seed data for Community-Based Lost & Found Management System
-- ============================================================================

-- 1. Insert Initial College Community
INSERT INTO public.communities (id, name, slug, description, location, is_active)
VALUES (
    'c0000000-0000-0000-0000-000000000001',
    'Oakridge Institute of Technology',
    'oakridge-tech',
    'Main campus community for students, faculty, staff, and campus security.',
    'Building A, University Avenue, Campus Center',
    true
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    slug = EXCLUDED.slug,
    location = EXCLUDED.location;

-- 2. Secondary Community for Multi-Community / Multi-Campus testing
INSERT INTO public.communities (id, name, slug, description, location, is_active)
VALUES (
    'c0000000-0000-0000-0000-000000000002',
    'Pine Valley Medical College',
    'pine-valley-med',
    'Medical campus community including teaching hospital and health sciences library.',
    'Health Sciences Quad, Pine Valley',
    true
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    slug = EXCLUDED.slug,
    location = EXCLUDED.location;
