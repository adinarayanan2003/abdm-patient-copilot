from __future__ import annotations

from app.models.abdm import ABHAPatient, ABDMConsent, ConsentStatus
from app.models.chat import ChatMessage, ChatSession, MessageRole
from app.models.health_records import ChatHealthContext
from app.models.schemas import CreateSessionRequest, SendMessageRequest


def test_create_patient():
    patient = ABHAPatient(
        abha_id="91441234567890",
        abha_address="ramesh.kumar@abdm",
        name="Ramesh Kumar",
        preferred_language="hi",
    )
    assert patient.preferred_language == "hi"


def test_consent_lifecycle():
    consent = ABDMConsent(
        abha_id="91441234567890",
        purpose="health-education",
    )
    assert consent.status == ConsentStatus.requested
    consent.status = ConsentStatus.granted
    assert consent.status == ConsentStatus.granted


def test_chat_session_creation():
    session = ChatSession(
        language="hi",
        abha_id="91441234567890",
    )
    assert session.language == "hi"
    assert session.id
    assert session.messages == []


def test_add_message():
    session = ChatSession(language="en")
    msg = ChatMessage(
        session_id=session.id,
        role=MessageRole.user,
        content="What is HbA1c?",
    )
    session.add_message(msg)
    assert len(session.messages) == 1
    assert session.messages[0].content == "What is HbA1c?"


def test_conversation_history():
    session = ChatSession(language="en")
    for i in range(5):
        session.add_message(ChatMessage(
            session_id=session.id,
            role=MessageRole.user,
            content=f"Question {i}",
        ))
    history = session.conversation_history()
    assert len(history) == 5


def test_health_context_empty():
    context = ChatHealthContext()
    assert context.is_empty()
    assert context.to_readable_text() == ""


def test_health_context_with_data():
    from app.models.health_records import ParsedCondition, ParsedMedication, ParsedObservation
    context = ChatHealthContext(
        conditions=[ParsedCondition(name="Type 2 Diabetes", status="active")],
        medications=[ParsedMedication(name="Metformin 500mg", dose="500mg", frequency="twice daily")],
        observations=[ParsedObservation(name="HbA1c", value="8.2", unit="%", reference_range="4.0-5.7")],
    )
    assert not context.is_empty()
    readable = context.to_readable_text()
    assert "Diabetes" in readable
    assert "Metformin" in readable
    assert "HbA1c" in readable


def test_create_session_request():
    request = CreateSessionRequest(
        abha_id="91441234567890",
        language="hi",
    )
    assert request.language == "hi"


def test_send_message_request():
    request = SendMessageRequest(
        session_id="test-session",
        content="What does this mean?",
        language="ta",
    )
    assert request.language == "ta"
