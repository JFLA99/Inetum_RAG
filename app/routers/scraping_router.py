from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models import ScrapingRun
from app.rag.vector_store import QdrantStore
from app.schemas.schemas import ScrapingResponse
from app.services.scraping_service import ScrapingService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/scraping", tags=["scraping"])


async def _background_scraping(service: ScrapingService, run_id: str) -> None:
    try:
        await service.run_scraping()
    except Exception:
        logger.exception("Error en tarea de scraping %s", run_id)


@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
async def run_scraping(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    service = ScrapingService(db)
    run_id = str(uuid4())
    asyncio.create_task(_background_scraping(service, run_id))
    return {"run_id": run_id, "status": "accepted"}


@router.get("/status", response_model=ScrapingResponse)
async def get_scraping_status(db: AsyncSession = Depends(get_db)) -> ScrapingResponse:
    stmt = (
        select(ScrapingRun)
        .order_by(ScrapingRun.started_at.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    last_run = result.scalar_one_or_none()
    qdrant_info = {}
    try:
        qdrant_info = QdrantStore().get_collection_info()
    except Exception:
        logger.exception("Error consultando info de Qdrant")

    if not last_run:
        return ScrapingResponse(pages_scraped=0, chunks_indexed=0, duration_seconds=0.0, status="idle")

    duration_seconds = (
        (last_run.finished_at - last_run.started_at).total_seconds()
        if last_run.finished_at
        else 0.0
    )
    return ScrapingResponse(
        pages_scraped=last_run.pages_scraped,
        chunks_indexed=last_run.chunks_indexed,
        duration_seconds=duration_seconds,
        status=last_run.status,
    )
