-- 011: audit every assessment and assessment result create and update.
--
-- Before this migration, saving an assessment or a result left no trace in
-- audit_logs. Students were audited by the API and intervention plans by
-- triggers (010); these two tables were not covered by either.
--
-- After 011, AFTER INSERT / AFTER UPDATE triggers on both tables write an
-- audit row in the same transaction as the save, whichever path made it: the
-- API's service role, or a signed-in teacher through the Supabase data API.
-- If the audit row cannot be written, the save fails.
--
-- Metadata carries identifiers, column names and enum values only. These
-- columns hold free text that may describe a student, so their values are
-- never copied into audit_logs:
--
--   * assessments: title, assessment_type, notes, response_data
--   * assessment_results: summary, and status, which is TEXT here and not an
--     enum as it is on assessments
--
-- Scores are left out too: the audit trail records who changed a score, and
-- must not become a second copy of student records.
--
-- Not covered here, as for plans: DELETE (organization admins only, through
-- the data API) and reads.

CREATE OR REPLACE FUNCTION public.aeos_audit_assessment_record()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth, pg_temp
AS $$
DECLARE
    entity TEXT := TG_ARGV[0];
    new_row JSONB := to_jsonb(NEW);
    old_row JSONB;
    details JSONB;
    actor_id UUID;
    changed JSONB;
BEGIN
    details := jsonb_build_object('student_id', NEW.student_id);
    IF entity = 'assessment' THEN
        details := details || jsonb_build_object('status', new_row -> 'status');
    ELSE
        details := details || jsonb_build_object('assessment_id', new_row -> 'assessment_id');
    END IF;

    IF TG_OP = 'INSERT' THEN
        -- created_by is bound to the signed-in actor by the insert policies
        -- for data-API writes, and set from the server-derived actor by FastAPI.
        INSERT INTO public.audit_logs
            (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
        VALUES (
            gen_random_uuid(), NEW.organization_id, entity, NEW.id,
            entity || '.create', NEW.created_by, details
        );
        RETURN NEW;
    END IF;

    -- Every column except the automatic timestamp, so a column added later is
    -- reported without changing this function.
    old_row := to_jsonb(OLD);
    SELECT jsonb_agg(field.key ORDER BY field.key) INTO changed
    FROM jsonb_each(new_row) AS field
    WHERE field.key <> 'updated_at'
      AND field.value IS DISTINCT FROM old_row -> field.key;

    IF changed IS NULL THEN
        RETURN NEW;
    END IF;

    -- The signed-in member of this organization who made the change. A write
    -- with no signed-in user (the service role) has no such member; it is
    -- attributed to the row's author and marked so it cannot pass for one.
    SELECT membership.id INTO actor_id
    FROM public.users AS membership
    WHERE membership.auth_user_id = auth.uid()::text
      AND membership.organization_id = NEW.organization_id
    LIMIT 1;

    details := details || jsonb_build_object(
        'changed_fields', changed,
        'actor_resolved', actor_id IS NOT NULL
    );
    -- The student and assessment a row belongs to can be changed. Keep where
    -- it came from, or a record moved between students could not be traced.
    IF changed ? 'student_id' THEN
        details := details || jsonb_build_object('student_id_from', OLD.student_id);
    END IF;
    IF changed ? 'assessment_id' THEN
        details := details || jsonb_build_object('assessment_id_from', old_row -> 'assessment_id');
    END IF;
    IF entity = 'assessment' AND changed ? 'status' THEN
        details := details || jsonb_build_object('status_from', old_row -> 'status');
    END IF;

    INSERT INTO public.audit_logs
        (id, organization_id, entity_type, entity_id, action, performed_by, metadata)
    VALUES (
        gen_random_uuid(), NEW.organization_id, entity, NEW.id,
        entity || '.update', COALESCE(actor_id, NEW.created_by), details
    );
    RETURN NEW;
END;
$$;

-- Triggers run without the caller holding EXECUTE, so no client role needs it.
REVOKE ALL ON FUNCTION public.aeos_audit_assessment_record() FROM PUBLIC, anon, authenticated;

CREATE TRIGGER assessments_audit_insert
AFTER INSERT ON public.assessments
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_assessment_record('assessment');

CREATE TRIGGER assessments_audit_update
AFTER UPDATE ON public.assessments
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_assessment_record('assessment');

CREATE TRIGGER assessment_results_audit_insert
AFTER INSERT ON public.assessment_results
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_assessment_record('assessment_result');

CREATE TRIGGER assessment_results_audit_update
AFTER UPDATE ON public.assessment_results
FOR EACH ROW
EXECUTE FUNCTION public.aeos_audit_assessment_record('assessment_result');
