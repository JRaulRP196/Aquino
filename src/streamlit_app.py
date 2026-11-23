
import hashlib
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

# ========================================
# IMPORTACIONES
# ========================================

# Módulos de Raúl
from Analyzer.loader import leerArchivo
from Analyzer.cleaner import limpieza_general

# Módulos de Dylan
from Analyzer.machine_learning import (
    detectar_outliers,
    clustering_kmeans,
    clustering_dbscan,
)

# Visualización
from Visualization.charts import (
    columnas_numericas,
    columnas_categoricas,
    histograma,
    boxplot,
    dispersion,
    mapa_correlacion,
    grafico_outliers,
    grafico_clusters,
    grafico_silhouette,
)

# Insights
from Analyzer.insights import generar_insights

# Exporter
from Visualization.report import (
    reporte_html,
    reporte_pdf,
)

# Presentation
from Visualization.presentation import presentacion_pptx


# ========================================
# CONFIGURACIÓN
# ========================================

st.set_page_config(
    page_title="Aquino - Analizador de datos",
    layout="wide"
)

st.title("Aquino - Analizador de Datos")
st.caption("Estadística, Machine Learning y visualización")


# ========================================
# CARGA DE ARCHIVOS - RAÚL
# ========================================

@st.cache_data
def cargar_archivo(nombre, contenido):
    """
    Guarda temporalmente el archivo subido y utiliza
    leerArchivo() del módulo original de Raúl.
    """

    extension = Path(nombre).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise ValueError("Formato no permitido.")

    with tempfile.TemporaryDirectory() as carpeta:

        ruta = Path(carpeta) / f"dataset{extension}"

        ruta.write_bytes(contenido)

        df = leerArchivo(ruta)

    if df is None or df.empty:
        raise ValueError("El archivo está vacío.")

    return df


@st.cache_data
def limpiar_datos(df):
    """Utiliza la limpieza original de Raúl."""

    return limpieza_general(df.copy())


# ========================================
# BARRA LATERAL
# ========================================

st.sidebar.header("Archivos")

archivos = st.sidebar.file_uploader(
    "Cargar CSV o Excel",
    type=["csv", "xlsx"],
    accept_multiple_files=True
)

if not archivos:

    st.info("Cargá un archivo para comenzar.")

    st.stop()


indice = st.sidebar.selectbox(
    "Seleccionar archivo",
    range(len(archivos)),
    format_func=lambda i: archivos[i].name
)

archivo = archivos[indice]


# ========================================
# PROCESAMIENTO DEL ARCHIVO
# ========================================

try:

    df_original = cargar_archivo(
        archivo.name,
        archivo.getvalue()
    )

    df_limpio = limpiar_datos(df_original)

except Exception as error:

    st.error(f"Error al cargar: {error}")

    st.stop()


if df_limpio is None or df_limpio.empty:

    st.warning("No quedaron registros después de la limpieza.")

    st.stop()


# ========================================
# FILTROS
# ========================================

df = df_limpio.copy()

numericas = columnas_numericas(df)

categoricas = columnas_categoricas(df)

st.sidebar.subheader("Filtros")

columnas_filtro = st.sidebar.multiselect(
    "Variables para filtrar",
    numericas + categoricas
)


for columna in columnas_filtro:

    if columna in numericas:

        minimo = float(df_limpio[columna].min())

        maximo = float(df_limpio[columna].max())

        if minimo < maximo:

            rango = st.sidebar.slider(
                columna,
                min_value=minimo,
                max_value=maximo,
                value=(minimo, maximo)
            )

            df = df[
                df[columna].between(
                    rango[0],
                    rango[1]
                )
            ]

    else:

        opciones = sorted(
            df_limpio[columna].dropna().unique().tolist(),
            key=str
        )

        seleccion = st.sidebar.multiselect(
            columna,
            opciones,
            default=opciones
        )

        df = df[
            df[columna].isin(seleccion)
        ]


# Conservar los atributos de limpieza
df.attrs = df_limpio.attrs.copy()


if df.empty:

    st.warning("Los filtros no devolvieron registros.")

    st.stop()


# Actualizar variables después de los filtros
numericas = columnas_numericas(df)

categoricas = columnas_categoricas(df)


# ========================================
# IDENTIFICACIÓN DE LOS DATOS ACTUALES
# ========================================

try:

    datos_hash = (
        pd.util.hash_pandas_object(
            df,
            index=True
        ).values.tobytes()
    )

except (TypeError, ValueError):

    datos_hash = df.to_csv(
        index=True
    ).encode("utf-8")


firma = hashlib.sha256(
    archivo.name.encode("utf-8") + datos_hash
).hexdigest()


# ========================================
# VARIABLES GENERALES
# ========================================

figuras = []

metodo_correlacion_actual = "pearson"

clave_outliers = None

clave_clusters = None


# ========================================
# PESTAÑAS PRINCIPALES
# ========================================

(
    tab_resumen,
    tab_estadisticas,
    tab_relaciones,
    tab_outliers,
    tab_clusters,
    tab_insights,
    tab_reporte,
    tab_presentacion,
) = st.tabs(
    [
        "Resumen",
        "Estadísticas",
        "Relaciones",
        "Outliers",
        "Clustering",
        "Insights",
        "Reporte",
        "Presentación"
    ]
)


# ========================================
# PESTAÑA 1: RESUMEN
# ========================================

with tab_resumen:

    st.header("Resumen del dataset")

    a, b, c, d = st.columns(4)

    a.metric(
        "Registros originales",
        len(df_original)
    )

    b.metric(
        "Registros limpios",
        len(df_limpio)
    )

    c.metric(
        "Registros filtrados",
        len(df)
    )

    d.metric(
        "Variables",
        len(df.columns)
    )

    st.subheader("Vista previa")

    vista = st.radio(
        "Datos a mostrar",
        ["Filtrados", "Originales", "Limpios"],
        horizontal=True
    )

    opciones = {
        "Filtrados": df,
        "Originales": df_original,
        "Limpios": df_limpio
    }

    st.dataframe(
        opciones[vista].head(250),
        use_container_width=True
    )

    st.subheader("Tipos de variables")

    tipos = pd.DataFrame({
        "Variable": df.columns,
        "Tipo": df.dtypes.astype(str).values
    })

    st.dataframe(
        tipos,
        hide_index=True,
        use_container_width=True
    )


# ========================================
# PESTAÑA 2: ESTADÍSTICAS
# ========================================

with tab_estadisticas:

    st.header("Estadísticas descriptivas")

    if not numericas:

        st.info(
            "No existen variables numéricas disponibles."
        )

    else:

        st.dataframe(
            df[numericas].describe().T.round(3),
            use_container_width=True
        )

        columna = st.selectbox(
            "Seleccionar variable",
            numericas
        )

        bins = st.slider(
            "Intervalos del histograma",
            5,
            80,
            30
        )

        grupos = (
            ["Sin agrupar"]
            + [
                c for c in categoricas
                if df[c].nunique() <= 15
            ]
        )

        grupo = st.selectbox(
            "Agrupar boxplot",
            grupos
        )

        fig_hist = histograma(
            df,
            columna,
            bins
        )

        fig_box = boxplot(
            df,
            columna,
            None if grupo == "Sin agrupar" else grupo
        )

        izquierda, derecha = st.columns(2)

        izquierda.plotly_chart(
            fig_hist,
            use_container_width=True
        )

        derecha.plotly_chart(
            fig_box,
            use_container_width=True
        )

        figuras.extend([
            ("Histograma", fig_hist),
            ("Boxplot", fig_box)
        ])


# ========================================
# PESTAÑA 3: RELACIONES
# ========================================

with tab_relaciones:

    st.header("Relaciones entre variables")

    if len(numericas) < 2:

        st.info(
            "Se necesitan al menos dos variables numéricas."
        )

    else:

        metodo = st.radio(
            "Correlación",
            ["pearson", "spearman"],
            horizontal=True
        )

        metodo_correlacion_actual = metodo

        fig_heatmap = mapa_correlacion(
            df,
            metodo
        )

        st.plotly_chart(
            fig_heatmap,
            use_container_width=True
        )

        x = st.selectbox(
            "Variable X",
            numericas,
            key="rel_x"
        )

        y = st.selectbox(
            "Variable Y",
            numericas,
            index=1,
            key="rel_y"
        )

        color = st.selectbox(
            "Categoría para colorear",
            ["Sin color"] + categoricas
        )

        fig_dispersion = dispersion(
            df,
            x,
            y,
            None if color == "Sin color" else color
        )

        st.plotly_chart(
            fig_dispersion,
            use_container_width=True
        )

        figuras.extend([
            ("Correlaciones", fig_heatmap),
            ("Dispersión", fig_dispersion)
        ])


# ========================================
# PESTAÑA 4: OUTLIERS - DYLAN
# ========================================

with tab_outliers:

    st.header("Detección de outliers")

    if not numericas:

        st.info("No hay variables numéricas.")

    else:

        with st.form("form_outliers"):

            metodo_outliers = st.selectbox(
                "Método",
                ["iqr", "zscore", "isolation_forest"]
            )

            columnas_outliers = st.multiselect(
                "Variables",
                numericas,
                default=numericas[:3]
            )

            umbral_z = st.number_input(
                "Umbral Z",
                min_value=0.1,
                value=3.0
            )

            factor_iqr = st.number_input(
                "Factor IQR",
                min_value=0.1,
                value=1.5
            )

            contaminacion = st.slider(
                "Contaminación",
                0.01,
                0.50,
                0.05
            )

            ejecutar_outliers = st.form_submit_button(
                "Detectar outliers"
            )


        clave_outliers = repr((
            firma,
            metodo_outliers,
            columnas_outliers,
            umbral_z,
            factor_iqr,
            contaminacion
        ))


        if ejecutar_outliers:

            try:

                if not columnas_outliers:

                    raise ValueError(
                        "Seleccioná al menos una variable."
                    )

                # Algoritmo original de Dylan
                _, resultado = detectar_outliers(
                    df,
                    metodo=metodo_outliers,
                    columnas=columnas_outliers,
                    z_umbral=umbral_z,
                    iqr_factor=factor_iqr,
                    contaminacion=contaminacion
                )

                st.session_state["outliers"] = (
                    clave_outliers,
                    resultado
                )

            except Exception as error:

                st.error(
                    f"No se pudieron detectar los outliers: {error}"
                )


        guardado = st.session_state.get("outliers")


        if (
            guardado is not None
            and guardado[0] == clave_outliers
        ):

            resultado = guardado[1]

            a, b = st.columns(2)

            a.metric(
                "Outliers",
                resultado["outliers"]
            )

            b.metric(
                "Porcentaje",
                f"{resultado['porcentaje']:.2f}%"
            )

            indices = resultado["indices_outliers"]


            # Gráfico de outliers
            if len(numericas) >= 2:

                x = st.selectbox(
                    "Eje X",
                    numericas,
                    key="out_x"
                )

                y = st.selectbox(
                    "Eje Y",
                    numericas,
                    index=1,
                    key="out_y"
                )

                fig = grafico_outliers(
                    df,
                    x,
                    y,
                    indices
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                figuras.append(
                    ("Outliers", fig)
                )


            # Mostrar registros atípicos
            st.subheader("Registros identificados")

            atipicos = df.loc[
                df.index.isin(indices)
            ]

            st.dataframe(
                atipicos,
                use_container_width=True
            )


            # Descargar datos sin outliers
            sin_outliers = df.loc[
                ~df.index.isin(indices)
            ]

            st.download_button(
                "Descargar datos sin outliers",
                data=sin_outliers.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="sin_outliers.csv",
                mime="text/csv"
            )


# ========================================
# PESTAÑA 5: CLUSTERING - DYLAN
# ========================================

with tab_clusters:

    st.header("Análisis de clustering")

    if not numericas:

        st.info("No hay variables numéricas.")

    else:

        with st.form("form_clustering"):

            algoritmo = st.selectbox(
                "Algoritmo",
                ["kmeans", "dbscan"]
            )

            columnas_clusters = st.multiselect(
                "Variables para clustering",
                numericas,
                default=numericas[:3]
            )

            max_k = st.slider(
                "Máximo número de clusters",
                2,
                12,
                8
            )

            eps = st.number_input(
                "Epsilon DBSCAN",
                min_value=0.1,
                value=1.2
            )

            min_samples = st.number_input(
                "Mínimo de muestras",
                min_value=1,
                value=5
            )

            ejecutar_clusters = st.form_submit_button(
                "Ejecutar clustering"
            )


        clave_clusters = repr((
            firma,
            algoritmo,
            columnas_clusters,
            max_k,
            eps,
            min_samples
        ))


        if ejecutar_clusters:

            try:

                if not columnas_clusters:

                    raise ValueError(
                        "Seleccioná al menos una variable."
                    )


                if algoritmo == "kmeans":

                    # Algoritmo original de Dylan
                    asignados, info = clustering_kmeans(
                        df,
                        columnas=columnas_clusters,
                        max_clusters=max_k
                    )

                else:

                    # Algoritmo original de Dylan
                    asignados, info = clustering_dbscan(
                        df,
                        columnas=columnas_clusters,
                        eps=eps,
                        min_samples=int(min_samples)
                    )


                st.session_state["clusters"] = (
                    clave_clusters,
                    asignados,
                    info
                )


            except Exception as error:

                st.error(
                    f"No se pudo ejecutar el clustering: {error}"
                )


        guardado = st.session_state.get("clusters")


        if (
            guardado is not None
            and guardado[0] == clave_clusters
        ):

            asignados = guardado[1]

            info = guardado[2]

            st.subheader("Perfil de cada cluster")

            st.dataframe(
                info["perfiles"],
                use_container_width=True
            )


            if algoritmo == "kmeans":

                st.metric(
                    "K óptimo",
                    info["k_optimo"]
                )

                st.metric(
                    "Silhouette",
                    info["silhouette"]
                )

                fig_k = grafico_silhouette(
                    info["puntajes_por_k"]
                )

                st.plotly_chart(
                    fig_k,
                    use_container_width=True
                )

                figuras.append(
                    ("Silhouette", fig_k)
                )


            else:

                st.metric(
                    "Clusters detectados",
                    info["numero_clusters"]
                )

                st.metric(
                    "Registros de ruido",
                    info["registros_ruido"]
                )


            # Gráfico de clusters
            if len(numericas) >= 2:

                x = st.selectbox(
                    "Variable X",
                    numericas,
                    key="cluster_x"
                )

                y = st.selectbox(
                    "Variable Y",
                    numericas,
                    index=1,
                    key="cluster_y"
                )

                fig = grafico_clusters(
                    asignados,
                    x,
                    y
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                figuras.append(
                    ("Clusters", fig)
                )


            # Descargar resultados
            st.download_button(
                "Descargar clusters",
                data=asignados.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="clusters.csv",
                mime="text/csv"
            )


# ========================================
# RESULTADOS ACTUALES DE MACHINE LEARNING
# ========================================

outlier_actual = None

guardado_outlier = st.session_state.get("outliers")

if (
    guardado_outlier is not None
    and clave_outliers is not None
    and guardado_outlier[0] == clave_outliers
):

    outlier_actual = guardado_outlier[1]


cluster_actual = None

guardado_cluster = st.session_state.get("clusters")

if (
    guardado_cluster is not None
    and clave_clusters is not None
    and guardado_cluster[0] == clave_clusters
):

    cluster_actual = guardado_cluster[2]


# ========================================
# PESTAÑA 6: INSIGHTS
# ========================================

try:

    insights = generar_insights(
        df,
        outliers=outlier_actual,
        clustering=cluster_actual,
        metodo_correlacion=metodo_correlacion_actual
    )

except Exception as error:

    insights = []

    st.error(
        f"No se pudieron generar los insights: {error}"
    )


with tab_insights:

    st.header("Insights - Conclusiones automáticas")

    st.write(
        "El sistema convierte los resultados estadísticos y de "
        "Machine Learning en conclusiones priorizadas."
    )

    if not insights:

        st.info(
            "No hay suficientes resultados para generar conclusiones."
        )

    else:

        for item in insights:

            prioridad = item.get(
                "prioridad",
                4
            )

            etiquetas = {
                1: "Alta",
                2: "Media",
                3: "Baja",
                4: "Informativa"
            }

            etiqueta = etiquetas.get(
                prioridad,
                "Informativa"
            )

            with st.container(border=True):

                st.markdown(
                    f"**Prioridad {prioridad} - {etiqueta}**"
                )

                st.markdown(
                    f"**{item.get('categoria', 'General')}**"
                )

                st.write(
                    item.get("texto", "")
                )

                if item.get("evidencia"):

                    st.caption(
                        item["evidencia"]
                    )


# ========================================
# PESTAÑA 7: EXPORTER - REPORTES
# ========================================

with tab_reporte:

    st.header("Exporter - Reportes descargables")

    st.write(
        "Descarga los datos y resultados del análisis en diferentes formatos."
    )


    # ------------------------------------
    # EXPORTACIÓN CSV
    # ------------------------------------

    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "Descargar datos filtrados (CSV)",
        data=csv,
        file_name="datos_filtrados.csv",
        mime="text/csv"
    )


    # ------------------------------------
    # EXPORTACIÓN HTML
    # ------------------------------------

    try:

        html = reporte_html(
            archivo.name,
            df,
            figuras,
            insights,
            outlier_actual,
            cluster_actual
        )

        st.download_button(
            "Descargar reporte completo (HTML)",
            data=html,
            file_name="reporte_aquino.html",
            mime="text/html"
        )

    except Exception as error:

        st.error(
            f"No se pudo generar el reporte HTML: {error}"
        )


    # ------------------------------------
    # EXPORTACIÓN PDF
    # ------------------------------------

    try:

        pdf = reporte_pdf(
            archivo.name,
            df,
            figuras,
            insights,
            outlier_actual,
            cluster_actual
        )

        if pdf:

            st.download_button(
                "Descargar reporte completo (PDF)",
                data=pdf,
                file_name="reporte_aquino.pdf",
                mime="application/pdf"
            )

        else:

            st.warning(
                "No se pudo generar el contenido del PDF."
            )

    except Exception as error:

        st.warning(
            f"No se pudo generar el PDF: {error}"
        )


# ========================================
# PESTAÑA 8: PRESENTATION
# ========================================

with tab_presentacion:

    st.header("Presentation - Presentación final")

    st.write(
        "Genera una presentación PowerPoint con el resumen, "
        "los insights priorizados, los resultados de Machine Learning "
        "y las recomendaciones."
    )

    st.subheader("Resumen de la presentación")

    a, b, c = st.columns(3)

    a.metric(
        "Registros analizados",
        len(df)
    )

    b.metric(
        "Variables",
        len(df.columns)
    )

    c.metric(
        "Insights generados",
        len(insights)
    )


    # ------------------------------------
    # GENERACIÓN DE POWERPOINT
    # ------------------------------------

    try:

        pptx = presentacion_pptx(
            archivo.name,
            df,
            insights,
            outlier_actual,
            cluster_actual,
            figuras
        )

        st.download_button(
            "Descargar presentación PowerPoint",
            data=pptx,
            file_name="presentacion_final_aquino.pptx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "presentationml.presentation"
            )
        )

    except Exception as error:

        st.error(
            f"No se pudo generar la presentación: {error}"
        )
