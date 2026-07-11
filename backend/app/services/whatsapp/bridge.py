from __future__ import annotations

import json
import logging
from typing import Any

from app.config import Settings
from app.models.chat import ChatMessage, ChatSession, ContentType, MessageRole
from app.services.chat.graph import ConversationGraph
from app.services.chat.generator import ResponseGenerator
from app.services.chat.retriever import ContextRetriever
from app.services.chat.safety import SafetyGuardrails
from app.services.chat.triage import TriageRouter
from app.services.llm import LLMProvider
from app.services.session_store import _shared_sessions
from app.services.whatsapp.client import WhatsAppClient
from app.services.whatsapp.templates import WhatsAppTemplates

logger = logging.getLogger(__name__)


class WhatsAppBridge:
    """Bridges WhatsApp messages to the backend conversation engine."""

    COMMANDS = {
        "link": "link_abha",
        "records": "show_records",
        "help": "show_help",
        "language": "change_language",
        "reset": "reset_session",
        "menu": "show_menu",
    }

    def __init__(self, settings: Settings):
        self.settings = settings
        self.whatsapp = WhatsAppClient(settings)
        self.llm = LLMProvider(settings)
        self.triage = TriageRouter()
        self.safety = SafetyGuardrails()
        self.store = _shared_sessions

    def _build_graph(self) -> ConversationGraph:
        return ConversationGraph(
            retriever=ContextRetriever(),
            generator=ResponseGenerator(self.settings, self.llm),
            safety=self.safety,
            triage=self.triage,
        )

    async def handle_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        entries = payload.get("entry", [])
        results: list[dict[str, Any]] = []

        for entry in entries:
            changes = entry.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                messages = value.get("messages", [])
                contacts = value.get("contacts", [])

                contact_name = ""
                if contacts:
                    profile = contacts[0].get("profile", {})
                    contact_name = profile.get("name", "")

                for msg in messages:
                    result = await self._process_message(msg, contact_name)
                    results.append(result)

        return {"processed": len(results), "results": results}

    async def _process_message(self, message: dict[str, Any], contact_name: str) -> dict[str, Any]:
        wa_id = message.get("from", "")
        msg_id = message.get("id", "")
        msg_type = message.get("type", "text")

        await self.whatsapp.mark_as_read(msg_id)

        session = self._find_or_create_session(wa_id, contact_name)

        if msg_type == "text":
            text_body = message.get("text", {}).get("body", "")
            return await self._handle_text_message(session, text_body)

        if msg_type == "interactive":
            interactive = message.get("interactive", {})
            btn_reply = interactive.get("button_reply", {})
            reply_id = btn_reply.get("id", "")
            return await self._handle_button_reply(session, reply_id)

        if msg_type in ("audio", "voice"):
            return await self._handle_voice_message(session, message)

        if msg_type == "image":
            return await self._handle_image_message(session, message)

        return {"wa_id": wa_id, "status": "unsupported_type", "type": msg_type}

    async def _handle_text_message(self, session: ChatSession, text: str) -> dict[str, Any]:
        text_lower = text.lower().strip()

        command = self.COMMANDS.get(text_lower)
        if command == "show_help":
            return await self._send_help(session)
        if command == "show_records":
            return await self._send_records_summary(session)
        if command == "show_menu":
            return await self._send_menu(session)
        if command == "link_abha":
            return await self._send_abha_prompt(session)
        if command == "change_language":
            return await self._send_language_picker(session)
        if command == "reset_session":
            return await self._reset_session(session)

        triage_result = self.triage.classify(text, session.language)

        if triage_result.category == "emergency":
            em = WhatsAppTemplates.emergency_message(session.language)
            await self.whatsapp.send_text_message(session.whatsapp_wa_id, em)
            return {"wa_id": session.whatsapp_wa_id, "status": "emergency_alerted"}

        from app.models.health_records import ChatHealthContext
        health_context = ChatHealthContext.model_validate(
            session.active_context if session.active_context else {}
        )

        graph = self._build_graph()
        result = graph.run(
            session_id=session.id,
            message=text,
            language=session.language,
            health_context=health_context,
            conversation_history=session.conversation_history(),
        )

        response_text = result["response"]

        await self.whatsapp.send_text_message(session.whatsapp_wa_id, response_text)

        return {"wa_id": session.whatsapp_wa_id, "status": "responded", "safety_passed": result["safety_passed"]}

    async def _handle_button_reply(self, session: ChatSession, reply_id: str) -> dict[str, Any]:
        prompts = {
            "explain_conditions": "Can you explain my health conditions in simple terms?",
            "explain_medications": "What are my medications and what do they do?",
            "explain_labs": "Can you help me understand my lab results?",
            "general_question": "",
            "link_abha": "",
            "change_lang_en": "",
            "change_lang_hi": "",
            "change_lang_ta": "",
            "change_lang_te": "",
        }

        if reply_id == "link_abha":
            return await self._send_abha_prompt(session)

        if reply_id.startswith("change_lang_"):
            lang = reply_id.replace("change_lang_", "")
            session.language = lang
            self.store[session.id] = session
            welcome = WhatsAppTemplates.welcome_message(session.patient_name, lang)
            await self.whatsapp.send_text_message(session.whatsapp_wa_id, f"{welcome['header']}\n\n{welcome['body']}")
            return {"wa_id": session.whatsapp_wa_id, "status": "language_changed", "language": lang}

        prompt = prompts.get(reply_id, reply_id.replace("_", " ").title())
        if prompt:
            return await self._handle_text_message(session, prompt)

        return {"wa_id": session.whatsapp_wa_id, "status": "unknown_button", "reply_id": reply_id}

    async def _handle_voice_message(self, session: ChatSession, message: dict[str, Any]) -> dict[str, Any]:
        await self.whatsapp.send_text_message(
            session.whatsapp_wa_id,
            "Voice messages will be supported soon. Please type your question for now.",
        )
        return {"wa_id": session.whatsapp_wa_id, "status": "voice_acknowledged"}

    async def _handle_image_message(self, session: ChatSession, message: dict[str, Any]) -> dict[str, Any]:
        await self.whatsapp.send_text_message(
            session.whatsapp_wa_id,
            "I see you sent an image. Image upload for prescriptions and reports will be supported soon. Please describe your question in text for now.",
        )
        return {"wa_id": session.whatsapp_wa_id, "status": "image_acknowledged"}

    async def _send_help(self, session: ChatSession) -> dict[str, Any]:
        text = (
            "ABDM Patient Copilot\n\n"
            "Commands:\n"
            "- Type your health question directly\n"
            "- 'records' — View your health records summary\n"
            "- 'link' — Link your ABHA ID\n"
            "- 'language' — Change language\n"
            "- 'menu' — Show main menu\n"
            "- 'help' — Show this help\n"
            "- 'reset' — Start a new conversation\n\n"
            f"Current language: {session.language}"
        )
        await self.whatsapp.send_text_message(session.whatsapp_wa_id, text)
        return {"wa_id": session.whatsapp_wa_id, "status": "help_sent"}

    async def _send_records_summary(self, session: ChatSession) -> dict[str, Any]:
        if not session.active_context:
            msg = WhatsAppTemplates.no_records_linked(session.language)
            await self.whatsapp.send_text_message(session.whatsapp_wa_id, msg)
            return {"wa_id": session.whatsapp_wa_id, "status": "no_records"}

        from app.models.health_records import ChatHealthContext
        context = ChatHealthContext.model_validate(session.active_context)
        readable = context.to_readable_text()

        msg = WhatsAppTemplates.records_summary(readable, session.language)
        text = f"*{msg['header']}*\n\n{msg['body']}\n\n_{msg['footer']}_"
        await self.whatsapp.send_text_message(session.whatsapp_wa_id, text)
        return {"wa_id": session.whatsapp_wa_id, "status": "records_sent"}

    async def _send_menu(self, session: ChatSession) -> dict[str, Any]:
        has_records = bool(session.active_context)
        body = "What would you like to do?" if has_records else "Let's get started! What would you like to do?"
        buttons: list[dict[str, str]] = []
        if has_records:
            buttons.extend([
                {"id": "explain_conditions", "title": "My Conditions"},
                {"id": "explain_medications", "title": "My Medicines"},
                {"id": "explain_labs", "title": "Lab Results"},
            ])
        buttons.extend([
            {"id": "link_abha", "title": "Link ABHA ID"},
            {"id": "change_lang_hi", "title": "हिंदी"},
        ])
        await self.whatsapp.send_interactive_message(
            session.whatsapp_wa_id, body, buttons, "ABDM Patient Copilot"
        )
        return {"wa_id": session.whatsapp_wa_id, "status": "menu_sent"}

    async def _send_abha_prompt(self, session: ChatSession) -> dict[str, Any]:
        prompts = {
            "en": "To link your health records, please share your 14-digit ABHA ID.\n\nExample: 91-XXXX-XXXX-XXXX\n\nType your ABHA ID to continue.",
            "hi": "अपने स्वास्थ्य रिकॉर्ड लिंक करने के लिए, कृपया अपनी 14 अंकों की ABHA ID साझा करें।\n\nउदाहरण: 91-XXXX-XXXX-XXXX\n\nजारी रखने के लिए अपनी ABHA ID टाइप करें।",
        }
        msg = prompts.get(session.language, prompts["en"])
        await self.whatsapp.send_text_message(session.whatsapp_wa_id, msg)
        return {"wa_id": session.whatsapp_wa_id, "status": "abha_prompt_sent"}

    async def _send_language_picker(self, session: ChatSession) -> dict[str, Any]:
        buttons = [
            {"id": "change_lang_en", "title": "English"},
            {"id": "change_lang_hi", "title": "हिंदी"},
            {"id": "change_lang_ta", "title": "தமிழ்"},
            {"id": "change_lang_te", "title": "తెలుగు"},
            {"id": "change_lang_bn", "title": "বাংলা"},
            {"id": "change_lang_mr", "title": "मराठी"},
        ]
        await self.whatsapp.send_interactive_message(
            session.whatsapp_wa_id,
            "Select your preferred language:",
            buttons,
            "Language / भाषा",
        )
        return {"wa_id": session.whatsapp_wa_id, "status": "language_picker_sent"}

    async def _reset_session(self, session: ChatSession) -> dict[str, Any]:
        await self.whatsapp.send_text_message(
            session.whatsapp_wa_id,
            "Starting fresh. How can I help you today?",
        )
        return {"wa_id": session.whatsapp_wa_id, "status": "session_reset"}

    def _find_or_create_session(self, wa_id: str, contact_name: str) -> ChatSession:
        for session in self.store.values():
            if session.whatsapp_wa_id == wa_id:
                return session

        from datetime import datetime, timezone
        session = ChatSession(
            whatsapp_wa_id=wa_id,
            patient_name=contact_name,
            language="en",
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.store[session.id] = session
        return session
