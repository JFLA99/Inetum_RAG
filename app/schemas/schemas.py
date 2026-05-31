from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SourceDoc(BaseModel):
    url: str
    title: str
    score: float


class ChatRequest(BaseModel):
    question: str
    session_id: Optional[UUID] = None
    use_rerank: bool = True
    top_k: int = 5


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceDoc]
    session_id: UUID
    response_time_ms: int


class SessionSummary(BaseModel):
    session_id: UUID
    total_messages: int
    created_at: datetime
    last_message_at: datetime


class MessageItem(BaseModel):
    role: str
    content: str
    sources: List[SourceDoc]
    created_at: datetime


class ScrapingResponse(BaseModel):
    pages_scraped: int
    chunks_indexed: int
    duration_seconds: float
    status: str


class AnalyticsSummary(BaseModel):
    total_sessions: int
    total_messages: int
    avg_messages_per_session: float
    avg_response_time_ms: float
    top_sessions: List[Dict[str, int]]
    messages_by_hour: Dict[str, int]
    avg_answer_length: float
