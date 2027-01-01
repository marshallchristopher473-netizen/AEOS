"""Executed proof for migration 010 against real PostgreSQL.

What the in-memory fake cannot show:

  * every intervention plan create and update writes an audit row in the same
    transaction, whichever path made it (the API or a teacher through the
    Supabase data API, both under RLS);
  * if the audit row cannot be written, the plan is not saved (atomicity),
    with a negative control proving the probe targets the audit write;
  * audit_logs refuses UPDATE for every role, with a negative control;
  * aeos_create_intervention_plan_from_ai_feedback() re-checks approval in the
    database, writes plan + create audit + provenance together, and allows one
    plan per decision;
  * audit metadata holds identifiers only, never plan or student text.

Synthetic rows only. Runs in a scratch database created and dropped for this
module (the same pattern as test_create_persists_real_db.py), so committed
rows cannot disturb the row counts of the shared RLS suites.
"""

import json
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from tests.test_ai_feedback_rls import insert_decision, insert_draft, reserve
from tests.test_create_persists_real_db import (  # noqa: F401 - fixtures are used by name
    RealDbClient,
    TEACHER_A,
    admin_db,
    connected_as,
    fresh_database,
    real_client,
    real_service_role_client,
)
from tests.test_rls_enforcement import (
    ADMIN_A,
    ASSESSMENT_A,
    AUTH_A,
    AUTH_ADMIN_A,
    DATABASE_URL,
    ORG_A,
    ORG_B,
    PEER_A,
    STUDENT_A,
    USER_A,
    _become,
    psycopg,
)

from app.api.intervention_plans import (  # noqa: E402
    InterventionPlanCreateRequest,
    InterventionPlanResponse,
    create_intervention_plan,
)
from app.models.ai_feedback import AiFeedbackPlanCreateRequest  # noqa: E402
from app.models.schemas import AuthenticatedActor  # noqa: E402
from app.services.ai_feedback.service import AiFeedbackService  # noqa: E402

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="AEOS_TEST_DATABASE_URL is not set; migration 010 tests require PostgreSQL",
)

PLAN_TITLE = "Synthetic M4 plan title"
PLAN_TEXT = "Synthetic teacher-approved plan text for M4."
CREATE_FN = "aeos_create_intervention_plan_from_ai_feedback"
PROVENANCE = "intervention_plan.created_from_ai_feedback"
# Many chains share this module's database; the rate limits are not under test.
UNLIMITED = {
    "user_hourly_requests": 10_000,
    "org_daily_requests": 10_000,
    "user_daily_cost_microusd": 10**12,
    "org_daily_cost_microusd": 10**12,
}


def plan_audit_rows(conn, plan_id):
    return conn.execute(
        "SELECT action, performed_by::text, organization_id::text, metadata "
        "FROM public.audit_logs WHERE entity_type = 'intervention_plan' AND entity_id = %s "
        "ORDER BY created_at, action",
        (plan_id,),
    ).fetchall()


def plan_count(conn, plan_id):
    return conn.execute(
        "SELECT count(*) FROM public.intervention_plans WHERE id = %s", (plan_id,)
    ).fetchone()[0]


def insert_plan_sql(conn, plan_id, created_by=USER_A, title=PLAN_TITLE):
    conn.execute(
        "INSERT INTO public.intervention_plans "
        "(id, organization_id, student_id, assessment_id, created_by, title, summary) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (plan_id, ORG_A, STUDENT_A, ASSESSMENT_A, created_by, title, PLAN_TEXT),
    )


@pytest.fixture
def tx(fresh_database):
    """A superuser connection whose work is always rolled back."""
    with psycopg.connect(fresh_database) as conn:
        conn.execute("SET lock_timeout = '10s'")
        try:
            yield conn
        finally:
            conn.rollback()


def approved_chain(conn, decision="accepted", decided_by=USER_A, requester=USER_A, text=PLAN_TEXT):
    """Committed request -> draft -> decision in organization A."""
    row, result = reserve(conn, limits=UNLIMITED, created_by=requester)
    assert result["outcome"] == "reserved"
    draft_id = insert_draft(conn, row["id"])
    decision_id = insert_decision(conn, draft_id, decision=decision, decided_by=decided_by, text=text)
    return {"request_id": row["id"], "draft_id": draft_id, "decision_id": decision_id}


def call_create(conn, chain, actor=USER_A, org=ORG_A, decision_id=None, status="draft", title=PLAN_TITLE):
    """Call the function as the API does. On error the caller's rollback
    (or ROLLBACK TO SAVEPOINT) also reverts the role."""
    conn.execute("SET ROLE service_role")
    (result,) = conn.execute(
        f"SELECT public.{CREATE_FN}(%s, %s, %s, %s, %s, %s, %s)",
        (org, actor, chain["draft_id"], decision_id or chain["decision_id"], title, status, "high"),
    ).fetchone()
    conn.execute("RESET ROLE")
    return result


# ---------------------------------------------------------------------------
# Every plan save is audited, whichever path made it.
# ---------------------------------------------------------------------------


def test_api_plan_create_writes_one_create_audit_row_with_identifiers_only(real_client, admin_db):
    created = create_intervention_plan(
        InterventionPlanCreateRequest(
            student_id=STUDENT_A, assessment_id=ASSESSMENT_A, title=PLAN_TITLE, summary=PLAN_TEXT
        ),
        TEACHER_A,
        real_client,
    )

    rows = plan_audit_rows(admin_db, created.id)
    assert [(r[0], r[1], r[2]) for r in rows] == [("intervention_plan.create", USER_A, ORG_A)]
    assert rows[0][3] == {
        "student_id": STUDENT_A, "assessment_id": ASSESSMENT_A, "status": "draft", "priority": "medium",
    }
    assert PLAN_TITLE not in json.dumps(rows[0][3]) and PLAN_TEXT not in json.dumps(rows[0][3])


def test_data_api_insert_and_update_are_audited_with_the_signed_in_actor(fresh_database, admin_db):
    plan_id = str(uuid.uuid4())
    with psycopg.connect(fresh_database) as teacher:
        _become(teacher, AUTH_A)
        insert_plan_sql(teacher, plan_id)
        teacher.commit()
    with psycopg.connect(fresh_database) as admin:
        _become(admin, AUTH_ADMIN_A)
        updated = admin.execute(
            "UPDATE public.intervention_plans SET status = 'active', title = 'Synthetic retitled' "
            "WHERE id = %s",
            (plan_id,),
        ).rowcount
        admin.commit()
    assert updated == 1

    rows = plan_audit_rows(admin_db, plan_id)
    assert [(r[0], r[1]) for r in rows] == [
        ("intervention_plan.create", USER_A),
        ("intervention_plan.update", ADMIN_A),
    ]
    assert rows[1][3] == {
        "changed_fields": ["status", "title"],
        "status_from": "draft",
        "status_to": "active",
        "actor_resolved": True,
    }
    assert "Synthetic retitled" not in json.dumps(rows[1][3])


def test_service_role_update_is_attributed_to_the_author_and_marked_unresolved(tx):
    plan_id = str(uuid.uuid4())
    insert_plan_sql(tx, plan_id)
    tx.execute("SET LOCAL ROLE service_role")
    tx.execute("UPDATE public.intervention_plans SET priority = 'high' WHERE id = %s", (plan_id,))
    tx.execute("RESET ROLE")

    rows = plan_audit_rows(tx, plan_id)
    assert [(r[0], r[1]) for r in rows] == [
        ("intervention_plan.create", USER_A),
        ("intervention_plan.update", USER_A),
    ]
    assert rows[1][3]["actor_resolved"] is False
    assert rows[1][3]["changed_fields"] == ["priority"]


def test_update_that_changes_nothing_writes_no_audit_row(tx):
    plan_id = str(uuid.uuid4())
    insert_plan_sql(tx, plan_id)
    tx.execute("UPDATE public.intervention_plans SET title = title WHERE id = %s", (plan_id,))

    assert [r[0] for r in plan_audit_rows(tx, plan_id)] == ["intervention_plan.create"]


# ---------------------------------------------------------------------------
# Atomicity: no plan without its audit row.
# ---------------------------------------------------------------------------


def _block_audit_action(conn, action):
    """Make the audit write for `action` fail. NOT VALID skips existing rows."""
    conn.execute(
        "ALTER TABLE public.audit_logs ADD CONSTRAINT probe_block_audit_action "
        f"CHECK (action <> '{action}') NOT VALID"
    )


def test_plan_is_not_saved_when_its_audit_row_cannot_be_written(tx):
    plan_id = str(uuid.uuid4())
    _block_audit_action(tx, "intervention_plan.create")
    tx.execute("SAVEPOINT probe")

    with pytest.raises(psycopg.errors.CheckViolation):
        insert_plan_sql(tx, plan_id)
    tx.execute("ROLLBACK TO SAVEPOINT probe")

    assert plan_count(tx, plan_id) == 0


def test_atomicity_negative_control_plan_saves_when_another_action_is_blocked(tx):
    """The probe constraint only fails the plan because it targets the plan's
    audit row; blocking a different action leaves the save working."""
    plan_id = str(uuid.uuid4())
    _block_audit_action(tx, "probe.unrelated_action")

    insert_plan_sql(tx, plan_id)

    assert plan_count(tx, plan_id) == 1


def test_plan_from_feedback_is_not_saved_when_its_provenance_row_fails(fresh_database, tx):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
    _block_audit_action(tx, PROVENANCE)
    tx.execute("SAVEPOINT probe")

    title = f"Synthetic atomicity probe {uuid.uuid4()}"
    with pytest.raises(psycopg.errors.CheckViolation):
        call_create(tx, chain, title=title)
    tx.execute("ROLLBACK TO SAVEPOINT probe")

    leaked = tx.execute(
        "SELECT count(*) FROM public.intervention_plans WHERE title = %s", (title,)
    ).fetchone()[0]
    stray_creates = tx.execute(
        "SELECT count(*) FROM public.audit_logs a WHERE a.action = 'intervention_plan.create' "
        "AND NOT EXISTS (SELECT 1 FROM public.intervention_plans p WHERE p.id = a.entity_id)"
    ).fetchone()[0]
    assert (leaked, stray_creates) == (0, 0)


# ---------------------------------------------------------------------------
# audit_logs is append-only.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("role", ["service_role", None])
def test_no_role_can_rewrite_an_audit_row(tx, role):
    plan_id = str(uuid.uuid4())
    insert_plan_sql(tx, plan_id)
    if role:
        tx.execute(f"SET LOCAL ROLE {role}")

    with pytest.raises(psycopg.errors.FeatureNotSupported):
        tx.execute(
            "UPDATE public.audit_logs SET performed_by = %s WHERE entity_id = %s", (PEER_A, plan_id)
        )


def test_append_only_negative_control_update_succeeds_without_the_trigger(tx):
    plan_id = str(uuid.uuid4())
    insert_plan_sql(tx, plan_id)
    tx.execute("ALTER TABLE public.audit_logs DISABLE TRIGGER audit_logs_append_only")

    updated = tx.execute(
        "UPDATE public.audit_logs SET performed_by = %s WHERE entity_id = %s", (PEER_A, plan_id)
    ).rowcount

    assert updated == 1, "without the trigger the update must succeed, or the trigger test proves nothing"


# ---------------------------------------------------------------------------
# Plan from teacher-approved AI feedback, inside the database.
# ---------------------------------------------------------------------------


def test_approved_decision_creates_plan_with_create_and_provenance_rows(fresh_database, admin_db):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup, decision="revised")
        result = call_create(setup, chain, status="active")

    assert result["outcome"] == "created"
    plan = result["plan"]
    assert (plan["summary"], plan["status"], plan["priority"]) == (PLAN_TEXT, "active", "high")
    assert (plan["student_id"], plan["assessment_id"], plan["created_by"]) == (STUDENT_A, ASSESSMENT_A, USER_A)
    InterventionPlanResponse(**plan)

    rows = plan_audit_rows(admin_db, plan["id"])
    assert sorted((r[0], r[1]) for r in rows) == [
        ("intervention_plan.create", USER_A),
        (PROVENANCE, USER_A),
    ]
    provenance = next(r[3] for r in rows if r[0] == PROVENANCE)
    assert provenance == {
        "draft_id": chain["draft_id"], "decision_id": chain["decision_id"], "decision": "revised",
    }
    assert all(PLAN_TEXT not in json.dumps(r[3]) and PLAN_TITLE not in json.dumps(r[3]) for r in rows)


def test_second_request_for_the_same_decision_is_already_created(fresh_database):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
        first = call_create(setup, chain)
        second = call_create(setup, chain)

    assert first["outcome"] == "created"
    assert second == {"outcome": "already_created", "intervention_plan_id": first["plan"]["id"]}


def test_one_provenance_row_per_decision_is_enforced_by_a_unique_index(fresh_database, tx):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
        first = call_create(setup, chain)

    with pytest.raises(psycopg.errors.UniqueViolation):
        tx.execute(
            "INSERT INTO public.audit_logs (id, organization_id, entity_type, entity_id, action, performed_by, metadata) "
            "VALUES (gen_random_uuid(), %s, 'intervention_plan', %s, %s, %s, %s)",
            (ORG_A, first["plan"]["id"], PROVENANCE, USER_A,
             json.dumps({"decision_id": chain["decision_id"]})),
        )


@pytest.mark.parametrize(
    ("setup_kwargs", "call_kwargs", "expected"),
    [
        ({"decision": "rejected", "text": None}, {}, "not_approved"),
        ({}, {"actor": PEER_A}, "not_owner"),
        ({}, {"org": ORG_B}, "not_found"),
        ({}, {"decision_id": str(uuid.uuid4())}, "not_approved"),
    ],
)
def test_database_refuses_unapproved_or_foreign_requests(fresh_database, admin_db, setup_kwargs, call_kwargs, expected):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup, **setup_kwargs)
        before = admin_db.execute("SELECT count(*) FROM public.intervention_plans").fetchone()[0]
        result = call_create(setup, chain, **call_kwargs)

    assert result == {"outcome": expected}
    assert admin_db.execute("SELECT count(*) FROM public.intervention_plans").fetchone()[0] == before


def test_an_earlier_approval_cannot_be_used_after_a_later_rejection(fresh_database, admin_db):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
        insert_decision(setup, chain["draft_id"], decision="rejected", text=None)
        result = call_create(setup, chain)

    assert result == {"outcome": "not_approved"}


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_client_roles_cannot_call_the_plan_function(fresh_database, role):
    with psycopg.connect(fresh_database) as conn:
        conn.execute(f"SET ROLE {role}")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                f"SELECT public.{CREATE_FN}(%s, %s, %s, %s, 'x', 'draft', 'low')",
                (ORG_A, USER_A, str(uuid.uuid4()), str(uuid.uuid4())),
            )


# ---------------------------------------------------------------------------
# The FastAPI service against the real function.
# ---------------------------------------------------------------------------


def test_service_creates_the_plan_through_the_database_function(
    fresh_database, real_client, real_service_role_client, admin_db
):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
    service = AiFeedbackService(
        real_client,
        SimpleNamespace(enabled=True, organization_allowlist=frozenset({ORG_A})),
        service_role_client=real_service_role_client,
    )

    plan = service.create_plan_from_feedback(
        chain["draft_id"], AiFeedbackPlanCreateRequest(title=PLAN_TITLE), TEACHER_A
    )

    assert plan["summary"] == PLAN_TEXT and plan["organization_id"] == ORG_A
    assert {r[0] for r in plan_audit_rows(admin_db, plan["id"])} == {"intervention_plan.create", PROVENANCE}

    with pytest.raises(HTTPException) as repeat:
        service.create_plan_from_feedback(
            chain["draft_id"], AiFeedbackPlanCreateRequest(title=PLAN_TITLE), TEACHER_A
        )
    assert repeat.value.status_code == 409
    assert repeat.value.detail["code"] == "plan_already_created"


def test_service_refuses_an_admin_acting_for_the_teacher(fresh_database, real_service_role_client):
    with psycopg.connect(fresh_database, autocommit=True) as setup:
        chain = approved_chain(setup)
    admin = AuthenticatedActor(user_id=ADMIN_A, organization_id=ORG_A, role="admin", auth_user_id=AUTH_ADMIN_A)

    with connected_as(fresh_database, "authenticated", AUTH_ADMIN_A) as admin_client:
        service = AiFeedbackService(
            admin_client,
            SimpleNamespace(enabled=True, organization_allowlist=frozenset({ORG_A})),
            service_role_client=real_service_role_client,
        )
        with pytest.raises(HTTPException) as refused:
            service.create_plan_from_feedback(
                chain["draft_id"], AiFeedbackPlanCreateRequest(title=PLAN_TITLE), admin
            )

    assert refused.value.status_code == 403
