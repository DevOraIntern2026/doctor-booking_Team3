"""FastAPI entry point for the AI Medical Assistant (Phase 3: local Qwen3-4B through Ollama)."""

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from ollama import Client

from app.schemas.internal import PreprocessedRequest
from app.schemas.model_output import AIModelOutput, FollowUp, MedicalAnalysis, MedicalContent, UrgencyLevel
from app.schemas.request import AIRequest
from app.schemas.response import FinalAIResponse, SpecialtyInfo
from app.services.model_service import ModelServiceError, generate_medical_response, get_client
from app.services.output_guard import guard_model_output
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages, response_language_for
from app.services.recommendation_service import recommend_doctors

app = FastAPI(title="AI Medical Assistant", version="0.1.0")

# Fixed safety message for clear current emergencies: no diagnosis and no country-specific number.
_EMERGENCY_CONTENT = {
    "ar": MedicalContent(
        summary=(
            "الأعراض المذكورة قد تحتاج إلى رعاية طبية عاجلة. "
            "يُرجى التواصل مع خدمات الطوارئ المحلية أو التوجه إلى أقرب قسم طوارئ."
        ),
        explanation="هذه رسالة سلامة تلقائية وليست تشخيصًا طبيًا.",
        when_to_seek_care="فورًا.",
    ),
    "en": MedicalContent(
        summary=(
            "The symptoms described may require immediate medical attention. "
            "Please contact local emergency services or go to the nearest emergency department."
        ),
        explanation="This is an automatic safety message, not a medical diagnosis.",
        when_to_seek_care="Immediately.",
    ),
}

_URGENCY_RANK: dict[UrgencyLevel, int] = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _emergency_response(preprocessed: PreprocessedRequest) -> FinalAIResponse:
    language = response_language_for(preprocessed.sanitized_message)
    return FinalAIResponse(
        request_id=preprocessed.request_id,
        status="success",
        intent="medical_emergency",
        language=language,
        content=_EMERGENCY_CONTENT[language].model_copy(deep=True),
        medical=MedicalAnalysis(urgency="critical", emergency=True),
        follow_up=FollowUp(needed=False),
        # Never route a critical emergency to regular doctors.
        specialty=None,
        recommended_doctors=[],
    )


def _to_final_response(preprocessed: PreprocessedRequest, output: AIModelOutput) -> FinalAIResponse:
    medical = output.medical_analysis
    # The deterministic pre-check may raise the model's urgency, never lower it.
    if _URGENCY_RANK[preprocessed.safety.risk_level] > _URGENCY_RANK[medical.urgency]:
        medical = medical.model_copy(update={"urgency": preprocessed.safety.risk_level})

    recommendation = output.recommendation
    specialty = None
    if recommendation.doctor_needed and recommendation.specialty_id and not medical.emergency:
        specialty = SpecialtyInfo(id=recommendation.specialty_id, reason=recommendation.specialty_reason)

    # Real doctors come from the backend Doctors API; the model never supplies
    # them. Looked up only when a specialty was actually chosen, and never for an
    # emergency (that path returns earlier and never reaches here). Any upstream
    # problem yields an empty list rather than failing the medical answer.
    doctors = recommend_doctors(specialty.id if specialty else None, preprocessed.location)

    return FinalAIResponse(
        request_id=preprocessed.request_id,
        status="success",
        intent=output.intent,
        language=output.language.response_language,
        content=output.content,
        medical=medical,
        follow_up=output.follow_up,
        specialty=specialty,
        recommended_doctors=doctors,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default 422 body echoes the submitted values ("input"), which may contain
    # PII. Return only the error type, location and message.
    errors = [
        {key: error[key] for key in ("type", "loc", "msg") if key in error}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(ModelServiceError)
async def model_error_handler(_: Request, exc: ModelServiceError) -> JSONResponse:
    # Fixed code and message only: no stack trace, host, path or raw model output.
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": {"code": exc.code, "message": exc.message}},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=FinalAIResponse)
def chat(request: AIRequest, client: Client = Depends(get_client)) -> FinalAIResponse:
    preprocessed = preprocess_request(request)

    # Safety short-circuit: a clear, current emergency gets the fixed emergency message
    # immediately, without waiting for the model.
    if preprocessed.safety.emergency_detected:
        return _emergency_response(preprocessed)

    messages = build_model_messages(preprocessed)
    output = generate_medical_response(messages, client)
    output = guard_model_output(output, preprocessed)
    return _to_final_response(preprocessed, output)


# DEVELOPMENT/DEBUG ONLY. This endpoint exposes internal preprocessing details, including
# the raw PII values that were detected. Disable or protect it before any production deployment.
@app.post("/preprocess", response_model=PreprocessedRequest, tags=["debug"])
def preprocess(request: AIRequest) -> PreprocessedRequest:
    return preprocess_request(request)


@app.get("/")
def root():
    return {
        "service": "AI Medical Assistant",
        "status": "running"
    }