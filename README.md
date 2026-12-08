# Analizador de Datos

Aplicación de consola (con selector de archivos gráfico) que carga un archivo `.csv` o `.xlsx`, lo limpia, lo prepara y calcula estadísticas y relaciones entre sus variables.

## Instalación y ejecución

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
cd src
python app.py
```

> Hay que ejecutar desde `src/` porque los imports son `from Analyzer.loader import ...`.

Archivos de ejemplo en `src/test/` (`winequality-red.csv`, `winequality-white.csv`, `datos_prueba.xlsx`).

## Estructura

```
src/
├── app.py                    # Menú principal y orquestación del flujo
├── Analyzer/
│   ├── loader.py             # Lectura de archivos
│   ├── cleaner.py            # Limpieza y transformación del DataFrame
│   ├── types_detector.py     # Detección de tipos de columnas
│   └── stats.py              # Estadísticas, correlación y eta²
└── test/                     # Datos de prueba
```

## Flujo del programa (`app.py`)

```
leerArchivo → limpieza_general → estadisticas_descriptivas
            → tratamiento_variables → eta2 → matriz_correlacion
```

1. El usuario elige "Analizar archivo" y selecciona el archivo en un diálogo.
2. `leerArchivo(path)` devuelve un `DataFrame`.
3. `limpieza_general(df)` lo limpia.
4. `estadisticas_descriptivas(df)` imprime el resumen (con los datos aún en su escala original).
5. `tratamiento_variables(df)` codifica categóricas y estandariza numéricas.
6. `eta2(df)` y `matriz_correlacion(df)` analizan las relaciones.

## Funciones clave por módulo

### `loader.py` — Lectura

| Función                      | Qué hace                                                                                                     |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `leerArchivo(ruta)`          | Recibe un `Path`; según la extensión (`.csv`/`.xlsx`) delega a la función correcta. Devuelve un `DataFrame`. |
| `leerCSV(path)`              | Detecta automáticamente la codificación (chardet) y el separador (`,`, `;`, tab…).                           |
| `leerExcel(path)`            | Lee **todas** las hojas y las concatena en un solo `DataFrame`.                                              |
| `detectarCodificacion(ruta)` | Devuelve la codificación del archivo con `chardet`.                                                          |

### `types_detector.py` — Tipos de columnas

Todas reciben un `df` y devuelven una **lista de nombres de columnas**:

| Función                        | Devuelve                                                                     |
| ------------------------------ | ---------------------------------------------------------------------------- |
| `columnas_numericas(df)`       | Columnas numéricas.                                                          |
| `columnas_textuales(df)`       | Columnas de texto.                                                           |
| `columnas_fechas(df)`          | Columnas datetime.                                                           |
| `columnas_identificadoras(df)` | Enteros que parecen ID (nombre `id`/`_id`/`id_` o índice único y creciente). |
| `detectar_tipos_datos(df)`     | Imprime los `dtypes`.                                                        |

### `cleaner.py` — Limpieza y transformación

Hay dos etapas públicas:

**`limpieza_general(df)`** (antes de las estadísticas descriptivas):

- Normaliza nombres de columnas: minúsculas, sin espacios extremos, espacios → `_`.
- `eliminar_duplicados(df)`: quita filas duplicadas.
- `eliminar_nulos(df)`: trata `""`, `"N/A"`, `"NA"`, `"-"`, `"null"` como nulos y **elimina** esas filas.
- `convertir_fechas(df)`: por cada columna datetime crea `anio_de_X`, `mes_de_X`, `dia_de_X`.
- Guarda en `df.attrs["identificadoras"]` la lista de columnas ID.

**`tratamiento_variables(df)`** (preparación para el análisis):

- `convertir_categoricas(df, max)`: las columnas de texto con ≤ `max` valores distintos (10 por defecto en el flujo) se codifican a enteros con `LabelEncoder`.
- `estandarizacion(df)`: `StandardScaler` (media 0, desv. 1) sobre las numéricas.

### `stats.py` — Análisis

| Función                                | Qué hace                                                                                                                                                  |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `estadisticas_descriptivas(df)`        | Imprime `df.describe()` redondeado a 2 decimales.                                                                                                         |
| `matriz_correlacion(df)`               | Heatmap de correlación de Pearson. Excluye identificadores y categóricas.                                                                                 |
| `eta2(df)`                             | Calcula η² (relación categórica → numérica) para cada par. Devuelve la lista de relaciones fuertes (η² > 0.5) como `[(categoria, numerica, valor), ...]`. |
| `relaciones_fuertes(eta2, umbral=0.5)` | Filtra y ordena de mayor a menor los pares sobre el umbral.                                                                                               |

## Metadatos en `df.attrs` (importante para quien use el DataFrame)

El pipeline guarda información en `df.attrs`. Úsenla en vez de volver a detectarla:

| Clave             | Contenido                                                  | La pone                 |
| ----------------- | ---------------------------------------------------------- | ----------------------- |
| `identificadoras` | Columnas ID (no analizar como numéricas).                  | `limpieza_general`      |
| `categoricas`     | Columnas de texto ya codificadas a enteros.                | `convertir_categoricas` |
| `mapeos`          | `{columna: {codigo: etiqueta_original}}` para decodificar. | `convertir_categoricas` |

Ejemplo: para mostrar el nombre original de una categoría, `df.attrs["mapeos"]["columna"][codigo]`.

## Cosas a tener en cuenta

- Los códigos de las categóricas (0, 1, 2…) son **etiquetas arbitrarias, no una escala**. No usarlas en Pearson ni como si fueran números; para eso existe η².
- `eta2(df)` y `matriz_correlacion(df)` requieren haber pasado antes por `limpieza_general` y `tratamiento_variables` (dependen de `df.attrs`). `eta2` lanza `KeyError` si falta `categoricas`.
- Tras `estandarizacion` los valores numéricos están **estandarizados**; si necesitan valores originales (p. ej. para gráficos), usen el DataFrame de después de `limpieza_general`.
- En `app.py`, el resultado de `eta2(df)` hoy **no se usa** (no se imprime ni se guarda): es el punto de enganche para la sección de _insights_.
- Solo se soportan `.csv` y `.xlsx`.

---

## Visualización e Interfaz — Maurice Lang

Esta parte complementa la aplicación de consola, sin reemplazar `app.py` ni volver a implementar el código de Raúl y Dylan. Utiliza **Streamlit** para la interfaz y **Plotly** para los gráficos interactivos.

### Archivos añadidos

Esta es la estructura **ampliada** del proyecto; la estructura de consola descrita arriba se conserva:

```text
src/
├── app.py                       # Consola original
├── streamlit_app.py             # Interfaz web de Streamlit (Maurice)
├── Analyzer/
│   ├── loader.py                # Carga de archivos (Raúl)
│   ├── cleaner.py               # Limpieza y preparación (Raúl)
│   ├── types_detector.py        # Detección de variables (Raúl)
│   ├── stats.py                 # Estadísticas y relaciones (Raúl)
│   └── machine_learning.py      # Outliers y clustering (Dylan)
├── Visualization/
│   ├── __init__.py              # Paquete de visualización (Maurice)
│   ├── charts.py                # Gráficos Plotly (Maurice)
│   └── report.py                # Exportación HTML básica (Maurice)
└── test/                        # Datos de prueba
```

### Ejecución de la interfaz web

Desde la **raíz del repositorio** (no desde `src/`):

```bash
# Linux / Arch Linux / macOS
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run src/streamlit_app.py
```

En Windows, activar el entorno con `.venv\Scripts\activate` antes de instalar las dependencias y ejecutar Streamlit. La aplicación se abre normalmente en `http://localhost:8501`.

> La consola sigue ejecutándose con `cd src && python app.py`. La interfaz web es un punto de entrada separado.

### `streamlit_app.py` — Interfaz principal

Permite cargar uno o varios archivos CSV/XLSX y **seleccionar uno para analizarlo**. Cada archivo se procesa individualmente; no mezcla automáticamente datasets con distintas columnas. Reutiliza `leerArchivo()` y `limpieza_general()` y mantiene los datos originales, limpios y filtrados para visualizarlos sin alterar el archivo subido.

La aplicación dispone de seis pestañas:

| Pestaña          | Funcionalidad                                                                                                    |
| ---------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Resumen**      | Cantidad de filas originales, limpias y filtradas; variables, tipos y vista previa de los datos.                 |
| **Estadísticas** | Tabla de estadísticas descriptivas, histogramas y boxplots interactivos.                                         |
| **Relaciones**   | Dispersión entre variables y heatmap de correlaciones Pearson/Spearman.                                          |
| **Outliers**     | Selección de Z-score, IQR o Isolation Forest; muestra cantidades, porcentajes y registros atípicos.              |
| **Clustering**   | Ejecuta K-means o DBSCAN; muestra perfiles de clusters, silhouette cuando corresponde y gráfico de agrupaciones. |
| **Reporte**      | Descarga los datos filtrados como CSV y genera un HTML con los gráficos disponibles.                             |

Los filtros laterales permiten seleccionar variables numéricas y categóricas. Se aplican sobre una copia del DataFrame limpio y afectan los gráficos y análisis interactivos.

### `Visualization/charts.py` — Gráficos con Plotly

Las funciones reciben un `DataFrame` y los nombres de las variables seleccionadas y devuelven figuras de Plotly (`go.Figure`) que Streamlit muestra mediante `st.plotly_chart()`.

| Función                                             | Qué hace                                                                                                               |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `columnas_numericas(df)`                            | Selecciona variables numéricas adecuadas para graficar, excluyendo identificadores conocidos y categorías codificadas. |
| `columnas_categoricas(df)`                          | Obtiene las columnas categóricas para filtros y agrupaciones.                                                          |
| `histograma(df, columna, bins=30)`                  | Muestra la distribución de una variable numérica.                                                                      |
| `boxplot(df, columna, grupo=None)`                  | Muestra mediana, cuartiles y observaciones atípicas.                                                                   |
| `dispersion(df, x, y, color=None)`                  | Compara dos variables numéricas, con color opcional según una categoría.                                               |
| `mapa_correlacion(df, metodo="pearson")`            | Genera el heatmap de correlaciones Pearson o Spearman.                                                                 |
| `grafico_outliers(df, x, y, indices_outliers)`      | Distingue valores normales y atípicos usando los índices devueltos por Dylan.                                          |
| `grafico_clusters(df, x, y, etiqueta="cluster_ml")` | Colorea los grupos generados por K-means o DBSCAN; en DBSCAN, `-1` indica ruido.                                       |
| `grafico_silhouette(puntajes)`                      | Compara puntuaciones silhouette de los valores de `k` evaluados por K-means.                                           |

### Integración con `Analyzer/machine_learning.py` — Dylan

La interfaz **no recalcula ni duplica los algoritmos de Machine Learning**; consume sus resultados:

| Función existente            | Resultado utilizado por la interfaz                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `detectar_outliers(df, ...)` | Reporte con cantidad, porcentaje e `indices_outliers`, para marcar puntos y descargar un CSV sin esas filas. |
| `clustering_kmeans(df, ...)` | DataFrame con `cluster_ml`, `k_optimo`, `silhouette`, `puntajes_por_k` y perfiles.                           |
| `clustering_dbscan(df, ...)` | DataFrame con `cluster_ml`, número de clusters, ruido, silhouette y perfiles.                                |

Para estos análisis se utiliza el DataFrame posterior a `limpieza_general()`, conservando los valores en su escala original. Dylan aplica el escalado necesario dentro de las funciones de Machine Learning.

### `Visualization/report.py` — Reporte HTML

| Función                                | Qué hace                                                                                                                          |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `reporte_html(nombre, datos, figuras)` | Genera un HTML autocontenido con información del dataset, vista previa de hasta 100 registros y figuras interactivas disponibles. |

La interfaz también ofrece descargas CSV de los datos filtrados, datos sin outliers y datos con etiquetas de clusters. **La exportación definitiva a PDF no forma parte de esta implementación** y queda para el módulo Exporter del equipo.

### Flujo de la interfaz (`streamlit_app.py`)

```text
Carga CSV/XLSX
    ↓
leerArchivo → limpieza_general (Raúl)
    ↓
Filtros y selección de variables (Maurice)
    ├── Estadísticas y relaciones → Gráficos Plotly (Maurice)
    ├── detectar_outliers (Dylan) → Gráfico de outliers (Maurice)
    └── clustering_kmeans / clustering_dbscan (Dylan)
                            → Gráficos de clusters y silhouette (Maurice)
    ↓
Interfaz Streamlit → Descargas CSV / HTML
```

### Ejemplo para probar la visualización

1. Ejecutar `streamlit run src/streamlit_app.py` desde la raíz del repositorio.
2. Subir `src/test/winequality-red.csv`.
3. En **Estadísticas**, elegir `alcohol` para crear un histograma y un boxplot.
4. En **Relaciones**, comparar `alcohol` con `quality` y visualizar el heatmap.
5. En **Outliers**, ejecutar IQR y observar los valores señalados.
6. En **Clustering**, ejecutar K-means, revisar los perfiles de los grupos y el puntaje silhouette.
7. Descargar el resultado CSV o el reporte HTML.

> **Consideración:** el HTML incluye los gráficos disponibles en la ejecución actual. No se debe asumir que contiene automáticamente todos los análisis si no fueron calculados o conservados previamente en la interfaz.



---

# Nuevos módulos: Insights, Exporter y Presentation

La aplicación Aquino incorpora tres módulos adicionales que complementan
el análisis exploratorio de datos, sin reemplazar los algoritmos originales.

## 1. Insights

Archivo: `src/Analyzer/insights.py`

Genera conclusiones automáticas a partir de los resultados disponibles.

Analiza:

- Correlaciones de Pearson y Spearman entre variables numéricas.
- Relaciones entre variables categóricas y numéricas mediante eta cuadrado.
- Cantidad y porcentaje de valores atípicos.
- Agrupaciones detectadas mediante K-Means y DBSCAN.
- Coeficiente Silhouette cuando está disponible.

Cada conclusión contiene:

- Prioridad.
- Categoría.
- Texto explicativo.
- Evidencia del análisis.

Las prioridades se organizan de la siguiente manera:

| Prioridad | Descripción |
|---|---|
| 1 | Alta |
| 2 | Media |
| 3 | Baja |
| 4 | Informativa |

Las correlaciones representan asociaciones estadísticas y no demuestran causalidad.

## 2. Exporter

Archivo: `src/Visualization/report.py`

Permite generar reportes descargables en:

- CSV: datos filtrados.
- HTML: conclusiones, resultados, gráficos y vista previa.
- PDF: versión imprimible del reporte.

Funciones principales:

- `reporte_html()`
- `reporte_pdf()`

El reporte incluye hasta 100 filas como vista previa de los datos.

## 3. Presentation

Archivo: `src/Visualization/presentation.py`

Genera una presentación PowerPoint con:

1. Portada de Aquino.
2. Resumen del archivo analizado.
3. Hallazgos principales.
4. Detección de valores atípicos.
5. Resultados de clustering.
6. Conclusiones y recomendaciones.
7. Gráficos disponibles.

Función principal:

`presentacion_pptx()`

La presentación se descarga en formato `.pptx`.

## 4. Ejecución de la aplicación

Desde la carpeta principal del proyecto:

### macOS / Linux

```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run src/streamlit_app.py
```

### Windows

```bash
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run src/streamlit_app.py
```

## 5. Uso

1. Cargar un archivo CSV o XLSX.
2. Seleccionar el archivo que se desea analizar.
3. Aplicar filtros si son necesarios.
4. Consultar las estadísticas y relaciones.
5. Ejecutar la detección de outliers.
6. Ejecutar K-Means o DBSCAN.
7. Consultar las conclusiones en Insights.
8. Descargar los reportes desde Reporte.
9. Descargar la presentación desde Presentación.

Los módulos utilizan los resultados de los análisis existentes y no vuelven
a implementar los algoritmos de limpieza ni de Machine Learning.
