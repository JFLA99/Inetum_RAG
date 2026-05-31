from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from app.rag.embeddings import EmbeddingService
from app.rag.reranker import CrossEncoderReranker
from app.rag.vector_store import QdrantStore, ScoredPoint
from app.config import settings


class RetrieverStrategy(ABC):
    """Interfaz para estrategias de recuperación de documentos."""

    @abstractmethod
    async def retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        raise NotImplementedError


class SimpleRetriever(RetrieverStrategy):
    """Recuperador que solo usa Qdrant."""

    def __init__(self, embedding_service: EmbeddingService, store: QdrantStore) -> None:
        self.embedding_service = embedding_service
        self.store = store

    async def retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        query_vector = await self.embedding_service.embed_query(query)
        if not query_vector:
            return []
        documents = await asyncio.to_thread(self.store.search, query_vector, top_k)
        return [
            {
                "id": doc.id,
                "score": doc.score,
                "payload": doc.payload,
            }
            for doc in documents
        ]


class RerankedRetriever(RetrieverStrategy):
    """Recuperador que rerankea resultados de Qdrant con un cross-encoder."""

    def __init__(self, embedding_service: EmbeddingService, store: QdrantStore, reranker: CrossEncoderReranker) -> None:
        self.embedding_service = embedding_service
        self.store = store
        self.reranker = reranker

    async def retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        query_vector = await self.embedding_service.embed_query(query)
        if not query_vector:
            return []
        documents = await asyncio.to_thread(self.store.search, query_vector, settings.TOP_K_RETRIEVAL)
        if not documents:
            return []
        docs_dicts = [
            {"id": doc.id, "score": doc.score, "payload": doc.payload}
            for doc in documents
        ]
        return await self.reranker.rerank(query, docs_dicts, top_k)
