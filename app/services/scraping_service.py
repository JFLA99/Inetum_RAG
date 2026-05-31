from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import ScrapingRun
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import QdrantStore
from app.scraping.scraper import BBVAScraper
from app.util.text_utils import chunk_text

logger = logging.getLogger(__name__)


class ScrapingService:
    """Servicio que orquesta el scraping, la ingestión y el registro en DB."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.scraper = BBVAScraper()
        self.embedding_service = EmbeddingService()
        self.vector_store = QdrantStore()

    async def run_scraping(self) -> dict[str, Any]:
        run = ScrapingRun(status="running", pages_scraped=0, chunks_indexed=0)
        self.session.add(run)
        await self.session.commit()

        pages_scraped = 0
        chunks_indexed = 0
        start_time = datetime.utcnow()

        try:
            async for page in self.scraper.scrape_site():
                pages_scraped += 1
                chunks = chunk_text(
                    page["text"],
                    settings.CHUNK_SIZE,
                    settings.CHUNK_OVERLAP,
                    {"url": page["url"], "title": page["title"]},
                )
                embeddings = await self.embedding_service.embed_texts([chunk["text"] for chunk in chunks])
                for chunk, embedding in zip(chunks, embeddings):
                    chunk["embedding"] = embedding.tolist() if hasattr(embedding, "tolist") else list(embedding)
                indexed = self.vector_store.upsert_chunks(chunks)
                chunks_indexed += indexed

            run.pages_scraped = pages_scraped
            run.chunks_indexed = chunks_indexed
            run.status = "completed"
            run.finished_at = datetime.utcnow()
            await self.session.commit()
        except Exception as error:
            logger.exception("Error durante la ejecución de scraping")
            run.status = "failed"
            run.error_message = str(error)
            run.finished_at = datetime.utcnow()
            await self.session.commit()
            raise

        duration_seconds = (datetime.utcnow() - start_time).total_seconds()
        return {
            "pages_scraped": pages_scraped,
            "chunks_indexed": chunks_indexed,
            "duration_seconds": duration_seconds,
            "status": run.status,
        }
