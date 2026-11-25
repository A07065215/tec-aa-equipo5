# DanuStore: de descuento para todos a la promoción correcta

Tableros de Streamlit para DanuStore (Equipo 5, Culiacán Guasave Analytics). Explican por qué bajaron las ventas
(tablero descriptivo) y a quién, qué y con qué promoción conviene contactar (tablero predictivo: segmentos GMM,
LightGBM, recomendación y experimento A/B).

- App publicada: (pega aquí la URL de share.streamlit.io)
- Python: 3.13

## Cómo ejecutarlo en tu computadora

1. Instala GitHub Desktop y Python 3.13 (o 3.12).
2. En GitHub Desktop: File > Clone repository, elige este repositorio.
3. Antes de trabajar: Fetch origin y, si aparece, Pull origin.
4. Windows: Repository > Show in Explorer y doble clic en `ejecutar_windows.bat`.
   Mac: Repository > Open in Terminal y escribe `bash ejecutar_mac.command`.
5. Se abre http://localhost:8501. Para detener: Ctrl + C en la ventana negra.

A mano (equivalente):

    python -m venv .venv
    # Windows: .venv\Scripts\activate      Mac: source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m streamlit run app.py

En la barra lateral se elige el tablero: **Descriptivo: ventas** o **Predictivo: campañas**.

## Qué hay en el repositorio

| Carpeta / archivo | Contenido |
|---|---|
| `app.py` | Los dos tableros (descriptivo y predictivo) |
| `data/` | Lo que lee la app: ventas (`ventas_desc.parquet`), resultados de los modelos por cliente (`clientes.parquet`), métricas del modelo (`meta.json`) y el mapa de México (`mexico_states.geojson`) |
| `notebooks/Evidencia_2_Equipo5_v2_tablero.ipynb` | Notebook completo: limpieza, GMM, LightGBM, filtrado colaborativo, A/B y la generación de los archivos de `data/` |
| `modelo/` | Datos crudos para volver a correr el notebook (ventas, clientes, productos e inventario) y la asignación de los grupos del experimento |
| `notebooks/colab_a_github.ipynb` | Guía del profesor para pasar código de Colab a GitHub |
| `revisar.py` | Revisor del profesor: confirma que el proyecto es portable |

## Por qué la app no corre los modelos

Entrenar los modelos tarda unos 15 minutos. Por eso el notebook los corre una vez y guarda los resultados en
`data/`; la app solo lee esos archivos. Así abre en segundos en cualquier computadora y en share.streamlit.io.

## Cómo volver a generar los datos (opcional)

1. Descomprime los `.zip` de `modelo/` y pon todo lo de `modelo/` junto al notebook (o súbelo cuando Colab lo pida).
2. Corre `notebooks/Evidencia_2_Equipo5_v2_tablero.ipynb` completo (unos 15 minutos).
3. El notebook crea la carpeta `datos_tablero/`: copia sus archivos a `data/`, reemplazando los anteriores.
4. Corre `python3 revisar.py`, prueba la app en local y haz commit y push.

## Reglas del equipo

1. Pull antes de empezar. Commit y push al terminar.
2. Una persona por archivo a la vez.
3. Si corre en tu compu, entonces haces push. Nunca antes.
4. No se suben contraseñas, llaves ni datos confidenciales del cliente. Este repositorio es **privado** porque tiene
   datos de DanuStore; el profesor (@kluzter) está agregado como colaborador.
