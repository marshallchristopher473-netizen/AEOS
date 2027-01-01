"""Regressions for AEOS-P0-QUAL-95 findings F1 and F2.

F1: a failed database write or a rejected request must not put row contents,
request values or student writing in the server log.
F2: a malformed identifier, date or status must be refused with 422 before it
reaches the database, not crash as a 500.

An exception that escapes the application is printed in full by the web
server, chained exceptions included. `send` therefore counts the formatted
traceback of an escaping exception as log output, next to the captured log
records.

Synthetic data only. The database errors below copy the shape PostgREST
returns, including the "Failing row contains" detail.
"""

import json
import logging
import traceback
import uuid
from typing import NamedTuple

import httpx
import pytest
from postgrest.exceptions import APIError

from tests.fakes import ASSESSMENT_A, ORG_A, SCHOOL_A, STUDENT_A, FakeQuery
from tests.test_ai_feedback import (  # noqa: F401 - harness is a fixture
    draft_body,
    good_output,
    harness,
    ready_draft,
)

MARK = "SYNTHETIC-PRIVATE-MARKER"
BAD = "not-a-uuid"
HALF_EMOJI = "\ud83d"
DRAFT = "00000000-0000-4000-8000-000000000001"

STUDENT = {"first_name": "Synthetic", "last_name": "Student"}
ASSESSMENT = {"student_id": STUDENT_A, "title": "Synthetic screen", "assessment_type": "ela"}
RESULT = {"assessment_id": ASSESSMENT_A}
PLAN = {"student_id": STUDENT_A, "title": "Synthetic plan"}
REJECTION = {"decision": "rejected", "teacher_confirmed": True}


class Outcome(NamedTuple):
    status: int
    body: str
    log: str


@pytest.fixture
def send(harness, caplog):  # noqa: F811
    caplog.set_level(logging.DEBUG, logger="aeos")

    def _send(method, path, body=None):
        caplog.clear()
        try:
            response = harness["client"].request(
                method,
                path,
                # Encoded here because the test client refuses to send half an
                # emoji or NaN, and a real caller can send both.
                content=None if body is None else json.dumps(body),
                headers={"Idempotency-Key": str(uuid.uuid4()), "Content-Type": "application/json"},
            )
        except Exception as exc:  # noqa: BLE001 - what the web server would print
            escaped = "".join(traceback.format_exception(exc))
            return Outcome(500, "Internal Server Error", caplog.text + escaped)
        return Outcome(response.status_code, response.text, caplog.text)

    return _send


def database_error(code, message="synthetic database error", details=None):
    return APIError({"code": code, "message": message, "details": details, "hint": None})


def failing_row(*values):
    return database_error(
        "23514",
        "new row violates check constraint",
        f"Failing row contains ({', '.join(map(str, values))}).",
    )


def fail_insert(monkeypatch, table, error):
    execute = FakeQuery.execute

    def _execute(self):
        if self.operation == "insert" and self.table == table:
            raise error
        return execute(self)

    monkeypatch.setattr(FakeQuery, "execute", _execute)


def assert_logged_safely(outcome, operation, code, *private):
    assert outcome.status == 500
    for value in (MARK, ORG_A, STUDENT_A, *private):
        assert value not in outcome.log
        assert value not in outcome.body
    assert "Traceback" not in outcome.log
    assert f"request failed: operation={operation} code={code}\n" in outcome.log


# ---------------------------------------------------------------------------
# F1: nothing private in the log. One test per trigger in the QUAL-95 table.
# ---------------------------------------------------------------------------


def test_f1_1_duplicate_student_number_is_not_logged(send, monkeypatch):
    fail_insert(monkeypatch, "students", database_error(
        "23505",
        'duplicate key value violates unique constraint "students_org_student_number_unique"',
        f"Key (organization_id, student_number)=({ORG_A}, {MARK}) already exists.",
    ))

    outcome = send("POST", "/students", {**STUDENT, "student_number": MARK})

    assert_logged_safely(outcome, "POST /students", "23505")


def test_f1_2_impossible_birth_date_is_not_logged(send, harness, monkeypatch):  # noqa: F811
    typed = "31/02/2015"
    fail_insert(monkeypatch, "students", database_error(
        "22008", f'date/time field value out of range: "{typed}"'
    ))

    outcome = send("POST", "/students", {**STUDENT, "birth_date": typed})

    assert outcome.status == 422
    assert outcome.log == ""
    assert typed not in outcome.body
    assert harness["db"].queries == []


@pytest.mark.parametrize(
    ("path", "body", "field"),
    [
        ("/ai-feedback/drafts", draft_body(), "response_text"),
        ("/students", STUDENT, "last_name"),
    ],
)
def test_f1_3_half_an_emoji_does_not_log_the_field(send, path, body, field):
    outcome = send("POST", path, {**body, field: f"{MARK} {HALF_EMOJI} text"})

    assert outcome.status == 422
    assert outcome.log == ""
    assert MARK not in outcome.body
    assert json.loads(outcome.body)["detail"][0]["loc"] == ["body", field]


@pytest.mark.parametrize(
    ("path", "table", "body"),
    [
        ("/students", "students", {**STUDENT, "last_name": MARK, "iep_status": True}),
        ("/assessments", "assessments", {**ASSESSMENT, "notes": MARK}),
        ("/assessment-results", "assessment_results", {**RESULT, "summary": MARK}),
        ("/intervention-plans", "intervention_plans", {**PLAN, "summary": MARK}),
    ],
)
def test_f1_4_constraint_failure_does_not_log_the_row(send, monkeypatch, path, table, body):
    fail_insert(monkeypatch, table, failing_row(uuid.uuid4(), ORG_A, STUDENT_A, MARK, True))

    outcome = send("POST", path, body)

    assert_logged_safely(outcome, f"POST {path}", "23514")


def test_f1_5_reservation_failure_does_not_log_student_writing(send, harness):  # noqa: F811
    writing = f"{MARK} synthetic student writing"

    def fail(_client, params):
        raise failing_row(ORG_A, STUDENT_A, params["p_request"]["response_text"])

    harness["db"].rpc_handlers["aeos_reserve_ai_feedback_request"] = fail

    outcome = send("POST", "/ai-feedback/drafts", draft_body(response_text=writing))

    assert_logged_safely(outcome, "POST /ai-feedback/drafts", "23514", writing)


def test_f1_6_decision_failure_then_unreachable_database_does_not_log_approved_text(
    send, harness, monkeypatch  # noqa: F811
):
    draft = ready_draft(harness)
    execute = FakeQuery.execute
    state = {"down": False}

    def _execute(self):
        if state["down"]:
            raise httpx.ConnectError("connection refused")
        if self.operation == "insert" and self.table == "ai_feedback_decisions":
            state["down"] = True
            raise failing_row(ORG_A, self.payload["approved_text"])
        return execute(self)

    monkeypatch.setattr(FakeQuery, "execute", _execute)

    outcome = send(
        "POST",
        f"/ai-feedback/drafts/{draft['id']}/decisions",
        {"decision": "revised", "approved_text": f"{MARK} revised", "teacher_confirmed": True},
    )

    assert state["down"], "the double failure was not exercised"
    assert_logged_safely(
        outcome, "POST /ai-feedback/drafts/{draft_id}/decisions", "ConnectError", draft["id"]
    )


# The rule behind F1 is that no database or validation error reaches the log
# with its contents, so these cover the same hole on paths not in the table.


def test_read_failure_logs_the_route_template_not_the_requested_id(send, monkeypatch):
    def _execute(self):
        raise database_error("57014", f"canceling statement: {MARK}")

    monkeypatch.setattr(FakeQuery, "execute", _execute)

    outcome = send("GET", f"/students/{STUDENT_A}")

    assert_logged_safely(outcome, "GET /students/{student_id}", "57014")


def test_error_code_is_logged_only_when_it_looks_like_a_code(send, monkeypatch):
    fail_insert(monkeypatch, "students", database_error(f"{MARK} not a code"))

    assert_logged_safely(send("POST", "/students", STUDENT), "POST /students", "unrecognized")


def test_stored_row_that_fails_response_validation_is_not_logged(send, harness):  # noqa: F811
    harness["db"].tables["students"][0]["last_name"] = [MARK]

    outcome = send("GET", "/students")

    assert outcome.status == 500
    assert MARK not in outcome.log and MARK not in outcome.body
    assert "request failed: operation=GET /students code=ValidationError at=api/students.py:" in outcome.log


def test_unexpected_error_logs_its_type_and_place_but_not_its_message(send, monkeypatch):
    fail_insert(monkeypatch, "students", RuntimeError(MARK))

    outcome = send("POST", "/students", STUDENT)

    assert outcome.status == 500
    assert json.loads(outcome.body) == {"detail": "Internal server error"}
    assert MARK not in outcome.log and "Traceback" not in outcome.log
    assert (
        "request failed: operation=POST /students code=RuntimeError at=services/tenant_scope.py:"
        in outcome.log
    )


def test_number_that_json_cannot_repeat_is_a_422(send):
    outcome = send("POST", "/assessment-results", {**RESULT, "summary": MARK, "score": float("nan")})

    assert outcome.status == 422
    assert outcome.log == ""
    assert MARK not in outcome.body


# ---------------------------------------------------------------------------
# F2: every malformed input in the QUAL-95 probe is a 422 before the database.
# ---------------------------------------------------------------------------


@pytest.fixture
def typed_database(monkeypatch):
    """Refuse the malformed value the way PostgreSQL does for a typed column."""
    execute = FakeQuery.execute

    def _execute(self):
        if BAD in {**self.filters, **(self.payload or {})}.values():
            raise database_error("22P02", f'invalid input syntax: "{BAD}"')
        return execute(self)

    monkeypatch.setattr(FakeQuery, "execute", _execute)


@pytest.mark.parametrize(
    ("method", "path", "body", "field"),
    [
        ("GET", f"/students/{BAD}", None, "student_id"),
        ("GET", f"/assessments/{BAD}", None, "assessment_id"),
        ("GET", f"/assessment-results/{BAD}", None, "assessment_result_id"),
        ("GET", f"/intervention-plans/{BAD}", None, "plan_id"),
        ("GET", f"/intervention-plans/{BAD}/audit-events", None, "plan_id"),
        ("GET", f"/assessment-results?assessment_id={BAD}", None, "assessment_id"),
        ("GET", f"/ai-feedback/drafts?assessment_id={BAD}", None, "assessment_id"),
        ("GET", f"/ai-feedback/drafts/{BAD}", None, "draft_id"),
        ("POST", "/students", {**STUDENT, "school_id": BAD}, "school_id"),
        ("POST", "/students", {**STUDENT, "birth_date": BAD}, "birth_date"),
        ("POST", "/assessment-results", {"assessment_id": BAD}, "assessment_id"),
        ("POST", "/intervention-plans", {**PLAN, "student_id": BAD}, "student_id"),
        ("POST", "/intervention-plans", {**PLAN, "assessment_id": BAD}, "assessment_id"),
        ("POST", "/ai-feedback/drafts", draft_body(assessment_id=BAD), "assessment_id"),
        ("POST", f"/ai-feedback/drafts/{BAD}/decisions", REJECTION, "draft_id"),
        ("POST", f"/ai-feedback/drafts/{BAD}/intervention-plan", {"title": "Plan"}, "draft_id"),
        ("POST", "/assessments", {**ASSESSMENT, "status": BAD}, "status"),
    ],
)
def test_f2_malformed_value_is_a_422_before_the_database(
    send, harness, admin_actor_a, typed_database, method, path, body, field  # noqa: F811
):
    if path.endswith("/audit-events"):
        harness["actor"] = admin_actor_a

    outcome = send(method, path, body)

    assert outcome.status == 422
    [error] = json.loads(outcome.body)["detail"]
    assert error["loc"][-1] == field
    assert outcome.log == ""
    assert harness["db"].queries == []


@pytest.mark.parametrize("unstorable", ["\x00", HALF_EMOJI], ids=["nul", "half-emoji"])
@pytest.mark.parametrize(
    ("path", "body", "field"),
    [
        ("/students", STUDENT, "last_name"),
        ("/students", STUDENT, "student_number"),
        ("/assessments", ASSESSMENT, "notes"),
        ("/assessment-results", RESULT, "summary"),
        ("/intervention-plans", PLAN, "summary"),
        ("/ai-feedback/drafts", draft_body(), "response_text"),
        (f"/ai-feedback/drafts/{DRAFT}/decisions",
         {"decision": "revised", "teacher_confirmed": True}, "approved_text"),
        (f"/ai-feedback/drafts/{DRAFT}/intervention-plan", {}, "title"),
    ],
)
def test_f2_text_postgresql_cannot_store_is_a_422(
    send, harness, path, body, field, unstorable  # noqa: F811
):
    outcome = send("POST", path, {**body, field: f"{MARK} {unstorable} text"})

    assert outcome.status == 422
    [error] = json.loads(outcome.body)["detail"]
    assert error["loc"] == ["body", field]
    assert outcome.log == "" and MARK not in outcome.body
    assert harness["db"].queries == []


@pytest.mark.parametrize(
    "value",
    # Pydantic alone would read the numeric ones as Unix timestamps.
    ["31/02/2015", "2015-02-31", "2015-13-01", "20150203", "1234569600", 1234569600, "today", ""],
)
def test_birth_date_must_be_a_real_iso_date(send, harness, value):  # noqa: F811
    assert send("POST", "/students", {**STUDENT, "birth_date": value}).status == 422
    assert harness["db"].queries == []


def test_birth_date_in_year_zero_is_a_422(send, harness):  # noqa: F811
    # Python has no year 0, and Pydantic reports it as a crash, not as bad input.
    outcome = send("POST", "/students", {**STUDENT, "birth_date": "0000-01-01"})

    assert outcome.status == 422
    [error] = json.loads(outcome.body)["detail"]
    assert error["loc"] == ["body", "birth_date"]
    assert outcome.log == ""
    assert harness["db"].queries == []


# ---------------------------------------------------------------------------
# Controls: valid input still works, and authentication still answers first.
# ---------------------------------------------------------------------------


def test_valid_values_reach_the_database_as_json(send, harness):  # noqa: F811
    harness["provider"].completions = [good_output()]
    requests = [
        ("/students", {**STUDENT, "school_id": SCHOOL_A.upper(), "birth_date": "2015-02-03"}),
        ("/assessments", {**ASSESSMENT, "status": "in_review"}),
        ("/assessment-results", {**RESULT, "score": 5, "max_score": 10}),
        ("/intervention-plans", {**PLAN, "assessment_id": ASSESSMENT_A.upper()}),
        ("/ai-feedback/drafts", draft_body(assessment_id=ASSESSMENT_A.upper())),
    ]
    for path, body in requests:
        outcome = send("POST", path, body)
        assert outcome.status == 201, (path, outcome.body)
        assert outcome.log == ""

    # UUID and date objects would fail here, as they do in the real client.
    json.dumps(harness["db"].queries)
    [student] = [q for q in harness["db"].queries if q["table"] == "students" and q["operation"] == "insert"]
    assert student["payload"]["school_id"] == SCHOOL_A
    assert student["payload"]["birth_date"] == "2015-02-03"


def test_malformed_id_without_a_token_is_still_a_401(public_client):
    for path in (f"/students/{BAD}", f"/ai-feedback/drafts?assessment_id={BAD}"):
        assert public_client.get(path).status_code == 401


def test_malformed_id_from_a_non_admin_is_still_a_403(api_client):
    assert api_client.get(f"/intervention-plans/{BAD}/audit-events").status_code == 403
