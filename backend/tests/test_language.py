from __future__ import annotations

from app.services.language.translation import TranslationService


def test_detect_hindi():
    svc = TranslationService()
    assert svc.detect_language("नमस्ते, मैं आपका रोगी हूं") == "hi"


def test_detect_tamil():
    svc = TranslationService()
    assert svc.detect_language("வணக்கம், நான் உங்கள் நோயாளி") == "ta"


def test_detect_english():
    svc = TranslationService()
    assert svc.detect_language("Hello, I am a patient") == "en"


def test_translate_same_language():
    svc = TranslationService()
    result = svc.translate("Hello world", "en", "en")
    assert result == "Hello world"


def test_translate_known_phrase_hindi():
    svc = TranslationService()
    result = svc.translate(
        "Hello! I'm your ABDM Patient Copilot.", "en", "hi"
    )
    assert "नमस्ते" in result


def test_supported_languages():
    svc = TranslationService()
    languages = svc.supported_languages()
    assert "hi" in languages
    assert "ta" in languages
    assert "te" in languages
    assert "bn" in languages
    assert len(languages) >= 10


def test_supports_pair():
    svc = TranslationService()
    assert svc.supports_pair("en", "hi")
    assert svc.supports_pair("hi", "en")
    assert svc.supports_pair("en", "en")
