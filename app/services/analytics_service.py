from __future__ import annotations

import logging
from typing import Dict, List

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Servicio que calcula métricas de conversación a partir de Postgres."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_summary(self) -> Dict[str, object]:
        try:
            total_messages = await self.session.scalar(select(func.count(Conversation.id)))
            total_sessions = await self.session.scalar(select(func.count(func.distinct(Conversation.session_id))))
            avg_messages_per_session = (
                float(total_messages) / total_sessions if total_sessions else 0.0
            )
            avg_response_time_ms = await self.session.scalar(
                select(func.avg(Conversation.response_time_ms)).where(Conversation.response_time_ms.is_not(None))
            ) or 0.0

            top_sessions_query = (
                select(Conversation.session_id, func.count(Conversation.id).label("total"))
                .group_by(Conversation.session_id)
                .order_by(desc("total"))
                .limit(5)
            )
            top_sessions_result = await self.session.execute(top_sessions_query)
            top_sessions = [
                {"session_id": str(row.session_id), "messages": row.total}
                for row in top_sessions_result
            ]

            messages_by_hour_query = (
                select(func.date_trunc("hour", Conversation.created_at).label("hour"), func.count(Conversation.id))
                .group_by("hour")
                .order_by("hour")
            )
            messages_by_hour_result = await self.session.execute(messages_by_hour_query)
            messages_by_hour: List[Dict[str, int]] = [
                {row.hour.strftime("%Y-%m-%d %H:%M"): row.count}
                for row in messages_by_hour_result
            ]

            avg_answer_length = await self.session.scalar(
                select(func.avg(func.length(Conversation.content))).where(Conversation.role == "assistant")
            ) or 0.0

            return {
                "total_sessions": total_sessions,
                "total_messages": total_messages,
                "avg_messages_per_session": avg_messages_per_session,
                "avg_response_time_ms": float(avg_response_time_ms),
                "top_sessions": top_sessions,
                "messages_by_hour": messages_by_hour,
                "avg_answer_length": float(avg_answer_length),
            }
        except Exception:
            logger.exception("Error calculando métricas de analíticas")
            return {
                "total_sessions": 0,
                "total_messages": 0,
                "avg_messages_per_session": 0.0,
                "avg_response_time_ms": 0.0,
                "top_sessions": [],
                "messages_by_hour": [],
                "avg_answer_length": 0.0,
            }
