from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class TriageResult(BaseModel):
    category: str = "general_chat"
    confidence: float = 1.0
    emergency_message: str = ""
    language: str = "en"


class TriageRouter:
    """Classifies incoming messages to route them appropriately."""

    EMERGENCY_KEYWORDS = [
        "chest pain", "heart attack", "can't breathe", "difficulty breathing",
        "severe bleeding", "bleeding heavily", "stroke", "facial drooping",
        "can't move", "paralysis", "seizure", "unconscious", "fainted",
        "suicide", "kill myself", "want to die", "overdose",
        "severe burn", "poisoning", "animal bite severe",
        "severe allergic", "anaphylaxis", "throat swelling",
    ]

    EMERGENCY_RESPONSES = {
        "en": "This sounds like a medical emergency. Please call 108 (ambulance) or 112 (emergency services) immediately. Do not wait.",
        "hi": "यह एक चिकित्सा आपातकाल लगता है। कृपया तुरंत 108 (एम्बुलेंस) या 112 (आपातकालीन सेवा) पर कॉल करें। प्रतीक्षा न करें।",
        "ta": "இது மருத்துவ அவசரநிலை போல் தெரிகிறது. உடனடியாக 108 (ஆம்புலன்ஸ்) அல்லது 112 (அவசர சேவைகள்) அழைக்கவும். காத்திருக்க வேண்டாம்.",
        "te": "ఇది వైద్య అత్యవసర పరిస్థితిలా ఉంది. దయచేసి వెంటనే 108 (అంబులెన్స్) లేదా 112 (అత్యవసర సేవలు)కు కాల్ చేయండి. వేచి ఉండకండి.",
        "bn": "এটি একটি চিকিৎসা জরুরি অবস্থা বলে মনে হচ্ছে। অনুগ্রহ করে অবিলম্বে ১০৮ (অ্যাম্বুলেন্স) বা ১১২ (জরুরি পরিষেবা) এ কল করুন। অপেক্ষা করবেন না।",
        "mr": "ही एक वैद्यकीय आणीबाणी असल्यासारखी वाटते. कृपया ताबडतोब १०८ (रुग्णवाहिका) किंवा ११२ (आणीबाणी सेवा) वर कॉल करा. वाट पाहू नका.",
    }

    MEDICAL_QUESTION_PATTERNS = [
        "what is", "explain", "meaning of", "what does", "tell me about",
        "side effects", "dosage", "medicine", "medication", "drug",
        "lab result", "test result", "report", "diagnosis", "symptom",
        "treatment", "surgery", "procedure", "blood", "x-ray", "scan",
        "HbA1c", "cholesterol", "blood pressure", "sugar", "diabetes",
    ]

    RECORDS_PATTERNS = [
        "my records", "my reports", "show me", "fetch", "past visits",
        "history", "previous", "old reports", "download", "get records",
    ]

    def classify(self, message: str, language: str = "en") -> TriageResult:
        message_lower = message.lower().strip()

        for keyword in self.EMERGENCY_KEYWORDS:
            if keyword in message_lower:
                return TriageResult(
                    category="emergency",
                    confidence=1.0,
                    emergency_message=self.EMERGENCY_RESPONSES.get(language, self.EMERGENCY_RESPONSES["en"]),
                    language=language,
                )

        if any(p in message_lower for p in self.RECORDS_PATTERNS):
            return TriageResult(category="records_request", confidence=0.8, language=language)

        if any(p.lower() in message_lower for p in self.MEDICAL_QUESTION_PATTERNS):
            return TriageResult(category="medical_question", confidence=0.7, language=language)

        schedule_patterns = ["appointment", "schedule", "when is my", "follow up", "next visit"]
        if any(p in message_lower for p in schedule_patterns):
            return TriageResult(category="scheduling", confidence=0.7, language=language)

        return TriageResult(category="general_chat", confidence=0.6, language=language)

    async def classify_with_llm(
        self,
        message: str,
        language: str = "en",
        llm_client: Any = None,
    ) -> TriageResult:
        keyword_result = self.classify(message, language)
        if keyword_result.category == "emergency":
            return keyword_result
        if llm_client is None or not getattr(llm_client, "ready", False):
            return keyword_result
        return keyword_result
