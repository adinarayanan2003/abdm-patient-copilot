from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

_audit_store: dict[str, list[dict[str, Any]]] = {}


class AuditLogger:
    """Simple audit logger for DPDP Act compliance."""

    @staticmethod
    def log(session_id: str, event: str, detail: str = "", meta: dict[str, Any] | None = None) -> None:
        entry = {
            "session_id": session_id,
            "event": event,
            "detail": detail,
            "meta": meta or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if session_id not in _audit_store:
            _audit_store[session_id] = []
        _audit_store[session_id].append(entry)
        logger.info(f"AUDIT [{session_id}] {event}: {detail}")

    @staticmethod
    def get_events(session_id: str) -> list[dict[str, Any]]:
        return _audit_store.get(session_id, [])

    @staticmethod
    def delete_events(session_id: str) -> None:
        _audit_store.pop(session_id, None)
