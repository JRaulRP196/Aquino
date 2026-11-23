## Visualización e Interfaz — Maurice Lang

**Responsable:** Maurice Lang  
**Tecnologías:** Python, Streamlit, Plotly y Pandas.  
**Estado:** En desarrollo.

### Objetivo

Desarrollar una interfaz gráfica interactiva para facilitar el análisis y la visualización de datos, integrando las funciones estadísticas de Raúl y los algoritmos de Machine Learning de Dylan.

### `streamlit_app.py` — Interfaz principal

Aplicación web desarrollada con Streamlit que permite:

- Cargar archivos CSV y Excel.
- Seleccionar y visualizar datasets.
- Aplicar filtros sobre variables numéricas y categóricas.
- Consultar estadísticas descriptivas.
- Ejecutar análisis de outliers y clustering mediante los módulos existentes.
- Explorar gráficos interactivos.
- Descargar datos y reportes.

La interfaz se organiza en seis pestañas:

| Pestaña      | Funcionalidad                                                              |
| ------------ | -------------------------------------------------------------------------- |
| Resumen      | Vista previa, registros, variables y tipos de datos.                       |
| Estadísticas | Estadísticas descriptivas, histogramas y boxplots.                         |
| Relaciones   | Gráficos de dispersión y correlaciones Pearson/Spearman.                   |
| Outliers     | Visualización de anomalías detectadas por Z-score, IQR e Isolation Forest. |
| Clustering   | Visualización de K-means, DBSCAN y perfiles de agrupaciones.               |
| Reporte      | Descarga de datos en CSV y visualizaciones en HTML.                        |

### `Visualization/charts.py` — Gráficos interactivos

Módulo encargado de generar gráficos utilizando Plotly.

| Función                | Descripción                                                             |
| ---------------------- | ----------------------------------------------------------------------- |
| `histograma()`         | Distribución de variables numéricas.                                    |
| `boxplot()`            | Mediana, cuartiles y valores atípicos.                                  |
| `dispersion()`         | Relaciones entre dos variables.                                         |
| `mapa_correlacion()`   | Heatmaps de Pearson y Spearman.                                         |
| `grafico_outliers()`   | Visualización de registros atípicos identificados por Machine Learning. |
| `grafico_clusters()`   | Representación de agrupaciones K-means y DBSCAN.                        |
| `grafico_silhouette()` | Comparación de puntuaciones para la selección de K.                     |

Los gráficos permitirán explorar los resultados de forma interactiva, seleccionar variables y visualizar sus relaciones.

### `Visualization/report.py` — Exportación

Módulo para generar un reporte HTML descargable con las visualizaciones y un resumen de los datos analizados.

La exportación PDF definitiva corresponde al módulo de reportes del equipo.

### Integración con los demás módulos

El módulo de visualización reutiliza las funcionalidades existentes:

**Datos y Estadísticas — Raúl**

- `leerArchivo()`
- `limpieza_general()`
- Resultados estadísticos y matrices de correlación.

**Machine Learning — Dylan**

- `detectar_outliers()`
- `clustering_kmeans()`
- `clustering_dbscan()`
- Perfiles de clusters y resultados silhouette.

La interfaz no modifica los algoritmos existentes. Su función es presentar los resultados de una manera visual y comprensible.

### Ejecución de la interfaz

Desde la raíz del repositorio:

```bash
source .venv/bin/activate
streamlit run src/streamlit_app.py
```

La aplicación normalmente estará disponible en `http://localhost:8501`.

### Flujo de visualización

```text
Carga de CSV/Excel
       ↓
Limpieza de datos (Raúl)
       ↓
Filtros y selección de variables
       ↓
Análisis estadístico / ML
       ↓
Visualización con Plotly (Maurice)
       ↓
Interfaz Streamlit (Maurice)
       ↓
Descarga CSV / HTML
```
