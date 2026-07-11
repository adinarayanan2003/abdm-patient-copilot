from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)

WHATSAPP_API_BASE = "https://graph.facebook.com/v22.0"


class WhatsAppClient:
    """Client for Meta WhatsApp Cloud API."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.phone_number_id: str = getattr(settings, "whatsapp_phone_number_id", "")
        self.access_token: str = getattr(settings, "whatsapp_access_token", "")
        self.verify_token: str = getattr(settings, "whatsapp_verify_token", "abdm_copilot_verify_token")

    @property
    def ready(self) -> bool:
        return bool(self.phone_number_id and self.access_token)

    def verify_webhook(self, mode: str, token: str, challenge: str) -> tuple[bool, str]:
        if mode == "subscribe" and token == self.verify_token:
            return True, challenge
        return False, ""

    async def send_text_message(self, to: str, text: str) -> dict[str, Any]:
        return await self._send_message(to, {"type": "text", "text": {"body": text}})

    async def send_template_message(
        self,
        to: str,
        template_name: str,
        language_code: str = "en",
        components: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        message: dict[str, Any] = {
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
            },
        }
        if components:
            message["template"]["components"] = components
        return await self._send_message(to, message)

    async def send_interactive_message(
        self,
        to: str,
        body_text: str,
        buttons: list[dict[str, str]],
        header_text: str = "",
        footer_text: str = "",
    ) -> dict[str, Any]:
        message: dict[str, Any] = {
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body_text},
                "action": {"buttons": []},
            },
        }
        if header_text:
            message["interactive"]["header"] = {"type": "text", "text": header_text}
        if footer_text:
            message["interactive"]["footer"] = {"text": footer_text}

        for i, btn in enumerate(buttons):
            message["interactive"]["action"]["buttons"].append({
                "type": "reply",
                "reply": {
                    "id": btn.get("id", f"btn_{i}"),
                    "title": btn.get("title", "Select"),
                },
            })

        return await self._send_message(to, message)

    async def send_health_summary_card(
        self,
        to: str,
        patient_name: str,
        summary_text: str,
        conditions_count: int = 0,
        medications_count: int = 0,
    ) -> dict[str, Any]:
        header_text = f"Health Record Summary - {patient_name}"
        body = (
            f"{summary_text}\n\n"
            f"Conditions: {conditions_count} | Medications: {medications_count}\n"
            f"What would you like to know?"
        )
        buttons = [
            {"id": "explain_conditions", "title": "My Conditions"},
            {"id": "explain_medications", "title": "My Medicines"},
            {"id": "explain_labs", "title": "Lab Results"},
            {"id": "general_question", "title": "Ask Something"},
        ]
        return await self.send_interactive_message(to, body, buttons, header_text)

    async def mark_as_read(self, message_id: str) -> bool:
        if not self.ready:
            return True
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    f"{WHATSAPP_API_BASE}/{self.phone_number_id}/messages",
                    headers={"Authorization": f"Bearer {self.access_token}"},
                    json={"messaging_product": "whatsapp", "status": "read", "message_id": message_id},
                )
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"Failed to mark message as read: {e}")
            return False

    async def _send_message(self, to: str, message: dict[str, Any]) -> dict[str, Any]:
        if not self.ready:
            logger.info(f"[DEMO] WhatsApp message to {to}: {message.get('type')}")
            return {"status": "demo_sent", "to": to, "type": message.get("type")}

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            **message,
        }
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    f"{WHATSAPP_API_BASE}/{self.phone_number_id}/messages",
                    headers={"Authorization": f"Bearer {self.access_token}"},
                    json=payload,
                )
                data = resp.json()
                if resp.status_code != 200:
                    logger.error(f"WhatsApp send failed: {data}")
                    return {"status": "error", "error": data}
                return {"status": "sent", "message_id": data.get("messages", [{}])[0].get("id", "")}
        except Exception as e:
            logger.error(f"WhatsApp send exception: {e}")
            return {"status": "error", "error": str(e)}
