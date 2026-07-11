from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):
    abha_id: str = ""
    language: str = "en"
    phone_number: str = ""
    whatsapp_wa_id: str = ""


class CreateSessionResponse(BaseModel):
    session_id: str
    patient_name: str
    language: str
    consent_required: bool
    records_linked: bool
    health_context_summary: str = ""


class SendMessageRequest(BaseModel):
    session_id: str
    content: str
    language: str = "en"
    content_type: Literal["text", "voice"] = "text"


class SendMessageResponse(BaseModel):
    message_id: str
    role: str
    content: str
    language: str
    safety_passed: bool
    safety_notes: list[str] = Field(default_factory=list)
    translated_from: str | None = None
    audio_url: str | None = None
    emergency_detected: bool = False
    emergency_message: str = ""


class VoiceMessageRequest(BaseModel):
    session_id: str
    audio_base64: str
    audio_format: Literal["wav", "mp3", "ogg"] = "wav"
    source_language: str = ""


class TranslateRequest(BaseModel):
    text: str
    source_language: str
    target_language: str


class TranslateResponse(BaseModel):
    translated_text: str
    source_language: str
    target_language: str
    source: str = ""


class TTSRequest(BaseModel):
    text: str
    language: str
    gender: Literal["male", "female"] = "female"


class TTSResponse(BaseModel):
    audio_base64: str
    format: str = "wav"
    language: str
    source: str = ""


class STTRequest(BaseModel):
    audio_base64: str
    audio_format: Literal["wav", "mp3", "ogg"] = "wav"
    source_language: str = ""


class STTResponse(BaseModel):
    text: str
    language: str
    confidence: float = 0.0
    source: str = ""


class ExplainedTerm(BaseModel):
    term: str
    explanation: str
    source: str = ""


class ExplainRecordRequest(BaseModel):
    session_id: str
    record_reference: str = ""
    specific_term: str = ""


class ExplainRecordResponse(BaseModel):
    session_id: str
    record_reference: str
    explanation: str
    terms_explained: list[ExplainedTerm] = Field(default_factory=list)
    language: str
    safety_passed: bool


class ABHAVerifyRequest(BaseModel):
    abha_id: str
    abha_address: str = ""
    otp: str = ""


class ABHAVerifyResponse(BaseModel):
    verified: bool
    abha_id: str
    abha_address: str
    name: str | None = None
    message: str = ""


class ConsentRequest(BaseModel):
    abha_id: str
    hip_id: str = ""
    purpose: str = "health-education"
    care_contexts: list[str] = Field(default_factory=list)
    date_range_days: int = 365


class ConsentResponse(BaseModel):
    consent_id: str
    status: str
    message: str


class HealthRecordQuery(BaseModel):
    abha_id: str
    consent_id: str
    care_context: str = ""


class HealthRecordResponse(BaseModel):
    records_found: int
    records: list[dict[str, Any]] = Field(default_factory=list)
    parsed_context: dict[str, Any] = Field(default_factory=dict)
    message: str = ""


class ApiError(BaseModel):
    detail: str
    meta: dict[str, Any] = Field(default_factory=dict)
