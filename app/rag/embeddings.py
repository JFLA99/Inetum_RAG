from __future__ import annotations

import asyncio
import logging
from typing import List

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Servicio de embeddings locales usando sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generar embeddings para una lista de textos."""
        try:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(
                None,
                lambda: self._model.encode(texts, convert_to_numpy=True, normalize_embeddings=True),
            )
        except Exception:
            logger.exception("Error generando embeddings para textos")
            return []

    async def embed_query(self, query: str) -> List[float]:
        """Generar embedding para una consulta."""
        try:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(
                None,
                lambda: self._model.encode(query, convert_to_numpy=True, normalize_embeddings=True),
            )
        except Exception:
            logger.exception("Error generando embedding para query")
            return []
