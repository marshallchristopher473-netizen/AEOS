-- STAGING ONLY. SYNTHETIC DATA ONLY. Applied to aeos-staging on 2026-12-29.
-- Links the orgb.teacher sign-in account to the sample "Demo District" organization
-- and gives that organization one labelled row per table, so hosted_attack.py has a
-- real target everywhere. Safe to re-run. Create the sign-in account first
-- (Authentication -> Users -> Add user, "Auto Confirm User" checked).
DO $$
DECLARE
    org CONSTANT uuid := '11111111-1111-4111-8111-111111111111';
    teacher CONSTANT uuid := '5e0d0000-0000-4000-8000-000000000021';
    prefix CONSTANT text := '5e0d0000-0000-4000-8000-0000000001';
    zero_hash CONSTANT text := repeat('0', 64);
    label CONSTANT text := 'Isolation test (synthetic)';
    account uuid;
    student uuid;
BEGIN
    SELECT id INTO account FROM auth.users
    WHERE lower(email) = 'orgb.teacher@aeos-staging.example.com' AND email_confirmed_at IS NOT NULL;
    IF account IS NULL THEN RAISE EXCEPTION 'Create the orgb.teacher sign-in account first'; END IF;

    INSERT INTO public.users (id, organization_id, auth_user_id, email, full_name, role, status)
    VALUES (teacher, org, account::text, 'orgb.teacher@aeos-staging.example.com', 'Org B Teacher (synthetic)', 'teacher', 'active')
    ON CONFLICT (id) DO NOTHING;
    SELECT id INTO student FROM public.students WHERE organization_id = org ORDER BY id LIMIT 1;

    INSERT INTO public.assessments (id, organization_id, student_id, created_by, title, assessment_type)
    VALUES ((prefix || '31')::uuid, org, student, teacher, label, 'quiz') ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.assessment_results (id, organization_id, assessment_id, student_id, created_by, summary)
    VALUES ((prefix || '41')::uuid, org, (prefix || '31')::uuid, student, teacher, label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.ai_recommendations (id, organization_id, assessment_id, created_by, model_name, recommendation_text)
    VALUES ((prefix || '51')::uuid, org, (prefix || '31')::uuid, teacher, 'none', label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.intervention_plans (id, organization_id, student_id, assessment_id, created_by, title)
    VALUES ((prefix || '61')::uuid, org, student, (prefix || '31')::uuid, teacher, label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.intervention_actions (id, intervention_plan_id, action_type, description)
    VALUES ((prefix || '71')::uuid, (prefix || '61')::uuid, 'test', label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.progress_events (id, organization_id, student_id, actor_id, event_type, event_message)
    VALUES ((prefix || '81')::uuid, org, student, teacher, 'progress_logged', label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.ai_feedback_requests (id, organization_id, assessment_id, student_id, created_by, request_key,
        input_sha256, data_classification, response_text, rubric_id, rubric_version, rubric_sha256, prompt_version,
        provider, model_id, reserved_cost_microusd)
    VALUES ((prefix || '91')::uuid, org, (prefix || '31')::uuid, student, teacher, gen_random_uuid(),
        zero_hash, 'synthetic', label, 'TEST', '0', zero_hash, '0', 'none', 'none', 1) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.ai_feedback_drafts (id, organization_id, request_id, status, output, draft_text)
    VALUES ((prefix || '92')::uuid, org, (prefix || '91')::uuid, 'ready', '{}', label) ON CONFLICT (id) DO NOTHING;
    INSERT INTO public.ai_feedback_decisions (id, organization_id, draft_id, decided_by, decision, approved_text,
        teacher_confirmed, decision_key, payload_sha256)
    VALUES ((prefix || '93')::uuid, org, (prefix || '92')::uuid, teacher, 'accepted', label, true,
        gen_random_uuid(), zero_hash) ON CONFLICT (id) DO NOTHING;
END $$;
