from tests.fakes import (
    ASSESSMENT_A,
    ASSESSMENT_B,
    ORG_A,
    ORG_B,
    PLAN_A,
    PLAN_B,
    STUDENT_A,
    STUDENT_B,
    USER_A,
)


def valid_payload():
    return {
        "student_id": STUDENT_A,
        "title": "Reading Support Plan",
        "summary": "Synthetic Tier 2 support",
        "priority": "high",
    }


def test_intervention_collection_is_tenant_scoped(api_client, fake_db):
    response = api_client.get("/intervention-plans")

    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [PLAN_A]
    assert fake_db.queries[-1]["filters"] == {"organization_id": ORG_A}


def test_same_tenant_intervention_object_is_returned(api_client):
    response = api_client.get(f"/intervention-plans/{PLAN_A}")

    assert response.status_code == 200
    assert response.json()["id"] == PLAN_A


def test_cross_tenant_intervention_object_is_404(api_client, fake_db):
    response = api_client.get(f"/intervention-plans/{PLAN_B}")

    assert response.status_code == 404
    assert fake_db.queries[-1]["filters"] == {
        "id": PLAN_B,
        "organization_id": ORG_A,
    }


def test_intervention_create_derives_tenant_and_actor_server_side(api_client, fake_db):
    response = api_client.post("/intervention-plans", json=valid_payload())

    assert response.status_code == 201
    assert response.json()["organization_id"] == ORG_A
    assert response.json()["created_by"] == USER_A
    inserted = fake_db.queries[-1]["payload"]
    assert inserted["organization_id"] == ORG_A
    assert inserted["created_by"] == USER_A


def test_intervention_create_rejects_cross_tenant_student_id(api_client, fake_db):
    payload = valid_payload()
    payload["student_id"] = STUDENT_B

    response = api_client.post("/intervention-plans", json=payload)

    assert response.status_code == 404
    assert fake_db.queries[-1]["filters"] == {
        "id": STUDENT_B,
        "organization_id": ORG_A,
    }


def test_intervention_create_rejects_spoofed_authority_fields(api_client):
    response = api_client.post(
        "/intervention-plans",
        json={**valid_payload(), "organization_id": ORG_B, "created_by": "attacker"},
    )

    assert response.status_code == 422


def test_intervention_create_accepts_same_student_assessment(api_client, fake_db):
    payload = valid_payload()
    payload["assessment_id"] = ASSESSMENT_A

    response = api_client.post("/intervention-plans", json=payload)

    assert response.status_code == 201
    assert response.json()["assessment_id"] == ASSESSMENT_A


def test_intervention_create_rejects_cross_tenant_assessment_id(api_client, fake_db):
    payload = valid_payload()
    payload["assessment_id"] = ASSESSMENT_B

    response = api_client.post("/intervention-plans", json=payload)

    assert response.status_code == 404


def test_intervention_create_rejects_assessment_for_a_different_student(api_client, fake_db):
    other_student_assessment = {
        "id": "44444444-4444-4444-8444-000000000099",
        "organization_id": ORG_A,
        "student_id": STUDENT_B,
        "created_by": USER_A,
        "title": "Mismatched student assessment",
        "assessment_type": "curriculum_based",
        "status": "draft",
    }
    # Same organization as the actor, but the wrong student — this is the
    # attack this relationship check exists to reject: an assessment that is
    # in-tenant but does not belong to the student named on the plan.
    other_student_assessment["organization_id"] = ORG_A
    fake_db.tables["assessments"].append(other_student_assessment)

    payload = valid_payload()
    payload["assessment_id"] = other_student_assessment["id"]

    response = api_client.post("/intervention-plans", json=payload)

    assert response.status_code == 404


def test_intervention_create_defaults_to_teacher_reviewable_draft(api_client, fake_db):
    payload = valid_payload()
    del payload["priority"]

    response = api_client.post("/intervention-plans", json=payload)

    assert response.status_code == 201
    inserted = fake_db.queries[-1]["payload"]
    assert inserted["status"] == "draft"
    assert inserted["priority"] == "medium"


def test_intervention_create_rejects_unknown_status_and_priority(api_client, fake_db):
    for field, value in (("status", "approved"), ("status", ""), ("priority", "urgent")):
        payload = valid_payload()
        payload[field] = value
        writes_before = len(fake_db.queries)

        response = api_client.post("/intervention-plans", json=payload)

        assert response.status_code == 422, (field, value)
        assert len(fake_db.queries) == writes_before, (field, value)


# ---------------------------------------------------------------------------
# Audit history (M4). Admin-only, tenant-scoped, identifiers only.
# ---------------------------------------------------------------------------


def _audit_row(row_id, entity_id, action, org=ORG_A, created_at=None, metadata=None):
    return {
        "id": row_id,
        "organization_id": org,
        "entity_type": "intervention_plan",
        "entity_id": entity_id,
        "action": action,
        "performed_by": USER_A,
        "metadata": metadata or {},
        "created_at": created_at,
    }


def test_admin_lists_a_plans_audit_history_oldest_first(admin_client, fake_db):
    fake_db.tables["audit_logs"] = [
        _audit_row("a-2", PLAN_A, "intervention_plan.update", created_at="2026-01-02T00:00:00+00:00",
                   metadata={"changed_fields": ["status"], "status_from": "draft", "status_to": "active"}),
        _audit_row("a-1", PLAN_A, "intervention_plan.create", created_at="2026-01-01T00:00:00+00:00",
                   metadata={"student_id": STUDENT_A}),
        # Another plan in the same organization, and a non-plan entity with the same id.
        _audit_row("other-plan", "plan-other", "intervention_plan.create"),
        {**_audit_row("other-type", PLAN_A, "student.read"), "entity_type": "student"},
    ]

    response = admin_client.get(f"/intervention-plans/{PLAN_A}/audit-events")

    assert response.status_code == 200, response.json()
    events = response.json()
    assert [event["id"] for event in events] == ["a-1", "a-2"]
    assert events[1]["metadata"]["changed_fields"] == ["status"]
    assert fake_db.queries[-1]["filters"] == {
        "organization_id": ORG_A,
        "entity_type": "intervention_plan",
        "entity_id": PLAN_A,
    }


def test_audit_history_of_another_organizations_plan_is_404(admin_client, fake_db):
    fake_db.tables["audit_logs"] = [_audit_row("b-1", PLAN_B, "intervention_plan.create", org=ORG_B)]

    response = admin_client.get(f"/intervention-plans/{PLAN_B}/audit-events")

    assert response.status_code == 404
    assert not any(query["table"] == "audit_logs" for query in fake_db.queries)


def test_teacher_cannot_read_audit_history(api_client, fake_db):
    response = api_client.get(f"/intervention-plans/{PLAN_A}/audit-events")

    assert response.status_code == 403
    assert fake_db.queries == []


def test_support_cannot_read_audit_history(support_client, fake_db):
    response = support_client.get(f"/intervention-plans/{PLAN_A}/audit-events")

    assert response.status_code == 403
    assert fake_db.queries == []
