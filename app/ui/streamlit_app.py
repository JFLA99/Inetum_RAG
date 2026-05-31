from __future__ import annotations

import asyncio
import logging
import os
from typing import Any, Dict, List, Optional

import httpx
import streamlit as st

logger = logging.getLogger(__name__)

API_URL = os.getenv("BACKEND_URL", "http://app:8000")


async def _fetch_json(method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
    url = f"{API_URL}{path}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        if method == "GET":
            response = await client.get(url)
        else:
            response = await client.post(url, json=payload)
        response.raise_for_status()
        return response.json()


def fetch_json(method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
    try:
        return asyncio.run(_fetch_json(method, path, payload))
    except Exception as error:
        logger.exception("Error en llamada a backend %s %s", method, path)
        st.error(f"Error al conectar con el backend: {error}")
        return None


def get_sessions() -> List[Dict[str, Any]]:
    result = fetch_json("GET", "/api/v1/chat/sessions")
    return result or []


def get_session_history(session_id: str) -> List[Dict[str, Any]]:
    result = fetch_json("GET", f"/api/v1/chat/sessions/{session_id}")
    return result or []


def send_chat_query(question: str, session_id: Optional[str], use_rerank: bool, top_k: int) -> Optional[Dict[str, Any]]:
    payload = {
        "question": question,
        "session_id": session_id,
        "use_rerank": use_rerank,
        "top_k": top_k,
    }
    return fetch_json("POST", "/api/v1/chat/query", payload)


def run_scraping() -> Optional[Dict[str, Any]]:
    return fetch_json("POST", "/api/v1/scraping/run")


def get_scraping_status() -> Optional[Dict[str, Any]]:
    return fetch_json("GET", "/api/v1/scraping/status")


def get_analytics_summary() -> Optional[Dict[str, Any]]:
    return fetch_json("GET", "/api/v1/analytics/summary")


def display_sources(sources: List[Dict[str, Any]]) -> None:
    if not sources:
        st.info("No se encontraron fuentes para esta respuesta.")
        return
    with st.expander("Ver fuentes usadas"):
        for source in sources:
            st.write(f"- **{source.get('title', 'Sin título')}**")
            st.write(f"  - URL: {source.get('url', '')}")
            st.write(f"  - Score: {source.get('score', 0.0):.4f}")


def page_chat() -> None:
    st.title("💬 Chat BBVA Colombia")
    st.write("Consulta el contenido del sitio institucional de BBVA Colombia usando RAG.")

    sessions = get_sessions()
    session_options = ["Nueva conversación"] + [str(item["session_id"]) for item in sessions]
    selected_session = st.selectbox("Selecciona una sesión", session_options)

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
        st.session_state.session_id = None

    if selected_session != "Nueva conversación":
        st.session_state.session_id = selected_session
        st.session_state.chat_history = get_session_history(selected_session)
    else:
        st.session_state.session_id = None
        st.session_state.chat_history = []

    use_rerank = st.checkbox("Usar reranker", value=True)
    top_k = st.slider("Top K resultados", min_value=1, max_value=10, value=5)

    question = st.chat_input("Escribe tu pregunta sobre BBVA Colombia...")
    if question:
        with st.spinner("Consultando al backend..."):
            result = send_chat_query(question, st.session_state.session_id, use_rerank, top_k)
            if result:
                st.session_state.session_id = result.get("session_id")
                st.session_state.chat_history.append({"role": "user", "content": question, "sources": []})
                st.session_state.chat_history.append({"role": "assistant", "content": result.get("answer", ""), "sources": result.get("sources", [])})

    for message in st.session_state.chat_history:
        if message["role"] == "user":
            st.chat_message("user").write(message["content"])
        else:
            with st.chat_message("assistant"):
                st.write(message["content"])
                display_sources(message.get("sources", []))

    if st.session_state.session_id:
        st.markdown(f"**ID de sesión:** `{st.session_state.session_id}`")


def page_scraping() -> None:
    st.title("🔍 Scraping BBVA")
    st.write("Ejecuta scraping del sitio institucional y revisa el estado de indexación.")

    if st.button("Ejecutar Scraping"):
        result = run_scraping()
        if result:
            st.success("Scraping iniciado. Puede tardar varios minutos.")
            st.write(result)

    status = get_scraping_status()
    if status:
        st.metric("Páginas scrapeadas", status.get("pages_scraped", 0))
        st.metric("Chunks indexados", status.get("chunks_indexed", 0))
        st.metric("Estado", status.get("status", "desconocido"))
        st.metric("Duración (s)", status.get("duration_seconds", 0.0))


def page_analytics() -> None:
    st.title("📊 Analíticas de conversación")
    st.write("Métricas de sesiones y rendimiento de respuesta.")

    summary = get_analytics_summary()
    if not summary:
        return

    st.metric("Sesiones totales", summary.get("total_sessions", 0))
    st.metric("Mensajes totales", summary.get("total_messages", 0))
    st.metric("Mensajes promedio por sesión", round(summary.get("avg_messages_per_session", 0.0), 2))
    st.metric("Tiempo medio de respuesta (ms)", round(summary.get("avg_response_time_ms", 2)))
    st.metric("Longitud promedio de respuestas", round(summary.get("avg_answer_length", 0.0), 2))

    top_sessions = summary.get("top_sessions", [])
    if top_sessions:
        st.subheader("Top 5 sesiones más activas")
        for item in top_sessions:
            st.write(f"- Sesión `{item.get('session_id')}`: {item.get('messages')} mensajes")

    messages_by_hour = summary.get("messages_by_hour", {}) or {}
    if messages_by_hour:
        st.subheader("Mensajes por hora")
        st.bar_chart(messages_by_hour)


def main() -> None:
    st.set_page_config(page_title="RAG BBVA", layout="wide")
    st.sidebar.title("RAG BBVA")
    menu = st.sidebar.radio("Navegación", ["💬 Chat", "🔍 Scraping", "📊 Analíticas"])
    st.sidebar.markdown("---")
    st.sidebar.write(f"Backend: {API_URL}")

    if menu == "💬 Chat":
        page_chat()
    elif menu == "🔍 Scraping":
        page_scraping()
    elif menu == "📊 Analíticas":
        page_analytics()


if __name__ == "__main__":
    main()
