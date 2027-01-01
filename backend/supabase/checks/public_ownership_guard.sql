-- G1-F3: reject public objects that could inherit Supabase-managed
-- administrative-role defaults. Read-only; no role/grant or schema writes.
-- Run with psql -X -v ON_ERROR_STOP=1 against the exact target database.
DO $aeos_public_ownership$
DECLARE
    table_count bigint;
    routine_count bigint;
    violations text;
BEGIN
    WITH public_objects AS (
        SELECT 'relation' AS kind,
               pg_catalog.format('%I.%I', n.nspname, c.relname) AS object_name,
               pg_catalog.pg_get_userbyid(c.relowner)::text AS owner
        FROM pg_catalog.pg_class AS c
        JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind IN ('r', 'p', 'f', 'm')
        UNION ALL
        SELECT 'routine' AS kind,
               pg_catalog.format('%I.%I(%s)', n.nspname, p.proname,
                                 pg_catalog.pg_get_function_identity_arguments(p.oid)) AS object_name,
               pg_catalog.pg_get_userbyid(p.proowner)::text AS owner
        FROM pg_catalog.pg_proc AS p
        JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
    )
    SELECT count(*) FILTER (WHERE kind = 'relation'),
           count(*) FILTER (WHERE kind = 'routine'),
           pg_catalog.string_agg(
               pg_catalog.format('%s %s owned by %s', kind, object_name, owner),
               '; ' ORDER BY kind, object_name
           ) FILTER (WHERE owner IS DISTINCT FROM 'postgres')
    INTO table_count, routine_count, violations
    FROM public_objects;

    IF table_count = 0 OR routine_count = 0 THEN
        RAISE EXCEPTION USING
            ERRCODE = '23514',
            MESSAGE = 'AEOS F3 ownership gate: empty or incomplete public schema';
    END IF;
    IF violations IS NOT NULL THEN
        RAISE EXCEPTION USING
            ERRCODE = '23514',
            MESSAGE = 'AEOS F3 ownership gate: non-postgres public object',
            DETAIL = violations;
    END IF;
END
$aeos_public_ownership$;
