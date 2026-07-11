from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class MessageRole(StrEnum):
    user = "user"
    assistant = "assistant"
    system = "system"


class ContentType(StrEnum):
    text = "text"
    voice = "voice"
    image = "image"


class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    role: MessageRole
    content: str
    language: str = "en"
    content_type: ContentType = ContentType.text
    audio_url: str | None = None
    safety_passed: bool = True
    safety_notes: list[str] = Field(default_factory=list)
    translated_from: str | None = None
    timestamp: str = ""

    def to_openai_message(self) -> dict[str, str]:
        return {"role": self.role.value, "content": self.content}


class ChatSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    abha_patient_id: str = ""
    abha_id: str = ""
    patient_name: str = ""
    language: str = "en"
    messages: list[ChatMessage] = Field(default_factory=list)
    active_context: dict[str, object] = Field(default_factory=dict)
    consent_valid: bool = False
    consent_id: str = ""
    whatsapp_wa_id: str = ""
    phone_number: str = ""
    created_at: str = ""
    updated_at: str = ""

    def add_message(self, message: ChatMessage) -> None:
        self.messages.append(message)

    def last_assistant_message(self) -> ChatMessage | None:
        for msg in reversed(self.messages):
            if msg.role == MessageRole.assistant:
                return msg
        return None

    def conversation_history(self, limit: int = 10) -> list[dict[str, str]]:
        return [msg.to_openai_message() for msg in self.messages[-limit:]]
