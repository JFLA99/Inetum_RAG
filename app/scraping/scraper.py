from __future__ import annotations

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncGenerator, Dict, List
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.config import settings
from app.scraping.cleaner import clean_text, extract_metadata, remove_tags

logger = logging.getLogger(__name__)

DATA_RAW = Path("data/raw")
DATA_CLEAN = Path("data/clean")
DATA_RAW.mkdir(parents=True, exist_ok=True)
DATA_CLEAN.mkdir(parents=True, exist_ok=True)


@dataclass
class ScrapedPage:
    url: str
    title: str
    description: str
    text: str
    raw_html: str


class BBVAScraper:
    """Scraper asíncrono para el sitio BBVA Colombia."""

    def __init__(self) -> None:
        self.base_url = settings.BASE_URL
        self.max_pages = settings.MAX_PAGES
        self.delay = settings.REQUEST_DELAY_SECONDS
        self.seen_urls: set[str] = set()
        self.robot_parser = RobotFileParser()
        self.robot_parser.set_url(urljoin(self.base_url, "/robots.txt"))
        try:
            self.robot_parser.read()
        except Exception:
            logger.warning("No se pudo leer robots.txt, continuando sin restricción")

    async def fetch_page(self, url: str) -> str:
        """Descargar una página web con timeout y manejo de errores."""
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.text
        except Exception as error:
            logger.exception("Error descargando página %s", url)
            raise

    def _hash_url(self, url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()

    def _save_raw(self, url: str, html: str) -> None:
        try:
            path = DATA_RAW / f"{self._hash_url(url)}.html"
            path.write_text(html, encoding="utf-8")
        except Exception:
            logger.exception("Error guardando HTML crudo para %s", url)

    def _save_clean(self, url: str, text: str) -> None:
        try:
            path = DATA_CLEAN / f"{self._hash_url(url)}.txt"
            path.write_text(text, encoding="utf-8")
        except Exception:
            logger.exception("Error guardando texto limpio para %s", url)

    def _normalize_url(self, link: str, current_url: str) -> str:
        parsed = urlparse(link)
        if parsed.scheme in {"http", "https"}:
            return link
        return urljoin(current_url, link)

    def _get_links(self, html: str, current_url: str) -> list[str]:
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html, "lxml")
            links = []
            for anchor in soup.find_all("a", href=True):
                href = anchor["href"].strip()
                if not href or href.startswith("#"):
                    continue
                normalized = self._normalize_url(href, current_url)
                if normalized.startswith(self.base_url) and normalized not in self.seen_urls:
                    links.append(normalized)
            return links
        except Exception:
            logger.exception("Error extrayendo links de %s", current_url)
            return []

    def _allowed(self, url: str) -> bool:
        try:
            return self.robot_parser.can_fetch("*", url)
        except Exception:
            return True

    async def scrape_site(self) -> AsyncGenerator[Dict[str, str], None]:
        """Recorrer el sitio BBVA y devolver páginas scrapeadas hasta el límite."""
        queue = [self.base_url]
        while queue and len(self.seen_urls) < self.max_pages:
            url = queue.pop(0)
            if url in self.seen_urls:
                continue
            if not self._allowed(url):
                logger.info("URL no permitida por robots.txt: %s", url)
                continue
            try:
                html = await self.fetch_page(url)
            except Exception:
                continue
            self.seen_urls.add(url)
            cleaned_html = remove_tags(html)
            text = clean_text(cleaned_html)
            metadata = extract_metadata(html, url)
            self._save_raw(url, html)
            self._save_clean(url, text)
            await asyncio.sleep(self.delay)
            yield {
                "url": metadata["url"],
                "title": metadata["title"],
                "description": metadata["description"],
                "text": text,
                "raw_html": html,
            }

            for link in self._get_links(html, url):
                if len(self.seen_urls) + len(queue) >= self.max_pages:
                    break
                queue.append(link)
