# Arquitectura inicial y decisiones de diseño

Decisiones iniciales:

- Base vectorial: Qdrant, desplegada por Docker.
- Embeddings: `sentence-transformers/all-MiniLM-L6-v2` (buena relación precisión/velocidad). Se evaluará usar modelos mayores si se requiere mayor precisión.
- Interfaz: `FastAPI` para exponer endpoints conversacionales y pruebas manuales.

Patrones de diseño a aplicar (plan):

1. Factory (creacionales) — para instanciar clientes de embeddings y clientes de vector DB.
2. Repository (estructural/comportamental) — para encapsular operaciones de persistencia en Qdrant.
3. Strategy (comportamental) — para permitir intercambiar fácilmente distintos modelos de embeddings o métodos de recuperación.

Más detalles se añadirán conforme se implementen los componentes.
