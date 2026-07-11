from __future__ import annotations

from app.services.chat.triage import TriageResult, TriageRouter


def test_triage_emergency():
    router = TriageRouter()
    result = router.classify("I have severe chest pain and can't breathe")
    assert result.category == "emergency"
    assert result.confidence == 1.0
    assert result.emergency_message


def test_triage_emergency_hindi():
    router = TriageRouter()
    result = router.classify("chest pain and difficulty breathing", language="hi")
    assert result.category == "emergency"
    assert "108" in result.emergency_message or "112" in result.emergency_message


def test_triage_medical_question():
    router = TriageRouter()
    result = router.classify("What does my HbA1c result mean?")
    assert result.category == "medical_question"


def test_triage_records_request():
    router = TriageRouter()
    result = router.classify("Show me my past records")
    assert result.category == "records_request"


def test_triage_general_chat():
    router = TriageRouter()
    result = router.classify("Hello, how are you?")
    assert result.category == "general_chat"


def test_triage_scheduling():
    router = TriageRouter()
    result = router.classify("When is my next appointment?")
    assert result.category == "scheduling"
