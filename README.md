# Aquino — Analizador de Datos

Aplicación en Python que carga un archivo `.csv` o `.xlsx`, lo limpia, calcula estadísticas y relaciones entre variables, detecta valores atípicos, agrupa los registros con Machine Learning, genera conclusiones automáticas y exporta los resultados (CSV, HTML, PDF y PowerPoint).

Tiene dos puntos de entrada:

| Punto de entrada       | Tipo                                    | Para qué                                                      |
| ---------------------- | --------------------------------------- | ------------------------------------------------------------- |
| `src/app.py`           | Consola (con selector de archivos Tk)   | Flujo estadístico básico + Machine Learning opcional.         |
| `src/streamlit_app.py` | Interfaz web (Streamlit + Plotly)       | Análisis interactivo completo, insights y exportación.        |

## Instalación

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### Dependencias del sistema para el PDF (WeasyPrint)

WeasyPrint necesita las bibliotecas nativas **Pango/GLib** (entre ellas `libgobject-2.0-0`). No son paquetes de Python, así que **no van en `requirements.txt`**: se instalan en el sistema operativo. Sin ellas, la app funciona igual y solo falla la descarga del PDF con el error `cannot load library 'libgobject-2.0-0'`.

**Windows** (con [MSYS2](https://www.msys2.org/)):

```powershell
# En la terminal "MSYS2 MINGW64":
pacman -S mingw-w64-x86_64-pango

# En PowerShell, antes de ejecutar la app (o como variable de entorno permanente):
$env:WEASYPRINT_DLL_DIRECTORIES = "C:\msys64\mingw64\bin"
```

**Linux (Debian/Ubuntu):**

```bash
sudo apt install libpango-1.0-0 libpangoft2-1.0-0
```

**macOS:**

```bash
brew install pango
```

## Ejecución

**Interfaz web** (desde la raíz del repositorio):

```bash
streamlit run src/streamlit_app.py
```

Se abre en `http://localhost:8501`.

**Consola** (desde `src/`, porque los imports son `from Analyzer.loader import ...`):

```bash
cd src
python app.py
```

Archivos de ejemplo en `src/test/`: `winequality-red.csv`, `winequality-white.csv`, `datos_prueba.xlsx`.

## Estructura

```text
src/
├── app.py                       # Menú de consola                         (Raúl, Dylan)
├── streamlit_app.py             # Interfaz web                            (Maurice, Sofía)
├── Analyzer/
│   ├── loader.py                # Lectura de archivos                     (Raúl)
│   ├── types_detector.py        # Detección de tipos de columnas          (Raúl)
│   ├── cleaner.py               # Limpieza y transformación               (Raúl)
│   ├── stats.py                 # Estadísticas, correlación y η²          (Raúl)
│   ├── machine_learning.py      # Outliers y clustering                   (Dylan)
│   └── insights.py              # Conclusiones automáticas                (Sofía)
├── Visualization/
│   ├── charts.py                # Gráficos Plotly                         (Maurice)
│   ├── report.py                # Reportes HTML y PDF                     (Maurice, Sofía)
│   └── presentation.py          # Presentación PowerPoint                 (Sofía)
└── test/                        # Datos de prueba
```

## Flujos del programa

### Consola (`app.py`)

```text
leerArchivo → limpieza_general → estadisticas_descriptivas
            → tratamiento_variables → eta2 → matriz_correlacion
            → (opcional) ejecutar_analisis_ml
```

1. El usuario elige "Analizar archivo" y lo selecciona en un diálogo.
2. `leerArchivo(path)` devuelve un `DataFrame` y `limpieza_general(df)` lo limpia.
3. `estadisticas_descriptivas(df)` imprime el resumen con los datos en su escala original.
4. Se guarda una copia (`df_ml`) **antes** de transformar, para el Machine Learning.
5. `tratamiento_variables(df)` codifica las categóricas y estandariza las numéricas; luego se calculan `eta2` y `matriz_correlacion`.
6. Si el usuario responde `s`, `ejecutar_analisis_ml(df_ml)` pide el método de outliers y de clustering, y muestra el perfil de cada clúster.

### Interfaz web (`streamlit_app.py`)

```text
Carga CSV/XLSX (uno o varios; se analiza uno a la vez)
    ↓
leerArchivo → limpieza_general
    ↓
Filtros laterales (numéricos por rango, categóricos por valores)
    ├── Estadísticas y relaciones   → charts.py
    ├── detectar_outliers           → grafico_outliers
    └── clustering_kmeans / dbscan  → grafico_clusters, grafico_silhouette
    ↓
generar_insights → reporte_html / reporte_pdf / presentacion_pptx
```

| Pestaña          | Qué hace                                                                                              |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| **Resumen**      | Filas originales, limpias y filtradas; tipos de variables y vista previa.                             |
| **Estadísticas** | Tabla descriptiva, histograma y boxplot (agrupable por una categórica con ≤ 15 valores).              |
| **Relaciones**   | Heatmap Pearson/Spearman y dispersión entre dos variables con color opcional.                         |
| **Outliers**     | Z-score, IQR o Isolation Forest; muestra los registros atípicos y permite descargar los datos sin ellos. |
| **Clustering**   | K-Means (k automático) o DBSCAN; perfiles de clúster, silhouette y descarga con etiquetas.            |
| **Insights**     | Conclusiones automáticas ordenadas por prioridad.                                                     |
| **Reporte**      | Descarga CSV filtrado, reporte HTML y reporte PDF.                                                    |
| **Presentación** | Descarga una presentación `.pptx` con los resultados.                                                 |

Los resultados de outliers y clustering se guardan en `st.session_state` junto con una **firma** (hash del archivo + datos filtrados + parámetros). Si cambian los filtros o los parámetros, los resultados anteriores dejan de mostrarse y no se mezclan con datos distintos.

## Funciones clave por módulo

### `Analyzer/loader.py` — Lectura

| Función                      | Qué hace                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------ |
| `leerArchivo(ruta)`          | Recibe un `Path`; según la extensión (`.csv`/`.xlsx`) llama a la función correcta.               |
| `leerCSV(path)`              | Detecta la codificación (chardet) y el separador (`,`, `;`, tab…).                               |
| `leerExcel(path)`            | Lee **todas** las hojas y las concatena en un solo `DataFrame`.                                  |
| `detectarCodificacion(ruta)` | Devuelve la codificación del archivo.                                                            |

### `Analyzer/types_detector.py` — Tipos de columnas

Todas reciben un `df` y devuelven una **lista de nombres de columnas**:

| Función                        | Devuelve                                                                     |
| ------------------------------ | ---------------------------------------------------------------------------- |
| `columnas_numericas(df)`       | Columnas numéricas.                                                          |
| `columnas_textuales(df)`       | Columnas de texto.                                                           |
| `columnas_fechas(df)`          | Columnas datetime.                                                           |
| `columnas_identificadoras(df)` | Enteros que parecen ID (nombre `id`/`_id`/`id_` o índice único y creciente). |
| `detectar_tipos_datos(df)`     | Imprime los `dtypes`.                                                        |

### `Analyzer/cleaner.py` — Limpieza y transformación

**`limpieza_general(df)`** (antes de las estadísticas descriptivas):

- Normaliza los nombres de columnas: minúsculas, sin espacios al inicio ni al final, espacios → `_`.
- `eliminar_duplicados(df)`: quita las filas duplicadas.
- `eliminar_nulos(df)`: trata `""`, `"N/A"`, `"NA"`, `"-"` y `"null"` como nulos y **elimina** esas filas.
- `convertir_fechas(df)`: por cada columna datetime crea `anio_de_X`, `mes_de_X` y `dia_de_X`.
- Guarda en `df.attrs["identificadoras"]` la lista de columnas ID.

**`tratamiento_variables(df)`** (preparación para el análisis estadístico):

- `convertir_categoricas(df, max)`: codifica a enteros con `LabelEncoder` las columnas de texto con ≤ `max` valores distintos (10 en el flujo).
- `estandarizacion(df)`: aplica `StandardScaler` (media 0, desviación 1) a las numéricas.

### `Analyzer/stats.py` — Análisis estadístico

| Función                                | Qué hace                                                                                                           |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `estadisticas_descriptivas(df)`        | Imprime `df.describe()` redondeado a 2 decimales.                                                                  |
| `matriz_correlacion(df)`               | Heatmap de la correlación de Pearson. Excluye los identificadores y las categóricas.                                |
| `eta2(df)`                             | η² (relación categórica → numérica) para cada par. Devuelve `[(categoria, numerica, valor), ...]` con η² > 0.5.    |
| `relaciones_fuertes(eta2, umbral=0.5)` | Filtra los pares que superan el umbral y los ordena de mayor a menor.                                              |

### `Analyzer/machine_learning.py` — Outliers y clustering

Trabaja con el `DataFrame` de **después de `limpieza_general`**, en escala original; el escalado lo hace internamente. No modifica el `DataFrame` recibido.

| Función                                                      | Qué hace                                                                                                                |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| `seleccionar_columnas(df, columnas=None)`                    | Variables numéricas válidas: excluye IDs, categóricas codificadas y columnas constantes.                                 |
| `preparar_variables(df, columnas=None)`                      | Imputa los nulos con la mediana y aplica `StandardScaler`.                                                               |
| `detectar_outliers(df, metodo="iqr", eliminar=False, ...)`   | `zscore`, `iqr` o `isolation_forest`. Devuelve `(df, reporte)` con `outliers`, `porcentaje`, `indices_outliers`, etc.   |
| `clustering_kmeans(df, columnas=None, max_clusters=8)`       | Prueba k = 2…`max_clusters` y elige el de mejor silhouette. Devuelve `(df + cluster_ml, reporte)`.                      |
| `clustering_dbscan(df, columnas=None, eps=1.2, min_samples=5)` | Agrupa por densidad; `-1` = ruido. Devuelve `(df + cluster_ml, reporte)`.                                              |
| `perfilar_clusters(df, etiquetas, columnas)`                 | Tamaño, porcentaje y variables que más distinguen a cada clúster frente a la media general.                             |
| `ejecutar_analisis_ml(df)`                                   | Menú interactivo de consola usado por `app.py`.                                                                         |

Claves del reporte de clustering: K-Means → `k_optimo`, `silhouette`, `puntajes_por_k`, `columnas`, `perfiles`; DBSCAN → `numero_clusters`, `registros_ruido`, `silhouette`, `eps`, `min_samples`, `columnas`, `perfiles`.

### `Analyzer/insights.py` — Conclusiones automáticas

`generar_insights(df, outliers=None, clustering=None, metodo_correlacion="pearson")` devuelve una lista de diccionarios `{prioridad, categoria, texto, evidencia}` ordenada por prioridad. Analiza:

- Correlaciones Pearson/Spearman entre variables numéricas.
- Relaciones categórica → numérica mediante η².
- Cantidad y porcentaje de outliers (si se pasan).
- Clústeres de K-Means/DBSCAN y su silhouette (si se pasan).

| Prioridad | Significado |
| --------- | ----------- |
| 1         | Alta        |
| 2         | Media       |
| 3         | Baja        |
| 4         | Informativa |

> Las correlaciones son asociaciones estadísticas y no demuestran causalidad.

### `Visualization/charts.py` — Gráficos Plotly

Todas devuelven un `go.Figure`.

| Función                                             | Qué hace                                                                              |
| --------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `columnas_numericas(df)` / `columnas_categoricas(df)` | Columnas aptas para graficar y filtrar (excluyen IDs y categóricas codificadas).    |
| `histograma(df, columna, bins=30)`                  | Distribución de una variable numérica.                                                |
| `boxplot(df, columna, grupo=None)`                  | Mediana, cuartiles y atípicos, opcionalmente por grupo.                               |
| `dispersion(df, x, y, color=None)`                  | Relación entre dos variables numéricas.                                               |
| `mapa_correlacion(df, metodo="pearson")`            | Heatmap Pearson o Spearman.                                                           |
| `grafico_outliers(df, x, y, indices_outliers)`      | Distingue los puntos normales de los atípicos.                                        |
| `grafico_clusters(df, x, y, etiqueta="cluster_ml")` | Colorea los grupos; en DBSCAN, `-1` es ruido.                                         |
| `grafico_silhouette(puntajes)`                      | Silhouette por cada k evaluado en K-Means.                                            |

### `Visualization/report.py` y `presentation.py` — Exportación

| Función                                                                    | Salida                                                                                              |
| -------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `reporte_html(nombre, datos, figuras, insights, outliers, clustering)`     | HTML autocontenido (bytes): insights, resultados de ML, gráficos interactivos y vista previa de 100 filas. |
| `reporte_pdf(nombre, datos, figuras, insights, outliers, clustering)`      | El mismo reporte convertido a PDF con WeasyPrint.                                                   |
| `presentacion_pptx(nombre, datos, insights, outliers, clustering, figuras)` | `.pptx` con portada, resumen, hallazgos, outliers, clustering, conclusiones y gráficos.              |

Solo incluyen lo que se calculó en la sesión actual: si no se ejecutó el clustering, por ejemplo, no aparece en el reporte.

## Metadatos en `df.attrs`

El pipeline guarda información en `df.attrs`; úsenla en lugar de volver a detectarla:

| Clave             | Contenido                                                  | La pone                 |
| ----------------- | ---------------------------------------------------------- | ----------------------- |
| `identificadoras` | Columnas ID (no analizar como numéricas).                  | `limpieza_general`      |
| `categoricas`     | Columnas de texto ya codificadas a enteros.                | `convertir_categoricas` |
| `mapeos`          | `{columna: {codigo: etiqueta_original}}` para decodificar. | `convertir_categoricas` |

Ejemplo: `df.attrs["mapeos"]["columna"][codigo]` devuelve el nombre original de una categoría.

> Muchas operaciones de pandas (filtrar, `copy`, `concat`) no siempre conservan `attrs`. Por eso el código hace `df.attrs = original.attrs.copy()` después de filtrar o copiar; repitan ese patrón si agregan pasos nuevos.

## Cosas a tener en cuenta

- Los códigos de las categóricas (0, 1, 2…) son **etiquetas arbitrarias, no una escala**. No las usen en Pearson; para eso existe η².
- `eta2(df)` y `matriz_correlacion(df)` necesitan que antes se hayan ejecutado `limpieza_general` y `tratamiento_variables`. `eta2` lanza `KeyError` si falta `categoricas`.
- Después de `estandarizacion`, los valores numéricos están estandarizados. Para gráficos, ML o reportes usen el `DataFrame` de después de `limpieza_general`.
- En `app.py`, el resultado de `eta2(df)` todavía **no se usa** (ni se imprime ni se guarda).
- La interfaz web no llama a `tratamiento_variables`: trabaja siempre con los datos en escala original.
- `clustering_*` agrega la columna `cluster_ml` y falla si esa columna ya existe.
- Solo se soportan `.csv` y `.xlsx`.

## Ejemplo rápido (interfaz web)

1. `streamlit run src/streamlit_app.py`
2. Subir `src/test/winequality-red.csv`.
3. **Estadísticas** → elegir `alcohol`.
4. **Relaciones** → comparar `alcohol` con `quality`.
5. **Outliers** → ejecutar IQR.
6. **Clustering** → ejecutar K-Means y revisar los perfiles y el silhouette.
7. **Insights** → leer las conclusiones.
8. **Reporte** / **Presentación** → descargar HTML, PDF o PPTX.

## Equipo

| Integrante | Parte                                                         |
| ---------- | ------------------------------------------------------------- |
| Raúl       | Lectura, limpieza, detección de tipos y estadística           |
| Dylan      | Machine Learning (outliers y clustering)                      |
| Maurice    | Visualización con Plotly e interfaz Streamlit                 |
| Sofía      | Insights, exportación HTML/PDF y presentación PowerPoint      |
