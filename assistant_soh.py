"""Contexto de la última medición y conversación de la sesión."""
import sys
import requests
import streamlit as st

# URL pública del Worker. La clave de Groq se configura exclusivamente allí.
ENDPOINT = "https://bateria-soh-asistente.mojayef.workers.dev/"


def reset_dialog():
    for key in ("dialog", "case", "chat_error", "automatic_comment"):
        st.session_state.pop(key, None)


def explain(case):
    votes = case["votos"]
    best = max(votes)
    st.markdown(f"**Apoyo a la categoría {case['categoria']} · {best * 20} %**")
    st.write(
        f"{best} de los 5 registros más cercanos pertenecen a este intervalo. "
        "Cada vecino aporta 20 puntos porcentuales. Esta proporción describe el acuerdo "
        "local del modelo y no mide la probabilidad real de acertar."
    )
    if votes.count(best) > 1:
        st.warning("Hubo empate. KNN eligió la categoría de menor número entre las empatadas.")
    elif best < 5:
        st.write("Hay votos para otros intervalos. Consulta el desglose antes de interpretar el resultado.")
    else:
        st.caption("Incluso con unanimidad, la estimación puede fallar en vehículos distintos a los del estudio.")


def ask(question, automatic=False):
    state = st.session_state
    payload = {
        "question": question,
        "case": state.get("case"),
        "history": state.get("dialog", [])[-6:],
    }
    try:
        response = requests.post(ENDPOINT, json=payload, headers={} if sys.platform == "emscripten" else {"Origin": "https://ymontagutf.github.io"}, timeout=35)
        if response.status_code == 429:
            state.chat_error = "Se alcanzó el límite de consultas. Espera un minuto y vuelve a intentarlo."
            return
        response.raise_for_status()
        answer = response.json()["answer"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Respuesta vacía")
    except (requests.RequestException, ValueError, KeyError, TypeError, OSError):
        state.chat_error = "Groq no pudo responder. Puedes volver a intentarlo. La estimación de KNN sigue disponible."
        return
    state.pop("chat_error", None)
    if automatic:
        state.automatic_comment = answer
    state.setdefault("dialog", []).extend([
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ])


def assistant_panel():
    state = st.session_state
    st.subheader("Asistente de batería")
    if not ENDPOINT:
        st.info("La conexión con Groq está pendiente de configuración.")
        return
    st.caption("Las consultas y el contexto de esta conversación se procesan mediante Cloudflare y Groq.")
    if state.get("case"):
        st.caption("El asistente tiene las cinco mediciones, el resultado y los votos de la última estimación compartida.")
    else:
        st.caption("Puedes preguntar por el formulario, el análisis exploratorio o los modelos.")
    with st.form("ask_soh", clear_on_submit=True):
        question = st.text_input("Pregunta al asistente", max_chars=1200, placeholder="¿Qué significa que los cinco vecinos coincidan?")
        send = st.form_submit_button("Preguntar")
    if send and question.strip():
        ask(question.strip())
    if state.get("chat_error"):
        st.warning(state.chat_error)
    if state.get("dialog"):
        for message in state.dialog:
            with st.chat_message(message["role"]):
                st.text(message["content"])
        st.button("Borrar conversación y contexto", on_click=reset_dialog)

