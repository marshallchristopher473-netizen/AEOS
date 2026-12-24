"""Executed proof that the AEOS RLS migrations enforce tenant isolation.

WHAT THIS FILE IS FOR
---------------------
Every other RLS test in this suite asserts against the *text* of the migration
files (`test_security_artifacts.py` string-matches, `test_fk_relationship_rls.py`
regex-parses). Those cannot detect a policy that fails to parse, fails to apply,
or fails to deny. This module closes that gap: it runs 001 -> 002 -> 003 against a
real PostgreSQL server, seeds two synthetic organizations, and attempts real
cross-tenant SELECT / INSERT / UPDATE / DELETE as an authenticated member of
organization A against organization B's rows.

NO REAL DATA. Every row is synthetic and generated in this file.

NEGATIVE CONTROL
----------------
`TestNegativeControl` disables the specific RLS protection under test and proves
the same attack then succeeds. Without it, a green suite would be indistinguishable
from a suite that silently tests nothing. If those tests ever stop observing a
breach with RLS off, this module has itself become vacuous.

SCOPE (deliberately bounded)
----------------------------
This measures the direct-database / PostgREST boundary, which is what RLS governs.
It does NOT measure the FastAPI request path: the backend connects with the
service-role client, which carries BYPASSRLS, so RLS never constrains application
traffic today. That is documented in the header of 002_tenant_rls.sql and is a
separate question from the one this file answers.

RUNNING LOCALLY
---------------
    export AEOS_TEST_DATABASE_URL=postgresql://postgres@localhost:5432/postgres
    python -m pytest tests/test_rls_enforcement.py -v

Without AEOS_TEST_DATABASE_URL these tests SKIP, so the existing suite is
unaffected on machines with no database.
"""

import os
import uuid
from pathlib import Path

import pytest

REQUIRED = os.environ.get("AEOS_REQUIRE_RLS_TESTS") == "1"
DATABASE_URL = os.environ.get("AEOS_TEST_DATABASE_URL")

# A security test that silently skips is worse than no test: CI stays green while
# proving nothing. In the dedicated CI job AEOS_REQUIRE_RLS_TESTS=1 turns a
# missing/unreachable database into a hard collection error instead of a skip.
#
# ORDERING IS PART OF THE CONTRACT. This guard MUST run before any module-level
# skip. `pytest.importorskip("psycopg")` previously sat above it, so with
# psycopg absent the whole module skipped at exit code 0 even under
# AEOS_REQUIRE_RLS_TESTS=1 — required mode reported success having executed
# nothing. Both required-mode failure causes are therefore checked here first,
# and only then is the import allowed to skip.
if REQUIRED and not DATABASE_URL:
    raise RuntimeError(
        "AEOS_REQUIRE_RLS_TESTS=1 but AEOS_TEST_DATABASE_URL is unset. "
        "The RLS enforcement tests would have skipped silently."
    )

if REQUIRED:
    # Hard import: in required mode a missing driver is a failure, never a skip.
    import psycopg
else:
    # Outside required mode a machine without the driver may still skip.
    psycopg = pytest.importorskip(
        "psycopg", reason="psycopg is required for RLS enforcement tests"
    )

from psycopg.conninfo import conninfo_to_dict, make_conninfo  # noqa: E402


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = BACKEND_DIR / "supabase" / "migrations"
SHIM_SQL = Path(__file__).resolve().parent / "sql" / "supabase_shim.sql"
PUBLIC_OWNERSHIP_GUARD_SQL = BACKEND_DIR / "supabase" / "checks" / "public_ownership_guard.sql"

MIGRATIONS = (
    "001_initial_schema.sql",
    "002_tenant_rls.sql",
    "003_fk_relationship_hardening.sql",
    "004_org_lifecycle_and_write_authority.sql",
    "005_revoke_rls_blind_table_privileges.sql",
    "006_ai_feedback_drafts.sql",
    "007_ai_feedback_draft_ownership.sql",
    "008_revoke_maintain_and_anon_function_execute.sql",
    "009_primary_key_defaults.sql",
    "010_intervention_plan_audit.sql",
    "011_assessment_audit.sql",
    "012_result_checks_and_delete_audit.sql",
)

# Set in CI to the PostgreSQL major version the job's service runs, so a job
# meant to exercise PostgreSQL 17 cannot pass while quietly running 16.
EXPECTED_SERVER_MAJOR = os.environ.get("AEOS_EXPECT_PG_MAJOR")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="AEOS_TEST_DATABASE_URL is not set; RLS enforcement tests require PostgreSQL",
)


# Synthetic tenants, in a UUID namespace deliberately disjoint from the demo
# rows that 001_initial_schema.sql seeds (organization 11111111-...). Those
# seeded rows are left in place and act as a third tenant that must remain
# invisible to both synthetic organizations.
ORG_A = "0aaa0000-0000-4000-8000-000000000001"
ORG_B = "0bbb0000-0000-4000-8000-000000000002"
SCHOOL_A = "0aaa0000-0000-4000-8000-000000000003"
SCHOOL_B = "0bbb0000-0000-4000-8000-000000000004"
USER_A = "0aaa0000-0000-4000-8000-000000000005"
USER_B = "0bbb0000-0000-4000-8000-000000000006"
# auth.uid() returns UUID, so the authenticated subject must be UUID-shaped.
AUTH_A = "0aaa0000-0000-4000-8000-000000000007"
AUTH_B = "0bbb0000-0000-4000-8000-000000000008"
# Second teacher and an admin, both in organization A, for the peer-access and
# delete-authority cases (M2).
PEER_A = "0aaa0000-0000-4000-8000-000000000010"
AUTH_PEER_A = "0aaa0000-0000-4000-8000-000000000011"
ADMIN_A = "0aaa0000-0000-4000-8000-000000000012"
AUTH_ADMIN_A = "0aaa0000-0000-4000-8000-000000000013"
SUPPORT_A = "0aaa0000-0000-4000-8000-000000000014"
AUTH_SUPPORT_A = "0aaa0000-0000-4000-8000-000000000015"
# A student created by the peer teacher, not by USER_A.
STUDENT_PEER = "0aaa0000-0000-4000-8000-000000000016"
# A student in organization A with NO school. `students_update`'s WITH CHECK is
# `aeos_can_write_org(...) AND (school_id IS NULL OR <school belongs to org>)`,
# so a NULL school_id satisfies the second conjunct vacuously and leaves
# `aeos_can_write_org` as the only control on that write path. That is exactly
# the condition M09 removes, so this row is what makes the mutation observable.
STUDENT_A_NO_SCHOOL = "0aaa0000-0000-4000-8000-000000000019"
STUDENT_A = "0aaa0000-0000-4000-8000-000000000009"
STUDENT_B = "0bbb0000-0000-4000-8000-00000000000a"
ASSESSMENT_A = "0aaa0000-0000-4000-8000-00000000000b"
ASSESSMENT_B = "0bbb0000-0000-4000-8000-00000000000c"
PLAN_A = "0aaa0000-0000-4000-8000-00000000000d"
PLAN_B = "0bbb0000-0000-4000-8000-00000000000e"
RESULT_A = "0aaa0000-0000-4000-8000-000000000017"
RESULT_B = "0bbb0000-0000-4000-8000-000000000018"
# Seeded by 001_initial_schema.sql.
ORG_DEMO = "11111111-1111-4111-8111-111111111111"


SEED_SQL = f"""
INSERT INTO public.organizations (id, name, type, status) VALUES
    ('{ORG_A}', 'Synthetic Org A', 'district', 'active'),
    ('{ORG_B}', 'Synthetic Org B', 'district', 'active');

INSERT INTO public.schools (id, organization_id, name, status) VALUES
    ('{SCHOOL_A}', '{ORG_A}', 'Synthetic School A', 'active'),
    ('{SCHOOL_B}', '{ORG_B}', 'Synthetic School B', 'active');

INSERT INTO public.users
    (id, organization_id, auth_user_id, email, full_name, role, status) VALUES
    ('{USER_A}', '{ORG_A}', '{AUTH_A}', 'teacher-a@synthetic.test', 'Teacher A', 'teacher', 'active'),
    ('{PEER_A}', '{ORG_A}', '{AUTH_PEER_A}', 'peer-a@synthetic.test', 'Peer A', 'teacher', 'active'),
    ('{ADMIN_A}', '{ORG_A}', '{AUTH_ADMIN_A}', 'admin-a@synthetic.test', 'Admin A', 'admin', 'active'),
    ('{SUPPORT_A}', '{ORG_A}', '{AUTH_SUPPORT_A}', 'support-a@synthetic.test', 'Support A', 'support', 'active'),
    ('{USER_B}', '{ORG_B}', '{AUTH_B}', 'teacher-b@synthetic.test', 'Teacher B', 'teacher', 'active');

INSERT INTO public.students
    (id, organization_id, school_id, first_name, last_name, grade_level, status, created_by) VALUES
    ('{STUDENT_A}', '{ORG_A}', '{SCHOOL_A}', 'Ada', 'Synthetic', '6', 'active', '{USER_A}'),
    ('{STUDENT_PEER}', '{ORG_A}', '{SCHOOL_A}', 'Grace', 'Synthetic', '6', 'active', '{PEER_A}'),
    ('{STUDENT_A_NO_SCHOOL}', '{ORG_A}', NULL, 'Noether', 'Synthetic', '6', 'active', '{USER_A}'),
    ('{STUDENT_B}', '{ORG_B}', '{SCHOOL_B}', 'Blaise', 'Synthetic', '7', 'active', '{USER_B}');

INSERT INTO public.assessments
    (id, organization_id, student_id, created_by, title, assessment_type, status) VALUES
    ('{ASSESSMENT_A}', '{ORG_A}', '{STUDENT_A}', '{USER_A}', 'Org A Assessment', 'ela', 'draft'),
    ('{ASSESSMENT_B}', '{ORG_B}', '{STUDENT_B}', '{USER_B}', 'Org B Assessment', 'ela', 'draft');

INSERT INTO public.intervention_plans
    (id, organization_id, student_id, assessment_id, created_by, title, status) VALUES
    ('{PLAN_A}', '{ORG_A}', '{STUDENT_A}', '{ASSESSMENT_A}', '{USER_A}', 'Org A Plan', 'draft'),
    ('{PLAN_B}', '{ORG_B}', '{STUDENT_B}', '{ASSESSMENT_B}', '{USER_B}', 'Org B Plan', 'draft');

INSERT INTO public.assessment_results
    (id, organization_id, assessment_id, student_id, created_by, summary, status) VALUES
    ('{RESULT_A}', '{ORG_A}', '{ASSESSMENT_A}', '{STUDENT_A}', '{USER_A}', 'Org A Result', 'draft'),
    ('{RESULT_B}', '{ORG_B}', '{ASSESSMENT_B}', '{STUDENT_B}', '{USER_B}', 'Org B Result', 'draft');
"""


@pytest.fixture(scope="session")
def migrated_database():
    """Apply shim + 001 -> 002 -> 003 to a scratch database, then seed two tenants.

    Migration failure surfaces here as a hard error, which is itself the first
    thing this module is meant to detect.
    """
    admin_url = DATABASE_URL
    db_name = f"aeos_rls_{uuid.uuid4().hex[:12]}"

    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{db_name}"')

    target_url = _swap_database(admin_url, db_name)

    try:
        with psycopg.connect(target_url, autocommit=True) as conn:
            conn.execute(SHIM_SQL.read_text())

            for migration in MIGRATIONS:
                path = MIGRATIONS_DIR / migration
                assert path.exists(), f"missing migration: {path}"
                conn.execute(path.read_text())

            # Table privileges come from the shim's ALTER DEFAULT PRIVILEGES,
            # applied as each migration creates its tables — which is exactly
            # when Supabase grants them. There is deliberately no blanket
            # `GRANT ALL ON ALL TABLES` here any more: run once after all the
            # migrations, it re-granted whatever a migration had revoked
            # (005), so the suite tested a privilege state production never
            # has. `test_authenticated_keeps_every_dml_grant_rls_governs`
            # proves the DML grants the RLS tests rely on are still present.
            conn.execute(
                "GRANT ALL ON ALL SEQUENCES IN SCHEMA public "
                "TO anon, authenticated, service_role"
            )

            conn.execute(SEED_SQL)

        yield target_url
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (db_name,),
            )
            conn.execute(f'DROP DATABASE IF EXISTS "{db_name}"')


def _swap_database(url, db_name):
    """Re-point a connection string at a different database.

    Uses psycopg's own conninfo parser rather than string surgery so that URLs
    carrying query parameters (``?host=/tmp&port=5432``) and keyword-form DSNs
    are both handled correctly.
    """
    params = conninfo_to_dict(url)
    params["dbname"] = db_name
    return make_conninfo(**params)


@pytest.fixture
def admin_conn(migrated_database):
    """Privileged connection (BYPASSRLS), used only for setup and assertions.

    `lock_timeout` matters: the negative control takes an ACCESS EXCLUSIVE lock
    via ALTER TABLE, which blocks behind any open reader transaction. Without a
    timeout that contention hangs the CI job forever instead of failing.
    """
    with psycopg.connect(migrated_database, autocommit=True) as conn:
        conn.execute("SET lock_timeout = '10s'")
        yield conn


@pytest.fixture
def as_org_a(migrated_database):
    """Connection acting as an authenticated member of organization A.

    `SET ROLE authenticated` drops the session's BYPASSRLS, and
    `request.jwt.claims` is the same GUC PostgREST populates from a verified
    JWT, so `auth.uid()` resolves exactly as it does in production.
    """
    with psycopg.connect(migrated_database) as conn:
        _become(conn, AUTH_A)
        yield conn


@pytest.fixture
def as_org_a_peer(migrated_database):
    """A second teacher in organization A who did not create STUDENT_A."""
    with psycopg.connect(migrated_database) as conn:
        _become(conn, AUTH_PEER_A)
        yield conn


@pytest.fixture
def as_org_a_admin(migrated_database):
    """An admin in organization A."""
    with psycopg.connect(migrated_database) as conn:
        _become(conn, AUTH_ADMIN_A)
        yield conn


@pytest.fixture
def as_org_a_support(migrated_database):
    """A support-role member of organization A (read-only by policy)."""
    with psycopg.connect(migrated_database) as conn:
        _become(conn, AUTH_SUPPORT_A)
        yield conn


@pytest.fixture
def as_org_b(migrated_database):
    """An authenticated teacher in organization B, attacking organization A."""
    with psycopg.connect(migrated_database) as conn:
        _become(conn, AUTH_B)
        yield conn


@pytest.fixture
def suspended_org_a(admin_conn, as_org_a):
    """Suspend organization A for the duration of one test."""
    as_org_a.rollback()
    admin_conn.execute(
        "UPDATE public.organizations SET status = 'suspended' WHERE id = %s", (ORG_A,)
    )
    try:
        yield
    finally:
        as_org_a.rollback()
        admin_conn.execute(
            "UPDATE public.organizations SET status = 'active' WHERE id = %s", (ORG_A,)
        )


def _become(conn, auth_user_id):
    """Assume the `authenticated` role and inject a verified JWT subject.

    Applied in autocommit so both settings are session-level. This matters:
    `SET ROLE` is transactional, so if it were applied inside the test's
    transaction, any later `rollback()` would silently revert the session to
    the superuser that opened the connection — which holds BYPASSRLS. Tests
    would then run as `postgres` and pass regardless of what the policies say.
    """
    previous = conn.autocommit
    conn.autocommit = True
    try:
        conn.execute("SET ROLE authenticated")
        conn.execute(
            "SELECT set_config('request.jwt.claims', %s, false)",
            (f'{{"sub": "{auth_user_id}", "role": "authenticated"}}',),
        )
    finally:
        conn.autocommit = previous


# ---------------------------------------------------------------------------
# Preconditions: prove the environment is the one we think it is.
# ---------------------------------------------------------------------------


class TestEnvironmentPreconditions:
    def test_migrations_apply_cleanly_and_create_expected_tables(self, admin_conn):
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            )
            names = {row[0] for row in cur.fetchall()}

        for expected in (
            "organizations",
            "schools",
            "users",
            "students",
            "assessments",
            "intervention_plans",
            "assessment_results",
        ):
            assert expected in names, f"{expected} was not created by the migrations"

    def test_f3_public_ownership_guard_accepts_migrated_schema(self, admin_conn):
        admin_conn.execute(PUBLIC_OWNERSHIP_GUARD_SQL.read_text())

    @pytest.mark.parametrize(
        "create_sql, owner_sql, object_name",
        (
            (
                "CREATE TABLE public.aeos_f3_wrong_owner (id integer)",
                "ALTER TABLE public.aeos_f3_wrong_owner OWNER TO authenticated",
                "public.aeos_f3_wrong_owner",
            ),
            (
                "CREATE FUNCTION public.aeos_f3_wrong_owner() RETURNS integer "
                "LANGUAGE sql AS 'SELECT 1'",
                "ALTER FUNCTION public.aeos_f3_wrong_owner() OWNER TO authenticated",
                "public.aeos_f3_wrong_owner()",
            ),
        ),
    )
    def test_f3_public_ownership_guard_rejects_foreign_owner(
        self, migrated_database, create_sql, owner_sql, object_name
    ):
        # This fixture is a fresh scratch database created by the existing test
        # harness. Never run this ownership-transfer control on hosted Supabase.
        # The existing local authenticated role represents any non-postgres owner.
        with psycopg.connect(migrated_database) as conn:
            try:
                conn.execute(create_sql)
                conn.execute(owner_sql)
                with pytest.raises(
                    psycopg.errors.CheckViolation,
                    match="AEOS F3 ownership gate: non-postgres public object",
                ) as rejected:
                    conn.execute(PUBLIC_OWNERSHIP_GUARD_SQL.read_text())
                detail = rejected.value.diag.message_detail or ""
                assert object_name + " owned by authenticated" in detail
            finally:
                # No persistent object, role, privilege or fixture changes.
                conn.rollback()

    def test_rls_is_enabled_and_forced_on_tenant_tables(self, admin_conn):
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT relname, relrowsecurity, relforcerowsecurity "
                "FROM pg_class WHERE relnamespace = 'public'::regnamespace "
                "AND relname = ANY(%s)",
                (["students", "assessments", "intervention_plans", "assessment_results"],),
            )
            rows = cur.fetchall()

        assert rows, "expected tenant tables to exist"
        for relname, enabled, forced in rows:
            assert enabled, f"RLS not ENABLED on {relname}"
            assert forced, f"RLS not FORCED on {relname}"

    def test_policies_were_actually_created(self, admin_conn):
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM pg_policies WHERE schemaname = 'public'"
            )
            (count,) = cur.fetchone()
        assert count > 0, "no RLS policies exist despite migrations having run"

    def test_helper_owner_bypasses_rls_as_supabase_postgres_does(self, admin_conn):
        """The aeos_* helpers are SECURITY DEFINER and read public.users, which
        has FORCE RLS. They can only return rows because their owner bypasses
        RLS. Assert that precondition rather than relying on it silently."""
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT r.rolbypassrls, p.prosecdef "
                "FROM pg_proc p JOIN pg_roles r ON r.oid = p.proowner "
                "WHERE p.proname = 'aeos_has_org_access'"
            )
            row = cur.fetchone()
        assert row is not None, "aeos_has_org_access was not created"
        bypassrls, security_definer = row
        assert security_definer, "aeos_has_org_access must be SECURITY DEFINER"
        assert bypassrls, "helper owner must hold BYPASSRLS (matches Supabase `postgres`)"

    def test_authenticated_role_holds_table_grants(self, admin_conn):
        """If `authenticated` lacked GRANTs, every cross-tenant test below would
        pass with a permission error instead of an RLS denial."""
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT has_table_privilege('authenticated', 'public.students', %s)",
                ("SELECT",),
            )
            (can_select,) = cur.fetchone()
            cur.execute(
                "SELECT has_table_privilege('authenticated', 'public.students', %s)",
                ("DELETE",),
            )
            (can_delete,) = cur.fetchone()

        assert can_select, "authenticated must hold SELECT for RLS to be the control under test"
        assert can_delete, "authenticated must hold DELETE for RLS to be the control under test"

    def test_authenticated_session_does_not_bypass_rls(self, as_org_a):
        with as_org_a.cursor() as cur:
            cur.execute("SELECT current_user")
            (who,) = cur.fetchone()
            cur.execute("SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user")
            (bypass,) = cur.fetchone()
        assert who == "authenticated"
        assert not bypass, "authenticated must not hold BYPASSRLS"

    def test_identity_survives_rollback(self, as_org_a):
        """Guard the guard: `SET ROLE` is transactional, so an identity applied
        inside a transaction would silently revert to the superuser on rollback
        and every later assertion would run with BYPASSRLS."""
        as_org_a.rollback()
        with as_org_a.cursor() as cur:
            cur.execute("SELECT current_user, auth.uid()::text")
            who, subject = cur.fetchone()
        assert who == "authenticated", f"identity lost after rollback: {who}"
        assert subject == AUTH_A, "JWT subject lost after rollback"

    def test_auth_uid_resolves_the_injected_subject(self, as_org_a):
        with as_org_a.cursor() as cur:
            cur.execute("SELECT auth.uid()::text")
            (subject,) = cur.fetchone()
        assert subject == AUTH_A


# ---------------------------------------------------------------------------
# Cross-tenant denial, executed through the database.
# ---------------------------------------------------------------------------


class TestCrossTenantSelectDenial:
    @pytest.mark.parametrize(
        "table,foreign_id",
        [
            ("students", STUDENT_B),
            ("assessments", ASSESSMENT_B),
            ("intervention_plans", PLAN_B),
            ("assessment_results", RESULT_B),
        ],
    )
    def test_foreign_tenant_row_is_invisible(self, as_org_a, table, foreign_id):
        with as_org_a.cursor() as cur:
            cur.execute(f"SELECT id FROM public.{table} WHERE id = %s", (foreign_id,))
            assert cur.fetchall() == [], f"org A could read org B row in {table}"

    @pytest.mark.parametrize(
        "table,own_id",
        [
            ("students", STUDENT_A),
            ("assessments", ASSESSMENT_A),
            ("intervention_plans", PLAN_A),
        ],
    )
    def test_own_tenant_row_remains_visible(self, as_org_a, table, own_id):
        """Guards against a policy that denies everything, which would make the
        denial tests above pass while breaking the product."""
        with as_org_a.cursor() as cur:
            cur.execute(f"SELECT id FROM public.{table} WHERE id = %s", (own_id,))
            assert len(cur.fetchall()) == 1, f"org A cannot read its own {table} row"

    @pytest.mark.parametrize(
        "table",
        ["students", "assessments", "intervention_plans", "assessment_results"],
    )
    def test_unfiltered_scan_returns_only_own_tenant(self, as_org_a, table):
        """An unscoped `SELECT *` is the realistic exfiltration attempt."""
        with as_org_a.cursor() as cur:
            cur.execute(f"SELECT organization_id::text FROM public.{table}")
            orgs = {row[0] for row in cur.fetchall()}
        assert orgs == {ORG_A}, f"unfiltered scan of {table} leaked: {orgs}"


class TestCrossTenantInsertDenial:
    def test_insert_into_foreign_tenant_is_rejected(self, as_org_a):
        new_id = str(uuid.uuid4())
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.students "
                    "(id, organization_id, school_id, first_name, last_name, "
                    " grade_level, status, created_by) "
                    "VALUES (%s, %s, %s, 'Mallory', 'Injected', '8', 'active', %s)",
                    (new_id, ORG_B, SCHOOL_B, USER_B),
                )
        as_org_a.rollback()

    def test_insert_claiming_foreign_creator_is_rejected(self, as_org_a):
        """Tenant correct, actor spoofed: `created_by` must belong to the caller."""
        new_id = str(uuid.uuid4())
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.students "
                    "(id, organization_id, school_id, first_name, last_name, "
                    " grade_level, status, created_by) "
                    "VALUES (%s, %s, %s, 'Mallory', 'Spoofed', '8', 'active', %s)",
                    (new_id, ORG_A, SCHOOL_A, USER_B),
                )
        as_org_a.rollback()

    def test_assessment_cannot_reference_foreign_tenant_student(self, as_org_a):
        """FK smuggling: own org on the row, foreign org's student underneath.
        This is the bypass class 003_fk_relationship_hardening.sql exists to close."""
        new_id = str(uuid.uuid4())
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.assessments "
                    "(id, organization_id, student_id, created_by, title, "
                    " assessment_type, status) "
                    "VALUES (%s, %s, %s, %s, 'Smuggled', 'ela', 'draft')",
                    (new_id, ORG_A, STUDENT_B, USER_A),
                )
        as_org_a.rollback()

    def test_legitimate_insert_still_succeeds(self, as_org_a):
        """Proves the INSERT policies are not simply denying everything."""
        new_id = str(uuid.uuid4())
        with as_org_a.cursor() as cur:
            cur.execute(
                "INSERT INTO public.students "
                "(id, organization_id, school_id, first_name, last_name, "
                " grade_level, status, created_by) "
                "VALUES (%s, %s, %s, 'Grace', 'Legitimate', '6', 'active', %s)",
                (new_id, ORG_A, SCHOOL_A, USER_A),
            )
        as_org_a.rollback()


class TestCrossTenantUpdateDenial:
    @pytest.mark.parametrize(
        "table,foreign_id,column",
        [
            ("students", STUDENT_B, "last_name"),
            ("assessments", ASSESSMENT_B, "title"),
            ("intervention_plans", PLAN_B, "title"),
            ("assessment_results", RESULT_B, "summary"),
        ],
    )
    def test_update_of_foreign_row_affects_nothing(
        self, as_org_a, admin_conn, table, foreign_id, column
    ):
        with as_org_a.cursor() as cur:
            cur.execute(
                f"UPDATE public.{table} SET {column} = 'TAMPERED' WHERE id = %s",
                (foreign_id,),
            )
            assert cur.rowcount == 0, f"org A updated org B row in {table}"
        as_org_a.commit()

        with admin_conn.cursor() as cur:
            cur.execute(f"SELECT {column} FROM public.{table} WHERE id = %s", (foreign_id,))
            (value,) = cur.fetchone()
        assert value != "TAMPERED", f"org B row in {table} was modified"

    def test_update_cannot_move_own_row_into_foreign_tenant(self, as_org_a):
        """Tenant reassignment: taking a row you own and pushing it to org B."""
        with as_org_a.cursor() as cur:
            with pytest.raises(
                (psycopg.errors.InsufficientPrivilege, psycopg.errors.RaiseException)
            ):
                cur.execute(
                    "UPDATE public.students SET organization_id = %s WHERE id = %s",
                    (ORG_B, STUDENT_A),
                )
        as_org_a.rollback()


class TestCrossTenantDeleteDenial:
    @pytest.mark.parametrize(
        "table,foreign_id",
        [
            ("intervention_plans", PLAN_B),
            ("assessments", ASSESSMENT_B),
            ("students", STUDENT_B),
        ],
    )
    def test_delete_of_foreign_row_affects_nothing(
        self, as_org_a, admin_conn, table, foreign_id
    ):
        with as_org_a.cursor() as cur:
            cur.execute(f"DELETE FROM public.{table} WHERE id = %s", (foreign_id,))
            assert cur.rowcount == 0, f"org A deleted org B row in {table}"
        as_org_a.commit()

        with admin_conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM public.{table} WHERE id = %s", (foreign_id,))
            (count,) = cur.fetchone()
        assert count == 1, f"org B row in {table} no longer exists"


# ---------------------------------------------------------------------------
# Scope of the authorization contract: ORGANIZATION-level, not school-level.
# ---------------------------------------------------------------------------


class TestAuthorizationContractScope:
    """Pin the tenancy boundary so a future narrowing or widening is visible.

    `AuthenticatedActor` carries no school, no route filters by school, and
    `schools_select` is scoped by `aeos_has_org_access(organization_id)`.
    `school_id` participates in policies only as an FK integrity constraint
    *within* the tenant (`related_school.organization_id =
    students.organization_id`), never as an isolation boundary.

    These tests assert that contract rather than a stronger one the system
    does not implement. If per-school scoping is ever required, that is a
    product decision and these tests should change with it.
    """

    def test_school_is_not_an_isolation_boundary_within_a_tenant(
        self, as_org_a, admin_conn
    ):
        """A second school in the same organization stays visible: the boundary
        is the organization, not the school."""
        other_school = str(uuid.uuid4())
        admin_conn.execute(
            "INSERT INTO public.schools (id, organization_id, name, status) "
            "VALUES (%s, %s, 'Second School A', 'active')",
            (other_school, ORG_A),
        )
        try:
            with as_org_a.cursor() as cur:
                cur.execute("SELECT count(*) FROM public.schools")
                (visible,) = cur.fetchone()
            assert visible == 2, (
                "expected both organization-A schools to be visible; the contract "
                "is organization-level, not school-level"
            )
        finally:
            as_org_a.rollback()
            admin_conn.execute(
                "DELETE FROM public.schools WHERE id = %s", (other_school,)
            )

    def test_foreign_tenant_school_is_invisible(self, as_org_a):
        """School isolation that IS in the contract: across organizations."""
        with as_org_a.cursor() as cur:
            cur.execute("SELECT id FROM public.schools WHERE id = %s", (SCHOOL_B,))
            assert cur.fetchall() == [], "organization A could read organization B's school"

    def test_student_cannot_be_attached_to_foreign_tenant_school(self, as_org_a):
        """school_id is constrained to the acting tenant on write."""
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.students "
                    "(id, organization_id, school_id, first_name, last_name, "
                    " grade_level, status, created_by) "
                    "VALUES (%s, %s, %s, 'Cross', 'School', '8', 'active', %s)",
                    (str(uuid.uuid4()), ORG_A, SCHOOL_B, USER_A),
                )
        as_org_a.rollback()


# ---------------------------------------------------------------------------
# M1 — organization lifecycle. Suspension must contain, immediately.
# ---------------------------------------------------------------------------


class TestOrganizationLifecycle:
    def test_suspended_organization_cannot_read(self, as_org_a, suspended_org_a):
        with as_org_a.cursor() as cur:
            cur.execute("SELECT count(*) FROM public.students")
            (visible,) = cur.fetchone()
        assert visible == 0, "suspended organization could still read its students"

    def test_suspended_organization_cannot_write(self, as_org_a, suspended_org_a):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.students "
                    "(id, organization_id, school_id, first_name, last_name, "
                    " grade_level, status, created_by) "
                    "VALUES (%s, %s, %s, 'Sus', 'Pended', '8', 'active', %s)",
                    (str(uuid.uuid4()), ORG_A, SCHOOL_A, USER_A),
                )
        as_org_a.rollback()

    def test_suspended_organization_cannot_update(self, as_org_a, suspended_org_a):
        """Distinct from the INSERT case above, and not implied by it.

        `students_insert` is protected by BOTH `aeos_can_write_org` and
        `aeos_is_current_actor_for_org`, so the INSERT test still passes if only
        one of them loses its organization-active condition. Every `*_update`
        policy (004) relies on `aeos_can_write_org` alone, so UPDATE is the
        operation that actually pins that helper. The mutation suite found this
        gap: `aeos_can_write_org stops requiring an ACTIVE organization` was
        undetected until this test existed.
        """
        with as_org_a.cursor() as cur:
            cur.execute(
                "UPDATE public.students SET last_name = 'Suspended' WHERE id = %s",
                (STUDENT_A,),
            )
            assert cur.rowcount == 0, "suspended organization could still update"
        as_org_a.rollback()

    def test_suspended_organization_cannot_update_without_a_where_clause(
        self, as_org_a, admin_conn, suspended_org_a
    ):
        """M09 kill: the WHERE-less UPDATE shape, which no other test covers.

        Every other UPDATE probe in this file carries a `WHERE` clause. That
        matters more than it looks: PostgreSQL applies a table's SELECT policy
        to an UPDATE only when the statement has to locate rows — i.e. when it
        carries `WHERE` or `RETURNING`. A bare `UPDATE students SET ...` never
        consults the SELECT policy, so `aeos_has_org_access` (which is NOT
        mutated by M09) never gets a chance to deny it, and `students_update`'s
        `USING` clause stands alone:

            USING (public.aeos_can_write_org(students.organization_id))

        With `aeos_can_write_org` no longer requiring an ACTIVE organization,
        and with `WITH CHECK`'s school conjunct satisfied vacuously by
        STUDENT_A_NO_SCHOOL, nothing on that path carries the suspension
        condition. The mutant then writes to a suspended tenant's row.

        This is the test that makes M09 non-equivalent. It was the gap that let
        `aeos_can_write_org stops requiring an ACTIVE organization` be
        classified EQUIVALENT: the equivalence proof's 20 probes all used
        `WHERE`, so all 20 were masked by the SELECT policy.

        Asserted behaviourally, in two independent ways:
          * the statement must affect zero rows, and
          * the value in the database must be unchanged afterwards, read back
            on the privileged connection because the suspended actor cannot
            see its own rows.
        """
        before = admin_conn.execute(
            "SELECT first_name FROM public.students WHERE id = %s",
            (STUDENT_A_NO_SCHOOL,),
        ).fetchone()[0]
        assert before == "Noether", "fixture drifted; the probe would prove nothing"

        with as_org_a.cursor() as cur:
            # Deliberately no WHERE and no RETURNING.
            cur.execute("UPDATE public.students SET first_name = 'PWNED'")
            affected = cur.rowcount
        as_org_a.commit()

        after = admin_conn.execute(
            "SELECT first_name FROM public.students WHERE id = %s",
            (STUDENT_A_NO_SCHOOL,),
        ).fetchone()[0]

        assert affected == 0, (
            "a WHERE-less UPDATE by a member of a SUSPENDED organization "
            f"affected {affected} row(s)"
        )
        assert after == "Noether", (
            "a WHERE-less UPDATE persisted an unauthorized change against a "
            f"suspended organization: first_name is now {after!r}"
        )

    def test_suspended_organization_cannot_delete_without_a_where_clause(
        self, as_org_a_admin, admin_conn
    ):
        """Companion shape for DELETE, which is gated by `aeos_is_org_admin`.

        Run as an admin so DELETE authority actually exists; suspension is the
        only thing that should stop it. Pins `aeos_is_org_admin`'s
        organization-active condition against the same WHERE-less blind spot.
        """
        as_org_a_admin.rollback()
        admin_conn.execute(
            "UPDATE public.organizations SET status = 'suspended' WHERE id = %s",
            (ORG_A,),
        )
        try:
            with as_org_a_admin.cursor() as cur:
                cur.execute("DELETE FROM public.students")
                affected = cur.rowcount
            as_org_a_admin.commit()

            (remaining,) = admin_conn.execute(
                "SELECT count(*) FROM public.students WHERE organization_id = %s",
                (ORG_A,),
            ).fetchone()
            assert affected == 0, (
                f"a WHERE-less DELETE by a suspended organization's admin "
                f"removed {affected} row(s)"
            )
            assert remaining == 3, (
                f"suspended organization's rows were deleted: {remaining} left"
            )
        finally:
            as_org_a_admin.rollback()
            admin_conn.execute(
                "UPDATE public.organizations SET status = 'active' WHERE id = %s",
                (ORG_A,),
            )

    def test_suspended_organization_admin_cannot_delete(
        self, as_org_a_admin, admin_conn
    ):
        """Suspension must also contain admins, who hold DELETE authority.
        Pins the organization-active condition in `aeos_is_org_admin`."""
        as_org_a_admin.rollback()
        admin_conn.execute(
            "UPDATE public.organizations SET status = 'suspended' WHERE id = %s",
            (ORG_A,),
        )
        try:
            with as_org_a_admin.cursor() as cur:
                cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_A,))
                assert cur.rowcount == 0, "suspended organization's admin could delete"
        finally:
            as_org_a_admin.rollback()
            admin_conn.execute(
                "UPDATE public.organizations SET status = 'active' WHERE id = %s",
                (ORG_A,),
            )

    def test_suspended_organization_cannot_insert_intervention_action(
        self, as_org_a, suspended_org_a
    ):
        """`intervention_actions_insert` is gated SOLELY by `aeos_can_write_org`
        (003), with no actor binding and no row to read. It is therefore the
        only operation that isolates that helper's organization-active
        condition: on UPDATE/DELETE the SELECT policy finds the row first and
        `aeos_has_org_access` masks the result. The table has no API route but
        is reachable directly through PostgREST.
        """
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_org_a.cursor() as cur:
                cur.execute(
                    "INSERT INTO public.intervention_actions "
                    "(id, intervention_plan_id, action_type, description, status) "
                    "VALUES (%s, %s, 'check_in', 'Suspended-org write', 'pending')",
                    (str(uuid.uuid4()), PLAN_A),
                )
        as_org_a.rollback()

    def test_suspended_organization_admin_cannot_insert_school(
        self, as_org_a_admin, admin_conn
    ):
        """`schools_insert` is gated SOLELY by `aeos_is_org_admin`, isolating
        that helper's organization-active condition for the same reason."""
        as_org_a_admin.rollback()
        admin_conn.execute(
            "UPDATE public.organizations SET status = 'suspended' WHERE id = %s",
            (ORG_A,),
        )
        try:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                with as_org_a_admin.cursor() as cur:
                    cur.execute(
                        "INSERT INTO public.schools "
                        "(id, organization_id, name, status) "
                        "VALUES (%s, %s, 'Suspended-org School', 'active')",
                        (str(uuid.uuid4()), ORG_A),
                    )
        finally:
            as_org_a_admin.rollback()
            admin_conn.execute(
                "UPDATE public.organizations SET status = 'active' WHERE id = %s",
                (ORG_A,),
            )

    def test_active_organization_admin_may_insert_school(self, as_org_a_admin):
        """Positive control for the pair above: an active tenant still works."""
        with as_org_a_admin.cursor() as cur:
            cur.execute(
                "INSERT INTO public.schools (id, organization_id, name, status) "
                "VALUES (%s, %s, 'Active School', 'active')",
                (str(uuid.uuid4()), ORG_A),
            )
            assert cur.rowcount == 1, "active organization's admin could not add a school"
        as_org_a_admin.rollback()

    def test_active_organization_still_works(self, as_org_a):
        """Positive control: suspension enforcement must not deny healthy tenants."""
        with as_org_a.cursor() as cur:
            cur.execute("SELECT count(*) FROM public.students")
            (visible,) = cur.fetchone()
        # STUDENT_A, STUDENT_PEER and STUDENT_A_NO_SCHOOL.
        assert visible == 3, "active organization lost access to its own students"

    def test_disabled_member_cannot_read(self, as_org_a, admin_conn):
        as_org_a.rollback()
        admin_conn.execute(
            "UPDATE public.users SET status = 'disabled' WHERE id = %s", (USER_A,)
        )
        try:
            with as_org_a.cursor() as cur:
                cur.execute("SELECT count(*) FROM public.students")
                (visible,) = cur.fetchone()
            assert visible == 0, "disabled member could still read"
        finally:
            as_org_a.rollback()
            admin_conn.execute(
                "UPDATE public.users SET status = 'active' WHERE id = %s", (USER_A,)
            )

    @pytest.mark.parametrize(
        "table", ["organizations", "users", "students", "assessments"]
    )
    def test_anonymous_role_sees_nothing(self, migrated_database, table):
        with psycopg.connect(migrated_database) as conn:
            conn.execute("SET ROLE anon")
            with conn.cursor() as cur:
                cur.execute(f"SELECT count(*) FROM public.{table}")
                (visible,) = cur.fetchone()
            conn.rollback()
        assert visible == 0, f"anon could read public.{table}"


# ---------------------------------------------------------------------------
# M2 — peer access semantics within one tenant.
# UPDATE was creator-gated while DELETE was not; the destructive operation was
# the less restricted one. Updates are now open to same-tenant teachers/admins
# (ownership columns remain immutable) and DELETE is admin-only.
# ---------------------------------------------------------------------------


class TestPeerAccessSemantics:
    def test_teacher_may_update_peers_student(self, as_org_a):
        """A co-teacher must be able to edit a colleague's student record."""
        with as_org_a.cursor() as cur:
            cur.execute(
                "UPDATE public.students SET last_name = 'Edited' WHERE id = %s",
                (STUDENT_PEER,),
            )
            assert cur.rowcount == 1, "teacher could not update a peer's student"
        as_org_a.rollback()

    def test_teacher_may_not_delete_peers_student(self, as_org_a, admin_conn):
        with as_org_a.cursor() as cur:
            cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_PEER,))
            assert cur.rowcount == 0, "teacher deleted a peer's student"
        as_org_a.commit()

        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM public.students WHERE id = %s", (STUDENT_PEER,)
            )
            (surviving,) = cur.fetchone()
        assert surviving == 1, "peer's student no longer exists"

    def test_teacher_may_not_delete_own_student(self, as_org_a):
        """DELETE is admin-only for the MVP, including the creator's own rows."""
        with as_org_a.cursor() as cur:
            cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_A,))
            assert cur.rowcount == 0, "teacher deleted a student"
        as_org_a.rollback()

    def test_admin_may_delete_same_tenant_student(self, as_org_a_admin):
        with as_org_a_admin.cursor() as cur:
            cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_PEER,))
            assert cur.rowcount == 1, "admin could not delete a same-tenant student"
        as_org_a_admin.rollback()

    def test_admin_may_not_delete_foreign_tenant_student(self, as_org_a_admin):
        with as_org_a_admin.cursor() as cur:
            cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_B,))
            assert cur.rowcount == 0, "admin deleted another tenant's student"
        as_org_a_admin.rollback()

    def test_support_may_not_update(self, as_org_a_support):
        with as_org_a_support.cursor() as cur:
            cur.execute(
                "UPDATE public.students SET last_name = 'Edited' WHERE id = %s",
                (STUDENT_A,),
            )
            assert cur.rowcount == 0, "support role updated a student"
        as_org_a_support.rollback()

    def test_ownership_columns_remain_immutable_on_peer_update(self, as_org_a):
        """Opening UPDATE to peers must not open tenant or creator reassignment."""
        with as_org_a.cursor() as cur:
            with pytest.raises(
                (psycopg.errors.InsufficientPrivilege, psycopg.errors.RaiseException)
            ):
                cur.execute(
                    "UPDATE public.students SET created_by = %s WHERE id = %s",
                    (USER_A, STUDENT_PEER),
                )
        as_org_a.rollback()


# ---------------------------------------------------------------------------
# Privileges RLS does not govern: TRUNCATE, TRIGGER, REFERENCES.
# ---------------------------------------------------------------------------


# Every table the migrations create in `public`. Kept explicit so a missing
# table is a visible failure rather than a silently shorter loop.
PUBLIC_TABLES = (
    "ai_feedback_decisions",
    "ai_feedback_drafts",
    "ai_feedback_requests",
    "ai_recommendations",
    "assessment_results",
    "assessments",
    "audit_logs",
    "intervention_actions",
    "intervention_plans",
    "organizations",
    "progress_events",
    "schools",
    "students",
    "users",
)

# Table privileges that row-level security does not govern. RLS applies to
# SELECT, INSERT, UPDATE and DELETE only. TRUNCATE empties a table for every
# tenant at once; TRIGGER lets the holder attach triggers to every tenant's
# writes; REFERENCES lets the holder build constraints over the table. The
# application and PostgREST need none of them, so no client role may hold them.
RLS_BLIND_PRIVILEGES = ("TRUNCATE", "TRIGGER", "REFERENCES")

# Migration 006 tables refuse UPDATE for every role by trigger.
APPEND_ONLY_FEEDBACK_TABLES = ("ai_feedback_decisions", "ai_feedback_drafts", "ai_feedback_requests")
CLIENT_ROLES = ("anon", "authenticated")
DML_PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "DELETE")

# PostgreSQL 17 added MAINTAIN, which hosted Supabase runs: VACUUM, ANALYZE,
# CLUSTER, REINDEX, REFRESH MATERIALIZED VIEW and LOCK TABLE on the whole
# table. Like TRUNCATE it sits outside every policy, and Supabase's
# `GRANT ALL` includes it. PostgreSQL 16 has no such privilege, so it can only
# be checked, and only needs to be, on 17 or later.
MAINTAIN_MIN_SERVER_VERSION = 170000


def _server_version_num(conn):
    return int(conn.execute("SHOW server_version_num").fetchone()[0])


@pytest.fixture(scope="session")
def rls_blind_privileges(migrated_database):
    """RLS_BLIND_PRIVILEGES, plus MAINTAIN on an engine that has it."""
    with psycopg.connect(migrated_database) as conn:
        if _server_version_num(conn) >= MAINTAIN_MIN_SERVER_VERSION:
            return (*RLS_BLIND_PRIVILEGES, "MAINTAIN")
    return RLS_BLIND_PRIVILEGES


class TestPrivilegesRlsDoesNotGovern:
    """Pin the table privileges that sit outside every RLS policy.

    Supabase's standing grant, `GRANT ALL ... TO anon, authenticated`, which
    the shim mirrors, includes TRUNCATE. PostgreSQL does not apply row-level
    security to TRUNCATE, so while that grant stands, any authenticated
    member of any organization can empty every organization's rows in one
    statement, whatever the policies say. Migration 005 revokes it, for
    existing tables and, through the default privileges, for tables created
    later.
    """

    def test_every_public_table_is_covered(self, admin_conn):
        (names,) = admin_conn.execute(
            "SELECT array_agg(tablename::text ORDER BY tablename) "
            "FROM pg_tables WHERE schemaname = 'public'"
        ).fetchone()
        assert tuple(names) == PUBLIC_TABLES, (
            "public tables changed; update PUBLIC_TABLES so the privilege "
            f"checks below cover them: {names}"
        )

    @pytest.mark.parametrize("role", CLIENT_ROLES)
    def test_client_roles_hold_no_rls_blind_privilege(
        self, admin_conn, role, rls_blind_privileges
    ):
        held = [
            f"{table}:{privilege}"
            for table in PUBLIC_TABLES
            for privilege in rls_blind_privileges
            if admin_conn.execute(
                "SELECT has_table_privilege(%s, %s, %s)",
                (role, f"public.{table}", privilege),
            ).fetchone()[0]
        ]
        assert held == [], f"{role} holds privileges RLS does not govern: {held}"

    def test_authenticated_keeps_every_dml_grant_rls_governs(self, admin_conn):
        """Guard against over-revoking: if a DML grant went missing, the RLS
        denial tests would pass on a permission error instead of a policy."""
        missing = [
            f"{table}:{privilege}"
            for table in PUBLIC_TABLES
            for privilege in DML_PRIVILEGES
            if not admin_conn.execute(
                "SELECT has_table_privilege('authenticated', %s, %s)",
                (f"public.{table}", privilege),
            ).fetchone()[0]
        ]
        assert missing == [], f"authenticated lost DML grants: {missing}"

    @pytest.mark.parametrize("table", PUBLIC_TABLES)
    def test_cross_tenant_truncate_is_refused(self, as_org_b, admin_conn, table):
        """Organization B's teacher tries to empty the table, and with it
        organization A's rows. The privilege check runs before any foreign-key
        check, so a refusal here is specifically InsufficientPrivilege."""
        (before,) = admin_conn.execute(f"SELECT count(*) FROM public.{table}").fetchone()

        as_org_b.execute("SET LOCAL lock_timeout = '10s'")
        try:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                as_org_b.execute(f"TRUNCATE public.{table}")
        finally:
            # A connection fixture commits when its block exits normally, so a
            # TRUNCATE that wrongly succeeds must be undone here, before the
            # failure propagates, or it wipes the seed data every later test
            # depends on.
            as_org_b.rollback()

        (after,) = admin_conn.execute(f"SELECT count(*) FROM public.{table}").fetchone()
        assert after == before, f"{table} lost rows to a refused TRUNCATE"

    def test_tables_created_later_do_not_inherit_rls_blind_privileges(
        self, migrated_database, rls_blind_privileges
    ):
        """005 and 008 must also change the default privileges; otherwise the
        next migration's table silently regains TRUNCATE or MAINTAIN."""
        with psycopg.connect(migrated_database) as conn:
            try:
                conn.execute("CREATE TABLE public.aeos_privilege_probe (id int)")
                held = {
                    privilege: conn.execute(
                        "SELECT has_table_privilege("
                        "'authenticated', 'public.aeos_privilege_probe', %s)",
                        (privilege,),
                    ).fetchone()[0]
                    for privilege in (*rls_blind_privileges, "SELECT")
                }
            finally:
                conn.rollback()

        assert held["SELECT"], (
            "default privileges no longer grant DML, so this probe no longer "
            "models Supabase"
        )
        assert not any(held[p] for p in rls_blind_privileges), (
            f"a newly created table grants RLS-blind privileges: {held}"
        )


def _row_counts(conn):
    """Rows in every public table, across all tenants."""
    return {
        table: conn.execute(f"SELECT count(*) FROM public.{table}").fetchone()[0]
        for table in PUBLIC_TABLES
    }


def _act_as_client_role(conn, role, auth_user_id):
    """Inside the current transaction, drop to a client role.

    `anon` carries no subject, exactly as PostgREST presents an unauthenticated
    request; `authenticated` carries the given verified subject.
    """
    conn.execute(f"SET LOCAL ROLE {role}")
    claims = (
        f'{{"sub": "{auth_user_id}", "role": "authenticated"}}'
        if role == "authenticated"
        else '{"role": "anon"}'
    )
    conn.execute("SELECT set_config('request.jwt.claims', %s, true)", (claims,))
    (who,) = conn.execute("SELECT current_user").fetchone()
    assert who == role, f"the statement must run as {role}, not {who}"


# (client role, subject). `authenticated` is organization B's teacher, so a
# successful TRUNCATE would be a cross-tenant wipe of organization A.
TRUNCATE_ACTORS = (("anon", None), ("authenticated", AUTH_B))


def _truncate_cascade_attempt(conn, role, auth_user_id, table, grant_truncate=False):
    """Attempt `TRUNCATE public.<table> CASCADE` as a client role and measure.

    One transaction, always rolled back, so the shared seed never changes even
    when the TRUNCATE wrongly succeeds. Every public table is given rows first,
    then counted before and after the attempt from the privileged role, which
    sees the transaction's own uncommitted state. `grant_truncate` restores the
    privilege inside the transaction, for the negative control.

    Returns (refused, counts before, counts after).
    """
    try:
        conn.execute("SET LOCAL lock_timeout = '10s'")
        conn.execute(WHERELESS_EXTRA_SEED_SQL)
        if grant_truncate:
            conn.execute(f"GRANT TRUNCATE ON ALL TABLES IN SCHEMA public TO {role}")
        before = _row_counts(conn)
        empty = [table_name for table_name, rows in before.items() if rows == 0]
        assert empty == [], f"tables without rows would prove nothing: {empty}"

        conn.execute("SAVEPOINT truncate_attempt")
        _act_as_client_role(conn, role, auth_user_id)
        try:
            conn.execute(f"TRUNCATE public.{table} CASCADE")
        except psycopg.errors.InsufficientPrivilege:
            refused = True
            # Undoes the failed statement and the SET LOCAL ROLE together.
            conn.execute("ROLLBACK TO SAVEPOINT truncate_attempt")
        else:
            refused = False
            conn.execute("RESET ROLE")
        (who,) = conn.execute("SELECT current_user").fetchone()
        assert who != role, "counting must not run as the client role"
        return refused, before, _row_counts(conn)
    finally:
        conn.rollback()


class TestTruncateCascadeAndFutureTables:
    """`TRUNCATE ... CASCADE` from either client role, and the privileges a
    table created later by any authorized creator would hand out.

    `TestPrivilegesRlsDoesNotGovern` pins plain TRUNCATE for `authenticated`
    and new tables created by the migrating role through its schema-level
    default. CASCADE extends a TRUNCATE to every referencing table, so here
    every client role issues the exact CASCADE form against every table and
    every row of every table must survive. The default-privilege checks cover
    every role able to create in `public` and both scopes of default
    privileges, global and per-schema, because a per-schema REVOKE cannot
    remove a privilege a global default grants.
    """

    @pytest.mark.parametrize("table", PUBLIC_TABLES)
    @pytest.mark.parametrize(
        "role,auth_user_id",
        [pytest.param(role, sub, id=role) for role, sub in TRUNCATE_ACTORS],
    )
    def test_truncate_cascade_is_refused_and_every_row_survives(
        self, privileged_session, table, role, auth_user_id
    ):
        refused, before, after = _truncate_cascade_attempt(
            privileged_session, role, auth_user_id, table
        )
        assert refused, f"{role} was allowed TRUNCATE public.{table} CASCADE"
        assert after == before, (
            f"rows changed after {role} attempted TRUNCATE {table} CASCADE: "
            f"{before} -> {after}"
        )

    def test_every_authorized_creator_is_probed(self, admin_conn):
        """The creator list below must not be vacuous: the migrating role is in it."""
        creators = self._creators(admin_conn)
        assert "postgres" in creators, creators
        assert not set(creators) & set(CLIENT_ROLES), (
            f"a client role may create tables in public: {creators}"
        )

    def test_tables_created_by_every_authorized_creator_withhold_rls_blind_privileges(
        self, privileged_session, admin_conn, rls_blind_privileges
    ):
        """For each role that can create a table in `public` (a superuser, or a
        holder of CREATE on the schema), create one and read what the client
        roles receive. Rolled back, so nothing persists."""
        found = {}
        try:
            for creator in self._creators(admin_conn):
                probe = f"aeos_creator_probe_{creator}"
                privileged_session.execute(f'SET LOCAL ROLE "{creator}"')
                privileged_session.execute(f'CREATE TABLE public."{probe}" (id int)')
                privileged_session.execute("RESET ROLE")
                for role in CLIENT_ROLES:
                    for privilege in (*rls_blind_privileges, "SELECT"):
                        found[(creator, role, privilege)] = privileged_session.execute(
                            "SELECT has_table_privilege(%s, %s, %s)",
                            (role, f'public."{probe}"', privilege),
                        ).fetchone()[0]
        finally:
            privileged_session.rollback()

        assert found, "no creator was probed"
        leaked = sorted(
            key for key, held in found.items() if held and key[2] in rls_blind_privileges
        )
        assert leaked == [], f"new tables grant RLS-blind privileges: {leaked}"
        # Guard against a probe that passes because nothing is granted at all:
        # the migrating role's new tables still give `authenticated` SELECT.
        assert found[("postgres", "authenticated", "SELECT")]

    def test_no_default_privilege_entry_grants_rls_blind_privileges(
        self, admin_conn, rls_blind_privileges
    ):
        """Every default-privilege entry for tables, for any role, global or for
        schema `public`, withholds TRUNCATE, TRIGGER, REFERENCES and, on 17,
        MAINTAIN from the client roles. A global entry matters on its own: a
        per-schema REVOKE cannot take back what a global default grants."""
        rows = admin_conn.execute(
            """
            SELECT d.defaclrole::regrole::text,
                   COALESCE(d.defaclnamespace::regnamespace::text, '<global>'),
                   grantee.rolname,
                   acl.privilege_type
            FROM pg_default_acl d
            CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
            JOIN pg_roles grantee ON grantee.oid = acl.grantee
            WHERE d.defaclobjtype = 'r'
              AND (d.defaclnamespace = 0
                   OR d.defaclnamespace = 'public'::regnamespace)
            """
        ).fetchall()
        assert rows, "no default privileges exist, so this check models nothing"
        leaked = sorted(
            row for row in rows
            if row[2] in CLIENT_ROLES and row[3] in rls_blind_privileges
        )
        assert leaked == [], f"default privileges grant RLS-blind privileges: {leaked}"

    @staticmethod
    def _creators(admin_conn):
        return [
            name
            for (name,) in admin_conn.execute(
                "SELECT rolname FROM pg_roles "
                "WHERE rolname !~ '^pg_' "
                "AND (rolsuper OR has_schema_privilege(oid, 'public', 'CREATE')) "
                "ORDER BY rolname"
            ).fetchall()
        ]


# ---------------------------------------------------------------------------
# MAINTAIN on PostgreSQL 17 (F4), and helpers `anon` can call (F1).
# ---------------------------------------------------------------------------


def _reindex_attempt(conn, role, auth_user_id, table, grant_maintain=False):
    """Attempt `REINDEX TABLE public.<table>` as a client role.

    REINDEX needs MAINTAIN on PostgreSQL 17 (ownership before that) and holds
    an exclusive lock on every tenant's rows while it rebuilds. One
    transaction, always rolled back. `grant_maintain` restores the privilege
    inside it, for the negative control. Returns True when refused.
    """
    try:
        conn.execute("SET LOCAL lock_timeout = '10s'")
        if grant_maintain:
            conn.execute(f"GRANT MAINTAIN ON public.{table} TO {role}")
        conn.execute("SAVEPOINT reindex_attempt")
        _act_as_client_role(conn, role, auth_user_id)
        try:
            conn.execute(f"REINDEX TABLE public.{table}")
        except psycopg.errors.InsufficientPrivilege:
            conn.execute("ROLLBACK TO SAVEPOINT reindex_attempt")
            return True
        return False
    finally:
        conn.rollback()


class TestMaintainPrivilege:
    """On PostgreSQL 17, Supabase's `GRANT ALL` hands both client roles
    MAINTAIN. RLS does not govern it: with it, any tenant's teacher can
    REINDEX or CLUSTER, and so exclusively lock and rewrite, every tenant's
    table. Migration 008 revokes it on 17; 16 has no such privilege. The
    privilege-table checks above cover MAINTAIN through `rls_blind_privileges`;
    these tests pin the engine and the behaviour.

    Residual, by design: LOCK TABLE stays possible for any role holding UPDATE
    or DELETE on a table, on 16 and 17 alike, and the policies need those
    grants. Only a direct database session as a client role can issue it;
    PostgREST has no LOCK operation.
    """

    def test_engine_matches_what_the_privilege_checks_assume(
        self, admin_conn, rls_blind_privileges
    ):
        """MAINTAIN is checked exactly when the engine has it, so a 17 run
        cannot quietly check less, and a 16 run omits it only because the
        engine rejects it."""
        version = _server_version_num(admin_conn)
        if EXPECTED_SERVER_MAJOR:
            assert version // 10000 == int(EXPECTED_SERVER_MAJOR), (
                f"CI asked for PostgreSQL {EXPECTED_SERVER_MAJOR}; the server is {version}"
            )
        probe = "SELECT has_table_privilege('anon', 'public.students', 'MAINTAIN')"
        if version >= MAINTAIN_MIN_SERVER_VERSION:
            assert "MAINTAIN" in rls_blind_privileges
            admin_conn.execute(probe)
        else:
            assert "MAINTAIN" not in rls_blind_privileges
            with pytest.raises(psycopg.errors.InvalidParameterValue):
                admin_conn.execute(probe)

    @pytest.mark.parametrize("table", PUBLIC_TABLES)
    @pytest.mark.parametrize(
        "role,auth_user_id",
        [pytest.param(role, sub, id=role) for role, sub in TRUNCATE_ACTORS],
    )
    def test_client_roles_cannot_reindex_any_table(
        self, privileged_session, table, role, auth_user_id
    ):
        assert _reindex_attempt(privileged_session, role, auth_user_id, table), (
            f"{role} was allowed REINDEX TABLE public.{table}"
        )


# The SECURITY DEFINER helpers the policies call, with arguments for a direct
# call. They run as their owner, which bypasses RLS, so who may call them
# directly matters.
SECURITY_DEFINER_HELPERS = {
    "public.aeos_can_write_org(uuid)": (ORG_A,),
    "public.aeos_current_user_ids()": (),
    "public.aeos_has_org_access(uuid)": (ORG_A,),
    "public.aeos_is_current_actor_for_org(uuid, uuid)": (USER_A, ORG_A),
    "public.aeos_is_org_admin(uuid)": (ORG_A,),
    "public.aeos_can_read_ai_feedback_request(uuid, uuid)": (ORG_A, ORG_A),
}

# SECURITY DEFINER trigger functions from migrations 006, 010, 011 and 012. PostgreSQL refuses to
# call a trigger function directly, so these cannot be probed with SELECT like
# the helpers above; anon's EXECUTE is checked in the catalog instead.
SECURITY_DEFINER_TRIGGER_FUNCTIONS = (
    "public.aeos_ai_feedback_decision_integrity()",
    "public.aeos_ai_feedback_request_integrity()",
    "public.aeos_audit_ai_feedback_decision()",
    "public.aeos_audit_ai_feedback_draft()",
    "public.aeos_audit_assessment_record()",
    "public.aeos_audit_intervention_plan()",
    "public.aeos_audit_record_delete()",
    "public.aeos_audit_student()",
)


class TestHelperFunctionExecution:
    """Hosted Supabase grants EXECUTE on new functions in `public` to `anon`
    directly, and the migrations' `REVOKE ALL ... FROM PUBLIC` does not remove
    a direct grant. PostgREST serves every such function at
    `/rest/v1/rpc/<name>`, so with only the anon key a caller could invoke the
    SECURITY DEFINER helpers, which read membership with RLS bypassed. Every
    policy is written `TO authenticated`, so `anon` needs none of them.
    Migration 008 revokes the grant for existing functions and for functions
    created later.
    """

    def test_every_security_definer_function_is_listed(self, admin_conn):
        (names,) = admin_conn.execute(
            "SELECT array_agg(format('%I.%I(%s)', n.nspname, p.proname, "
            "oidvectortypes(p.proargtypes)) ORDER BY p.proname) "
            "FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
            "WHERE n.nspname = 'public' AND p.prosecdef"
        ).fetchone()
        assert sorted(names) == sorted(
            [*SECURITY_DEFINER_HELPERS, *SECURITY_DEFINER_TRIGGER_FUNCTIONS]
        ), (
            "SECURITY DEFINER functions changed; update SECURITY_DEFINER_HELPERS "
            "or SECURITY_DEFINER_TRIGGER_FUNCTIONS so the execution checks cover "
            f"them: {names}"
        )

    def test_anon_holds_no_execute_on_security_definer_trigger_functions(self, admin_conn):
        held = [
            signature
            for signature in SECURITY_DEFINER_TRIGGER_FUNCTIONS
            if admin_conn.execute(
                "SELECT has_function_privilege('anon', %s, 'EXECUTE')", (signature,)
            ).fetchone()[0]
        ]
        assert held == [], f"anon can execute SECURITY DEFINER trigger functions: {held}"

    def test_anon_cannot_call_any_security_definer_helper(self, privileged_session):
        """Each call runs as PostgREST runs an anon RPC: role `anon`, no subject."""
        called = []
        try:
            for signature, args in SECURITY_DEFINER_HELPERS.items():
                name = signature.split("(")[0]
                placeholders = ", ".join(["%s::uuid"] * len(args))
                privileged_session.execute("SAVEPOINT rpc_attempt")
                _act_as_client_role(privileged_session, "anon", None)
                try:
                    privileged_session.execute(f"SELECT {name}({placeholders})", args)
                    called.append(signature)
                except psycopg.errors.InsufficientPrivilege:
                    pass
                # Undoes the statement and the SET LOCAL ROLE together.
                privileged_session.execute("ROLLBACK TO SAVEPOINT rpc_attempt")
        finally:
            privileged_session.rollback()
        assert called == [], f"anon can execute SECURITY DEFINER helpers: {called}"

    def test_authenticated_keeps_execute_on_every_helper(self, admin_conn):
        """Guard against over-revoking: every policy calls these as
        `authenticated`, and would error without EXECUTE."""
        missing = [
            signature
            for signature in SECURITY_DEFINER_HELPERS
            if not admin_conn.execute(
                "SELECT has_function_privilege('authenticated', %s, 'EXECUTE')",
                (signature,),
            ).fetchone()[0]
        ]
        assert missing == [], f"authenticated lost EXECUTE on: {missing}"

    def test_helpers_created_later_are_not_executable_by_anon(self, privileged_session):
        """A future helper granted the way 002-004 grant theirs (REVOKE ALL
        FROM PUBLIC, GRANT EXECUTE TO authenticated) must not stay callable by
        `anon` through the standing default grant."""
        try:
            privileged_session.execute(
                "CREATE FUNCTION public.aeos_execute_probe() RETURNS boolean "
                "LANGUAGE sql SECURITY DEFINER SET search_path = public "
                "AS 'SELECT true'"
            )
            privileged_session.execute(
                "REVOKE ALL ON FUNCTION public.aeos_execute_probe() FROM PUBLIC"
            )
            privileged_session.execute(
                "GRANT EXECUTE ON FUNCTION public.aeos_execute_probe() TO authenticated"
            )
            held = {
                role: privileged_session.execute(
                    "SELECT has_function_privilege(%s, 'public.aeos_execute_probe()', 'EXECUTE')",
                    (role,),
                ).fetchone()[0]
                for role in CLIENT_ROLES
            }
        finally:
            privileged_session.rollback()
        assert held["authenticated"], "the probe no longer models how helpers are granted"
        assert not held["anon"], "a newly created helper is executable by anon"

    def test_no_default_privilege_entry_grants_anon_execute(self, admin_conn):
        """Global or for schema `public`, no default-privilege entry for
        functions may grant `anon` EXECUTE."""
        rows = admin_conn.execute(
            """
            SELECT d.defaclrole::regrole::text,
                   d.defaclnamespace,
                   grantee.rolname,
                   acl.privilege_type
            FROM pg_default_acl d
            CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
            JOIN pg_roles grantee ON grantee.oid = acl.grantee
            WHERE d.defaclobjtype = 'f'
              AND (d.defaclnamespace = 0
                   OR d.defaclnamespace = 'public'::regnamespace)
            """
        ).fetchall()
        assert rows, "no function default privileges exist, so this check models nothing"
        leaked = sorted(row for row in rows if row[2] == "anon")
        assert leaked == [], f"default privileges grant anon EXECUTE: {leaked}"


# ---------------------------------------------------------------------------
# WHERE-less UPDATE and DELETE on every table (SEC-G1-04).
# A statement with no WHERE and no RETURNING never consults the SELECT policy,
# so the UPDATE or DELETE policy's USING clause is the only control left. The
# M09 tests pin that shape for `students`; these pin it for every table.
# ---------------------------------------------------------------------------


# A text column per table, set to a constant so the SET clause reads no
# existing value (reading one would make PostgreSQL apply the SELECT policy).
WHERELESS_PROBE_COLUMN = {
    "ai_feedback_decisions": "approved_text",
    "ai_feedback_drafts": "draft_text",
    "ai_feedback_requests": "response_text",
    "ai_recommendations": "recommendation_text",
    "assessment_results": "summary",
    "assessments": "title",
    "audit_logs": "action",
    "intervention_actions": "description",
    "intervention_plans": "title",
    "organizations": "name",
    "progress_events": "event_message",
    "schools": "name",
    "students": "first_name",
    "users": "full_name",
}
WHERELESS_MARKER = "WHERELESS-PROBE"

# SEED_SQL leaves these tables without synthetic rows. A probe against a
# table where organization A owns nothing would prove nothing, so each probe
# adds one row per organization inside its own transaction.
RECOMMENDATION_A = "0aaa0000-0000-4000-8000-0000000000a1"
RECOMMENDATION_B = "0bbb0000-0000-4000-8000-0000000000b1"
ACTION_A = "0aaa0000-0000-4000-8000-0000000000a2"
ACTION_B = "0bbb0000-0000-4000-8000-0000000000b2"
AUDIT_A = "0aaa0000-0000-4000-8000-0000000000a3"
AUDIT_B = "0bbb0000-0000-4000-8000-0000000000b3"
EVENT_A = "0aaa0000-0000-4000-8000-0000000000a4"
EVENT_B = "0bbb0000-0000-4000-8000-0000000000b4"
# Migration 006 tables, seeded in dependency order (request -> draft -> decision).
FEEDBACK_REQUEST_A = "0aaa0000-0000-4000-8000-0000000000a5"
FEEDBACK_REQUEST_B = "0bbb0000-0000-4000-8000-0000000000b5"
FEEDBACK_DRAFT_A = "0aaa0000-0000-4000-8000-0000000000a6"
FEEDBACK_DRAFT_B = "0bbb0000-0000-4000-8000-0000000000b6"
FEEDBACK_DECISION_A = "0aaa0000-0000-4000-8000-0000000000a7"
FEEDBACK_DECISION_B = "0bbb0000-0000-4000-8000-0000000000b7"
_SHA = "0" * 64
WHERELESS_EXTRA_SEED_SQL = f"""
INSERT INTO public.ai_recommendations
    (id, organization_id, assessment_id, created_by, model_name, recommendation_text) VALUES
    ('{RECOMMENDATION_A}', '{ORG_A}', '{ASSESSMENT_A}', '{USER_A}', 'synthetic', 'Org A recommendation'),
    ('{RECOMMENDATION_B}', '{ORG_B}', '{ASSESSMENT_B}', '{USER_B}', 'synthetic', 'Org B recommendation');
INSERT INTO public.intervention_actions
    (id, intervention_plan_id, action_type, description) VALUES
    ('{ACTION_A}', '{PLAN_A}', 'synthetic', 'Org A action'),
    ('{ACTION_B}', '{PLAN_B}', 'synthetic', 'Org B action');
INSERT INTO public.audit_logs
    (id, organization_id, entity_type, entity_id, action, performed_by) VALUES
    ('{AUDIT_A}', '{ORG_A}', 'student', '{STUDENT_A}', 'create', '{USER_A}'),
    ('{AUDIT_B}', '{ORG_B}', 'student', '{STUDENT_B}', 'create', '{USER_B}');
INSERT INTO public.progress_events
    (id, organization_id, student_id, actor_id, event_type, event_message) VALUES
    ('{EVENT_A}', '{ORG_A}', '{STUDENT_A}', '{USER_A}', 'student_created', 'Org A event'),
    ('{EVENT_B}', '{ORG_B}', '{STUDENT_B}', '{USER_B}', 'student_created', 'Org B event');
INSERT INTO public.ai_feedback_requests
    (id, organization_id, assessment_id, student_id, created_by, request_key, input_sha256,
     data_classification, response_text, rubric_id, rubric_version, rubric_sha256,
     prompt_version, provider, model_id, reserved_cost_microusd) VALUES
    ('{FEEDBACK_REQUEST_A}', '{ORG_A}', '{ASSESSMENT_A}', '{STUDENT_A}', '{USER_A}', gen_random_uuid(), '{_SHA}',
     'synthetic', 'Org A synthetic response', 'RUB-CER3', '0.1', '{_SHA}', 'v1', 'synthetic', 'synthetic', 1),
    ('{FEEDBACK_REQUEST_B}', '{ORG_B}', '{ASSESSMENT_B}', '{STUDENT_B}', '{USER_B}', gen_random_uuid(), '{_SHA}',
     'synthetic', 'Org B synthetic response', 'RUB-CER3', '0.1', '{_SHA}', 'v1', 'synthetic', 'synthetic', 1);
INSERT INTO public.ai_feedback_drafts
    (id, organization_id, request_id, status, output, draft_text) VALUES
    ('{FEEDBACK_DRAFT_A}', '{ORG_A}', '{FEEDBACK_REQUEST_A}', 'ready', '{{}}', 'Org A draft'),
    ('{FEEDBACK_DRAFT_B}', '{ORG_B}', '{FEEDBACK_REQUEST_B}', 'ready', '{{}}', 'Org B draft');
INSERT INTO public.ai_feedback_decisions
    (id, organization_id, draft_id, decided_by, decision, approved_text, teacher_confirmed,
     decision_key, payload_sha256) VALUES
    ('{FEEDBACK_DECISION_A}', '{ORG_A}', '{FEEDBACK_DRAFT_A}', '{USER_A}', 'accepted', 'Org A draft', true,
     gen_random_uuid(), '{_SHA}'),
    ('{FEEDBACK_DECISION_B}', '{ORG_B}', '{FEEDBACK_DRAFT_B}', '{USER_B}', 'accepted', 'Org B draft', true,
     gen_random_uuid(), '{_SHA}');
"""

SUSPEND_ORG_A = f"UPDATE public.organizations SET status = 'suspended' WHERE id = '{ORG_A}'"
DISABLE_ADMIN_A = f"UPDATE public.users SET status = 'disabled' WHERE id = '{ADMIN_A}'"

# (id, acting subject, setup applied first). Every scenario must leave
# organization A's rows untouched.
WHERELESS_SCENARIOS = (
    ("suspended-org-admin", AUTH_ADMIN_A, SUSPEND_ORG_A),
    ("suspended-org-teacher", AUTH_A, SUSPEND_ORG_A),
    ("disabled-admin-account", AUTH_ADMIN_A, DISABLE_ADMIN_A),
    ("other-org-teacher", AUTH_B, None),
)


def _org_a_rows(table):
    if table == "organizations":
        return f"id = '{ORG_A}'"
    if table == "intervention_actions":
        return f"intervention_plan_id = '{PLAN_A}'"
    return f"organization_id = '{ORG_A}'"


@pytest.fixture
def privileged_session(migrated_database):
    """A superuser session for probes that must never commit."""
    with psycopg.connect(migrated_database) as conn:
        try:
            yield conn
        finally:
            conn.rollback()


def _whereless_write(conn, table, operation, actor_auth, setup_sql=None, disable_rls=False):
    """Run one WHERE-less write as `actor_auth` and measure organization A.

    Everything happens in one transaction that is always rolled back, so the
    shared seed data never changes, even when the write wrongly succeeds. The
    session drops to `authenticated` with `SET LOCAL ROLE` for the write alone,
    then returns to its privileged role with `RESET ROLE`, which can see the
    transaction's own uncommitted changes.

    Returns (org A rows before, org A rows after, org A rows carrying the marker).
    """
    column = WHERELESS_PROBE_COLUMN[table]
    org_a = _org_a_rows(table)
    try:
        conn.execute("SET LOCAL lock_timeout = '10s'")
        conn.execute(WHERELESS_EXTRA_SEED_SQL)
        if setup_sql:
            conn.execute(setup_sql)
        if disable_rls:
            conn.execute(f"ALTER TABLE public.{table} DISABLE ROW LEVEL SECURITY")
        (before,) = conn.execute(f"SELECT count(*) FROM public.{table} WHERE {org_a}").fetchone()
        assert before > 0, f"organization A owns no {table} rows; the probe would prove nothing"

        conn.execute("SET LOCAL ROLE authenticated")
        conn.execute(
            "SELECT set_config('request.jwt.claims', %s, true)",
            (f'{{"sub": "{actor_auth}", "role": "authenticated"}}',),
        )
        (who,) = conn.execute("SELECT current_user").fetchone()
        assert who == "authenticated", "the write must run as a client role"
        if operation == "UPDATE":
            # Deliberately no WHERE and no RETURNING.
            conn.execute(f"UPDATE public.{table} SET {column} = %s", (WHERELESS_MARKER,))
        else:
            conn.execute(f"DELETE FROM public.{table}")
        conn.execute("RESET ROLE")

        (after,) = conn.execute(f"SELECT count(*) FROM public.{table} WHERE {org_a}").fetchone()
        (marked,) = conn.execute(
            f"SELECT count(*) FROM public.{table} WHERE {org_a} AND {column} = %s",
            (WHERELESS_MARKER,),
        ).fetchone()
        return before, after, marked
    finally:
        conn.rollback()


class TestWherelessWritesAcrossEveryTable:
    """No actor outside organization A's active membership can change or
    remove organization A's rows with a WHERE-less statement, on any table."""

    @pytest.mark.parametrize("table", PUBLIC_TABLES)
    @pytest.mark.parametrize(
        "actor_auth,setup_sql",
        [pytest.param(auth, setup, id=name) for name, auth, setup in WHERELESS_SCENARIOS],
    )
    def test_whereless_update_leaves_org_a_untouched(
        self, privileged_session, table, actor_auth, setup_sql
    ):
        before, after, marked = _whereless_write(
            privileged_session, table, "UPDATE", actor_auth, setup_sql
        )
        assert marked == 0, f"a WHERE-less UPDATE rewrote {marked} of org A's {table} rows"
        assert after == before

    @pytest.mark.parametrize("table", PUBLIC_TABLES)
    @pytest.mark.parametrize(
        "actor_auth,setup_sql",
        [pytest.param(auth, setup, id=name) for name, auth, setup in WHERELESS_SCENARIOS],
    )
    def test_whereless_delete_leaves_org_a_untouched(
        self, privileged_session, table, actor_auth, setup_sql
    ):
        before, after, _ = _whereless_write(
            privileged_session, table, "DELETE", actor_auth, setup_sql
        )
        assert after == before, (
            f"a WHERE-less DELETE removed {before - after} of org A's {table} rows"
        )


# ---------------------------------------------------------------------------
# Negative control.
# ---------------------------------------------------------------------------


class TestNegativeControl:
    """Prove the tests above can fail.

    Each test disables one specific RLS protection, re-runs the exact attack the
    corresponding denial test performs, and asserts the breach becomes
    observable. If any of these stop detecting a breach, the denial tests above
    are no longer evidence of anything.
    """

    @pytest.fixture
    def students_rls_disabled(self, admin_conn, as_org_a):
        """Disable RLS on public.students for the duration of one test.

        ALTER TABLE needs ACCESS EXCLUSIVE, so the authenticated connection's
        transaction is released first on both entry and exit. Without the exit
        rollback, teardown deadlocks against the very transaction the test used.
        """
        as_org_a.rollback()
        admin_conn.execute("ALTER TABLE public.students DISABLE ROW LEVEL SECURITY")
        try:
            yield
        finally:
            as_org_a.rollback()
            admin_conn.execute("ALTER TABLE public.students ENABLE ROW LEVEL SECURITY")

    def test_select_breach_is_observable_without_rls(self, as_org_a, students_rls_disabled):
        with as_org_a.cursor() as cur:
            cur.execute("SELECT id FROM public.students WHERE id = %s", (STUDENT_B,))
            rows = cur.fetchall()
        assert len(rows) == 1, (
            "negative control failed: org B row still invisible with RLS disabled, "
            "so the SELECT denial test proves nothing"
        )

    def test_unfiltered_scan_breach_is_observable_without_rls(
        self, as_org_a, students_rls_disabled
    ):
        with as_org_a.cursor() as cur:
            cur.execute("SELECT organization_id::text FROM public.students")
            orgs = {row[0] for row in cur.fetchall()}
        assert ORG_B in orgs, (
            "negative control failed: unfiltered scan did not leak with RLS disabled"
        )

    def test_update_breach_is_observable_without_rls(
        self, as_org_a, admin_conn, students_rls_disabled
    ):
        with as_org_a.cursor() as cur:
            cur.execute(
                "UPDATE public.students SET last_name = 'TAMPERED' WHERE id = %s",
                (STUDENT_B,),
            )
            affected = cur.rowcount
        as_org_a.rollback()
        assert affected == 1, (
            "negative control failed: UPDATE still affected 0 rows with RLS disabled"
        )

    def test_delete_breach_is_observable_without_rls(
        self, as_org_a, students_rls_disabled
    ):
        with as_org_a.cursor() as cur:
            cur.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_B,))
            affected = cur.rowcount
        as_org_a.rollback()
        assert affected == 1, (
            "negative control failed: DELETE still affected 0 rows with RLS disabled"
        )

    def test_suspension_denial_is_caused_by_rls_not_the_fixture(
        self, as_org_a, suspended_org_a, students_rls_disabled
    ):
        """Negative control for M1: with RLS off, a suspended organization's
        member can read again — proving the suspension denial above is enforced
        by policy, not by the fixture merely breaking the session."""
        with as_org_a.cursor() as cur:
            cur.execute("SELECT count(*) FROM public.students")
            (visible,) = cur.fetchone()
        assert visible > 0, (
            "negative control failed: suspended-org reads stayed blocked with RLS "
            "disabled, so the suspension test proves nothing"
        )

    def test_insert_breach_is_observable_without_rls(
        self, as_org_a, students_rls_disabled
    ):
        new_id = str(uuid.uuid4())
        with as_org_a.cursor() as cur:
            cur.execute(
                "INSERT INTO public.students "
                "(id, organization_id, school_id, first_name, last_name, "
                " grade_level, status, created_by) "
                "VALUES (%s, %s, %s, 'Mallory', 'Injected', '8', 'active', %s)",
                (new_id, ORG_B, SCHOOL_B, USER_B),
            )
            affected = cur.rowcount
        as_org_a.rollback()
        assert affected == 1, (
            "negative control failed: INSERT into org B was still blocked with RLS disabled"
        )

    def test_truncate_breach_is_observable_with_the_privilege_restored(
        self, admin_conn, as_org_b
    ):
        """Negative control for the TRUNCATE denial: grant the privilege back
        and the same cross-tenant attack empties organization A's rows.

        TRUNCATE holds ACCESS EXCLUSIVE until the attacker's transaction ends,
        so the privileged connection cannot look until then. The attacker's
        own transaction therefore drops to the session's privileged role with
        `RESET ROLE` to inspect, and the rollback that follows restores both
        the table and the `authenticated` identity.
        """
        as_org_b.rollback()
        admin_conn.execute("GRANT TRUNCATE ON public.assessment_results TO authenticated")
        try:
            as_org_b.execute("SET LOCAL lock_timeout = '10s'")
            (who,) = as_org_b.execute("SELECT current_user").fetchone()
            assert who == "authenticated", "attack must run as a client role"
            as_org_b.execute("TRUNCATE public.assessment_results")
            as_org_b.execute("RESET ROLE")
            (org_a_left,) = as_org_b.execute(
                "SELECT count(*) FROM public.assessment_results "
                "WHERE organization_id = %s",
                (ORG_A,),
            ).fetchone()
        finally:
            as_org_b.rollback()
            admin_conn.execute(
                "REVOKE TRUNCATE ON public.assessment_results FROM authenticated"
            )

        assert org_a_left == 0, (
            "negative control failed: TRUNCATE with the privilege restored did "
            "not empty organization A's rows, so the denial test proves nothing"
        )
        (restored,) = admin_conn.execute(
            "SELECT count(*) FROM public.assessment_results WHERE organization_id = %s",
            (ORG_A,),
        ).fetchone()
        assert restored == 1, "rollback did not restore organization A's row"

    # The migration 006 tables and audit_logs (migration 010) are excluded from
    # this UPDATE control only: an append-only trigger refuses every UPDATE on
    # them, so with RLS disabled the write still fails rather than
    # demonstrating a breach. That second layer has its own negative controls
    # in tests/test_ai_feedback_rls.py and tests/test_intervention_plan_audit_db.py,
    # and the DELETE control below still covers these tables.
    @pytest.mark.parametrize(
        "table",
        [
            t
            for t in PUBLIC_TABLES
            if t not in (*APPEND_ONLY_FEEDBACK_TABLES, "audit_logs")
        ],
    )
    def test_whereless_update_breach_is_observable_without_rls(
        self, privileged_session, table
    ):
        """With RLS off on the table, the suspended admin's WHERE-less UPDATE
        must rewrite every one of organization A's rows."""
        before, _, marked = _whereless_write(
            privileged_session, table, "UPDATE", AUTH_ADMIN_A, SUSPEND_ORG_A,
            disable_rls=True,
        )
        assert marked == before, (
            f"negative control failed: only {marked} of {before} org A {table} "
            "rows changed with RLS disabled, so the sweep proves nothing"
        )

    # `organizations` and `users` are excluded: every tenant table references
    # them, several with ON DELETE RESTRICT, so a WHERE-less DELETE fails on a
    # foreign key before RLS could be observed. Their DELETE denial is still
    # asserted above, and their UPDATE negative control shows the probe sees
    # them.
    @pytest.mark.parametrize(
        "table", [t for t in PUBLIC_TABLES if t not in ("organizations", "users")]
    )
    def test_whereless_delete_breach_is_observable_without_rls(
        self, privileged_session, table
    ):
        before, after, _ = _whereless_write(
            privileged_session, table, "DELETE", AUTH_ADMIN_A, SUSPEND_ORG_A,
            disable_rls=True,
        )
        assert after == 0, (
            f"negative control failed: {after} of {before} org A {table} rows "
            "survived a WHERE-less DELETE with RLS disabled"
        )

    @pytest.mark.parametrize(
        "role,auth_user_id",
        [pytest.param(role, sub, id=role) for role, sub in TRUNCATE_ACTORS],
    )
    def test_truncate_cascade_breach_is_observable_with_the_privilege_restored(
        self, privileged_session, role, auth_user_id
    ):
        """With TRUNCATE granted back to the client role, `TRUNCATE
        organizations CASCADE` must empty every public table, every tenant's
        rows included. Otherwise the survival check above proves nothing."""
        refused, before, after = _truncate_cascade_attempt(
            privileged_session, role, auth_user_id, "organizations", grant_truncate=True
        )
        assert not refused, "negative control failed: the restored privilege was refused"
        assert all(before.values())
        assert after == {table: 0 for table in PUBLIC_TABLES}, (
            f"negative control failed: rows survived a permitted CASCADE: {after}"
        )

    @pytest.mark.parametrize(
        "role,auth_user_id",
        [pytest.param(role, sub, id=role) for role, sub in TRUNCATE_ACTORS],
    )
    def test_reindex_is_observable_with_maintain_restored(
        self, privileged_session, role, auth_user_id
    ):
        """With MAINTAIN granted back, the same REINDEX succeeds, so the
        refusal above comes from the missing privilege. PostgreSQL 16 has no
        MAINTAIN to grant back; there the control shows the engine rejects
        it, which is why 008 revokes it only on 17 and later."""
        if _server_version_num(privileged_session) < MAINTAIN_MIN_SERVER_VERSION:
            with pytest.raises(psycopg.errors.SyntaxError):
                privileged_session.execute(f"GRANT MAINTAIN ON public.students TO {role}")
            return
        refused = _reindex_attempt(
            privileged_session, role, auth_user_id, "students", grant_maintain=True
        )
        assert not refused, "negative control failed: REINDEX refused with MAINTAIN restored"
