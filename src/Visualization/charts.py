import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def columnas_numericas(df):
    """Obtiene variables numéricas, excluyendo identificadores."""
    excluidas = set(df.attrs.get("identificadoras", []))
    excluidas.update(df.attrs.get("categoricas", []))

    return [
        col
        for col in df.select_dtypes(include="number").columns
        if col not in excluidas
        and str(col).lower() != "id"
        and not str(col).lower().startswith("id_")
        and not str(col).lower().endswith("_id")
        and df[col].nunique(dropna=True) > 1
    ]


def columnas_categoricas(df):
    """Obtiene las columnas con categorías."""
    return df.select_dtypes(
        include=["object", "string", "category", "bool"]
    ).columns.tolist()


# ----------------------------------------
# HISTOGRAMAS
# ----------------------------------------


def histograma(df, columna, bins=30):
    """Visualiza la distribución de una variable numérica."""
    fig = px.histogram(
        df,
        x=columna,
        nbins=bins,
        title=f"Distribución de {columna}",
        labels={columna: columna, "count": "Frecuencia"},
    )

    fig.update_layout(bargap=0.05, yaxis_title="Frecuencia")

    return fig


# ----------------------------------------
# BOXPLOTS
# ----------------------------------------


def boxplot(df, columna, grupo=None):
    """Visualiza mediana, cuartiles y valores atípicos."""
    fig = px.box(
        df, x=grupo, y=columna, points="outliers", title=f"Diagrama de caja: {columna}"
    )

    return fig


# ----------------------------------------
# DISPERSIÓN
# ----------------------------------------


def dispersion(df, x, y, color=None):
    """Visualiza la relación entre dos variables."""
    fig = px.scatter(
        df, x=x, y=y, color=color, opacity=0.75, title=f"Relación entre {x} y {y}"
    )

    return fig


# ----------------------------------------
# HEATMAP DE CORRELACIONES
# ----------------------------------------


def mapa_correlacion(df, metodo="pearson"):
    """Genera un heatmap Pearson o Spearman."""
    columnas = columnas_numericas(df)

    if len(columnas) < 2:
        raise ValueError("Se necesitan al menos dos variables numéricas.")

    matriz = df[columnas].corr(method=metodo)

    fig = px.imshow(
        matriz,
        text_auto=".2f",
        zmin=-1,
        zmax=1,
        color_continuous_scale="RdBu_r",
        aspect="auto",
        title=f"Matriz de correlación {metodo.title()}",
    )

    return fig


# ----------------------------------------
# OUTLIERS - RESULTADOS DE DYLAN
# ----------------------------------------


def grafico_outliers(df, x, y, indices_outliers):
    """Distingue valores normales y atípicos."""

    datos = df[list(dict.fromkeys([x, y]))].copy()
    indices = set(indices_outliers)

    datos["Estado"] = ["Atípico" if i in indices else "Normal" for i in df.index]

    fig = px.scatter(
        datos,
        x=x,
        y=y,
        color="Estado",
        opacity=0.8,
        category_orders={"Estado": ["Normal", "Atípico"]},
        title="Detección de valores atípicos",
    )

    return fig


# ----------------------------------------
# CLUSTERING - RESULTADOS DE DYLAN
# ----------------------------------------


def grafico_clusters(df, x, y, etiqueta="cluster_ml"):
    """Grafica los grupos generados por K-Means o DBSCAN."""

    datos = df[list(dict.fromkeys([x, y, etiqueta]))].copy()

    datos["Grupo"] = datos[etiqueta].map(
        lambda valor: "Ruido (-1)" if valor == -1 else f"Cluster {valor}"
    )

    fig = px.scatter(
        datos, x=x, y=y, color="Grupo", opacity=0.8, title="Agrupaciones detectadas"
    )

    return fig


# ----------------------------------------
# SELECCIÓN AUTOMÁTICA DE K
# ----------------------------------------


def grafico_silhouette(puntajes):
    """Muestra la calidad de los valores de k evaluados."""

    datos = pd.DataFrame(
        {"k": list(puntajes.keys()), "Silhouette": list(puntajes.values())}
    )

    datos["k"] = datos["k"].astype(str)

    fig = px.bar(datos, x="k", y="Silhouette", title="Selección automática de K")

    return fig
