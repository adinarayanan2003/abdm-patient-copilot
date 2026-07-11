from __future__ import annotations

import base64
import logging
from typing import Any

logger = logging.getLogger(__name__)


class TextToSpeech:
    """Converts text to audio (base64) using Bhashini/Sarvam TTS."""

    def __init__(self, bhashini: Any = None, sarvam: Any = None):
        self.bhashini = bhashini
        self.sarvam = sarvam

    def synthesize(self, text: str, language: str = "en", gender: str = "female") -> dict[str, Any]:
        if self.bhashini is not None:
            return self._synthesize_bhashini(text, language, gender)

        if self.sarvam is not None:
            return self._synthesize_sarvam(text, language, gender)

        return {
            "audio_base64": "",
            "format": "wav",
            "language": language,
            "source": "fallback",
        }

    def _synthesize_bhashini(self, text: str, language: str, gender: str) -> dict[str, Any]:
        return {
            "audio_base64": "",
            "format": "wav",
            "language": language,
            "source": "bhashini",
        }

    def _synthesize_sarvam(self, text: str, language: str, gender: str) -> dict[str, Any]:
        return {
            "audio_base64": "",
            "format": "wav",
            "language": language,
            "source": "sarvam",
        }
