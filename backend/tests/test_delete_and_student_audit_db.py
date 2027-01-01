"""Executed proof for migration 012 against real PostgreSQL.

Result values the API rejects are rejected by the database too; every delete
leaves an audit row, including rows removed by a cascade; and a student written
directly through the Supabase data API is audited.

Synthetic rows only, in a scratch database created and dropped for this module.
"""

import json
import uuid

import pytest
from pydantic import ValidationError

from tests.test_ai_feedback_rls import insert_decision, insert_draft, reserve
from tests.test_create_persists_real_db import (  # noqa: F401 - fixtures are used by name
    TEACHER_A,
    admin_db,
    fresh_database,
    real_client,
)
from tests.test_rls_enforcement import (
    ADMIN_A,
    ASSESSMENT_A,
    AUTH_A,
    AUTH_ADMIN_A,
    AUTH_PEER_A,
    DATABASE_URL,
    ORG_A,
    ORG_B,
    PEER_A,
    PLAN_A,
    RESULT_A,
    SCHOOL_A,
    STUDENT_A,
    USER_A,
    _become,
    psycopg,
)

from app.api.students import StudentCreateRequest, create_student  # noqa: E402
from app.models.schemas import AssessmentResultCreateRequest  # noqa: E402

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="AEOS_TEST_DATABASE_URL is not set; migration 012 tests require PostgreSQL",
)

# Written into every free-text column, so one check covers all of them.
MARKER = "SYNTHETIC-STUDENT-TEXT"


@pytest.fixture
def tx(fresh_database):
    """A superuser connection whose work is always rolled back."""
    with psycopg.connect(fresh_database) as conn:
        conn.execute("SET lock_timeout = '10s'")
        try:
            yield conn
        finally:
            conn.rollback()


def as_member(conn, auth_user_id):
    """Become a signed-in member for the rest of this transaction."""
    conn.execute("SET LOCAL ROLE authenticated")
    conn.execute(
        "SELECT set_config('request.jwt.claims', %s, true)",
        (json.dumps({"sub": auth_user_id, "role": "authenticated"}),),
    )


def as_owner(conn):
    """Back to the superuser, with no signed-in subject."""
    conn.execute("RESET ROLE")
    conn.execute("SELECT set_config('request.jwt.claims', '', true)")


def audit_rows(conn, entity_id, action=None):
    rows = conn.execute(
        "SELECT action, performed_by::text, organization_id::text, metadata "
        "FROM public.audit_logs WHERE entity_id = %s ORDER BY created_at, action",
        (entity_id,),
    ).fetchall()
    return [row for row in rows if action is None or row[0] == action]


def exists(conn, table, row_id):
    return conn.execute(
        f"SELECT count(*) FROM public.{table} WHERE id = %s", (row_id,)
    ).fetchone()[0] == 1


def block_audit_action(conn, action):
    """Make the audit write for `action` fail. NOT VALID skips existing rows."""
    conn.execute(
        "ALTER TABLE public.audit_logs ADD CONSTRAINT probe_block_audit_action "
        f"CHECK (action <> '{action}') NOT VALID"
    )


def record_tree(conn):
    """One row of every record that hangs off STUDENT_A, keyed by audit entity."""
    ids = {
        "student": STUDENT_A,
        "assessment": ASSESSMENT_A,
        "assessment_result": RESULT_A,
        "intervention_plan": PLAN_A,
        "intervention_action": str(uuid.uuid4()),
        "ai_recommendation": str(uuid.uuid4()),
        "progress_event": str(uuid.uuid4()),
    }
    conn.execute(
        "INSERT INTO public.intervention_actions "
        "(id, intervention_plan_id, action_type, description) VALUES (%s, %s, %s, %s)",
        (ids["intervention_action"], PLAN_A, MARKER, MARKER),
    )
    conn.execute(
        "INSERT INTO public.ai_recommendations "
        "(id, organization_id, assessment_id, created_by, model_name, recommendation_text) "
        "VALUES (%s, %s, %s, %s, 'synthetic', %s)",
        (ids["ai_recommendation"], ORG_A, ASSESSMENT_A, USER_A, MARKER),
    )
    (event_type,) = conn.execute(
        "SELECT (enum_range(NULL::progress_event_type))[1]::text"
    ).fetchone()
    conn.execute(
        "INSERT INTO public.progress_events "
        "(id, organization_id, student_id, actor_id, event_type, event_message) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (ids["progress_event"], ORG_A, STUDENT_A, USER_A, event_type, MARKER),
    )
    request, result = reserve(conn, response_text=MARKER)
    assert result["outcome"] == "reserved"
    ids["ai_feedback_request"] = request["id"]
    ids["ai_feedback_draft"] = insert_draft(conn, request["id"])
    ids["ai_feedback_decision"] = insert_decision(conn, ids["ai_feedback_draft"], text=MARKER)
    return ids


TABLE = {
    "student": "students",
    "assessment": "assessments",
    "assessment_result": "assessment_results",
    "intervention_plan": "intervention_plans",
    "intervention_action": "intervention_actions",
    "ai_recommendation": "ai_recommendations",
    "progress_event": "progress_events",
    "ai_feedback_request": "ai_feedback_requests",
    "ai_feedback_draft": "ai_feedback_drafts",
    "ai_feedback_decision": "ai_feedback_decisions",
}


# ---------------------------------------------------------------------------
# Result values.
# ---------------------------------------------------------------------------

VALUES = [
    # score, max_score, status, accepted
    (None, None, "draft", True),
    (0, 0.01, "submitted", True),
    (9999.99, 9999.99, "in_review", True),
    (3, 4, "complete", True),
    (None, 4, "draft", True),
    (3, None, "draft", True),
    (9999, 1, "complete", False),
    (-50, None, "complete", False),
    (None, 0, "draft", False),
    (None, -1, "draft", False),
    (float("nan"), None, "draft", False),
    (None, float("nan"), "draft", False),
    (float("nan"), float("nan"), "draft", False),
    (1, 2, "totally-made-up", False),
    (1, 2, "", False),
]


def insert_result(conn, score, max_score, status):
    row_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO public.assessment_results "
        "(id, organization_id, assessment_id, student_id, created_by, score, max_score, status) "
        "VALUES (%s, %s, %s, %s, %s, %s::float8::numeric, %s::float8::numeric, %s)",
        (row_id, ORG_A, ASSESSMENT_A, STUDENT_A, USER_A, score, max_score, status),
    )
    return row_id


@pytest.mark.parametrize("score,max_score,status,accepted", VALUES)
def test_the_database_and_the_api_accept_the_same_result_values(
    tx, score, max_score, status, accepted
):
    payload = {"assessment_id": ASSESSMENT_A, "score": score, "max_score": max_score, "status": status}
    if accepted:
        AssessmentResultCreateRequest(**payload)
    else:
        with pytest.raises(ValidationError):
            AssessmentResultCreateRequest(**payload)

    as_member(tx, AUTH_A)
    if accepted:
        insert_result(tx, score, max_score, status)
    else:
        with pytest.raises(psycopg.errors.CheckViolation):
            insert_result(tx, score, max_score, status)


@pytest.mark.parametrize(
    "assignment",
    ["score = 9999, max_score = 1", "score = -50", "score = 'NaN'", "status = 'totally-made-up'"],
)
@pytest.mark.parametrize("role", ["peer teacher", "service role"])
def test_an_existing_result_cannot_be_changed_to_a_bad_value(tx, role, assignment):
    if role == "peer teacher":
        as_member(tx, AUTH_PEER_A)
    else:
        tx.execute("SET LOCAL ROLE service_role")

    with pytest.raises(psycopg.errors.CheckViolation):
        tx.execute(f"UPDATE public.assessment_results SET {assignment} WHERE id = %s", (RESULT_A,))


# ---------------------------------------------------------------------------
# Student create and update.
# ---------------------------------------------------------------------------

STUDENT_INSERT = (
    "INSERT INTO public.students "
    "(id, organization_id, school_id, first_name, last_name, created_by) "
    f"VALUES (%s, '{ORG_A}', '{SCHOOL_A}', '{MARKER}', '{MARKER}', '{USER_A}')"
)


def test_a_direct_student_insert_and_peer_edit_are_audited(tx):
    row_id = str(uuid.uuid4())
    as_member(tx, AUTH_A)
    tx.execute(STUDENT_INSERT, (row_id,))
    as_member(tx, AUTH_PEER_A)
    changed = tx.execute(
        f"UPDATE public.students SET iep_status = TRUE, first_name = '{MARKER}2', "
        "birth_date = '2014-02-03' WHERE id = %s",
        (row_id,),
    ).rowcount
    as_owner(tx)

    assert changed == 1
    create, update = audit_rows(tx, row_id)
    assert create[:3] == ("student.create", USER_A, ORG_A)
    assert update[:3] == ("student.update", PEER_A, ORG_A)
    assert update[3] == {
        "changed_fields": ["birth_date", "first_name", "iep_status"],
        "actor_resolved": True,
    }
    stored = json.dumps([create[3], update[3]])
    assert MARKER not in stored and "2014" not in stored


def test_the_api_student_create_still_writes_exactly_one_row(real_client, admin_db):
    created = create_student(
        StudentCreateRequest(first_name="Persisted", last_name="Synthetic"),
        TEACHER_A,
        real_client,
    )

    assert [row[:2] for row in audit_rows(admin_db, created.id)] == [("student.create", USER_A)]


def test_a_service_role_student_update_is_marked_unresolved(tx):
    tx.execute("SET LOCAL ROLE service_role")
    tx.execute("UPDATE public.students SET grade_level = '7' WHERE id = %s", (STUDENT_A,))
    as_owner(tx)

    (update,) = audit_rows(tx, STUDENT_A, "student.update")
    assert update[1] == USER_A
    assert update[3]["actor_resolved"] is False


def test_a_student_update_that_changes_nothing_writes_no_row(tx):
    tx.execute("UPDATE public.students SET grade_level = grade_level WHERE id = %s", (STUDENT_A,))

    assert audit_rows(tx, STUDENT_A) == []


def test_a_direct_student_insert_is_not_saved_when_its_audit_row_cannot_be_written(tx):
    row_id = str(uuid.uuid4())
    block_audit_action(tx, "student.create")
    as_member(tx, AUTH_A)
    tx.execute("SAVEPOINT probe")

    with pytest.raises(psycopg.errors.CheckViolation):
        tx.execute(STUDENT_INSERT, (row_id,))
    tx.execute("ROLLBACK TO SAVEPOINT probe")
    as_owner(tx)

    assert not exists(tx, "students", row_id)


# ---------------------------------------------------------------------------
# Delete.
# ---------------------------------------------------------------------------


def test_deleting_a_student_records_every_record_removed_with_it(tx):
    ids = record_tree(tx)
    as_member(tx, AUTH_ADMIN_A)
    assert tx.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_A,)).rowcount == 1
    as_owner(tx)

    # intervention_actions has no organization of its own; once its plan is
    # gone, the plan's delete row is the record.
    for entity, row_id in ids.items():
        assert not exists(tx, TABLE[entity], row_id), entity
        if entity == "intervention_action":
            continue
        rows = audit_rows(tx, row_id, f"{entity}.delete")
        assert [row[1:3] for row in rows] == [(ADMIN_A, ORG_A)], entity
        assert rows[0][3]["actor_resolved"] is True, entity

    stored = json.dumps([
        row[0] for row in tx.execute(
            "SELECT metadata FROM public.audit_logs WHERE action LIKE '%%.delete'"
        ).fetchall()
    ])
    assert MARKER not in stored
    assert STUDENT_A in stored


@pytest.mark.parametrize(
    "entity",
    ["assessment_result", "intervention_plan", "intervention_action", "assessment"],
)
def test_an_admin_delete_through_the_data_api_is_audited(tx, entity):
    ids = record_tree(tx)
    as_member(tx, AUTH_ADMIN_A)
    deleted = tx.execute(f"DELETE FROM public.{TABLE[entity]} WHERE id = %s", (ids[entity],)).rowcount
    as_owner(tx)

    assert deleted == 1
    (row,) = audit_rows(tx, ids[entity], f"{entity}.delete")
    assert row[1:3] == (ADMIN_A, ORG_A)


def test_deleting_a_school_records_the_school_and_the_students_it_unlinks(tx):
    as_member(tx, AUTH_ADMIN_A)
    assert tx.execute("DELETE FROM public.schools WHERE id = %s", (SCHOOL_A,)).rowcount == 1
    as_owner(tx)

    assert [row[1] for row in audit_rows(tx, SCHOOL_A, "school.delete")] == [ADMIN_A]
    (update,) = audit_rows(tx, STUDENT_A, "student.update")
    assert update[1] == ADMIN_A
    assert update[3]["changed_fields"] == ["school_id"]


def test_a_service_role_delete_is_attributed_to_the_author_and_marked_unresolved(tx):
    tx.execute("SET LOCAL ROLE service_role")
    tx.execute("DELETE FROM public.assessment_results WHERE id = %s", (RESULT_A,))
    as_owner(tx)

    (row,) = audit_rows(tx, RESULT_A, "assessment_result.delete")
    assert row[1] == USER_A
    assert row[3]["actor_resolved"] is False


def test_a_refused_delete_writes_no_row(tx):
    as_member(tx, AUTH_A)
    deleted = tx.execute("DELETE FROM public.students WHERE id = %s", (STUDENT_A,)).rowcount
    as_owner(tx)

    assert deleted == 0
    assert audit_rows(tx, STUDENT_A) == []


@pytest.mark.parametrize("entity", ["student", "assessment_result"])
def test_a_record_is_not_deleted_when_its_audit_row_cannot_be_written(tx, entity):
    row_id = {"student": STUDENT_A, "assessment_result": RESULT_A}[entity]
    block_audit_action(tx, f"{entity}.delete")
    as_member(tx, AUTH_ADMIN_A)
    tx.execute("SAVEPOINT probe")

    with pytest.raises(psycopg.errors.CheckViolation):
        tx.execute(f"DELETE FROM public.{TABLE[entity]} WHERE id = %s", (row_id,))
    tx.execute("ROLLBACK TO SAVEPOINT probe")
    as_owner(tx)

    assert exists(tx, TABLE[entity], row_id)


def test_organization_offboarding_still_works_and_leaves_the_other_tenant_alone(tx):
    ids = record_tree(tx)

    tx.execute("DELETE FROM public.organizations WHERE id = %s", (ORG_A,))
    tx.execute("SET CONSTRAINTS ALL IMMEDIATE")

    for entity, row_id in ids.items():
        assert not exists(tx, TABLE[entity], row_id), entity
    remaining = dict(tx.execute(
        "SELECT organization_id::text, count(*) FROM public.audit_logs GROUP BY 1"
    ).fetchall())
    assert ORG_A not in remaining
    assert exists(tx, "organizations", ORG_B)


@pytest.mark.parametrize("role", ["anon", "authenticated"])
@pytest.mark.parametrize("function", ["aeos_audit_student", "aeos_audit_record_delete"])
def test_client_roles_hold_no_execute_on_the_audit_functions(admin_db, role, function):
    (held,) = admin_db.execute(
        "SELECT has_function_privilege(%s, %s, 'EXECUTE')", (role, f"public.{function}()")
    ).fetchone()
    assert held is False
