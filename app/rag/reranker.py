from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Reranker basado en modelo cross-encoder."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> None:
        self.model_name = model_name
        self._model = CrossEncoder(model_name)

    async def rerank(self, query: str, documents: List[Dict[str, Any]], top_k: int) -> List[Dict[str, Any]]:
        """Reordenar documentos devueltos por el vector store."""
        try:
            pairs = [[query, doc["payload"].get("text", "")] for doc in documents]
            loop = asyncio.get_running_loop()
            scores = await loop.run_in_executor(None, self._model.predict, pairs)
            for document, score in zip(documents, scores):
                document["rerank_score"] = float(score)
            return sorted(documents, key=lambda item: item["rerank_score"], reverse=True)[:top_k]
        except Exception:
            logger.exception("Error rerankeando documentos")
            return documents[:top_k]
