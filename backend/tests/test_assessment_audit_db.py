"""Executed proof for migration 011 against real PostgreSQL.

Every assessment and assessment result create and update writes one audit row
in the same transaction, whichever path made it (the API's service role, or a
teacher through the Supabase data API under RLS). If the audit row cannot be
written, the save fails. Audit metadata never holds free text or scores.

Synthetic rows only, in a scratch database created and dropped for this module
(the same pattern as test_intervention_plan_audit_db.py).
"""

import json
import uuid

import pytest
from fastapi import HTTPException

from tests.test_create_persists_real_db import (  # noqa: F401 - fixtures are used by name
    TEACHER_A,
    admin_db,
    fresh_database,
    real_client,
)
from tests.test_rls_enforcement import (
    ADMIN_A,
    ASSESSMENT_A,
    ASSESSMENT_B,
    AUTH_A,
    AUTH_ADMIN_A,
    DATABASE_URL,
    ORG_A,
    STUDENT_A,
    STUDENT_B,
    STUDENT_PEER,
    USER_A,
    _become,
    psycopg,
)

from app.api.assessment_results import create_assessment_result  # noqa: E402
from app.api.assessments import create_assessment  # noqa: E402
from app.models.schemas import (  # noqa: E402
    AssessmentCreateRequest,
    AssessmentResultCreateRequest,
)

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="AEOS_TEST_DATABASE_URL is not set; migration 011 tests require PostgreSQL",
)

# Written into every free-text column, so one check covers all of them.
MARKER = "SYNTHETIC-STUDENT-TEXT"

INSERTS = {
    "assessments": (
        "INSERT INTO public.assessments "
        "(id, organization_id, student_id, created_by, title, assessment_type, notes, response_data) "
        f"VALUES (%s, '{ORG_A}', '{STUDENT_A}', '{USER_A}', '{MARKER}', '{MARKER}', '{MARKER}', "
        f"'{{\"answer\": \"{MARKER}\"}}')"
    ),
    "assessment_results": (
        "INSERT INTO public.assessment_results "
        "(id, organization_id, assessment_id, student_id, created_by, score, summary, status) "
        f"VALUES (%s, '{ORG_A}', '{ASSESSMENT_A}', '{STUDENT_A}', '{USER_A}', 41.25, '{MARKER}', '{MARKER}')"
    ),
}
ENTITY = {"assessments": "assessment", "assessment_results": "assessment_result"}
TABLES = tuple(INSERTS)


def audit_rows(conn, entity_id):
    return conn.execute(
        "SELECT entity_type, action, performed_by::text, organization_id::text, metadata "
        "FROM public.audit_logs WHERE entity_id = %s ORDER BY created_at, action",
        (entity_id,),
    ).fetchall()


def row_count(conn, table, row_id):
    return conn.execute(f"SELECT count(*) FROM public.{table} WHERE id = %s", (row_id,)).fetchone()[0]


@pytest.fixture
def tx(fresh_database):
    """A superuser connection whose work is always rolled back."""
    with psycopg.connect(fresh_database) as conn:
        conn.execute("SET lock_timeout = '10s'")
        try:
            yield conn
        finally:
            conn.rollback()


# ---------------------------------------------------------------------------
# The API path.
# ---------------------------------------------------------------------------


def test_api_assessment_create_writes_one_audit_row(real_client, admin_db):
    created = create_assessment(
        AssessmentCreateRequest(
            student_id=STUDENT_A, title=MARKER, assessment_type=MARKER, notes=MARKER
        ),
        TEACHER_A,
        real_client,
    )

    assert audit_rows(admin_db, created.id) == [
        ("assessment", "assessment.create", USER_A, ORG_A,
         {"student_id": STUDENT_A, "status": "draft"}),
    ]


def test_api_result_create_writes_one_audit_row(real_client, admin_db):
    created = create_assessment_result(
        AssessmentResultCreateRequest(assessment_id=ASSESSMENT_A, summary=MARKER),
        TEACHER_A,
        real_client,
    )

    assert audit_rows(admin_db, created.id) == [
        ("assessment_result", "assessment_result.create", USER_A, ORG_A,
         {"student_id": STUDENT_A, "assessment_id": ASSESSMENT_A}),
    ]


def test_refused_cross_tenant_creates_write_no_audit_row(real_client, admin_db):
    def total():
        return admin_db.execute("SELECT count(*) FROM public.audit_logs").fetchone()[0]

    before = total()
    with pytest.raises(HTTPException) as assessment:
        create_assessment(
            AssessmentCreateRequest(student_id=STUDENT_B, title="t", assessment_type="ela"),
            TEACHER_A, real_client,
        )
    with pytest.raises(HTTPException) as result:
        create_assessment_result(
            AssessmentResultCreateRequest(assessment_id=ASSESSMENT_B), TEACHER_A, real_client
        )

    assert (assessment.value.status_code, result.value.status_code) == (404, 404)
    assert total() == before


# ---------------------------------------------------------------------------
# The Supabase data API path, which never reaches FastAPI.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("table", TABLES)
def test_data_api_writes_are_audited_with_the_signed_in_actor(fresh_database, admin_db, table):
    row_id = str(uuid.uuid4())
    with psycopg.connect(fresh_database) as teacher:
        _become(teacher, AUTH_A)
        teacher.execute(INSERTS[table], (row_id,))
        teacher.commit()
    with psycopg.connect(fresh_database) as admin:
        _become(admin, AUTH_ADMIN_A)
        updated = admin.execute(
            f"UPDATE public.{table} SET status = 'complete' WHERE id = %s", (row_id,)
        ).rowcount
        admin.commit()
    assert updated == 1

    rows = audit_rows(admin_db, row_id)
    assert [r[:4] for r in rows] == [
        (ENTITY[table], f"{ENTITY[table]}.create", USER_A, ORG_A),
        (ENTITY[table], f"{ENTITY[table]}.update", ADMIN_A, ORG_A),
    ]
    assert rows[1][4]["changed_fields"] == ["status"]
    assert rows[1][4]["actor_resolved"] is True
    if table == "assessments":
        assert (rows[1][4]["status_from"], rows[1][4]["status"]) == ("draft", "complete")


@pytest.mark.parametrize("table", TABLES)
def test_service_role_update_is_attributed_to_the_author_and_marked_unresolved(tx, table):
    row_id = str(uuid.uuid4())
    tx.execute(INSERTS[table], (row_id,))
    tx.execute("SET LOCAL ROLE service_role")
    tx.execute(f"UPDATE public.{table} SET status = 'complete' WHERE id = %s", (row_id,))
    tx.execute("RESET ROLE")

    update = next(r for r in audit_rows(tx, row_id) if r[1].endswith(".update"))
    assert update[2] == USER_A
    assert update[4]["actor_resolved"] is False


# ---------------------------------------------------------------------------
# What the metadata holds.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "table,assignments,changed",
    [
        ("assessments",
         f"title = '{MARKER}2', assessment_type = '{MARKER}2', notes = '{MARKER}2', "
         f"response_data = '{{\"answer\": \"{MARKER}2\"}}'",
         ["assessment_type", "notes", "response_data", "title"]),
        ("assessment_results",
         f"summary = '{MARKER}2', status = '{MARKER}2', score = 42.25, max_score = 43.25",
         ["max_score", "score", "status", "summary"]),
    ],
)
def test_free_text_and_scores_are_named_but_never_copied(tx, table, assignments, changed):
    row_id = str(uuid.uuid4())
    tx.execute(INSERTS[table], (row_id,))
    tx.execute(f"UPDATE public.{table} SET {assignments} WHERE id = %s", (row_id,))

    rows = audit_rows(tx, row_id)
    stored = json.dumps([r[4] for r in rows])
    assert len(rows) == 2
    assert next(r[4] for r in rows if r[1].endswith(".update"))["changed_fields"] == changed
    assert MARKER not in stored
    assert not any(score in stored for score in ("41.25", "42.25", "43.25"))


def test_moving_an_assessment_to_another_student_records_both_students(tx):
    row_id = str(uuid.uuid4())
    tx.execute(INSERTS["assessments"], (row_id,))
    tx.execute(
        "UPDATE public.assessments SET student_id = %s WHERE id = %s", (STUDENT_PEER, row_id)
    )

    update = next(r[4] for r in audit_rows(tx, row_id) if r[1] == "assessment.update")
    assert (update["student_id_from"], update["student_id"]) == (STUDENT_A, STUDENT_PEER)


def test_moving_a_result_to_another_assessment_records_both_assessments(tx):
    row_id, other = str(uuid.uuid4()), str(uuid.uuid4())
    tx.execute(INSERTS["assessments"], (other,))
    tx.execute(INSERTS["assessment_results"], (row_id,))
    tx.execute(
        "UPDATE public.assessment_results SET assessment_id = %s WHERE id = %s", (other, row_id)
    )

    update = next(r[4] for r in audit_rows(tx, row_id) if r[1] == "assessment_result.update")
    assert (update["assessment_id_from"], update["assessment_id"]) == (ASSESSMENT_A, other)


@pytest.mark.parametrize("table", TABLES)
def test_update_that_changes_nothing_writes_no_audit_row(tx, table):
    row_id = str(uuid.uuid4())
    tx.execute(INSERTS[table], (row_id,))
    tx.execute(f"UPDATE public.{table} SET status = status WHERE id = %s", (row_id,))

    assert [r[1] for r in audit_rows(tx, row_id)] == [f"{ENTITY[table]}.create"]


# ---------------------------------------------------------------------------
# Atomicity: no save without its audit row.
# ---------------------------------------------------------------------------


def _block_audit_action(conn, action):
    """Make the audit write for `action` fail. NOT VALID skips existing rows."""
    conn.execute(
        "ALTER TABLE public.audit_logs ADD CONSTRAINT probe_block_audit_action "
        f"CHECK (action <> '{action}') NOT VALID"
    )


@pytest.mark.parametrize("table", TABLES)
def test_create_is_not_saved_when_its_audit_row_cannot_be_written(tx, table):
    row_id = str(uuid.uuid4())
    _block_audit_action(tx, f"{ENTITY[table]}.create")
    tx.execute("SAVEPOINT probe")

    with pytest.raises(psycopg.errors.CheckViolation):
        tx.execute(INSERTS[table], (row_id,))
    tx.execute("ROLLBACK TO SAVEPOINT probe")

    assert row_count(tx, table, row_id) == 0


@pytest.mark.parametrize("table", TABLES)
def test_atomicity_negative_control_saves_when_another_action_is_blocked(tx, table):
    row_id = str(uuid.uuid4())
    _block_audit_action(tx, "probe.unrelated_action")

    tx.execute(INSERTS[table], (row_id,))

    assert row_count(tx, table, row_id) == 1


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_client_roles_hold_no_execute_on_the_audit_function(admin_db, role):
    (held,) = admin_db.execute(
        "SELECT has_function_privilege(%s, 'public.aeos_audit_assessment_record()', 'EXECUTE')",
        (role,),
    ).fetchone()
    assert held is False
