import requests
from bs4 import BeautifulSoup


def fetch_page(url: str) -> str:
    """Descarga y retorna el contenido HTML de una página."""
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.text


def parse_html(html: str) -> str:
    """Parsea HTML y extrae texto plano (placeholder)."""
    soup = BeautifulSoup(html, "html.parser")
    # Ejemplo simple: concatenar todos los textos
    texts = [t.get_text(separator=" ", strip=True) for t in soup.find_all("p")]
    return "\n\n".join(texts)
