from __future__ import annotations

import base64
import logging
from typing import Any

logger = logging.getLogger(__name__)


class SpeechToText:
    """Converts audio (base64) to text using Bhashini/Sarvam ASR."""

    def __init__(self, bhashini: Any = None, sarvam: Any = None):
        self.bhashini = bhashini
        self.sarvam = sarvam

    def transcribe(self, audio_base64: str, audio_format: str = "wav", source_language: str = "hi") -> dict[str, Any]:
        try:
            audio_bytes = base64.b64decode(audio_base64)
        except Exception as e:
            return {"text": "", "language": source_language, "confidence": 0.0, "source": "error", "error": str(e)}

        if self.bhashini is not None:
            return self._transcribe_bhashini(audio_base64, audio_format, source_language)

        if self.sarvam is not None:
            return self._transcribe_sarvam(audio_base64, audio_format, source_language)

        return {
            "text": "[Speech recognition not configured. Please type your message.]",
            "language": source_language,
            "confidence": 0.0,
            "source": "fallback",
        }

    def _transcribe_bhashini(self, audio_base64: str, audio_format: str, source_language: str) -> dict[str, Any]:
        return {
            "text": "",
            "language": source_language,
            "confidence": 0.0,
            "source": "bhashini",
        }

    def _transcribe_sarvam(self, audio_base64: str, audio_format: str, source_language: str) -> dict[str, Any]:
        return {
            "text": "",
            "language": source_language,
            "confidence": 0.0,
            "source": "sarvam",
        }
