from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RequestModel(BaseModel):
    """Base for request bodies. Rejects unknown fields, and text PostgreSQL
    cannot store: a NUL character or half of a surrogate pair (a broken emoji)."""

    model_config = ConfigDict(extra="forbid")

    @field_validator("*")
    @classmethod
    def _text_is_storable(cls, value):
        if isinstance(value, str) and any(c == "\x00" or "\ud800" <= c <= "\udfff" for c in value):
            raise ValueError("text contains a character that cannot be stored")
        return value


class AuthenticatedActor(BaseModel):
    """Server-derived identity and authorization context."""

    user_id: str = Field(..., min_length=1)
    organization_id: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    auth_user_id: str = Field(..., min_length=1)


class AssessmentCreateRequest(RequestModel):
    student_id: UUID
    title: str = Field(..., min_length=1)
    assessment_type: str = Field(..., min_length=1)
    # Mirrors the assessment_status enum in 001_initial_schema.sql.
    status: Literal["draft", "submitted", "in_review", "complete"] = "draft"
    notes: Optional[str] = None


class AssessmentResponse(BaseModel):
    id: str
    organization_id: str
    student_id: str
    created_by: str
    title: str
    assessment_type: str
    status: str
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class AssessmentResultCreateRequest(RequestModel):
    assessment_id: UUID
    score: Optional[float] = Field(default=None, ge=0, le=9999.99, allow_inf_nan=False)
    max_score: Optional[float] = Field(default=None, ge=0.01, le=9999.99, allow_inf_nan=False)
    summary: Optional[str] = None
    status: Literal["draft", "submitted", "in_review", "complete"] = "draft"

    @model_validator(mode="after")
    def validate_score_range(self):
        if self.score is not None and self.max_score is not None:
            if self.score > self.max_score:
                raise ValueError("Score must not exceed the maximum score")
        return self


class AssessmentResultResponse(BaseModel):
    id: str
    organization_id: str
    assessment_id: str
    student_id: str
    created_by: str
    score: Optional[float] = None
    max_score: Optional[float] = None
    summary: Optional[str] = None
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
