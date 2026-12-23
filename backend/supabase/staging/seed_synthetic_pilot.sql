-- AEOS staging seed: one synthetic pilot organization, one teacher, one admin.
--
-- STAGING ONLY. SYNTHETIC DATA ONLY. Never run this against a database that
-- holds real student or staff records.
--
-- Before running:
--   1. Apply migrations 001-010 to the staging project.
--   2. In the Supabase dashboard (Authentication -> Users -> Add user), create
--      the two sign-in accounts below with "Auto Confirm User" checked.
--   3. If you used different emails, edit the two values in the DECLARE block.
--
-- Safe to re-run: existing rows are left as they are.
-- Fails (and changes nothing) if either sign-in account is missing.

DO $$
DECLARE
    teacher_email CONSTANT TEXT := 'pilot.teacher@aeos-staging.example.com';
    admin_email   CONSTANT TEXT := 'pilot.admin@aeos-staging.example.com';

    -- Fixed IDs so the seed is idempotent and easy to recognise as synthetic.
    org_id     CONSTANT UUID := '5e0d0000-0000-4000-8000-000000000001';
    school_id  CONSTANT UUID := '5e0d0000-0000-4000-8000-000000000002';
    teacher_id CONSTANT UUID := '5e0d0000-0000-4000-8000-000000000011';
    admin_id   CONSTANT UUID := '5e0d0000-0000-4000-8000-000000000012';

    teacher_auth_id UUID;
    admin_auth_id   UUID;
BEGIN
    SELECT id INTO teacher_auth_id FROM auth.users WHERE lower(email) = lower(teacher_email);
    SELECT id INTO admin_auth_id   FROM auth.users WHERE lower(email) = lower(admin_email);

    IF teacher_auth_id IS NULL OR admin_auth_id IS NULL THEN
        RAISE EXCEPTION 'Create both sign-in accounts first (missing: %)',
            concat_ws(', ',
                CASE WHEN teacher_auth_id IS NULL THEN teacher_email END,
                CASE WHEN admin_auth_id IS NULL THEN admin_email END);
    END IF;

    INSERT INTO public.organizations (id, name, type, status)
    VALUES (org_id, 'AEOS Staging Pilot (synthetic)', 'pilot', 'active')
    ON CONFLICT (id) DO NOTHING;

    INSERT INTO public.schools (id, organization_id, name, district_name, status)
    VALUES (school_id, org_id, 'Synthetic Middle School', 'Synthetic District', 'active')
    ON CONFLICT (id) DO NOTHING;

    INSERT INTO public.users (id, organization_id, auth_user_id, email, full_name, role, status)
    VALUES
        (teacher_id, org_id, teacher_auth_id::text, teacher_email, 'Pilot Teacher (synthetic)', 'teacher', 'active'),
        (admin_id,   org_id, admin_auth_id::text,   admin_email,   'Pilot Admin (synthetic)',   'admin',   'active')
    ON CONFLICT (id) DO NOTHING;
END
$$;

-- Check: expect two rows, one teacher and one admin, both active.
SELECT u.email, u.role, u.status, o.name AS organization
FROM public.users AS u
JOIN public.organizations AS o ON o.id = u.organization_id
WHERE u.organization_id = '5e0d0000-0000-4000-8000-000000000001'
ORDER BY u.role;
