from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response, status

from app.core.ai_feedback_settings import AiFeedbackSettings, get_ai_feedback_settings
from app.core.dependencies import get_current_actor, require_privileged_write
from app.api.intervention_plans import InterventionPlanResponse
from app.models.ai_feedback import (
    AiFeedbackDecisionCreateRequest,
    AiFeedbackDraftCreateRequest,
    AiFeedbackDraftResponse,
    AiFeedbackPlanCreateRequest,
)
from app.models.schemas import AuthenticatedActor
from app.services.ai_feedback.provider import get_feedback_provider_factory
from app.services.ai_feedback.service import AiFeedbackService, parse_idempotency_key
from app.services.supabase_service import get_supabase_admin_client, get_supabase_user_client

router = APIRouter(prefix="/ai-feedback", tags=["ai-feedback"])


@router.post(
    "/drafts",
    response_model=AiFeedbackDraftResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_feedback_draft(
    payload: AiFeedbackDraftCreateRequest,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedActor = Depends(require_privileged_write),
    client=Depends(get_supabase_user_client),
    service_role_client=Depends(get_supabase_admin_client),
    settings: AiFeedbackSettings = Depends(get_ai_feedback_settings),
    provider_factory=Depends(get_feedback_provider_factory),
):
    """Draft criterion-linked feedback for one synthetic response.

    Returns 201 for a new draft and 200 when the same Idempotency-Key and
    payload are replayed; the provider is never called twice for one key.
    """
    service = AiFeedbackService(client, settings, provider_factory, service_role_client)
    service.ensure_available(actor, for_generation=True)
    draft, created = service.create_draft(payload, parse_idempotency_key(idempotency_key), actor)
    if not created:
        response.status_code = status.HTTP_200_OK
    return draft


@router.get("/drafts", response_model=list[AiFeedbackDraftResponse])
def list_feedback_drafts(
    assessment_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_user_client),
    settings: AiFeedbackSettings = Depends(get_ai_feedback_settings),
):
    service = AiFeedbackService(client, settings)
    service.ensure_available(actor)
    return service.list_drafts(str(assessment_id), actor)


@router.get("/drafts/{draft_id}", response_model=AiFeedbackDraftResponse)
def get_feedback_draft(
    draft_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_user_client),
    settings: AiFeedbackSettings = Depends(get_ai_feedback_settings),
):
    service = AiFeedbackService(client, settings)
    service.ensure_available(actor)
    return service.get_draft(str(draft_id), actor)


@router.post(
    "/drafts/{draft_id}/decisions",
    response_model=AiFeedbackDraftResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_feedback_decision(
    draft_id: UUID,
    payload: AiFeedbackDecisionCreateRequest,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedActor = Depends(require_privileged_write),
    client=Depends(get_supabase_user_client),
    service_role_client=Depends(get_supabase_admin_client),
    settings: AiFeedbackSettings = Depends(get_ai_feedback_settings),
):
    """Record an explicit teacher decision. Append-only: each call adds a row
    and the latest row is the current decision."""
    service = AiFeedbackService(client, settings, service_role_client=service_role_client)
    service.ensure_available(actor)
    draft, created = service.record_decision(
        str(draft_id), payload, parse_idempotency_key(idempotency_key), actor
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    return draft


@router.post(
    "/drafts/{draft_id}/intervention-plan",
    response_model=InterventionPlanResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_plan_from_feedback(
    draft_id: UUID,
    payload: AiFeedbackPlanCreateRequest,
    actor: AuthenticatedActor = Depends(require_privileged_write),
    client=Depends(get_supabase_user_client),
    service_role_client=Depends(get_supabase_admin_client),
    settings: AiFeedbackSettings = Depends(get_ai_feedback_settings),
):
    """Create an intervention plan from the teacher-approved feedback of a
    draft's current decision. 409 when there is no accepted or revised
    decision (a rejected draft never becomes a plan) or when a plan was
    already created from that decision."""
    service = AiFeedbackService(client, settings, service_role_client=service_role_client)
    service.ensure_available(actor)
    return InterventionPlanResponse(**service.create_plan_from_feedback(str(draft_id), payload, actor))
