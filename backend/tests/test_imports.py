from __future__ import annotations


def test_imports():
    from app.config import Settings, get_settings
    from app.main import app
    from app.models.abdm import ABHAPatient, ABDMConsent, ConsentStatus
    from app.models.chat import ChatMessage, ChatSession
    from app.models.health_records import ChatHealthContext
    from app.models.schemas import CreateSessionRequest, SendMessageRequest
    from app.services.chat.triage import TriageRouter
    from app.services.chat.safety import SafetyGuardrails
    from app.services.abdm.fhir_parser import FHIRRecordParser
    from app.services.language.translation import TranslationService
    from app.services.llm import LLMProvider
    assert True
