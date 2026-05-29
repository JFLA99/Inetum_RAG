# Inetum_RAG

Proyecto RAG (Retrieval-Augmented Generation) para Inetum — inicio del repositorio.

Stack inicial elegido:

- Lenguaje: Python 3.10+
- Base vectorial: Qdrant (self-hosted via Docker)
- Embeddings: modelos de Hugging Face / sentence-transformers (ej. all-MiniLM-L6-v2 o modelos más grandes según necesidad)
- Reranker / LLM: OpenAI GPT (opcional) o modelos locales según disponibilidad
- API / Interfaz: FastAPI (interfaz conversacional mínima)

Estructura creada en este commit:

- `.gitignore` — exclusiones para Python
- `requirements.txt` — dependencias iniciales
- `src/` — paquete principal con `app.py` (entrada) y módulos esqueleto
- `src/scraper/` — módulo inicial para web scraping
- `docs/architecture.md` — notas de arquitectura y patrones de diseño a aplicar
- `.env.example` — variables de entorno recomendadas

Próximos pasos:

1. Agregar Dockerfile y `docker-compose.yml` para levantar la app y Qdrant.
2. Scaffold de la lógica de scraping y almacenamiento crudo/limpio.
3. Vectorización e integración con Qdrant.

Si estás de acuerdo, sigo con el paso 2 (Docker + docker-compose) y hago el siguiente commit.
# Inetum_RAG
Sistema RAG con busqueda WEB
