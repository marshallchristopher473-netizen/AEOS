-- 012: result value checks, delete audit, and direct student write audit.
--
-- Forward-only: this migration edits none of 001-011.
--
-- ---------------------------------------------------------------------------
-- Why
-- ---------------------------------------------------------------------------
-- A signed-in teacher can write to tables through the Supabase data API without
-- passing through FastAPI, so a rule or an audit write that lives only in the
-- API does not apply to that path. Before 012:
--
--   * assessment_results accepted values the API rejects: a score above the
--     maximum, a negative score, NaN, or any text as status. A NaN row made the
--     API's result reads fail for the whole organization.
--   * No DELETE left an audit row. Deleting a student also removed assessments,
--     results, plans and AI feedback records without trace.
--   * Students were audited by the API only, so a direct insert or update left
--     no audit row.
--
-- ---------------------------------------------------------------------------
-- Before applying to a database that already holds rows
-- ---------------------------------------------------------------------------
-- The constraints are validated against existing rows. If any row breaks them,
-- this migration fails and changes nothing. This query lists such rows:
--
--   SELECT id FROM public.assessment_results
--   WHERE score < 0 OR score > 9999.99
--      OR max_score < 0.01 OR max_score > 9999.99
--      OR score > max_score
--      OR status NOT IN ('draft', 'submitted', 'in_review', 'complete');
--
-- NaN sorts above every number in PostgreSQL, so the upper bounds catch it.
--
-- ---------------------------------------------------------------------------
-- Not covered
-- ---------------------------------------------------------------------------
--   * Organization offboarding writes no delete rows: the organization's audit
--     trail is removed with it.
--   * A school or AI draft deleted with no signed-in member (service role or
--     SQL console) has no user to attribute it to, and is not recorded.
--   * A student INSERT with no signed-in member is left to the API, which writes
--     student.create itself. A script that inserts students with the service
--     role is not audited.
--   * TRUNCATE (not available through the data API) and reads.

-- ---------------------------------------------------------------------------
-- Result values: the same rules as AssessmentResultCreateRequest.
-- A NULL score or maximum stays allowed.
-- ---------------------------------------------------------------------------

ALTER TABLE public.assessment_results
    ADD CONSTRAINT assessment_results_score_range
        CHECK (score >= 0 AND score <= 9999.99),
    ADD CONSTRAINT assessment_results_max_score_range
        CHECK (max_score >= 0.01 AND max_score <= 9999.99),
    ADD CONSTRAINT assessment_results_score_within_max
        CHECK (score <= max_score),
    ADD CONSTRAINT assessment_results_status_known
        CHECK (status IN ('draft', 'submitted', 'in_review', 'complete'));

-- ---------------------------------------------------------------------------
-- Student create / update audit.
-- Metadata carries column names only: names, birth date and IEP status are
-- never copied into audit_logs.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.aeos_audit_student()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth, pg_temp
AS $$
DECLARE
    old_row JSONB;
    actor_id UUID;
    changed JSONB;
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- No signed-in user means the API's service role, which records
        -- student.create itself. A second row here would double-count it.
        IF auth.uid() IS NULL THEN
            RETURN NEW;
        END IF;
        -- created_by is bound to the signed-in actor by the insert policy.
        INSERT INTO public.audit_logs
            (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
        VALUES (
            gen_random_uuid(), NEW.organization_id, 'student', NEW.id,
            'student.create', NEW.created_by, '{}'::jsonb
        );
        RETURN NEW;
    END IF;

    old_row := to_jsonb(OLD);
    SELECT jsonb_agg(field.key ORDER BY field.key) INTO changed
    FROM jsonb_each(to_jsonb(NEW)) AS field
    WHERE field.key <> 'updated_at'
      AND field.value IS DISTINCT FROM old_row -> field.key;

    IF changed IS NULL THEN
        RETURN NEW;
    END IF;

    -- A safeguard: if a cascade ever cleared school_id after the organization
    -- row was gone, an audit row here would break the foreign key and block
    -- offboarding. Today students are removed first.
    IF NOT EXISTS (SELECT 1 FROM public.organizations WHERE id = NEW.organization_id) THEN
        RETURN NEW;
    END IF;

    SELECT membership.id INTO actor_id
    FROM public.users AS membership
    WHERE membership.auth_user_id = auth.uid()::text
      AND membership.organization_id = NEW.organization_id
    LIMIT 1;

    INSERT INTO public.audit_logs
        (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
    VALUES (
        gen_random_uuid(), NEW.organization_id, 'student', NEW.id,
        'student.update', COALESCE(actor_id, NEW.created_by),
        jsonb_build_object('changed_fields', changed, 'actor_resolved', actor_id IS NOT NULL)
    );
    RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.aeos_audit_student() FROM PUBLIC, anon, authenticated;

CREATE TRIGGER students_audit_insert
AFTER INSERT ON public.students
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_student();

CREATE TRIGGER students_audit_update
AFTER UPDATE ON public.students
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_student();

-- ---------------------------------------------------------------------------
-- Delete audit. Row triggers also fire for rows removed by ON DELETE CASCADE,
-- so deleting a student records each record that went with it.
-- Metadata carries identifiers only.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.aeos_audit_record_delete()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth, pg_temp
AS $$
DECLARE
    entity TEXT := TG_ARGV[0];
    old_row JSONB := to_jsonb(OLD);
    org_id UUID := (to_jsonb(OLD) ->> 'organization_id')::uuid;
    -- Who the row names, used when there is no signed-in member.
    named_user UUID := COALESCE(
        to_jsonb(OLD) ->> 'created_by',
        to_jsonb(OLD) ->> 'decided_by',
        to_jsonb(OLD) ->> 'actor_id'
    )::uuid;
    actor_id UUID;
BEGIN
    -- intervention_actions has no organization of its own. When its plan is
    -- being deleted the plan is already gone, and the plan's row records it.
    IF TG_TABLE_NAME = 'intervention_actions' THEN
        SELECT plan.organization_id, plan.created_by INTO org_id, named_user
        FROM public.intervention_plans AS plan
        WHERE plan.id = (old_row ->> 'intervention_plan_id')::uuid;
    END IF;

    -- Organization offboarding: audit rows cannot outlive the organization.
    IF org_id IS NULL
       OR NOT EXISTS (SELECT 1 FROM public.organizations WHERE id = org_id) THEN
        RETURN OLD;
    END IF;

    SELECT membership.id INTO actor_id
    FROM public.users AS membership
    WHERE membership.auth_user_id = auth.uid()::text
      AND membership.organization_id = org_id
    LIMIT 1;

    IF COALESCE(actor_id, named_user) IS NULL THEN
        RETURN OLD;
    END IF;

    INSERT INTO public.audit_logs
        (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
    VALUES (
        gen_random_uuid(), org_id, entity, OLD.id,
        entity || '.delete', COALESCE(actor_id, named_user),
        jsonb_strip_nulls(jsonb_build_object(
            'student_id', old_row -> 'student_id',
            'school_id', old_row -> 'school_id',
            'assessment_id', old_row -> 'assessment_id',
            'intervention_plan_id', old_row -> 'intervention_plan_id',
            'request_id', old_row -> 'request_id',
            'draft_id', old_row -> 'draft_id'
        )) || jsonb_build_object('actor_resolved', actor_id IS NOT NULL)
    );
    RETURN OLD;
END;
$$;

REVOKE ALL ON FUNCTION public.aeos_audit_record_delete() FROM PUBLIC, anon, authenticated;

CREATE TRIGGER schools_audit_delete
AFTER DELETE ON public.schools
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('school');

CREATE TRIGGER students_audit_delete
AFTER DELETE ON public.students
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('student');

CREATE TRIGGER assessments_audit_delete
AFTER DELETE ON public.assessments
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('assessment');

CREATE TRIGGER assessment_results_audit_delete
AFTER DELETE ON public.assessment_results
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('assessment_result');

CREATE TRIGGER ai_recommendations_audit_delete
AFTER DELETE ON public.ai_recommendations
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('ai_recommendation');

CREATE TRIGGER intervention_plans_audit_delete
AFTER DELETE ON public.intervention_plans
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('intervention_plan');

CREATE TRIGGER intervention_actions_audit_delete
AFTER DELETE ON public.intervention_actions
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('intervention_action');

CREATE TRIGGER progress_events_audit_delete
AFTER DELETE ON public.progress_events
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('progress_event');

CREATE TRIGGER ai_feedback_requests_audit_delete
AFTER DELETE ON public.ai_feedback_requests
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('ai_feedback_request');

CREATE TRIGGER ai_feedback_drafts_audit_delete
AFTER DELETE ON public.ai_feedback_drafts
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('ai_feedback_draft');

CREATE TRIGGER ai_feedback_decisions_audit_delete
AFTER DELETE ON public.ai_feedback_decisions
FOR EACH ROW EXECUTE FUNCTION public.aeos_audit_record_delete('ai_feedback_decision');
