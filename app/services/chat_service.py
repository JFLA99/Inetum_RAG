from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation
from app.rag.pipeline import RAGPipeline
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import QdrantStore
from app.rag.retriever import RerankedRetriever, SimpleRetriever
from app.rag.reranker import CrossEncoderReranker
from app.schemas.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)


class ChatFacade:
    """Fachada que orquesta el flujo completo de chat."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.embedding_service = EmbeddingService()
        self.vector_store = QdrantStore()

    async def _get_recent_history(self, session_id: UUID, limit: int) -> List[Dict[str, Any]]:
        stmt = (
            select(Conversation)
            .where(Conversation.session_id == session_id)
            .order_by(Conversation.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [
            {
                "role": row.role,
                "content": row.content,
            }
            for row in reversed(rows)
        ]

    async def _save_message(
        self,
        session_id: UUID,
        role: str,
        content: str,
        sources: List[Dict[str, Any]],
        response_time_ms: Optional[int] = None,
    ) -> None:
        message = Conversation(
            session_id=session_id,
            role=role,
            content=content,
            sources=sources,
            response_time_ms=response_time_ms,
        )
        self.session.add(message)
        await self.session.commit()

    async def chat(self, request: ChatRequest) -> ChatResponse:
        session_id = request.session_id or uuid4()
        history = await self._get_recent_history(session_id, request.top_k)
        strategy = (
            RerankedRetriever(self.embedding_service, self.vector_store, CrossEncoderReranker())
            if request.use_rerank
            else SimpleRetriever(self.embedding_service, self.vector_store)
        )
        pipeline = RAGPipeline(strategy)
        response = await pipeline.generate_answer(request, history)
        await self._save_message(session_id, "user", request.question, [])
        await self._save_message(
            session_id,
            "assistant",
            response.answer,
            [source.dict() for source in response.sources],
            response.response_time_ms,
        )
        return response
