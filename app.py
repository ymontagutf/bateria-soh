"""Estimador de estado de salud para baterías de vehículos eléctricos."""
import json
from pathlib import Path

import numpy as np
import streamlit as st

from model import NEIGHBORS, classify
from explore import comparison, exploration, project
from assistant_soh import ENDPOINT, ask, assistant_panel, explain, reset_dialog

ROOT = Path(__file__).resolve().parent
FIELDS = (
    ("Tiempo del paso (s)", "Tiempo transcurrido dentro del paso de medición.", 1.0),
    ("Voltaje (V)", "Voltaje medido en el paquete de batería.", 0.1),
    ("Corriente (A)", "Conserva el signo de la lectura original.", 0.1),
    ("Kilometraje (km)", "Lectura del odómetro. El modelo recibe metros.", 1.0),
    ("Estado de carga · SOC (%)", "Porcentaje de carga en el momento de la medición.", 1.0),
)
DISPLAY_FACTOR = (1, 1, 1, 0.001, 100)
RANGES = (
    "95–100 %", "91–<95 %", "88–<91 %", "85–<88 %",
    "82–<85 %", "80–<82 %", "Menos de 80 %",
)
QUALIFICATIONS = ("A+", "A", "A−", "B+", "B", "B−", "C")

st.set_page_config(page_title="Salud de batería", page_icon="🔋", layout="wide")


@st.cache_resource
def load_model():
    metadata = json.loads((ROOT / "metrics.json").read_text(encoding="utf-8"))
    with np.load(ROOT / "knn.npz", allow_pickle=False) as artifact:
        return metadata, artifact["points"], artifact["classes"]


def set_example():
    reset_dialog()
    for index, (value, factor) in enumerate(zip(metadata["example"], DISPLAY_FACTOR)):
        st.session_state[f"field_{index}"] = value * factor
    st.session_state.pop("result", None)


def show_result(values, category, votes):
    st.metric("Rango estimado de SOH", RANGES[category - 1])
    st.markdown(f"**Categoría {category} · {QUALIFICATIONS[category - 1]}**")
    st.progress(
        int(votes[category - 1]) / NEIGHBORS,
        text=f"{votes[category - 1]} de {NEIGHBORS} vecinos votaron por esta categoría",
    )
    explain({"categoria": category, "votos": votes.tolist()})
    outside = [
        field[0] for i, field in enumerate(FIELDS)
        if not metadata["range_min"][i] <= values[i] <= metadata["range_max"][i]
    ]
    if outside:
        st.warning("Fuera del rango de entrenamiento · " + ", ".join(outside))
    with st.expander("Ver todos los votos"):
        for i, (interval, vote) in enumerate(zip(RANGES, votes), start=1):
            st.write(f"**{i}** · {interval} · {vote}/{NEIGHBORS} · {vote / NEIGHBORS:.0%}")


metadata, points, classes = load_model()
st.html("""
<style>
  .block-container {max-width: 1060px; padding-top: 3.8rem;}
  .battery-hero {background: linear-gradient(110deg,#102a32,#174b47);
    padding: clamp(1.4rem,4vw,2.8rem); border-radius: 1.2rem; margin-bottom: 1.35rem;}
  .battery-hero h1 {color: #f5fffd; margin: 0; padding: 0; letter-spacing: -.045em;
    font-size: clamp(2rem,5vw,3.2rem);}
  .battery-hero p {color: #caece4; margin: .55rem 0 0; max-width: 38rem;}
  div[data-testid="stMetricValue"] {color:#116658; font-weight: 700;}
  div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 1rem;}
</style>
""")
st.markdown("""
<section class="battery-hero">
  <h1>Salud de batería</h1>
  <p>Estima el rango de estado de salud (SOH) de una batería de vehículo eléctrico a partir de cinco mediciones.</p>
  <p><strong>Autores</strong> · José Valentín Restrepo, Esteban Gómez y Yeison Montagut</p>
</section>
""", unsafe_allow_html=True)

estimator, introduction, analysis, models = st.tabs(
    ["Estimador", "Proyecto", "Análisis exploratorio", "Comparación de modelos"]
)
with introduction:
    project()
with analysis:
    exploration()
with models:
    comparison()
with estimator:
    st.image(str(ROOT / "portada.png"), use_container_width=True)
    st.html("""
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;text-align:center;line-height:1.4;margin-bottom:1rem">
      <div><strong>Datos del vehículo</strong><br>Introduce las cinco mediciones.</div>
      <div><strong>Comparación con KNN</strong><br>El modelo busca los cinco registros más parecidos.</div>
      <div><strong>Salud estimada</strong><br>Sus votos indican un rango de capacidad respecto a la batería nueva.</div>
    </div>
    """)
form_column, result_column = estimator.columns([1.15, 1], gap="medium")
with form_column:
    st.subheader("Mediciones")
    st.button("Cargar ejemplo", on_click=set_example)
    with st.form("measurements"):
        inputs = []
        for index, (label, help_text, step) in enumerate(FIELDS):
            minimum = 0.0 if index in (0, 1, 3, 4) else None
            maximum = 100.0 if index == 4 else None
            inputs.append(st.number_input(
                label, value=None, min_value=minimum, max_value=maximum, step=step,
                format="%.4f", placeholder="Introduce una medición",
                help=help_text, key=f"field_{index}",
            ))
        share = False
        if ENDPOINT:
            share = st.checkbox("Recibir un comentario de Groq", value=True)
            st.caption("Al estimar con esta opción, las cinco mediciones, la categoría y los votos se envían a Cloudflare y Groq. Cada estimación inicia una conversación nueva.")
        submitted = st.form_submit_button("Estimar SOH", type="primary")
    if submitted:
        reset_dialog()
        st.session_state.pop("result", None)
        if any(value is None or not np.isfinite(value) for value in inputs):
            st.error("Completa las cinco mediciones con valores numéricos.")
        else:
            values = np.array(inputs) / DISPLAY_FACTOR
            category, votes = classify(values, points, classes)
            st.session_state["result"] = (values, category, votes)
            if share:
                st.session_state.case = {
                    "mediciones": {field[0]: value for field, value in zip(FIELDS, inputs)},
                    "categoria": category,
                    "grado": QUALIFICATIONS[category - 1],
                    "intervalo_SOH": RANGES[category - 1],
                    "votos": votes.tolist(),
                    "apoyo_porcentaje": int(votes.max()) * 20,
                    "fuera_de_rango": [
                        field[0] for i, field in enumerate(FIELDS)
                        if not metadata["range_min"][i] <= values[i] <= metadata["range_max"][i]
                    ],
                }
                ask("Interpreta esta estimación y explica el apoyo a la clase predicha.", automatic=True)

with result_column:
    with st.container(border=True):
        st.subheader("Estimación")
        if "result" in st.session_state:
            show_result(*st.session_state["result"])
            if st.session_state.get("automatic_comment"):
                st.markdown("**Interpretación de Groq**")
                st.text(st.session_state.automatic_comment)
            st.caption("Resultado calculado con las últimas mediciones enviadas.")
        else:
            st.write("Introduce las mediciones o carga un ejemplo y selecciona **Estimar SOH**.")

    with st.expander("Modelo y evaluación"):
        st.markdown("**KNN de 5 vecinos** · Distancia euclidiana · Voto uniforme")
        st.write(
            f"Exactitud {metadata['accuracy']:.2%} · F1 ponderado {metadata['weighted_f1']:.2%} "
            f"en {metadata['test_rows']:,} registros de prueba."
        )
        st.write(
            f"Los conjuntos comparten {metadata['overlap_batteries']} de "
            f"{metadata['test_batteries']} valores de BATT presentes en prueba. "
            "La capacidad de generalizar a otras baterías sigue sin verificarse."
        )
        st.caption("La estimación se calcula en tu navegador cuando usas la versión de GitHub Pages.")

with estimator:
    assistant_panel()
