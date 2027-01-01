-- Intervention plan audit trail, append-only audit rows, and an atomic
-- "plan from teacher-approved AI feedback" path.
--
-- Forward-only: this migration edits none of 001-009 and changes no existing
-- table, policy or function.
--
-- ---------------------------------------------------------------------------
-- Why
-- ---------------------------------------------------------------------------
-- Before 010:
--
--   * An intervention plan could be created or changed with no audit row.
--     Teachers can write intervention_plans directly through the Supabase data
--     API (002-004 policies), so an application-layer audit write would miss
--     that path. A database trigger sees every path.
--   * audit_logs rows could be UPDATEd by the service role, so the trail was
--     only as trustworthy as every server-side caller.
--   * The plan-from-AI-feedback endpoint (M3) inserted the plan and then wrote
--     its provenance audit row in a second request. If the second write failed
--     the plan existed without provenance, and two concurrent requests could
--     both pass the "already created?" lookup.
--
-- After 010:
--
--   * AFTER INSERT / AFTER UPDATE triggers on intervention_plans write an
--     audit row in the same transaction. If the audit row cannot be written,
--     the plan save fails. Metadata carries identifiers and enum values only;
--     the title and summary (free text that may describe a student) are never
--     copied into audit_logs.
--   * audit_logs refuses UPDATE for every role, including the service role.
--     DELETE is left to the service role for organization offboarding (the
--     ON DELETE CASCADE from organizations) and retention; clients still have
--     no DELETE policy.
--   * aeos_create_intervention_plan_from_ai_feedback() re-checks, inside the
--     database, that the decision is the draft's latest decision, is accepted
--     or revised, and was made by the requesting teacher; then inserts the
--     plan and its provenance row in one transaction. A partial unique index
--     allows one plan per decision, so concurrent requests cannot create two.
--
-- Not covered here: plan DELETE (admins only, via the data API) is not
-- audited yet. An AFTER DELETE trigger must not break organization offboarding
-- cascades, which needs its own change and test.

-- ---------------------------------------------------------------------------
-- audit_logs is append-only.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.aeos_reject_audit_log_update()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = public, pg_temp
AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs is append-only; record a new row instead'
        USING ERRCODE = '0A000';
END;
$$;

CREATE TRIGGER audit_logs_append_only
BEFORE UPDATE ON public.audit_logs
FOR EACH ROW
EXECUTE FUNCTION public.aeos_reject_audit_log_update();

-- ---------------------------------------------------------------------------
-- Intervention plan create / update audit, same transaction as the save.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.aeos_audit_intervention_plan()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth, pg_temp
AS $$
DECLARE
    actor_id UUID;
    changed TEXT[];
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- created_by is bound to the signed-in actor by the insert policy for
        -- data-API writes, and set from the server-derived actor by FastAPI.
        INSERT INTO public.audit_logs
            (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
        VALUES (
            gen_random_uuid(),
            NEW.organization_id,
            'intervention_plan',
            NEW.id,
            'intervention_plan.create',
            NEW.created_by,
            jsonb_build_object(
                'student_id', NEW.student_id,
                'assessment_id', NEW.assessment_id,
                'status', NEW.status,
                'priority', NEW.priority
            )
        );
        RETURN NEW;
    END IF;

    SELECT array_agg(column_name ORDER BY column_name) INTO changed
    FROM (VALUES
        ('title', NEW.title IS DISTINCT FROM OLD.title),
        ('status', NEW.status IS DISTINCT FROM OLD.status),
        ('summary', NEW.summary IS DISTINCT FROM OLD.summary),
        ('priority', NEW.priority IS DISTINCT FROM OLD.priority),
        ('assessment_id', NEW.assessment_id IS DISTINCT FROM OLD.assessment_id),
        ('evidence_summary', NEW.evidence_summary IS DISTINCT FROM OLD.evidence_summary)
    ) AS diff (column_name, is_changed)
    WHERE is_changed;

    IF changed IS NULL THEN
        RETURN NEW;
    END IF;

    -- The signed-in member of this organization who made the change. A write
    -- with no signed-in user (the service role) has no such member; it is
    -- attributed to the plan's author and marked so it cannot pass for one.
    SELECT membership.id INTO actor_id
    FROM public.users AS membership
    WHERE membership.auth_user_id = auth.uid()::text
      AND membership.organization_id = NEW.organization_id
    LIMIT 1;

    INSERT INTO public.audit_logs
        (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
    VALUES (
        gen_random_uuid(),
        NEW.organization_id,
        'intervention_plan',
        NEW.id,
        'intervention_plan.update',
        COALESCE(actor_id, NEW.created_by),
        jsonb_build_object(
            'changed_fields', to_jsonb(changed),
            'status_from', OLD.status,
            'status_to', NEW.status,
            'actor_resolved', actor_id IS NOT NULL
        )
    );
    RETURN NEW;
END;
$$;

CREATE TRIGGER intervention_plans_audit_insert
AFTER INSERT ON public.intervention_plans
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_intervention_plan();

CREATE TRIGGER intervention_plans_audit_update
AFTER UPDATE ON public.intervention_plans
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_intervention_plan();

-- ---------------------------------------------------------------------------
-- One plan per approved AI feedback decision.
-- ---------------------------------------------------------------------------

CREATE UNIQUE INDEX audit_logs_one_plan_per_ai_feedback_decision
    ON public.audit_logs (organization_id, (metadata ->> 'decision_id'))
    WHERE action = 'intervention_plan.created_from_ai_feedback';

-- ---------------------------------------------------------------------------
-- Atomic plan creation from teacher-approved AI feedback.
--
-- SECURITY INVOKER: callable only by the service role (granted below), which
-- already holds the table privileges it needs. Organization and actor come
-- from the FastAPI server-derived actor. Returns an outcome instead of raising
-- for the expected refusals so the API can map them to fixed error codes:
--
--   created          {"outcome": "created", "plan": {...}}
--   not_found        the draft is not in the organization
--   not_owner        the actor did not request the draft
--   not_approved     no decision, the given decision is not the latest, or the
--                    latest is a rejection / has no approved text
--   already_created  a plan was already created from this decision
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.aeos_create_intervention_plan_from_ai_feedback(
    p_organization_id UUID,
    p_actor_id UUID,
    p_draft_id UUID,
    p_decision_id UUID,
    p_title TEXT,
    p_status TEXT,
    p_priority TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SET search_path = public, pg_temp
AS $$
DECLARE
    source_request public.ai_feedback_requests;
    current_decision public.ai_feedback_decisions;
    new_plan public.intervention_plans;
    existing_plan_id UUID;
BEGIN
    SELECT request.* INTO source_request
    FROM public.ai_feedback_drafts AS draft
    JOIN public.ai_feedback_requests AS request
      ON request.id = draft.request_id
     AND request.organization_id = draft.organization_id
    WHERE draft.id = p_draft_id
      AND draft.organization_id = p_organization_id;

    IF source_request.id IS NULL THEN
        RETURN jsonb_build_object('outcome', 'not_found');
    END IF;
    IF source_request.created_by IS DISTINCT FROM p_actor_id THEN
        RETURN jsonb_build_object('outcome', 'not_owner');
    END IF;

    SELECT decision.* INTO current_decision
    FROM public.ai_feedback_decisions AS decision
    WHERE decision.id = p_decision_id
      AND decision.draft_id = p_draft_id
      AND decision.organization_id = p_organization_id;

    IF current_decision.id IS NULL
        OR current_decision.decision NOT IN ('accepted', 'revised')
        OR current_decision.approved_text IS NULL
        OR btrim(current_decision.approved_text) = ''
        OR current_decision.decided_by IS DISTINCT FROM p_actor_id
        OR EXISTS (
            SELECT 1
            FROM public.ai_feedback_decisions AS later
            WHERE later.draft_id = p_draft_id
              AND later.organization_id = p_organization_id
              AND later.created_at > current_decision.created_at
        )
    THEN
        RETURN jsonb_build_object('outcome', 'not_approved');
    END IF;

    SELECT audit.entity_id INTO existing_plan_id
    FROM public.audit_logs AS audit
    WHERE audit.organization_id = p_organization_id
      AND audit.action = 'intervention_plan.created_from_ai_feedback'
      AND audit.metadata ->> 'decision_id' = p_decision_id::text;

    IF existing_plan_id IS NOT NULL THEN
        RETURN jsonb_build_object('outcome', 'already_created', 'intervention_plan_id', existing_plan_id);
    END IF;

    BEGIN
        INSERT INTO public.intervention_plans
            (organization_id, student_id, assessment_id, created_by, title, status, priority, summary)
        VALUES (
            p_organization_id,
            source_request.student_id,
            source_request.assessment_id,
            p_actor_id,
            p_title,
            p_status::intervention_plan_status,
            p_priority,
            current_decision.approved_text
        )
        RETURNING * INTO new_plan;

        INSERT INTO public.audit_logs
            (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
        VALUES (
            gen_random_uuid(),
            p_organization_id,
            'intervention_plan',
            new_plan.id,
            'intervention_plan.created_from_ai_feedback',
            p_actor_id,
            jsonb_build_object(
                'draft_id', p_draft_id,
                'decision_id', p_decision_id,
                'decision', current_decision.decision
            )
        );
    EXCEPTION WHEN unique_violation THEN
        -- A concurrent request created the plan for this decision first. The
        -- plan inserted above is rolled back with this block.
        SELECT audit.entity_id INTO existing_plan_id
        FROM public.audit_logs AS audit
        WHERE audit.organization_id = p_organization_id
          AND audit.action = 'intervention_plan.created_from_ai_feedback'
          AND audit.metadata ->> 'decision_id' = p_decision_id::text;
        RETURN jsonb_build_object('outcome', 'already_created', 'intervention_plan_id', existing_plan_id);
    END;

    RETURN jsonb_build_object('outcome', 'created', 'plan', to_jsonb(new_plan));
END;
$$;

REVOKE ALL ON FUNCTION public.aeos_reject_audit_log_update() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.aeos_audit_intervention_plan() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.aeos_create_intervention_plan_from_ai_feedback(
    UUID, UUID, UUID, UUID, TEXT, TEXT, TEXT
) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.aeos_create_intervention_plan_from_ai_feedback(
    UUID, UUID, UUID, UUID, TEXT, TEXT, TEXT
) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.aeos_create_intervention_plan_from_ai_feedback(
    UUID, UUID, UUID, UUID, TEXT, TEXT, TEXT
) TO service_role;
