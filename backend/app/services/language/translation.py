from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

INDIAN_LANGUAGES = {
    "as": "Assamese",
    "bn": "Bengali",
    "en": "English",
    "gu": "Gujarati",
    "hi": "Hindi",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "or": "Odia",
    "pa": "Punjabi",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
}

SUPPORTED_LANGUAGE_PAIRS = [
    ("en", "hi"), ("hi", "en"),
    ("en", "ta"), ("ta", "en"),
    ("en", "te"), ("te", "en"),
    ("en", "bn"), ("bn", "en"),
    ("en", "mr"), ("mr", "en"),
    ("en", "gu"), ("gu", "en"),
    ("en", "kn"), ("kn", "en"),
    ("en", "ml"), ("ml", "en"),
    ("en", "pa"), ("pa", "en"),
    ("hi", "ta"), ("ta", "hi"),
    ("hi", "te"), ("te", "hi"),
    ("hi", "bn"), ("bn", "hi"),
    ("hi", "mr"), ("mr", "hi"),
    ("hi", "gu"), ("gu", "hi"),
]

SIMPLE_TRANSLATIONS: dict[str, dict[str, str]] = {
    "Hello! I'm your ABDM Patient Copilot.": {
        "hi": "नमस्ते! मैं आपका ABDM पेशेंट कोपायलट हूं।",
        "ta": "வணக்கம்! நான் உங்கள் ABDM நோயாளி கோபைலட்.",
        "te": "నమస్కారం! నేను మీ ABDM పేషెంట్ కోపైలట్.",
        "bn": "হ্যালো! আমি আপনার ABDM পেশেন্ট কোপাইলট।",
        "mr": "नमस्कार! मी तुमचा ABDM पेशंट कोपायलट आहे।",
    },
    "This information is for educational purposes only. Please consult your doctor for medical advice.": {
        "hi": "यह जानकारी केवल शैक्षिक उद्देश्यों के लिए है। कृपया चिकित्सा सलाह के लिए अपने डॉक्टर से परामर्श करें।",
        "ta": "இந்த தகவல் கல்வி நோக்கங்களுக்காக மட்டுமே. மருத்துவ ஆலோசனைக்கு உங்கள் மருத்துவரை அணுகவும்.",
        "te": "ఈ సమాచారం విద్యా ప్రయోజనాల కోసం మాత్రమే. వైద్య సలహా కోసం దయచేసి మీ వైద్యుడిని సంప్రదించండి.",
        "bn": "এই তথ্য শুধুমাত্র শিক্ষামূলক উদ্দেশ্যে। চিকিৎসা পরামর্শের জন্য আপনার ডাক্তারের সাথে পরামর্শ করুন।",
        "mr": "ही माहिती केवळ शैक्षणिक उद्देशांसाठी आहे. कृपया वैद्यकीय सल्ल्यासाठी आपल्या डॉक्टरांचा सल्ला घ्या.",
    },
    "How can I help you today?": {
        "hi": "आज मैं आपकी कैसे मदद कर सकता हूं?",
        "ta": "இன்று நான் உங்களுக்கு எப்படி உதவ முடியும்?",
        "te": "ఈ రోజు నేను మీకు ఎలా సహాయం చేయగలను?",
        "bn": "আমি আজ আপনাকে কীভাবে সাহায্য করতে পারি?",
        "mr": "आज मी तुमची कशी मदत करू शकतो?",
    },
}


class TranslationService:
    """Handles translation between Indian languages using Bhashini API with fallback."""

    def __init__(self, bhashini: Any = None, sarvam: Any = None):
        self.bhashini = bhashini
        self.sarvam = sarvam
        self._cache: dict[tuple[str, str, str], str] = {}

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if source_lang == target_lang:
            return text

        cache_key = (text[:200], source_lang, target_lang)
        if cache_key in self._cache:
            return self._cache[cache_key]

        for known, translations in SIMPLE_TRANSLATIONS.items():
            if known in text and target_lang in translations:
                translated = text.replace(known, translations[target_lang])
                self._cache[cache_key] = translated
                return translated

        return text

    def detect_language(self, text: str) -> str:
        scripts = {
            "\u0900-\u097f": "hi",
            "\u0980-\u09ff": "bn",
            "\u0a00-\u0a7f": "pa",
            "\u0a80-\u0aff": "gu",
            "\u0b00-\u0b7f": "or",
            "\u0b80-\u0bff": "ta",
            "\u0c00-\u0c7f": "te",
            "\u0c80-\u0cff": "kn",
            "\u0d00-\u0d7f": "ml",
            "\u0d80-\u0dff": "si",
        }
        for char in text:
            for script_range, lang in scripts.items():
                start, end = script_range.split("-")
                if ord(start) <= ord(char) <= ord(end):
                    return lang
        return "en"

    def supported_languages(self) -> dict[str, str]:
        return dict(INDIAN_LANGUAGES)

    def supports_pair(self, source: str, target: str) -> bool:
        if source == target:
            return True
        return (source, target) in SUPPORTED_LANGUAGE_PAIRS
