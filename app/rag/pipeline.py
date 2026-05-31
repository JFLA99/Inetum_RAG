from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from app.config import settings
from app.llm.llm_factory import LLMFactory
from app.rag.embeddings import EmbeddingService
from app.rag.retriever import RetrieverStrategy
from app.schemas.schemas import ChatRequest, ChatResponse, SourceDoc

logger = logging.getLogger(__name__)


class RAGPipeline:
    """Pipeline que orquesta la recuperación y la generación con OpenAI."""

    def __init__(self, retriever: RetrieverStrategy) -> None:
        self.retriever = retriever
        self.embedding_service = EmbeddingService()
        self.llm = LLMFactory.create()

    def build_prompt(
        self,
        question: str,
        context_documents: List[Dict[str, Any]],
        history: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        history_text = ""
        if history:
            history_lines = [f"{item['role']}: {item['content']}" for item in history]
            history_text = "\n".join(history_lines)

        context_text = []
        for doc in context_documents:
            payload = doc.get("payload", {})
            context_text.append(
                f"Fuente: {payload.get('url', '')}\nTitulo: {payload.get('title', '')}\nContenido:\n{payload.get('text', '')}\n"
            )

        prompt = (
            "Eres un asistente especializado en el sitio institucional de BBVA Colombia. "
            "Responde usando solo la información proporcionada a continuación. "
            "Si no tienes información suficiente, di honestamente que no sabes."
            "\n\n"
        )
        if history_text:
            prompt += f"Historial de conversación:\n{history_text}\n\n"
        prompt += "Contexto relevante:\n"
        prompt += "\n---\n".join(context_text)
        prompt += "\n\nPregunta: " + question + "\nRespuesta:"
        return prompt

    async def _call_model(self, prompt: str) -> str:
        try:
            response = await asyncio.to_thread(
                lambda: self.llm.responses.create(
                    model=settings.OPENAI_MODEL,
                    input=prompt,
                )
            )
            if hasattr(response, "output_text") and response.output_text:
                return response.output_text.strip()
            if response.output:
                return response.output[0].get("content", [{"text": ""}])[0].get("text", "").strip()
            return ""
        except Exception:
            logger.exception("Error llamando al modelo OpenAI")
            return ""

    async def generate_answer(
        self,
        request: ChatRequest,
        history: Optional[List[Dict[str, Any]]],
    ) -> ChatResponse:
        session_id = request.session_id or uuid4()
        start_time = time.time()
        context_documents = await self.retriever.retrieve(request.question, request.top_k)
        prompt = self.build_prompt(request.question, context_documents, history)
        answer = await self._call_model(prompt)
        response_time_ms = int((time.time() - start_time) * 1000)

        sources = []
        for doc in context_documents[: request.top_k]:
            payload = doc.get("payload", {})
            sources.append(
                SourceDoc(
                    url=payload.get("url", ""),
                    title=payload.get("title", ""),
                    score=float(doc.get("score", 0.0)),
                )
            )

        return ChatResponse(
            answer=answer,
            sources=sources,
            session_id=session_id,
            response_time_ms=response_time_ms,
        )
