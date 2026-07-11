from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app.config import Settings
from app.models.chat import ChatSession

logger = logging.getLogger(__name__)

_shared_sessions: dict[str, ChatSession] = {}


class SessionStore:
    """Manages chat sessions with in-memory + optional Redis storage."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._redis: Any = None

    @property
    def _sessions(self) -> dict[str, ChatSession]:
        return _shared_sessions

    def _get_redis(self):
        if self._redis is not None:
            return self._redis
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(self.settings.redis_url)
            return self._redis
        except Exception:
            return None

    def create(self, session: ChatSession) -> ChatSession:
        session.created_at = datetime.now(timezone.utc).isoformat()
        session.updated_at = session.created_at
        self._sessions[session.id] = session
        return session

    def get(self, session_id: str) -> ChatSession | None:
        return self._sessions.get(session_id)

    def update(self, session: ChatSession) -> ChatSession:
        session.updated_at = datetime.now(timezone.utc).isoformat()
        self._sessions[session.id] = session
        return session

    def delete(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def find_by_whatsapp_id(self, wa_id: str) -> ChatSession | None:
        for session in self._sessions.values():
            if session.whatsapp_wa_id == wa_id:
                return session
        return None

    def find_by_abha_id(self, abha_id: str) -> list[ChatSession]:
        return [s for s in self._sessions.values() if s.abha_id == abha_id]

    def session_count(self) -> int:
        return len(self._sessions)
