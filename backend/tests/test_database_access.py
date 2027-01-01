"""Whose authority each request uses at the database.

Business routes act as the signed-in user, so PostgreSQL row-level security
still separates tenants when an application filter is missing. The service-role
key bypasses row-level security and is limited to four routes, one job each.

The last section removes every organization filter from the application and
runs the real routes against PostgreSQL. The same requests made with the
service role are the control: they must expose the other tenant, which proves
the test can see a leak.

Synthetic rows only.
"""

import threading
from pathlib import Path

import httpx
import pytest
from fastapi import Depends, HTTPException
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
from postgrest import SyncPostgrestClient

from app.core.ai_feedback_settings import get_ai_feedback_settings
from app.core.auth import get_current_user, security_scheme
from app.core.dependencies import get_current_actor
from app.main import app
from app.services import supabase_service
from app.services.ai_feedback.provider import get_feedback_provider_factory
from app.services.supabase_service import get_supabase_admin_client, get_supabase_user_client
from tests import test_ai_feedback as ai
from tests.fakes import ORG_A as FAKE_ORG_A, STUDENT_A as FAKE_STUDENT_A, FakeClient, seeded_tables
from tests.test_ai_feedback_rls import insert_draft, reserve
from tests.test_create_persists_real_db import (  # noqa: F401 - fixtures are used by name
    RealDbClient,
    admin_db,
    connected_as,
    fresh_database,
)
from tests.test_rls_enforcement import (
    ASSESSMENT_A,
    ASSESSMENT_B,
    AUTH_ADMIN_A,
    DATABASE_URL,
    ORG_A,
    ORG_B,
    PLAN_A,
    PLAN_B,
    RESULT_A,
    RESULT_B,
    STUDENT_A,
    STUDENT_B,
    USER_B,
)

APP = Path(__file__).resolve().parents[1] / "app"
DRAFTS = "/ai-feedback/drafts"

SERVICE_ROLE_ROUTES = {
    ("GET", "/students/{student_id}"),
    ("POST", DRAFTS),
    ("POST", f"{DRAFTS}/{{draft_id}}/decisions"),
    ("POST", f"{DRAFTS}/{{draft_id}}/intervention-plan"),
}


@pytest.fixture(autouse=True)
def _reset_overrides():
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Which routes hold which key.
# ---------------------------------------------------------------------------


def _calls(dependant):
    found = {dependant.call}
    for child in dependant.dependencies:
        found |= _calls(child)
    return found


def _business_routes():
    return {
        (method, route.path): _calls(route.dependant)
        for route in app.routes
        if isinstance(route, APIRoute) and route.path != "/health"
        for method in route.methods
    }


def test_every_business_route_acts_as_the_signed_in_user():
    routes = _business_routes()

    assert len(routes) == 18
    assert [name for name, calls in routes.items() if get_supabase_user_client not in calls] == []


def test_the_service_role_key_is_limited_to_the_four_listed_routes():
    holders = {name for name, calls in _business_routes().items() if get_supabase_admin_client in calls}

    assert holders == SERVICE_ROLE_ROUTES


def test_no_other_source_file_reaches_for_the_service_role_key():
    """Catches a direct call, which the dependency graph above cannot see."""
    def users_of(name):
        return {
            path.relative_to(APP).as_posix() for path in APP.rglob("*.py") if name in path.read_text()
        }

    assert users_of("get_supabase_admin_client") == {
        "api/ai_feedback.py", "api/students.py", "services/supabase_service.py",
    }
    assert users_of("SUPABASE_SERVICE_ROLE_KEY") == {"core/config.py", "services/supabase_service.py"}


# ---------------------------------------------------------------------------
# What those four routes do with it.
# ---------------------------------------------------------------------------


@pytest.fixture
def split_databases(actor_a):
    """The same rows behind two clients, so each query shows whose key it used."""
    as_user, as_service_role = FakeClient(seeded_tables()), FakeClient()
    as_service_role.tables = as_user.tables
    provider = ai.FakeProvider([ai.good_output()])
    app.dependency_overrides.update({
        get_current_actor: lambda: actor_a,
        get_supabase_user_client: lambda: as_user,
        get_supabase_admin_client: lambda: as_service_role,
        get_ai_feedback_settings: lambda: ai.settings(),
        get_feedback_provider_factory: lambda: (lambda _settings: provider),
    })
    with TestClient(app) as client:
        yield {"client": client, "user": as_user, "service_role": as_service_role}


def _operations(client):
    done = [(q["operation"], q["table"] or q["payload"]["name"]) for q in client.queries]
    client.queries.clear()
    return done


def test_the_service_role_client_makes_only_the_listed_writes(split_databases):
    client, service_role = split_databases["client"], split_databases["service_role"]

    assert client.get(f"/students/{FAKE_STUDENT_A}").status_code == 200
    assert _operations(service_role) == [("insert", "audit_logs")]

    draft = ai.post_draft(split_databases)
    assert draft.status_code == 201, draft.json()
    assert _operations(service_role) == [
        ("rpc", "aeos_reserve_ai_feedback_request"), ("insert", "ai_feedback_drafts"),
    ]

    draft_id = draft.json()["id"]
    decided = ai.post_decision(
        split_databases, draft_id, decision="accepted", approved_text=draft.json()["draft_text"]
    )
    assert decided.status_code == 201, decided.json()
    assert _operations(service_role) == [("insert", "ai_feedback_decisions")]

    plan = client.post(f"{DRAFTS}/{draft_id}/intervention-plan", json={"title": "Synthetic plan"})
    assert plan.status_code == 201, plan.json()
    assert _operations(service_role) == [("rpc", "aeos_create_intervention_plan_from_ai_feedback")]

    # Every read those routes made used the teacher's own access.
    assert {operation for operation, _ in _operations(split_databases["user"])} == {"select"}


# ---------------------------------------------------------------------------
# The per-request client.
# ---------------------------------------------------------------------------


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(supabase_service, "SUPABASE_URL", "https://project.example.test")
    monkeypatch.setattr(supabase_service, "SUPABASE_ANON_KEY", "synthetic-anon-key")
    monkeypatch.setattr(supabase_service, "SUPABASE_SERVICE_ROLE_KEY", "synthetic-service-role-key")


def _bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


@pytest.mark.parametrize("role", [None, "", "anon", "service_role", "postgres", ["authenticated"]])
def test_only_a_signed_in_users_token_may_choose_the_database_role(configured, role):
    """PostgREST switches to the role the token names; service_role would
    bypass row-level security."""
    claims = {"sub": "auth-user-a"} if role is None else {"sub": "auth-user-a", "role": role}

    with pytest.raises(HTTPException) as refused:
        next(get_supabase_user_client(claims, _bearer("token")))

    assert refused.value.status_code == 401


def test_the_connection_is_closed_when_the_request_ends(configured):
    dependency = get_supabase_user_client({"role": "authenticated"}, _bearer("token"))
    client = next(dependency)
    assert client.session.is_closed is False

    dependency.close()

    assert client.session.is_closed is True


def test_overlapping_requests_each_carry_their_own_token(configured, monkeypatch):
    """Two people list students at the same moment. The barrier holds both
    requests open at the database together, so a shared client would show up
    as one person's token on the other's query."""
    both_waiting = threading.Barrier(2, timeout=10)
    sent = []

    def database(request):
        token = request.headers["authorization"].removeprefix("Bearer ")
        table = request.url.path.rsplit("/", 1)[-1]
        sent.append((token, table, request.headers["apikey"]))
        if table == "students":
            both_waiting.wait()
            return httpx.Response(200, json=[])
        if table == "organizations":
            return httpx.Response(200, json=[{"id": FAKE_ORG_A, "status": "active"}])
        assert request.url.params["auth_user_id"] == f"eq.subject-of-{token}"
        return httpx.Response(200, json=[{
            "id": f"user-of-{token}", "organization_id": FAKE_ORG_A,
            "auth_user_id": f"subject-of-{token}", "role": "teacher", "status": "active",
        }])

    class LocalPostgrest(SyncPostgrestClient):
        def create_session(self, base_url, headers, timeout, verify=True):
            session = super().create_session(base_url, headers, timeout, verify)
            session._transport = httpx.MockTransport(database)
            session._mounts = {}
            return session

    monkeypatch.setattr(supabase_service, "SyncPostgrestClient", LocalPostgrest)

    async def verified(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)):
        return {"sub": f"subject-of-{credentials.credentials}", "role": "authenticated"}

    app.dependency_overrides[get_current_user] = verified
    statuses = {}
    with TestClient(app) as client:
        def ask(token):
            statuses[token] = client.get("/students", headers={"Authorization": f"Bearer {token}"}).status_code

        people = [threading.Thread(target=ask, args=(name,)) for name in ("ana", "ben")]
        for person in people:
            person.start()
        for person in people:
            person.join(timeout=20)

    assert statuses == {"ana": 200, "ben": 200}
    assert sorted(sent) == [
        (name, table, "synthetic-anon-key")
        for name in ("ana", "ben")
        for table in ("organizations", "students", "users")
    ]


# ---------------------------------------------------------------------------
# The application's organization filter is gone. Who still keeps tenants apart?
# ---------------------------------------------------------------------------


class NoOrganizationFilter(RealDbClient):
    """Every organization filter the application adds is dropped."""

    def select(self, table, columns, filters, row_limit):
        kept = [(column, value) for column, value in filters if column != "organization_id"]
        return super().select(table, columns, kept, row_limit)


def _exposures(url, role, auth_user_id, draft_b):
    """Sign in as organization A's admin, the most any member of A may see, and
    return every request that reached organization B."""
    with connected_as(url, role, auth_user_id, NoOrganizationFilter) as client_for_routes, \
            connected_as(url, "service_role", adapter=NoOrganizationFilter) as service_role:
        app.dependency_overrides.update({
            get_current_user: lambda: {"sub": AUTH_ADMIN_A, "role": "authenticated"},
            get_supabase_user_client: lambda: client_for_routes,
            get_supabase_admin_client: lambda: service_role,
            get_ai_feedback_settings: lambda: ai.settings(organization_allowlist=frozenset({ORG_A, ORG_B})),
        })
        exposed = set()
        with TestClient(app) as client:
            for path, own in (
                ("/students", STUDENT_A), ("/assessments", ASSESSMENT_A),
                ("/assessment-results", RESULT_A), ("/intervention-plans", PLAN_A),
            ):
                rows = client.get(path).json()
                assert own in {row["id"] for row in rows}, f"{path} lost organization A's own rows"
                if any(row["organization_id"] != ORG_A for row in rows):
                    exposed.add(f"GET {path}")
                assert client.get(f"{path}/{own}").status_code == 200

            for path in (
                f"/students/{STUDENT_B}", f"/assessments/{ASSESSMENT_B}",
                f"/assessment-results/{RESULT_B}", f"/intervention-plans/{PLAN_B}",
                f"/intervention-plans/{PLAN_B}/audit-events",
                f"{DRAFTS}?assessment_id={ASSESSMENT_B}", f"{DRAFTS}/{draft_b}",
            ):
                status_code = client.get(path).status_code
                assert status_code in (200, 404), path
                if status_code == 200:
                    exposed.add(f"GET {path}")

            for path, body in (
                ("/assessments", {"student_id": STUDENT_B, "title": "T", "assessment_type": "ela"}),
                ("/intervention-plans", {"student_id": STUDENT_B, "title": "T"}),
            ):
                status_code = client.post(path, json=body).status_code
                assert status_code in (201, 404), path
                if status_code == 201:
                    exposed.add(f"POST {path}")
        app.dependency_overrides.clear()
        return exposed


@pytest.mark.skipif(not DATABASE_URL, reason="AEOS_TEST_DATABASE_URL is not set; this test requires PostgreSQL")
def test_without_the_application_filter_the_database_still_separates_tenants(fresh_database, admin_db):
    request, outcome = reserve(
        admin_db, organization_id=ORG_B, assessment_id=ASSESSMENT_B, student_id=STUDENT_B, created_by=USER_B
    )
    assert outcome["outcome"] == "reserved"
    draft_b = insert_draft(admin_db, request["id"], org=ORG_B)

    assert _exposures(fresh_database, "authenticated", AUTH_ADMIN_A, draft_b) == set()

    # Control: with the service role, all 13 requests reach organization B.
    assert len(_exposures(fresh_database, "service_role", None, draft_b)) == 13
