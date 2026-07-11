from __future__ import annotations

import logging
from typing import Any, Literal, TypedDict

from langgraph.graph import END, StateGraph

from app.models.health_records import ChatHealthContext
from app.services.chat.generator import ResponseGenerator
from app.services.chat.retriever import ContextRetriever
from app.services.chat.safety import SafetyGuardrails
from app.services.chat.triage import TriageResult, TriageRouter

logger = logging.getLogger(__name__)

TRIAGE_SYSTEM_PROMPT = """\
You are a medical conversation classifier for ABDM Patient Copilot.
Classify the user's message into ONE of these categories:
- medical_question: Questions about health conditions, medications, lab results, symptoms, procedures
- records_request: User wants to view, fetch, or understand their health records
- scheduling: Questions about appointments, follow-ups, doctor visits
- emergency: Signs of a medical emergency (chest pain, severe bleeding, stroke symptoms, difficulty breathing, etc.)
- general_chat: Greetings, thanks, or general non-medical conversation

For emergency messages, include a brief emergency message in local language.

Return JSON with fields: category, confidence (0-1), emergency_message (if emergency), language
"""


class ConversationState(TypedDict, total=False):
    session_id: str
    message: str
    language: str
    patient_language: str
    health_context: ChatHealthContext
    health_context_text: str
    triage: TriageResult
    retrieved_docs: list[dict[str, Any]]
    raw_response: str
    final_response: str
    safety_result: dict[str, Any]
    emergency_detected: bool
    emergency_message: str
    translated_response: str
    translated: bool


class ConversationGraph:
    def __init__(
        self,
        retriever: ContextRetriever,
        generator: ResponseGenerator,
        safety: SafetyGuardrails,
        triage: TriageRouter,
    ):
        self.retriever = retriever
        self.generator = generator
        self.safety = safety
        self.triage = triage
        self.graph = self._build_graph()

    def run(
        self,
        session_id: str,
        message: str,
        language: str,
        health_context: ChatHealthContext,
        conversation_history: list[dict[str, str]],
    ) -> dict[str, Any]:
        state: ConversationState = {
            "session_id": session_id,
            "message": message,
            "language": language,
            "patient_language": language,
            "health_context": health_context,
            "health_context_text": health_context.to_readable_text() if not health_context.is_empty() else "",
            "retrieved_docs": [],
            "raw_response": "",
            "final_response": "",
            "safety_result": {},
            "emergency_detected": False,
            "emergency_message": "",
            "translated_response": "",
            "translated": False,
        }
        result = self.graph.invoke(state)
        return {
            "response": result.get("final_response", ""),
            "safety_passed": result.get("safety_result", {}).get("passed", True),
            "safety_notes": result.get("safety_result", {}).get("notes", []),
            "emergency_detected": result.get("emergency_detected", False),
            "emergency_message": result.get("emergency_message", ""),
            "translated": result.get("translated", False),
        }

    def _build_graph(self):
        graph = StateGraph(ConversationState)
        graph.add_node("triage", self._triage_node)
        graph.add_node("retrieve", self._retrieve_node)
        graph.add_node("generate", self._generate_node)
        graph.add_node("safety_check", self._safety_node)
        graph.add_node("emergency_response", self._emergency_node)
        graph.add_node("finalize", self._finalize_node)

        graph.set_entry_point("triage")

        graph.add_conditional_edges(
            "triage",
            self._route_after_triage,
            {
                "emergency": "emergency_response",
                "retrieve": "retrieve",
                "direct_generate": "generate",
                "direct_finalize": "finalize",
            },
        )

        graph.add_edge("retrieve", "generate")
        graph.add_edge("generate", "safety_check")
        graph.add_edge("emergency_response", "finalize")
        graph.add_edge("safety_check", "finalize")
        graph.add_edge("finalize", END)

        return graph.compile()

    def _triage_node(self, state: ConversationState) -> ConversationState:
        result = self.triage.classify(state["message"], state["language"])
        return {"triage": result}

    def _route_after_triage(self, state: ConversationState) -> Literal["emergency", "retrieve", "direct_generate", "direct_finalize"]:
        category = state["triage"].category
        if category == "emergency":
            return "emergency"
        if category == "medical_question" and state["health_context_text"]:
            return "retrieve"
        if category in ("medical_question", "records_request"):
            return "direct_generate"
        return "direct_finalize"

    def _retrieve_node(self, state: ConversationState) -> ConversationState:
        docs = self.retriever.retrieve(
            query=state["message"],
            health_context_text=state["health_context_text"],
        )
        return {"retrieved_docs": docs}

    def _generate_node(self, state: ConversationState) -> ConversationState:
        response = self.generator.generate(
            message=state["message"],
            language=state["language"],
            health_context_text=state["health_context_text"],
            retrieved_docs=state.get("retrieved_docs", []),
            triage=state["triage"],
        )
        return {"raw_response": response}

    def _safety_node(self, state: ConversationState) -> ConversationState:
        result = self.safety.check(state["raw_response"], state["message"], state["language"])
        return {"safety_result": result}

    def _emergency_node(self, state: ConversationState) -> ConversationState:
        em = state.get("triage", TriageResult(category="general_chat", confidence=1.0)).emergency_message
        msg = em or "This may be a medical emergency. Please call 108 (ambulance) or 112 (emergency) immediately. Do not wait for a response from this chat."
        return {
            "emergency_detected": True,
            "emergency_message": msg,
            "final_response": msg,
        }

    def _finalize_node(self, state: ConversationState) -> ConversationState:
        if state.get("emergency_detected"):
            return state
        raw = state.get("raw_response", "")
        safety = state.get("safety_result", {})
        if safety.get("blocked", False):
            raw = safety.get("blocked_message", raw)
        return {"final_response": raw}
