from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import Database
from app.rag.vector_store import QdrantStore
from app.routers.analytics_router import router as analytics_router
from app.routers.chat_router import router as chat_router
from app.routers.scraping_router import router as scraping_router

logger = logging.getLogger(__name__)

app = FastAPI(title="RAG BBVA", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(scraping_router)
app.include_router(analytics_router)


@app.on_event("startup")
async def startup_event() -> None:
    try:
        await Database.init_db()
        QdrantStore()
    except Exception:
        logger.exception("Error inicializando servicios en startup")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "rag-bbva"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
