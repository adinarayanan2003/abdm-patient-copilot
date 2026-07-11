from __future__ import annotations

import json
import logging
from typing import Any

from app.config import Settings
from app.services.chat.triage import TriageResult
from app.services.llm import LLMProvider

logger = logging.getLogger(__name__)

RESPONSE_SYSTEM_PROMPT_EN = """\
You are the ABDM Patient Copilot, a clinical education assistant that helps Indian patients understand their health records.
Your role is educational only. You are NOT a doctor.

CRITICAL RULES:
1. Never diagnose a condition. Say "This information suggests..." not "You have..."
2. Never recommend or change medications. Say "Consult your doctor about..." not "You should take..."
3. Never contradict a doctor's prescribed treatment.
4. Never tell a patient to ignore symptoms or skip a doctor visit.
5. Always explain medical terms in simple language. Use analogies when helpful.
6. Quote the health record data directly when available.
7. If you don't have enough information, say so and suggest the patient consult their doctor.
8. Keep responses warm, respectful, and culturally appropriate for Indian patients.
9. Responses should be concise (2-4 sentences for simple questions, 4-8 for complex ones).
10. End every response with a disclaimer statement.

DISCLAIMER (always include at the end):
"This information is for educational purposes only. Please consult your doctor for medical advice."
"""

RESPONSE_SYSTEM_PROMPT_HI = """\
आप ABDM पेशेंट कोपायलट हैं, एक क्लिनिकल शिक्षा सहायक जो भारतीय रोगियों को उनके स्वास्थ्य रिकॉर्ड समझने में मदद करता है।
आपकी भूमिका केवल शैक्षिक है। आप डॉक्टर नहीं हैं।

महत्वपूर्ण नियम:
1. कभी भी किसी बीमारी का निदान न करें।
2. कभी भी दवा की सिफारिश न करें या बदलाव न करें।
3. डॉक्टर के निर्धारित उपचार का कभी विरोध न करें।
4. रोगी को लक्षणों को अनदेखा करने या डॉक्टर के पास जाने से मना न करें।
5. चिकित्सा शब्दों को सरल भाषा में समझाएं।
6. जब उपलब्ध हो, स्वास्थ्य रिकॉर्ड का डेटा सीधे उद्धृत करें।
7. यदि पर्याप्त जानकारी नहीं है, तो कहें और डॉक्टर से परामर्श करने का सुझाव दें।
8. उत्तर भारतीय रोगियों के लिए सम्मानजनक और सांस्कृतिक रूप से उपयुक्त रखें।
9. हर उत्तर के अंत में अस्वीकरण शामिल करें।

अस्वीकरण (हमेशा अंत में शामिल करें):
"यह जानकारी केवल शैक्षिक उद्देश्यों के लिए है। कृपया चिकित्सा सलाह के लिए अपने डॉक्टर से परामर्श करें।"
"""

DISCLAIMERS = {
    "en": "This information is for educational purposes only. Please consult your doctor for medical advice.",
    "hi": "यह जानकारी केवल शैक्षिक उद्देश्यों के लिए है। कृपया चिकित्सा सलाह के लिए अपने डॉक्टर से परामर्श करें।",
    "ta": "இந்த தகவல் கல்வி நோக்கங்களுக்காக மட்டுமே. மருத்துவ ஆலோசனைக்கு உங்கள் மருத்துவரை அணுகவும்.",
    "te": "ఈ సమాచారం విద్యా ప్రయోజనాల కోసం మాత్రమే. వైద్య సలహా కోసం దయచేసి మీ వైద్యుడిని సంప్రదించండి.",
    "bn": "এই তথ্য শুধুমাত্র শিক্ষামূলক উদ্দেশ্যে। চিকিৎসা পরামর্শের জন্য আপনার ডাক্তারের সাথে পরামর্শ করুন।",
    "mr": "ही माहिती केवळ शैक्षणिक उद्देशांसाठी आहे. कृपया वैद्यकीय सल्ल्यासाठी आपल्या डॉक्टरांचा सल्ला घ्या.",
}


class ResponseGenerator:
    """Generates clinically safe responses using LLM with health context."""

    def __init__(self, settings: Settings, llm_provider: LLMProvider):
        self.settings = settings
        self.llm = llm_provider

    def generate(
        self,
        message: str,
        language: str = "en",
        health_context_text: str = "",
        retrieved_docs: list[dict[str, Any]] | None = None,
        triage: TriageResult | None = None,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> str:
        if triage and triage.category == "general_chat":
            return self._generate_general_response(message, language)

        if triage and triage.category == "records_request":
            return self._generate_records_response(message, language, health_context_text)

        if not self.settings.llm_ready:
            return self._fallback_response(message, language, health_context_text)

        try:
            return self._generate_with_llm(
                message, language, health_context_text, retrieved_docs or [], conversation_history or []
            )
        except Exception:
            logger.exception("LLM generation failed, using fallback")
            return self._fallback_response(message, language, health_context_text)

    def _generate_general_response(self, message: str, language: str) -> str:
        greetings = {
            "en": "Hello! I'm your ABDM Patient Copilot. I can help you understand your health records, lab results, and medications. What would you like to know?",
            "hi": "नमस्ते! मैं आपका ABDM पेशेंट कोपायलट हूं। मैं आपके स्वास्थ्य रिकॉर्ड, लैब रिजल्ट और दवाइयों को समझने में मदद कर सकता हूं। आप क्या जानना चाहेंगे?",
        }
        response = greetings.get(language, greetings["en"])
        disclaimer = DISCLAIMERS.get(language, DISCLAIMERS["en"])
        return f"{response}\n\n{disclaimer}"

    def _generate_records_response(self, message: str, language: str, health_context_text: str) -> str:
        if not health_context_text:
            msgs = {
                "en": "No health records are currently linked. You can link your ABHA ID to access your records. Once linked, I can help you understand them.",
                "hi": "अभी कोई स्वास्थ्य रिकॉर्ड लिंक नहीं है। अपने रिकॉर्ड तक पहुंचने के लिए आप अपनी ABHA ID लिंक कर सकते हैं। लिंक होने के बाद, मैं उन्हें समझने में आपकी मदद कर सकता हूं।",
            }
            response = msgs.get(language, msgs["en"])
        else:
            prefixes = {
                "en": "Here is a summary of your linked health records:\n\n",
                "hi": "यहां आपके लिंक किए गए स्वास्थ्य रिकॉर्ड का सारांश है:\n\n",
            }
            response = prefixes.get(language, prefixes["en"]) + health_context_text

        disclaimer = DISCLAIMERS.get(language, DISCLAIMERS["en"])
        return f"{response}\n\n{disclaimer}"

    def _generate_with_llm(
        self,
        message: str,
        language: str,
        health_context_text: str,
        retrieved_docs: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
    ) -> str:
        system_prompt = RESPONSE_SYSTEM_PROMPT_HI if language == "hi" else RESPONSE_SYSTEM_PROMPT_EN

        context_parts: list[str] = []
        if health_context_text:
            context_parts.append(f"PATIENT HEALTH RECORDS:\n{health_context_text}")
        if retrieved_docs:
            context_parts.append("RELEVANT CONTEXT:")
            for doc in retrieved_docs:
                context_parts.append(f"- {doc.get('content', '')}")

        user_prompt = "\n\n".join(context_parts) if context_parts else ""
        user_prompt += f"\n\nPATIENT QUESTION ({language}): {message}"
        user_prompt += f"\n\nRespond in {'Hindi' if language == 'hi' else 'English'}. Include the disclaimer."

        messages = [{"role": "system", "content": system_prompt}]

        if conversation_history:
            messages.extend(conversation_history[-6:])

        messages.append({"role": "user", "content": user_prompt})

        result = self.llm.chat(messages, temperature=0.5, max_tokens=600)
        response = result.get("content", "")

        disclaimer = DISCLAIMERS.get(language, DISCLAIMERS["en"])
        if disclaimer not in response:
            response += f"\n\n{disclaimer}"

        return response

    def _fallback_response(self, message: str, language: str, health_context_text: str) -> str:
        if not health_context_text:
            return "I don't have enough information to answer your question. Please link your ABHA health records and try again."

        response = (
            f"Based on your health records, I can provide some educational information about your question:\n\n"
            f"{health_context_text}\n\n"
        )

        disclaimer = DISCLAIMERS.get(language, DISCLAIMERS["en"])
        return f"{response}\n{disclaimer}"
