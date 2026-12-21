from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


ORG_A = "11111111-1111-4111-8111-111111111111"
ORG_B = "22222222-2222-4222-8222-222222222222"
USER_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
USER_SUPPORT_A = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
STUDENT_A = "33333333-3333-4333-8333-333333333333"
STUDENT_B = "44444444-4444-4444-8444-444444444444"
ASSESSMENT_A = "55555555-5555-4555-8555-555555555555"
ASSESSMENT_B = "66666666-6666-4666-8666-666666666666"
PLAN_A = "77777777-7777-4777-8777-777777777777"
PLAN_B = "88888888-8888-4888-8888-888888888888"
SCHOOL_A = "99999999-9999-4999-8999-999999999999"
SCHOOL_B = "10101010-1010-4010-8010-101010101010"
ASSESSMENT_RESULT_A = "12121212-1212-4212-8212-121212121212"
ASSESSMENT_RESULT_B = "13131313-1313-4313-8313-131313131313"


@dataclass
class FakeResponse:
    data: List[Dict[str, Any]]


class FakeQuery:
    def __init__(self, client: "FakeClient", table: str):
        self.client = client
        self.table = table
        self.operation = "select"
        self.filters: Dict[str, Any] = {}
        self.payload: Optional[Dict[str, Any]] = None
        self.row_limit: Optional[int] = None

    def select(self, *_args, **_kwargs):
        self.operation = "select"
        return self

    def insert(self, payload):
        self.operation = "insert"
        self.payload = deepcopy(payload)
        return self

    def eq(self, column: str, value: Any):
        self.filters[column] = value
        return self

    def limit(self, value: int):
        self.row_limit = value
        return self

    def execute(self) -> FakeResponse:
        self.client.queries.append(
            {
                "table": self.table,
                "operation": self.operation,
                "filters": deepcopy(self.filters),
                "payload": deepcopy(self.payload),
            }
        )

        if self.operation == "insert":
            row = deepcopy(self.payload or {})
            row.setdefault("id", self.client.next_id())
            self.client.tables.setdefault(self.table, []).append(row)
            return FakeResponse([deepcopy(row)])

        rows = [
            deepcopy(row)
            for row in self.client.tables.get(self.table, [])
            if all(row.get(key) == value for key, value in self.filters.items())
        ]
        if self.row_limit is not None:
            rows = rows[: self.row_limit]
        return FakeResponse(rows)


class FakeRpc:
    def __init__(self, client: "FakeClient", name: str, params: Dict[str, Any]):
        self.client = client
        self.name = name
        self.params = deepcopy(params)

    def execute(self) -> FakeResponse:
        self.client.queries.append(
            {"table": None, "operation": "rpc", "filters": {}, "payload": {"name": self.name, **self.params}}
        )
        handler = self.client.rpc_handlers.get(self.name)
        if handler is None:
            raise AssertionError(f"unexpected rpc: {self.name}")
        return FakeResponse(handler(self.client, deepcopy(self.params)))


def fake_reserve_ai_feedback_request(client: "FakeClient", params: Dict[str, Any]):
    """Mirror of public.aeos_reserve_ai_feedback_request (migration 006).

    The fake has no clock, so every stored row counts as inside both windows.
    The SQL itself is exercised against PostgreSQL in test_ai_feedback_rls.py.
    """
    request = params["p_request"]
    limits = params["p_limits"]
    rows = client.tables.setdefault("ai_feedback_requests", [])
    drafts = {row["request_id"]: row for row in client.tables.get("ai_feedback_drafts", [])}
    org, user = request["organization_id"], request["created_by"]

    for row in rows:
        if (row["organization_id"], row["created_by"], row["request_key"]) == (org, user, request["request_key"]):
            return {"outcome": "duplicate", "request_id": row["id"]}

    def cost(row):
        draft = drafts.get(row["id"])
        return draft["actual_cost_microusd"] if draft else row["reserved_cost_microusd"]

    org_rows = [row for row in rows if row["organization_id"] == org]
    user_rows = [row for row in org_rows if row["created_by"] == user]
    if len(user_rows) >= limits["user_hourly_requests"]:
        return {"outcome": "user_rate_limited"}
    if len(org_rows) >= limits["org_daily_requests"]:
        return {"outcome": "org_rate_limited"}
    if sum(map(cost, user_rows)) + request["reserved_cost_microusd"] > limits["user_daily_cost_microusd"]:
        return {"outcome": "user_budget_exceeded"}
    if sum(map(cost, org_rows)) + request["reserved_cost_microusd"] > limits["org_daily_cost_microusd"]:
        return {"outcome": "org_budget_exceeded"}

    rows.append(deepcopy(request))
    return {"outcome": "reserved", "request_id": request["id"]}


def fake_create_intervention_plan_from_ai_feedback(client: "FakeClient", params: Dict[str, Any]):
    """Mirror of public.aeos_create_intervention_plan_from_ai_feedback
    (migration 010): the same checks and outcomes, then the plan and its
    provenance audit row. The database also writes an
    'intervention_plan.create' row through a trigger; that trigger and the
    single-transaction guarantee are exercised against PostgreSQL in
    test_intervention_plan_audit_db.py.
    """
    org, actor = params["p_organization_id"], params["p_actor_id"]
    draft_id, decision_id = params["p_draft_id"], params["p_decision_id"]
    draft = next(
        (row for row in client.tables.get("ai_feedback_drafts", [])
         if row["id"] == draft_id and row["organization_id"] == org),
        None,
    )
    request = draft and next(
        (row for row in client.tables.get("ai_feedback_requests", [])
         if row["id"] == draft["request_id"] and row["organization_id"] == org),
        None,
    )
    if request is None:
        return {"outcome": "not_found"}
    if request["created_by"] != actor:
        return {"outcome": "not_owner"}

    decisions = [
        row for row in client.tables.get("ai_feedback_decisions", [])
        if row["draft_id"] == draft_id and row["organization_id"] == org
    ]
    latest = decisions[-1] if decisions else None
    text = (latest or {}).get("approved_text")
    if (
        latest is None
        or latest["id"] != decision_id
        or latest["decision"] not in ("accepted", "revised")
        or not text
        or not text.strip()
        or latest["decided_by"] != actor
    ):
        return {"outcome": "not_approved"}

    audits = client.tables.setdefault("audit_logs", [])
    for row in audits:
        if (
            row["organization_id"] == org
            and row["action"] == "intervention_plan.created_from_ai_feedback"
            and (row.get("metadata") or {}).get("decision_id") == decision_id
        ):
            return {"outcome": "already_created", "intervention_plan_id": row["entity_id"]}

    plan = {
        "id": client.next_id(),
        "organization_id": org,
        "student_id": request["student_id"],
        "assessment_id": request["assessment_id"],
        "created_by": actor,
        "title": params["p_title"],
        "status": params["p_status"],
        "priority": params["p_priority"],
        "summary": text,
    }
    client.tables.setdefault("intervention_plans", []).append(deepcopy(plan))
    audits.append(
        {
            "id": client.next_id(),
            "organization_id": org,
            "entity_type": "intervention_plan",
            "entity_id": plan["id"],
            "action": "intervention_plan.created_from_ai_feedback",
            "performed_by": actor,
            "metadata": {"draft_id": draft_id, "decision_id": decision_id, "decision": latest["decision"]},
        }
    )
    return {"outcome": "created", "plan": plan}


class FakeClient:
    def __init__(self, tables: Optional[Dict[str, List[Dict[str, Any]]]] = None):
        self.tables = deepcopy(tables or {})
        self.queries: List[Dict[str, Any]] = []
        self._id_counter = 0
        self.rpc_handlers = {
            "aeos_reserve_ai_feedback_request": fake_reserve_ai_feedback_request,
            "aeos_create_intervention_plan_from_ai_feedback": fake_create_intervention_plan_from_ai_feedback,
        }

    def table(self, name: str) -> FakeQuery:
        return FakeQuery(self, name)

    def rpc(self, name: str, params: Dict[str, Any]) -> FakeRpc:
        return FakeRpc(self, name, params)

    def next_id(self) -> str:
        self._id_counter += 1
        return f"00000000-0000-4000-8000-{self._id_counter:012d}"


def seeded_tables() -> Dict[str, List[Dict[str, Any]]]:
    return {
        "organizations": [
            {"id": ORG_A, "name": "Org A", "type": "district", "status": "active"},
            {"id": ORG_B, "name": "Org B", "type": "district", "status": "active"},
        ],
        "users": [
            {
                "id": USER_A,
                "organization_id": ORG_A,
                "auth_user_id": "auth-user-a",
                "email": "ignored-a@example.test",
                "role": "teacher",
                "status": "active",
            },
            {
                "id": USER_B,
                "organization_id": ORG_B,
                "auth_user_id": "auth-user-b",
                "email": "ignored-b@example.test",
                "role": "admin",
                "status": "active",
            },
            {
                "id": USER_SUPPORT_A,
                "organization_id": ORG_A,
                "auth_user_id": "auth-support-a",
                "email": "ignored-support-a@example.test",
                "role": "support",
                "status": "active",
            },
        ],
        "schools": [
            {"id": SCHOOL_A, "organization_id": ORG_A, "name": "A School"},
            {"id": SCHOOL_B, "organization_id": ORG_B, "name": "B School"},
        ],
        "students": [
            {
                "id": STUDENT_A,
                "organization_id": ORG_A,
                "created_by": USER_A,
                "first_name": "Ava",
                "last_name": "Alpha",
                "iep_status": False,
            },
            {
                "id": STUDENT_B,
                "organization_id": ORG_B,
                "created_by": USER_B,
                "first_name": "Ben",
                "last_name": "Beta",
                "iep_status": True,
            },
        ],
        "assessments": [
            {
                "id": ASSESSMENT_A,
                "organization_id": ORG_A,
                "student_id": STUDENT_A,
                "created_by": USER_A,
                "title": "A Reading Screen",
                "assessment_type": "curriculum_based",
                "status": "draft",
            },
            {
                "id": ASSESSMENT_B,
                "organization_id": ORG_B,
                "student_id": STUDENT_B,
                "created_by": USER_B,
                "title": "B Reading Screen",
                "assessment_type": "curriculum_based",
                "status": "draft",
            },
        ],
        "intervention_plans": [
            {
                "id": PLAN_A,
                "organization_id": ORG_A,
                "student_id": STUDENT_A,
                "assessment_id": None,
                "created_by": USER_A,
                "title": "A Reading Plan",
                "status": "draft",
                "priority": "medium",
            },
            {
                "id": PLAN_B,
                "organization_id": ORG_B,
                "student_id": STUDENT_B,
                "assessment_id": None,
                "created_by": USER_B,
                "title": "B Reading Plan",
                "status": "active",
                "priority": "high",
            },
        ],
        "assessment_results": [
            {
                "id": ASSESSMENT_RESULT_A,
                "organization_id": ORG_A,
                "assessment_id": ASSESSMENT_A,
                "student_id": STUDENT_A,
                "created_by": USER_A,
                "score": 82.5,
                "max_score": 100,
                "status": "draft",
            },
            {
                "id": ASSESSMENT_RESULT_B,
                "organization_id": ORG_B,
                "assessment_id": ASSESSMENT_B,
                "student_id": STUDENT_B,
                "created_by": USER_B,
                "score": 91,
                "max_score": 100,
                "status": "draft",
            },
        ],
    }
