from typing import Any, Dict, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_actor, require_admin, require_privileged_write
from app.models.schemas import AuthenticatedActor, RequestModel
from app.services.supabase_service import get_supabase_admin_client
from app.services.tenant_scope import (
    assert_related_row_in_tenant,
    get_tenant_scoped_row,
    insert_tenant_scoped_row,
    list_tenant_scoped_rows,
)

router = APIRouter(prefix="/intervention-plans", tags=["intervention-plans"])

# Mirrors the intervention_plan_status enum in 001_initial_schema.sql so an
# unknown status is a 422 here instead of a database error.
InterventionPlanStatus = Literal["draft", "active", "completed", "archived"]
InterventionPlanPriority = Literal["low", "medium", "high"]


class InterventionPlanCreateRequest(RequestModel):
    student_id: UUID
    assessment_id: Optional[UUID] = None
    title: str = Field(..., min_length=1)
    status: InterventionPlanStatus = "draft"
    summary: Optional[str] = None
    priority: InterventionPlanPriority = "medium"


class InterventionPlanAuditEvent(BaseModel):
    """One row of a plan's audit trail. ``metadata`` holds identifiers and
    enum values only (migration 010); plan text is never copied into it."""

    id: str
    action: str
    performed_by: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None


class InterventionPlanResponse(BaseModel):
    id: str
    organization_id: str
    student_id: str
    assessment_id: Optional[str] = None
    created_by: str
    title: str
    status: str
    summary: Optional[str] = None
    priority: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@router.post("", response_model=InterventionPlanResponse, status_code=status.HTTP_201_CREATED)
def create_intervention_plan(
    payload: InterventionPlanCreateRequest,
    actor: AuthenticatedActor = Depends(require_privileged_write),
    client=Depends(get_supabase_admin_client),
):
    # PostgREST expects the validated UUIDs as strings.
    data = payload.model_dump(mode="json", exclude_none=True)
    assert_related_row_in_tenant(
        client,
        "students",
        data["student_id"],
        actor.organization_id,
        "Student not found",
    )
    if payload.assessment_id:
        related_assessment = assert_related_row_in_tenant(
            client,
            "assessments",
            data["assessment_id"],
            actor.organization_id,
            "Assessment not found",
        )
        if related_assessment.get("student_id") != data["student_id"]:
            raise HTTPException(status_code=404, detail="Assessment not found")

    row = insert_tenant_scoped_row(
        client,
        "intervention_plans",
        {
            **data,
            "created_by": actor.user_id,
        },
        actor.organization_id,
    )
    return InterventionPlanResponse(**row)


@router.get("", response_model=list[InterventionPlanResponse])
def list_intervention_plans(
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_admin_client),
):
    return [
        InterventionPlanResponse(**row)
        for row in list_tenant_scoped_rows(
            client,
            "intervention_plans",
            actor.organization_id,
        )
    ]


@router.get("/{plan_id}", response_model=InterventionPlanResponse)
def get_intervention_plan(
    plan_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_admin_client),
):
    row = get_tenant_scoped_row(
        client,
        "intervention_plans",
        str(plan_id),
        actor.organization_id,
        "Intervention plan not found",
    )
    return InterventionPlanResponse(**row)


@router.get("/{plan_id}/audit-events", response_model=list[InterventionPlanAuditEvent])
def list_intervention_plan_audit_events(
    plan_id: UUID,
    actor: AuthenticatedActor = Depends(require_admin),
    client=Depends(get_supabase_admin_client),
):
    """Org admins only, matching the audit_logs read policy. A plan in another
    organization is reported as not found."""
    get_tenant_scoped_row(
        client,
        "intervention_plans",
        str(plan_id),
        actor.organization_id,
        "Intervention plan not found",
    )
    rows = (
        client.table("audit_logs")
        .select("*")
        .eq("organization_id", actor.organization_id)
        .eq("entity_type", "intervention_plan")
        .eq("entity_id", str(plan_id))
        .execute()
        .data
        or []
    )
    ordered = sorted(enumerate(rows), key=lambda pair: (pair[1].get("created_at") or "", pair[0]))
    return [
        InterventionPlanAuditEvent(
            id=row["id"],
            action=row["action"],
            performed_by=row["performed_by"],
            metadata=row.get("metadata") or {},
            created_at=row.get("created_at"),
        )
        for _, row in ordered
    ]
