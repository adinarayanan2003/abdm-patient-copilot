from __future__ import annotations

import logging
from typing import Any

from app.config import Settings

logger = logging.getLogger(__name__)


class ChromaHealthStore:
    """Vector store for health record embeddings using ChromaDB."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Any = None
        self._collection: Any = None

    @property
    def ready(self) -> bool:
        return self._get_collection() is not None

    def _get_collection(self):
        if self._collection is not None:
            return self._collection
        try:
            import chromadb
            self._client = chromadb.PersistentClient(path=self.settings.chroma_persist_path)
            self._collection = self._client.get_or_create_collection(
                name="health_records",
                metadata={"hnsw:space": "cosine"},
            )
            return self._collection
        except ImportError:
            logger.warning("chromadb not installed, vector store unavailable")
            return None
        except Exception as e:
            logger.warning(f"ChromaDB initialization failed: {e}")
            return None

    def index_health_context(
        self,
        session_id: str,
        health_context_text: str,
        abha_id: str = "",
    ) -> int:
        collection = self._get_collection()
        if collection is None or not health_context_text:
            return 0

        sections = self._chunk_text(health_context_text)
        ids = [f"{session_id}-{i}" for i in range(len(sections))]
        metadatas = [{"session_id": session_id, "abha_id": abha_id, "chunk_index": i} for i in range(len(sections))]

        try:
            collection.add(
                ids=ids,
                documents=sections,
                metadatas=metadatas,
            )
            return len(sections)
        except Exception as e:
            logger.error(f"Failed to index health context: {e}")
            return 0

    def search(
        self,
        query: str,
        session_id: str = "",
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        collection = self._get_collection()
        if collection is None:
            return []

        try:
            where = {"session_id": session_id} if session_id else None
            results = collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            )

            docs: list[dict[str, Any]] = []
            if results.get("documents") and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    metadata = results.get("metadatas", [[{}]])[0][i] if results.get("metadatas") else {}
                    distance = results.get("distances", [[0.0]])[0][i] if results.get("distances") else 0.0
                    docs.append({
                        "content": doc,
                        "score": 1.0 - min(distance, 1.0),
                        "source": "chromadb",
                        "metadata": metadata,
                    })
                docs.sort(key=lambda x: x["score"], reverse=True)
            return docs
        except Exception as e:
            logger.error(f"ChromaDB search failed: {e}")
            return []

    def delete_session(self, session_id: str) -> bool:
        collection = self._get_collection()
        if collection is None:
            return False
        try:
            collection.delete(where={"session_id": session_id})
            return True
        except Exception as e:
            logger.error(f"Failed to delete session data: {e}")
            return False

    def _chunk_text(self, text: str, chunk_size: int = 500) -> list[str]:
        lines = text.split("\n")
        chunks: list[str] = []
        current = ""
        for line in lines:
            if len(current) + len(line) > chunk_size and current:
                chunks.append(current.strip())
                current = line
            else:
                current += "\n" + line
        if current.strip():
            chunks.append(current.strip())
        return chunks or [text]
