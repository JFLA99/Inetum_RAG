#!/bin/sh
set -e

echo "Esperando a Postgres..."
while true; do
  python - <<'PY' >/dev/null 2>&1
import asyncio, os, asyncpg

async def check():
    conn = None
    try:
        conn = await asyncpg.connect(
            user=os.getenv('POSTGRES_USER', 'raguser'),
            password=os.getenv('POSTGRES_PASSWORD', 'ragpassword'),
            database=os.getenv('POSTGRES_DB', 'ragdb'),
            host=os.getenv('POSTGRES_HOST', 'postgres'),
            port=int(os.getenv('POSTGRES_PORT', 5432)),
        )
        await conn.close()
        return True
    except Exception:
        return False

asyncio.run(check())
PY
  if [ $? -eq 0 ]; then
    break
  fi
  echo "Postgres no disponible, reintentando..."
  sleep 2
done

echo "Esperando a Qdrant..."
while true; do
  python - <<'PY' >/dev/null 2>&1
import httpx, os

try:
    url = f"http://{os.getenv('QDRANT_HOST', 'qdrant')}:{os.getenv('QDRANT_PORT', '6333')}/health"
    resp = httpx.get(url, timeout=5.0)
    if resp.status_code == 200:
        raise SystemExit(0)
except Exception:
    raise SystemExit(1)
PY
  if [ $? -eq 0 ]; then
    break
  fi
  echo "Qdrant no disponible, reintentando..."
  sleep 2
done

echo "Inicializando base de datos..."
python -m app.db.init_db

echo "Iniciando servidor UVicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port ${API_PORT:-8000}
