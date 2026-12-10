# Salud de batería

App de Streamlit en español para estimar el **rango de estado de salud (SOH)** de una batería de vehículo eléctrico. El formulario usa tiempo del paso, voltaje, corriente, kilometraje y estado de carga. Incluye un ejemplo y muestra el voto de los cinco vecinos por categoría.

## Ejecutar en local

Desde esta carpeta, con Python 3.12:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Para servir la versión estática y probar Stlite, ejecuta `python -m http.server 8000` y abre `http://localhost:8000/`. GitHub Pages y la vista estática cargan Stlite 0.83.0 y Pyodide desde sus CDN.

## Configuración de GitHub Pages

El proyecto está preparado para un repositorio dedicado, por ejemplo `ymontagutf/bateria-soh`. En **Settings → Pages**, selecciona **Deploy from a branch**, rama `main` y carpeta `/ (root)`. Mantén los archivos de esta carpeta en la raíz del repositorio. `index.html` inicia Streamlit mediante Stlite y carga el modelo como archivo estático.

El artefacto `knn.npz` conserva las cinco mediciones y la clase de cada vecino de referencia, como requiere KNN. Quien acceda al sitio podrá descargar ese artefacto.

## Reproducir el modelo

```sh
python -m pip install -r requirements-train.txt
python train.py "/ruta/al/master_updated_file (1).csv"
```

Se reproduce el **experimento 2 de la primera comparación** de `Proyecto_VTE_YM_JVR_EG.ipynb`. La división es estratificada 80/20 con semilla 42. El entrenamiento aplica SMOTE a la clase 6 hasta 30 000 muestras y submuestrea la clase 7 hasta 35 000. KNN usa distancia euclidiana sobre las cinco variables en sus unidades originales.

La app convierte kilómetros a metros y SOC porcentual a fracción. Muestra votos del modelo sobre siete intervalos de SOH. Para empates exactos en la distancia del quinto vecino, la inferencia portátil prioriza el orden de entrenamiento. El entrenamiento verifica las predicciones y los votos frente a scikit-learn sobre una muestra de 256 registros de prueba.

`metrics.json` registra la evaluación reproducida y la huella del dataset. La partición original separa registros. El único valor de `BATT` aparece en ambos conjuntos. La capacidad de generalizar a otras baterías sigue sin verificarse.

## Asistente de batería

KNN calcula la clase en el dispositivo. Si se activa el comentario, Cloudflare y Groq reciben las cinco mediciones, la predicción y sus votos. Las preguntas incluyen hasta seis mensajes anteriores. Se puede borrar el contexto de la sesión. El asistente puede equivocarse.

El Worker usa el secreto cifrado GROQ_API_KEY y la variable GROQ_MODEL (openai/gpt-oss-120b). Conserva ambas al actualizar el servicio. LIMITER admite seis solicitudes por minuto por IP y ubicación de Cloudflare. El límite es aproximado y no constituye un tope global de gasto. El navegador solo admite consultas desde el origen publicado. Para probar el chat en local usa Streamlit con Python.
