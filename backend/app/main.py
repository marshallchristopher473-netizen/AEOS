from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import CORS_ALLOWED_ORIGINS
from app.core.errors import SafeErrorMiddleware, request_validation_error
from app.api.health import router as health_router
from app.api.assessments import router as assessments_router
from app.api.assessment_results import router as assessment_results_router
from app.api.students import router as students_router
from app.api.intervention_plans import router as intervention_plans_router
from app.api.ai_feedback import router as ai_feedback_router

app = FastAPI(
    title="AEOS Intervention Intelligence Platform API",
    version="0.1.0",
    description="MVP backend for assessment review and intervention planning workflows",
)

app.add_exception_handler(RequestValidationError, request_validation_error)
# Added before CORS so that it runs inside it and its 500s carry CORS headers.
app.add_middleware(SafeErrorMiddleware)

# Lets the teacher portal call the API from the browser. Auth is a bearer
# header, not cookies, so credentials mode stays off.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    # Idempotency-Key: AI feedback drafts and decisions are deduplicated by it.
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

app.include_router(health_router)
app.include_router(assessments_router)
app.include_router(assessment_results_router)
app.include_router(students_router)
app.include_router(intervention_plans_router)
app.include_router(ai_feedback_router)
