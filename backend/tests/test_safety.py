from __future__ import annotations

from app.services.chat.safety import SafetyGuardrails


def test_safety_passes_for_safe_response():
    guard = SafetyGuardrails()
    result = guard.check(
        "Your HbA1c of 8.2% is above the normal range (below 5.7%). "
        "This means your blood sugar has been elevated over the past few months. "
        "This information is for educational purposes only. Please consult your doctor for medical advice.",
        original_query="What does my HbA1c mean?",
    )
    assert result["passed"] is True
    assert result["blocked"] is False


def test_safety_blocks_diagnosis_language():
    guard = SafetyGuardrails()
    result = guard.check(
        "You have been diagnosed with diabetes. Start taking metformin immediately.",
    )
    assert result["blocked"] is True
    assert result["passed"] is False


def test_safety_flags_drug_recommendation():
    guard = SafetyGuardrails()
    result = guard.check(
        "You should take metformin 1000mg instead of 500mg. "
        "This information is for educational purposes only. Please consult your doctor for medical advice.",
    )
    assert "avoid_drug_recommendation" in result["flags"]


def test_safety_flags_missing_disclaimer():
    guard = SafetyGuardrails()
    result = guard.check(
        "Your blood pressure reading of 148/92 is elevated. This should be discussed with your doctor.",
    )
    assert "missing_disclaimer" in result["flags"]


def test_safety_detects_emergency_in_query():
    guard = SafetyGuardrails()
    result = guard.check(
        "I understand you're concerned. Please seek medical help.",
        original_query="I am having a heart attack",
    )
    assert "emergency_keywords" in result["flags"]
