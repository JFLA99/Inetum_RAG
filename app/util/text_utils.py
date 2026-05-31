from __future__ import annotations

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int, chunk_overlap: int, metadata: Dict[str, str]) -> List[Dict[str, str]]:
    """Dividir un texto en chunks con solapamiento y metadata asociada."""
    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser mayor que cero")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap debe ser menor que chunk_size")

    tokens = text.split()
    chunks: List[Dict[str, str]] = []
    start = 0
    index = 0

    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = " ".join(chunk_tokens).strip()
        chunk_meta = {
            "id": f"{metadata.get('url', 'doc')}-{index}",
            "url": metadata.get("url", ""),
            "title": metadata.get("title", ""),
            "text": chunk_text,
        }
        chunks.append(chunk_meta)
        if end == len(tokens):
            break
        start += chunk_size - chunk_overlap
        index += 1

    return chunks
