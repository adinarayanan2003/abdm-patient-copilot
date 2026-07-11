from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.models.chat import ChatMessage, ChatSession, ContentType, MessageRole
from app.models.schemas import (
    CreateSessionRequest,
    CreateSessionResponse,
    SendMessageRequest,
    SendMessageResponse,
    VoiceMessageRequest,
)
from app.services.abdm.client import ABDMClient
from app.services.abdm.fhir_parser import FHIRRecordParser
from app.services.chat.generator import ResponseGenerator
from app.services.chat.graph import ConversationGraph
from app.services.chat.retriever import ContextRetriever
from app.services.chat.safety import SafetyGuardrails
from app.services.chat.triage import TriageRouter
from app.services.language.pipeline import LanguagePipeline
from app.services.llm import LLMProvider
from app.services.session_store import SessionStore
from app.services.audit import AuditLogger

router = APIRouter()


@router.get("/chat/health")
def chat_health(settings: Settings = Depends(get_settings)):
    return {
        "ok": True,
        "demo_mode": settings.demo_mode,
        "llm_ready": settings.llm_ready,
        "language_ready": settings.language_ready,
        "abdm_ready": settings.abdm_ready,
    }


def get_session_store(settings: Settings = Depends(get_settings)) -> SessionStore:
    return SessionStore(settings)


def get_llm(settings: Settings = Depends(get_settings)) -> LLMProvider:
    return LLMProvider(settings)


def get_language_pipeline(settings: Settings = Depends(get_settings)) -> LanguagePipeline:
    return LanguagePipeline(settings)


def get_abdm_client(settings: Settings = Depends(get_settings)) -> ABDMClient:
    return ABDMClient(settings)


def get_fhir_parser() -> FHIRRecordParser:
    return FHIRRecordParser()


def _build_conversation_graph(settings: Settings, llm: LLMProvider) -> ConversationGraph:
    return ConversationGraph(
        retriever=ContextRetriever(),
        generator=ResponseGenerator(settings, llm),
        safety=SafetyGuardrails(),
        triage=TriageRouter(),
    )


@router.post("/chat/session", response_model=CreateSessionResponse)
def create_session(
    request: CreateSessionRequest,
    store: SessionStore = Depends(get_session_store),
    settings: Settings = Depends(get_settings),
):
    session = ChatSession(
        abha_id=request.abha_id,
        language=request.language,
        whatsapp_wa_id=request.whatsapp_wa_id,
        phone_number=request.phone_number,
    )
    session = store.create(session)
    AuditLogger.log(session.id, "session_created", f"ABHA: {request.abha_id}")

    return CreateSessionResponse(
        session_id=session.id,
        patient_name=session.patient_name or "Patient",
        language=session.language,
        consent_required=not session.consent_valid,
        records_linked=bool(session.active_context),
    )


@router.get("/chat/session/{session_id}")
def get_session(
    session_id: str,
    store: SessionStore = Depends(get_session_store),
):
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/chat/session/{session_id}")
def delete_session(
    session_id: str,
    store: SessionStore = Depends(get_session_store),
):
    deleted = store.delete(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    AuditLogger.log(session_id, "session_deleted", "Session and data deleted per DPDP")
    return {"status": "deleted", "session_id": session_id}


@router.post("/chat/message", response_model=SendMessageResponse)
def send_message(
    request: SendMessageRequest,
    store: SessionStore = Depends(get_session_store),
    llm: LLMProvider = Depends(get_llm),
    settings: Settings = Depends(get_settings),
):
    session = store.get(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    from app.models.health_records import ChatHealthContext
    health_context = ChatHealthContext.model_validate(
        session.active_context if session.active_context else {}
    )

    user_msg = ChatMessage(
        session_id=session.id,
        role=MessageRole.user,
        content=request.content,
        language=request.language or session.language,
        content_type=ContentType(request.content_type),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    session.add_message(user_msg)

    graph = _build_conversation_graph(settings, llm)
    result = graph.run(
        session_id=session.id,
        message=request.content,
        language=request.language or session.language,
        health_context=health_context,
        conversation_history=session.conversation_history(),
    )

    assistant_msg = ChatMessage(
        session_id=session.id,
        role=MessageRole.assistant,
        content=result["response"],
        language=request.language or session.language,
        safety_passed=result["safety_passed"],
        safety_notes=result.get("safety_notes", []),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    session.add_message(assistant_msg)
    store.update(session)

    AuditLogger.log(
        session.id,
        "message_exchange",
        f"User: {request.content[:100]}... | Safety: {result['safety_passed']}",
    )

    return SendMessageResponse(
        message_id=assistant_msg.id,
        role="assistant",
        content=result["response"],
        language=request.language or session.language,
        safety_passed=result["safety_passed"],
        safety_notes=result.get("safety_notes", []),
        emergency_detected=result.get("emergency_detected", False),
        emergency_message=result.get("emergency_message", ""),
    )


@router.post("/chat/message/voice", response_model=SendMessageResponse)
def send_voice_message(
    request: VoiceMessageRequest,
    store: SessionStore = Depends(get_session_store),
    llm: LLMProvider = Depends(get_llm),
    language_pipeline: LanguagePipeline = Depends(get_language_pipeline),
    settings: Settings = Depends(get_settings),
):
    session = store.get(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    stt_result = language_pipeline.speech_to_text(
        request.audio_base64,
        audio_format=request.audio_format,
        source_language=request.source_language or session.language,
    )
    transcribed = stt_result.get("text", "")
    detected_lang = stt_result.get("language", session.language)

    if not transcribed:
        raise HTTPException(status_code=400, detail="Could not transcribe audio. Please type your message.")

    text_request = SendMessageRequest(
        session_id=request.session_id,
        content=transcribed,
        language=detected_lang,
    )
    return send_message(text_request, store, llm, settings)
