from pathlib import Path
from zipfile import ZipFile

import streamlit as st


def figure(key, caption):
    with ZipFile(Path(__file__).with_name("figuras.zip")) as archive:
        image = archive.read(f"{key}.png")
    st.image(image, caption=caption, use_container_width=True)


def project():
    slide = st.radio("Presentación del proyecto", ["Carga y salud", "De la medición al resultado", "Cómo leer la categoría"], horizontal=True)
    if slide == "Carga y salud":
        st.subheader("¿Cuánta energía puede conservar la batería?")
        st.write("Imagina una batería que almacenaba 60 kWh cuando era nueva. Hoy admite 54 kWh. Aunque la cargues por completo, su capacidad máxima equivale al 90 % de la original.")
        for label, amount, detail in [
            ("Capacidad original", 100, "60 kWh"),
            ("Capacidad máxima actual", 90, "54 kWh · SOH del 90 %"),
            ("Energía disponible a media carga", 45, "27 kWh · SOC del 50 %"),
        ]:
            st.markdown(f"""<div style="margin:12px 0"><b>{label}</b> · {detail}
            <div style="background:#dce9e7;border-radius:8px;overflow:hidden;margin-top:7px">
            <div style="width:{amount}%;height:28px;background:#167b70"></div></div></div>""", unsafe_allow_html=True)
        st.caption("Ejemplo ilustrativo. Las tres barras usan 60 kWh como referencia. El SOC expresa la carga disponible respecto de la capacidad actual.")
    elif slide == "De la medición al resultado":
        st.subheader("¿Cómo estima la salud el modelo?")
        cards = st.columns(3)
        for card, title, body in zip(cards, ["Medir", "Buscar vecinos", "Votar"], [
            "Registra el tiempo del paso, el voltaje, la corriente, el kilometraje y el porcentaje de carga.",
            "KNN compara esas cinco medidas con 306.952 referencias y selecciona las cinco más cercanas por distancia euclidiana.",
            "Cada vecino aporta un voto. La categoría con más votos determina el intervalo de salud estimado.",
        ]):
            with card.container(border=True):
                st.subheader(title)
                st.write(body)
        st.info("Prueba el recorrido en Estimador. Pulsa Cargar ejemplo y después Estimar SOH. La lectura de ejemplo corresponde a la categoría 2.")
    else:
        st.subheader("Siete intervalos de salud")
        st.markdown("""| Categoría | Grado | Estado de salud |
|---|---|---|
|1|A+|95 % a 100 %|
|2|A|91 % a menos de 95 %|
|3|A−|88 % a menos de 91 %|
|4|B+|85 % a menos de 88 %|
|5|B|82 % a menos de 85 %|
|6|B−|80 % a menos de 82 %|
|7|C|Menos de 80 %|""")
        st.write("Los límites proceden del proyecto. Una lectura de 90 % pertenece al grado A−. Al llegar a 91 %, pasa al grado A. El resultado describe un intervalo de capacidad y deja abierta la vida útil restante.")


CHARTS = {
    "Categorías de salud": ("classes", "La clase 7 reúne el 20,36 % de los registros y la clase 6 el 6,79 %. Este desequilibrio motivó el ajuste del entrenamiento."),
    "Distribuciones de las seis variables": ("hist", "La línea naranja marca la mediana. El tiempo presenta una cola larga. El SOH observado va de 70,90 % a 98,81 %."),
    "Kilometraje y salud": ("mileage", "La correlación de Pearson es −0,957. En este conjunto, las lecturas con más kilometraje suelen tener menor SOH."),
    "Relaciones entre pares": ("pairs", "Muestra aleatoria de 3.500 filas, semilla 42. La diagonal muestra histogramas y cada cruce compara dos variables."),
    "Diagramas de caja por categoría": ("boxes", "Cada caja contiene el 50 % central. La línea marca la mediana. Los puntos exteriores superan los bigotes de 1,5 veces el rango intercuartílico."),
    "Carga frente a tiempo, voltaje y corriente": (5, "El color identifica el SOH observado. Las bandas muestran lecturas tomadas a distintos niveles de carga."),
    "Carga y estimación alternativa de salud": (6, "El color representa est_SOH. Sus extremos, entre −189,17 y 1,71 en escala fraccionaria, dificultan interpretar los tonos."),
    "Histogramas originales del notebook": (8, "Distribuciones en las unidades del archivo, con media, mediana y moda."),
    "Histogramas de variables derivadas": (7, "Potencia, energía, cambios de carga y estimación alternativa. BATT tiene un único valor."),
    "Correlaciones con SOH": (16, "Valores cercanos a −1 o 1 indican asociaciones lineales fuertes. La correlación por sí sola no establece causalidad."),
    "Correlaciones con la categoría": (17, "La escala de categorías se invierte respecto al SOH. El grado 1 indica mayor salud y el 7, menor salud."),
    "Categorías por nivel de carga": ("soc", "Cada línea distribuye el 100 % de un tramo de SOC entre las siete categorías de salud."),
    "Estrategias de balanceo": (22, "El notebook compara datos originales, submuestreo, SMOTE y una combinación. KNN usa la combinación, con 30.000 referencias de clase 6 y 35.000 de clase 7."),
    "Balanceo con carga alta": (63, "Experimento exploratorio del notebook para SOC desde 70 %."),
    "Balanceo con carga intermedia": (81, "Experimento exploratorio del notebook para SOC desde 30 % y por debajo de 70 %."),
}


def exploration():
    st.subheader("Análisis exploratorio de datos")
    for col, label, value in zip(st.columns(4), ["Registros", "Variables", "Valores ausentes", "Filas duplicadas"], ["415.194", "15", "0", "0"]):
        col.metric(label, value)
    choice = st.selectbox("Explorar gráficas", list(CHARTS))
    figure(*CHARTS[choice])
    with st.expander("Calidad de los datos y alcance"):
        st.write("Velocidad, aceleración y BATT son constantes. El modelo usa cinco mediciones y obtiene las etiquetas a partir del SOH observado.")
        st.write("En las seis variables principales, el criterio intercuartílico señala 54.684 filas y el criterio de puntuación Z absoluta superior a 3 señala 10.906. Son observaciones para revisar. El experimento conserva los registros.")
        st.write("Las gráficas proceden del notebook y de cálculos sobre el CSV completo, salvo la muestra indicada en la matriz de pares. Los análisis por nivel de carga son exploratorios.")


def comparison():
    st.subheader("¿Por qué se eligió KNN?")
    st.write("KNN acertó las 83.039 clasificaciones de prueba y obtuvo el mayor F1 ponderado. Random Forest quedó a 12 errores y el árbol de decisión a 169.")
    st.markdown("""| Modelo | Exactitud | Precisión | Sensibilidad | F1 |
|---|---:|---:|---:|---:|
| **KNN · 5 vecinos** | **100 %** | **100 %** | **100 %** | **100 %** |
| Random Forest | 99,9855 % | 99,9856 % | 99,9855 % | 99,9855 % |
| Árbol de decisión | 99,7965 % | 99,7968 % | 99,7965 % | 99,7965 % |""")
    st.caption("Primera comparación del notebook · División estratificada 80/20 · Precisión, sensibilidad y F1 ponderados por el número de casos de cada clase.")
    figure("errors", "Errores calculados a partir de la exactitud y del tamaño de la prueba.")
    st.markdown("""
**KNN** permite explicar cada resultado con los votos de cinco referencias. Conserva las mediciones de entrenamiento y calcula distancias en cada consulta.

**Random Forest** combina muchos árboles y obtuvo un resultado muy cercano. El notebook lo entrenó con la distribución original, mientras que KNN y el árbol individual usaron datos balanceados. Esa diferencia también puede influir en el resultado.

**Árbol de decisión** permite seguir reglas de corte sencillas y fue el tercero en exactitud. La regresión logística quedó fuera de los tres primeros con un 64,10 %.
""")
    st.warning("La prueba separó filas al azar. El kilometraje en metros pesa mucho en la distancia sin estandarizar y se relaciona estrechamente con el SOH. Para estimar el desempeño en otros vehículos se necesita una prueba con vehículos independientes.")
    st.write("Se excluyeron los experimentos finales que conservaron SOH entre las entradas, porque esa misma variable define la categoría que se intenta predecir.")
    selected = st.selectbox("Ver métricas por clase", ["KNN", "Random Forest", "Árbol de decisión"])
    matrix, roc = {"KNN": (34,36), "Random Forest": (50,52), "Árbol de decisión": (42,44)}[selected]
    figure(matrix, "Matriz de confusión en conteos y porcentajes por fila. La diagonal recoge los aciertos.")
    figure(roc, "Curvas ROC del notebook. Cada curva compara una categoría con las seis restantes.")
