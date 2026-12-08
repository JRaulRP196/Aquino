
import pandas as pd


def _columnas_numericas_validas(df):
    """Obtiene variables numéricas sin incluir identificadores ni constantes."""

    identificadoras = set(df.attrs.get("identificadoras", []))
    categoricas_codificadas = set(df.attrs.get("categoricas", []))

    columnas = []

    for columna in df.select_dtypes(include="number").columns:
        if columna in identificadoras or columna in categoricas_codificadas:
            continue

        nombre = str(columna).lower()

        if nombre == "id" or nombre.startswith("id_") or nombre.endswith("_id"):
            continue

        if df[columna].nunique(dropna=True) > 1:
            columnas.append(columna)

    return columnas


def _insights_correlaciones(df, metodo="pearson"):
    """Busca relaciones fuertes entre variables numéricas."""

    hallazgos = []
    columnas = _columnas_numericas_validas(df)

    if len(columnas) < 2:
        return hallazgos

    matriz = df[columnas].corr(method=metodo)

    for i, columna_x in enumerate(columnas):
        for columna_y in columnas[i + 1:]:

            valor = matriz.loc[columna_x, columna_y]

            if pd.isna(valor):
                continue

            valor = float(valor)

            if abs(valor) >= 0.85:
                prioridad = 1
                intensidad = "muy fuerte"

            elif abs(valor) >= 0.70:
                prioridad = 2
                intensidad = "fuerte"

            elif abs(valor) >= 0.50:
                prioridad = 3
                intensidad = "moderada"

            else:
                continue

            direccion = (
                "positiva" if valor > 0 else "negativa"
            )

            texto = (
                f"Se identificó una relación {intensidad} "
                f"{direccion} entre {columna_x} y {columna_y}, "
                f"con un coeficiente de {metodo} r={valor:.2f}."
            )

            hallazgos.append({
                "prioridad": prioridad,
                "categoria": "Correlación",
                "texto": texto,
                "evidencia": (
                    f"{columna_x} / {columna_y}: "
                    f"{metodo} = {valor:.4f}"
                )
            })

    return hallazgos


def _insights_eta2(df):
    """
    Analiza relaciones entre variables categóricas y numéricas.
    Trabaja con las categorías originales del DataFrame.
    """

    hallazgos = []

    columnas_numericas = _columnas_numericas_validas(df)

    columnas_categoricas = df.select_dtypes(
        include=["object", "string", "category", "bool"]
    ).columns.tolist()

    for categoria in columnas_categoricas:

        for numerica in columnas_numericas:

            temporal = df[[categoria, numerica]].dropna()

            if len(temporal) < 3:
                continue

            if temporal[categoria].nunique() < 2:
                continue

            media_total = temporal[numerica].mean()

            suma_total = (
                (temporal[numerica] - media_total) ** 2
            ).sum()

            if suma_total == 0:
                continue

            suma_grupos = 0

            for _, grupo in temporal.groupby(categoria, observed=True):
                suma_grupos += (
                    len(grupo) * (grupo[numerica].mean() - media_total) ** 2
                )

            eta2 = suma_grupos / suma_total

            if pd.isna(eta2):
                continue

            eta2 = float(eta2)

            if eta2 >= 0.70:
                prioridad = 1
                intensidad = "muy fuerte"

            elif eta2 >= 0.50:
                prioridad = 2
                intensidad = "fuerte"

            else:
                continue

            hallazgos.append({
                "prioridad": prioridad,
                "categoria": "Relación categórica",
                "texto": (
                    f"La variable {categoria} presenta una relación "
                    f"{intensidad} con {numerica}."
                ),
                "evidencia": (
                    f"Eta cuadrado = {eta2:.3f}. "
                    f"Grupos analizados: {temporal[categoria].nunique()}."
                )
            })

    return hallazgos


def _insights_outliers(outliers):
    """Convierte el reporte de outliers en una conclusión."""

    if not isinstance(outliers, dict):
        return []

    cantidad = outliers.get("outliers", 0)
    porcentaje = outliers.get("porcentaje", 0)
    metodo = outliers.get("metodo", "método seleccionado")

    try:
        cantidad = int(cantidad)
        porcentaje = float(porcentaje)
    except (TypeError, ValueError):
        return []

    if cantidad == 0:
        texto = "No se detectaron registros atípicos en los datos analizados."
        prioridad = 4

    elif porcentaje >= 15:
        texto = (
            f"Se detectaron {cantidad} registros atípicos, "
            f"equivalentes al {porcentaje:.2f}% de los datos. "
            "Se recomienda revisar su impacto antes de continuar."
        )
        prioridad = 1

    elif porcentaje >= 5:
        texto = (
            f"Se identificaron {cantidad} registros atípicos "
            f"({porcentaje:.2f}%). Conviene revisar estos registros."
        )
        prioridad = 2

    else:
        texto = (
            f"Se detectaron {cantidad} registros atípicos "
            f"({porcentaje:.2f}%)."
        )
        prioridad = 3

    return [{
        "prioridad": prioridad,
        "categoria": "Valores atípicos",
        "texto": texto,
        "evidencia": f"Método utilizado: {metodo}."
    }]


def _insights_clustering(clustering):
    """Genera conclusiones a partir del resultado de clustering."""

    if not isinstance(clustering, dict):
        return []

    metodo = clustering.get("metodo", "Clustering")

    if clustering.get("k_optimo") is not None:
        grupos = clustering["k_optimo"]

    elif clustering.get("numero_clusters") is not None:
        grupos = clustering["numero_clusters"]

    else:
        perfiles = clustering.get("perfiles")

        if isinstance(perfiles, pd.DataFrame) and "cluster" in perfiles.columns:
            grupos = perfiles.loc[
                perfiles["cluster"] != -1, "cluster"
            ].nunique()
        else:
            grupos = 0

    try:
        grupos = int(grupos)
    except (TypeError, ValueError):
        return []

    silhouette = clustering.get("silhouette")

    hallazgos = []

    if grupos == 0:
        texto = (
            "No se identificaron agrupaciones válidas en los datos. "
            "Se recomienda revisar los parámetros del algoritmo."
        )
        prioridad = 2

    else:
        texto = (
            f"Se detectaron {grupos} agrupaciones mediante {metodo}. "
            "Se recomienda analizar sus perfiles para identificar "
            "diferencias entre los grupos."
        )
        prioridad = 2

    evidencia = f"Algoritmo utilizado: {metodo}."

    if silhouette is not None:
        try:
            valor = float(silhouette)
            evidencia += f" Silhouette: {valor:.3f}."

            if valor >= 0.70:
                evidencia += " La separación de los grupos es alta."
            elif valor >= 0.50:
                evidencia += " La separación de los grupos es razonable."
            elif valor >= 0:
                evidencia += " La separación de los grupos es débil."
            else:
                evidencia += " El resultado requiere revisión."
        except (TypeError, ValueError):
            pass

    hallazgos.append({
        "prioridad": prioridad,
        "categoria": "Clustering",
        "texto": texto,
        "evidencia": evidencia
    })

    ruido = clustering.get("registros_ruido", 0)

    try:
        ruido = int(ruido)
    except (TypeError, ValueError):
        ruido = 0

    if ruido > 0:
        hallazgos.append({
            "prioridad": 2,
            "categoria": "Ruido en clustering",
            "texto": (
                f"El algoritmo identificó {ruido} registros "
                "que no pertenecen a ningún grupo."
            ),
            "evidencia": "Estos registros están etiquetados como ruido."
        })

    return hallazgos


def generar_insights(
    df,
    outliers=None,
    clustering=None,
    metodo_correlacion="pearson"
):
    """
    Genera conclusiones automáticas a partir de los resultados disponibles.

    Retorna una lista de diccionarios con:
    prioridad, categoria, texto y evidencia.
    """

    if df is None or df.empty:
        return []

    insights = []

    metodo = str(metodo_correlacion).lower()

    if metodo not in ("pearson", "spearman"):
        metodo = "pearson"

    insights.extend(
        _insights_correlaciones(df, metodo)
    )

    insights.extend(
        _insights_eta2(df)
    )

    insights.extend(
        _insights_outliers(outliers)
    )

    insights.extend(
        _insights_clustering(clustering)
    )

    insights.sort(
        key=lambda item: item["prioridad"]
    )

    return insights
