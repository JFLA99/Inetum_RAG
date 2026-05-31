from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List

from qdrant_client import QdrantClient
from qdrant_client.http import models as rest

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ScoredPoint:
    id: str
    score: float
    payload: Dict[str, Any]


class QdrantStore:
    """Almacén de vectores usando Qdrant."""

    def __init__(self) -> None:
        self.collection_name = settings.QDRANT_COLLECTION
        self._client = QdrantClient(url=f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        try:
            try:
                self._client.get_collection(self.collection_name)
            except Exception:
                self._client.create_collection(
                    collection_name=self.collection_name,
                    vectors=rest.VectorParams(size=384, distance=rest.Distance.COSINE),
                )
        except Exception:
            logger.exception("Error creando colección Qdrant")
            raise

    def upsert_chunks(self, chunks: List[Dict[str, Any]]) -> int:
        """Indexar chunks en Qdrant."""
        try:
            points = []
            for chunk in chunks:
                points.append(
                    rest.PointStruct(
                        id=chunk["id"],
                        vector=chunk["embedding"],
                        payload={
                            "url": chunk["url"],
                            "title": chunk["title"],
                            "text": chunk["text"],
                        },
                    )
                )
            self._client.upsert(collection_name=self.collection_name, points=points)
            return len(points)
        except Exception:
            logger.exception("Error indexando chunks en Qdrant")
            return 0

    def search(self, query_vector: List[float], top_k: int) -> List[ScoredPoint]:
        """Buscar vectores similares en la colección."""
        try:
            response = self._client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                with_payload=True,
            )
            return [ScoredPoint(id=str(point.id), score=point.score, payload=point.payload) for point in response]
        except Exception:
            logger.exception("Error buscando en Qdrant")
            return []

    def get_collection_info(self) -> Dict[str, Any]:
        """Obtener información de la colección Qdrant."""
        try:
            info = self._client.get_collection(self.collection_name)
            return {"name": info.name, "vectors_count": info.vectors_count}
        except Exception:
            logger.exception("Error consultando info de colección Qdrant")
            return {}
