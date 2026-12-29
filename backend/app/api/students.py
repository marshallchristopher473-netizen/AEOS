import re
from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import get_current_actor, require_privileged_write
from app.models.schemas import AuthenticatedActor, RequestModel
from app.services.audit_log import record_audit_event
from app.services.supabase_service import get_supabase_admin_client, get_supabase_user_client
from app.services.tenant_scope import (
    assert_related_row_in_tenant,
    get_tenant_scoped_row,
    insert_tenant_scoped_row,
    list_tenant_scoped_rows,
)

router = APIRouter(prefix="/students", tags=["students"])


class StudentCreateRequest(RequestModel):
    school_id: Optional[UUID] = None
    student_number: Optional[str] = None
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    grade_level: Optional[str] = None
    iep_status: bool = False
    birth_date: Optional[date] = None

    @field_validator("birth_date", mode="before")
    @classmethod
    def _birth_date_is_iso_text(cls, value):
        # Pydantic alone would also read a number as a Unix timestamp, and would
        # raise a plain ValueError (a 500, not a 422) for the year 0000.
        if value is not None and not (
            isinstance(value, str) and re.fullmatch(r"(?!0000)[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
        ):
            raise ValueError("must be a date in YYYY-MM-DD form")
        return value


class StudentResponse(BaseModel):
    id: str
    organization_id: str
    school_id: Optional[str] = None
    student_number: Optional[str] = None
    first_name: str
    last_name: str
    grade_level: Optional[str] = None
    iep_status: bool = False
    birth_date: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreateRequest,
    actor: AuthenticatedActor = Depends(require_privileged_write),
    client=Depends(get_supabase_user_client),
):
    # PostgREST expects validated UUIDs and dates as strings.
    data = payload.model_dump(mode="json", exclude_none=True)
    if payload.school_id:
        assert_related_row_in_tenant(
            client,
            "schools",
            data["school_id"],
            actor.organization_id,
            "School not found",
        )

    row = insert_tenant_scoped_row(
        client,
        "students",
        {
            **data,
            "created_by": actor.user_id,
        },
        actor.organization_id,
    )
    # The database writes the student.create audit row in the same transaction
    # (trigger students_audit_insert, migration 012).
    return StudentResponse(**row)


@router.get("", response_model=list[StudentResponse])
def list_students(
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_user_client),
):
    return [
        StudentResponse(**row)
        for row in list_tenant_scoped_rows(client, "students", actor.organization_id)
    ]


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    client=Depends(get_supabase_user_client),
    # Signed-in users may not write audit_logs, so only this row needs it.
    audit_client=Depends(get_supabase_admin_client),
):
    row = get_tenant_scoped_row(
        client,
        "students",
        str(student_id),
        actor.organization_id,
        "Student not found",
    )
    record_audit_event(
        audit_client,
        actor,
        entity_type="student",
        entity_id=row["id"],
        action="student.view",
    )
    return StudentResponse(**row)
