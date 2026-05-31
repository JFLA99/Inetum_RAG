from __future__ import annotations

import logging

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class LLMFactory:
    """Factory para crear el cliente OpenAI configurado para gpt-4o-mini."""

    @staticmethod
    def create() -> OpenAI:
        try:
            return OpenAI(api_key=settings.OPENAI_API_KEY)
        except Exception:
            logger.exception("Error creando cliente OpenAI")
            raise
