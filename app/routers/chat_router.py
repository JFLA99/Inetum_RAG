from __future__ import annotations

import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models import Conversation
from app.schemas.schemas import ChatRequest, ChatResponse, MessageItem, SessionSummary
from app.services.chat_service import ChatFacade

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post("/query", response_model=ChatResponse)
async def query_chat(request: ChatRequest, db: AsyncSession = Depends(get_db)) -> ChatResponse:
    facade = ChatFacade(db)
    return await facade.chat(request)


@router.get("/sessions", response_model=List[SessionSummary])
async def list_sessions(db: AsyncSession = Depends(get_db)) -> List[SessionSummary]:
    stmt = (
        select(
            Conversation.session_id,
            func.count(Conversation.id).label("total_messages"),
            func.min(Conversation.created_at).label("created_at"),
            func.max(Conversation.created_at).label("last_message_at"),
        )
        .group_by(Conversation.session_id)
        .order_by(desc("last_message_at"))
    )
    result = await db.execute(stmt)
    sessions = []
    for row in result:
        sessions.append(
            SessionSummary(
                session_id=row.session_id,
                total_messages=row.total_messages,
                created_at=row.created_at,
                last_message_at=row.last_message_at,
            )
        )
    return sessions


@router.get("/sessions/{session_id}", response_model=List[MessageItem])
async def get_session_history(session_id: UUID, db: AsyncSession = Depends(get_db)) -> List[MessageItem]:
    stmt = (
        select(Conversation)
        .where(Conversation.session_id == session_id)
        .order_by(Conversation.created_at)
    )
    result = await db.execute(stmt)
    messages = []
    for row in result.scalars().all():
        messages.append(
            MessageItem(
                role=row.role,
                content=row.content,
                sources=[
                    {"url": item.get("url", ""), "title": item.get("title", ""), "score": float(item.get("score", 0.0))}
                    for item in row.sources
                ],
                created_at=row.created_at,
            )
        )
    return messages


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    stmt = select(Conversation).where(Conversation.session_id == session_id)
    result = await db.execute(stmt)
    records = result.scalars().all()
    if not records:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada")
    for row in records:
        await db.delete(row)
    await db.commit()
