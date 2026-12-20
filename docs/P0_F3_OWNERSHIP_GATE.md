# P0 F3 ownership gate

The candidate's Stage A security record identifies Supabase's managed
`supabase_admin` default ACLs as a remaining risk (F3). These grants must not
be changed by AEOS. This guard rejects public relations and routines not
owned by `postgres`, rather than silently accepting an exception.

## Required validation

Run after migrations and before hosted cross-tenant tests and each release:
```bash
# Use an existing approved libpq service profile for the isolated project.
# Verify the destination first; do not print credentials or put them in git.
PGSERVICE=aeos_isolated psql -X -v ON_ERROR_STOP=1 \
  -f backend/supabase/checks/public_ownership_guard.sql
```

The same SQL is executed by the required PostgreSQL 16 and 17 RLS suite.
The positive case runs against the migrated scratch database; the two
negative cases create temporary test objects in that scratch database,
transfer them to an existing non-postgres test role, expect SQLSTATE
23514, then roll the transaction back. Never run the negative DDL cases
on hosted Supabase.

If psql is unavailable, run the exact SQL using approved read-only
Supabase SQL execution on the verified project, and record the result.
Do not substitute a successful local test for a hosted result.
A failed check blocks release; an unavailable check is BLOCKED. Re-run
after further schema changes. This is a release-time guard, not a permanent
DDL prevention mechanism; it does not remove the managed defaults or
independently prove tenant isolation. The remaining required live RLS,
authentication, grants and policy checks are unchanged.
