from __future__ import annotations

import logging
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Clase base para modelos ORM."""


class Database:
    """Singleton para conexión async a Postgres con SQLAlchemy."""

    _engine: AsyncEngine | None = None
    _session_factory: async_sessionmaker[AsyncSession] | None = None

    @classmethod
    def get_engine(cls) -> AsyncEngine:
        if cls._engine is None:
            database_url = (
                f"postgresql+asyncpg://{settings.POSTGRES_USER}:"
                f"{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:"
                f"{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
            )
            cls._engine = create_async_engine(
                database_url,
                echo=False,
                future=True,
            )
        return cls._engine

    @classmethod
    def get_session_factory(cls) -> async_sessionmaker[AsyncSession]:
        if cls._session_factory is None:
            cls._session_factory = async_sessionmaker(
                bind=cls.get_engine(),
                expire_on_commit=False,
                class_=AsyncSession,
            )
        return cls._session_factory

    @classmethod
    async def init_db(cls) -> None:
        """Crea las tablas definidas en los modelos si no existen."""
        engine = cls.get_engine()
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception as error:
            logger.exception("Error inicializando la base de datos")
            raise


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency de FastAPI para proveer sesión async de DB."""
    session_factory = Database.get_session_factory()
    async with session_factory() as session:
        yield session
