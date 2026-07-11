from __future__ import annotations

import json
import logging
from typing import Any

from app.config import Settings

logger = logging.getLogger(__name__)


class LLMProvider:
    """Abstraction over LLM backends (Azure OpenAI, direct OpenAI, local Ollama)."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Any = None

    @property
    def ready(self) -> bool:
        return self.settings.llm_ready

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            from openai import OpenAI
            self._client = OpenAI(
                base_url=self.settings.resolved_openai_base_url or None,
                api_key=self.settings.resolved_openai_api_key or "not-set",
            )
        except Exception:
            self._client = None
        return self._client

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.5,
        max_tokens: int = 600,
    ) -> dict[str, Any]:
        if not self.ready:
            return {"content": "", "role": "assistant", "source": "fallback"}

        client = self._get_client()
        if client is None:
            return {"content": "", "role": "assistant", "source": "fallback"}

        try:
            response = client.chat.completions.create(
                model=self.settings.text_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            choice = response.choices[0]
            return {
                "content": choice.message.content or "",
                "role": choice.message.role,
                "source": "openai",
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                },
            }
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return {"content": "", "role": "assistant", "source": "error", "error": str(e)}

    def structured_output(
        self,
        messages: list[dict[str, str]],
        schema: dict[str, Any],
        schema_name: str = "response",
    ) -> dict[str, Any]:
        if not self.ready:
            return {}

        client = self._get_client()
        if client is None:
            return {}

        try:
            response = client.chat.completions.create(
                model=self.settings.text_model,
                messages=messages,
                temperature=0.3,
                max_tokens=1000,
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": schema_name, "schema": schema},
                },
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception as e:
            logger.error(f"Structured output call failed: {e}")
            return {}
