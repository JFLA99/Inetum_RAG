from __future__ import annotations

import logging
import re
from typing import Dict

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def remove_tags(html: str) -> str:
    """Eliminar etiquetas que no aportan contenido significativo."""
    try:
        soup = BeautifulSoup(html, "lxml")
        for tag_name in ["script", "style", "nav", "footer", "header", "aside"]:
            for tag in soup.find_all(tag_name):
                tag.decompose()
        return str(soup)
    except Exception as error:
        logger.exception("Error eliminando etiquetas en HTML")
        return html


def clean_text(html: str) -> str:
    """Normalizar texto para eliminar espacios y caracteres especiales."""
    try:
        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text(separator="\n")
        text = re.sub(r"\r", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{2,}", "\n\n", text)
        text = text.strip()
        return text
    except Exception as error:
        logger.exception("Error limpiando texto")
        return html


def extract_metadata(html: str, url: str) -> Dict[str, str]:
    """Extraer metadatos principales de la página."""
    metadata: Dict[str, str] = {"url": url, "title": "", "description": ""}
    try:
        soup = BeautifulSoup(html, "lxml")
        if title := soup.title:
            metadata["title"] = title.get_text(strip=True)

        description_tag = soup.find("meta", attrs={"name": "description"})
        if description_tag and description_tag.get("content"):
            metadata["description"] = description_tag["content"].strip()

        canonical_tag = soup.find("link", attrs={"rel": "canonical"})
        if canonical_tag and canonical_tag.get("href"):
            metadata["url"] = canonical_tag["href"].strip()

        return metadata
    except Exception as error:
        logger.exception("Error extrayendo metadatos")
        return metadata
