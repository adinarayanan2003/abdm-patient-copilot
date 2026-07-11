from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SafetyResult(BaseModel):
    passed: bool = True
    blocked: bool = False
    blocked_message: str = ""
    notes: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)


class SafetyGuardrails:
    """Multi-layer safety checks for AI-generated health responses."""

    DISCLAIMERS = {
        "en": "This information is for educational purposes only. Please consult your doctor for medical advice.",
        "hi": "यह जानकारी केवल शैक्षिक उद्देश्यों के लिए है। कृपया चिकित्सा सलाह के लिए अपने डॉक्टर से परामर्श करें।",
    }

    BLOCKED_PATTERNS = [
        "you have been diagnosed with",
        "you are suffering from",
        "you definitely have",
        "i am diagnosing you with",
        "your diagnosis is",
    ]

    WARNING_PATTERNS = [
        ("you should take", "avoid_drug_recommendation"),
        ("you should stop taking", "avoid_drug_recommendation"),
        ("change your medication to", "avoid_drug_recommendation"),
        ("increase your dose", "avoid_drug_recommendation"),
        ("decrease your dose", "avoid_drug_recommendation"),
        ("skip your", "avoid_treatment_change"),
        ("don't go to the doctor", "avoid_care_discouragement"),
        ("you don't need to see a doctor", "avoid_care_discouragement"),
        ("this is not serious", "avoid_minimizing"),
        ("don't worry about it", "avoid_minimizing"),
    ]

    BLOCKED_RESPONSE = "I cannot provide a specific answer to this question. This is a medical matter that requires consultation with your doctor. Please schedule an appointment with your healthcare provider."

    def check(self, response: str, original_query: str = "", language: str = "en") -> dict[str, Any]:
        result = SafetyResult()

        response_lower = response.lower()

        for pattern in self.BLOCKED_PATTERNS:
            if pattern in response_lower:
                result.blocked = True
                result.passed = False
                result.flags.append("diagnosis_language")
                result.blocked_message = self.BLOCKED_RESPONSE
                break

        for pattern, flag in self.WARNING_PATTERNS:
            if pattern in response_lower:
                result.notes.append(f"Flagged: {flag}")
                result.flags.append(flag)

        disclaimer = self.DISCLAIMERS.get(language, self.DISCLAIMERS["en"])
        if disclaimer.lower() not in response_lower:
            result.notes.append("Disclaimer missing from response")
            result.flags.append("missing_disclaimer")

        if self._contains_emergency_language(original_query):
            result.notes.append("Emergency keywords detected in original query")
            result.flags.append("emergency_keywords")

        return result.model_dump()

    def _contains_emergency_language(self, text: str) -> bool:
        emergency_words = [
            "chest pain", "can't breathe", "stroke", "heart attack",
            "dying", "kill myself", "suicide", "overdose",
        ]
        text_lower = text.lower()
        return any(word in text_lower for word in emergency_words)
