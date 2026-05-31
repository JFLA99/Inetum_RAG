from __future__ import annotations

import asyncio
import logging

from app.db.database import Database

logger = logging.getLogger(__name__)


async def main() -> None:
    try:
        await Database.init_db()
        logger.info("Base de datos inicializada correctamente")
    except Exception:
        logger.exception("Error inicializando la base de datos")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
