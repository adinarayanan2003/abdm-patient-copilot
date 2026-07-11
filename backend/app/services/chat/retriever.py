from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ContextRetriever:
    """Retrieves relevant health context for a user query."""

    def retrieve(self, query: str, health_context_text: str = "", top_k: int = 5) -> list[dict[str, Any]]:
        if not health_context_text:
            return []

        sections = self._split_sections(health_context_text)

        results: list[dict[str, Any]] = []
        query_lower = query.lower()

        for section in sections:
            score = self._keyword_match_score(query_lower, section.lower())
            if score > 0:
                results.append({"content": section.strip(), "score": score, "source": "health_context"})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def _split_sections(self, text: str) -> list[str]:
        sections: list[str] = []
        current_section = ""
        for line in text.split("\n"):
            if line.strip() and not line.startswith("  ") and ":" in line:
                if current_section:
                    sections.append(current_section)
                current_section = line
            else:
                current_section += "\n" + line
        if current_section:
            sections.append(current_section)
        return sections

    def _keyword_match_score(self, query: str, section: str) -> float:
        query_terms = set(query.split())
        section_terms = set(section.split())
        if not query_terms:
            return 0.0
        overlap = query_terms & section_terms
        return len(overlap) / len(query_terms)

    def retrieve_from_store(
        self,
        query: str,
        session_id: str = "",
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        return []
