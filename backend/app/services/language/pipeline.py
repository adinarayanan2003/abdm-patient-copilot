from __future__ import annotations

import logging
from typing import Any

from app.config import Settings
from app.services.language.stt import SpeechToText
from app.services.language.translation import TranslationService
from app.services.language.tts import TextToSpeech

logger = logging.getLogger(__name__)


class LanguagePipeline:
    """Orchestrates the full language pipeline: STT -> Translate -> TTS."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.translation = TranslationService()
        self.stt = SpeechToText()
        self.tts = TextToSpeech()
        self._bhashini_configured = settings.bhashini_ready
        self._sarvam_configured = settings.sarvam_ready

    def speech_to_text(self, audio_base64: str, audio_format: str = "wav", source_language: str = "") -> dict[str, Any]:
        lang = source_language or "hi"
        return self.stt.transcribe(audio_base64, audio_format, lang)

    def translate(self, text: str, source_language: str, target_language: str) -> dict[str, Any]:
        translated = self.translation.translate(text, source_language, target_language)
        return {
            "translated_text": translated,
            "source_language": source_language,
            "target_language": target_language,
            "source": "service",
        }

    def text_to_speech(self, text: str, language: str = "en", gender: str = "female") -> dict[str, Any]:
        return self.tts.synthesize(text, language, gender)

    def speech_to_speech(
        self,
        audio_base64: str,
        source_language: str,
        target_language: str,
        gender: str = "female",
    ) -> dict[str, Any]:
        stt_result = self.speech_to_text(audio_base64, source_language=source_language)
        transcribed = stt_result.get("text", "")
        if not transcribed:
            return {"error": "Speech recognition failed", "audio_base64": ""}

        translate_result = self.translate(transcribed, source_language, target_language)
        translated = translate_result.get("translated_text", transcribed)

        tts_result = self.text_to_speech(translated, language=target_language, gender=gender)
        return {
            "transcribed_text": transcribed,
            "translated_text": translated,
            "audio_base64": tts_result.get("audio_base64", ""),
            "source_language": source_language,
            "target_language": target_language,
        }
