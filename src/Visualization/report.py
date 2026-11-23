
from datetime import datetime
from html import escape


def reporte_html(
    nombre,
    datos,
    figuras,
    insights=None,
    outliers=None,
    clustering=None
):
    """Genera un reporte HTML con resultados, conclusiones y gráficos."""

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    tabla = datos.head(100).to_html(
        index=False,
        escape=True,
        border=0
    )

    # ========================================
    # INSIGHTS
    # ========================================

    hallazgos = []

    for item in (insights or []):

        prioridad = escape(str(item.get("prioridad", "N/D")))
        categoria = escape(str(item.get("categoria", "General")))
        texto = escape(str(item.get("texto", "")))
        evidencia = escape(str(item.get("evidencia", "")))

        hallazgos.append(
            f"""
            <li>
                <strong>Prioridad {prioridad} - {categoria}</strong>
                <p>{texto}</p>
                <small>{evidencia}</small>
            </li>
            """
        )

    if not hallazgos:
        hallazgos.append(
            "<li>No hay conclusiones disponibles.</li>"
        )

    # ========================================
    # OUTLIERS
    # ========================================

    resultados_ml = []

    if isinstance(outliers, dict):

        resultados_ml.append(
            f"""
            <p>
                <strong>Outliers detectados:</strong>
                {int(outliers.get("outliers", 0))}
                ({float(outliers.get("porcentaje", 0)):.2f}%).
                Método: {escape(str(outliers.get("metodo", "N/D")))}.
            </p>
            """
        )

    # ========================================
    # CLUSTERING
    # ========================================

    if isinstance(clustering, dict):

        metodo = escape(str(clustering.get("metodo", "N/D")))

        if clustering.get("k_optimo") is not None:
            grupos = clustering["k_optimo"]
        else:
            grupos = clustering.get("numero_clusters", 0)

        silhouette = clustering.get("silhouette")

        if silhouette is None:
            silhouette_texto = "No disponible"
        else:
            try:
                silhouette_texto = f"{float(silhouette):.3f}"
            except (TypeError, ValueError):
                silhouette_texto = escape(str(silhouette))

        resultados_ml.append(
            f"""
            <p>
                <strong>Clustering:</strong> {escape(str(grupos))} grupos.
                Método: {metodo}.
                Silhouette: {silhouette_texto}.
            </p>
            """
        )

    if not resultados_ml:
        resultados_ml.append(
            "<p>No se ejecutaron análisis de Machine Learning.</p>"
        )

    # ========================================
    # GRÁFICOS
    # ========================================

    secciones = []

    for indice, (titulo, figura) in enumerate(figuras or []):

        if figura is None:
            continue

        try:
            grafico = figura.to_html(
                full_html=False,
                include_plotlyjs=(len(secciones) == 0)
            )

            secciones.append(
                f"""
                <section>
                    <h2>{escape(str(titulo))}</h2>
                    {grafico}
                </section>
                """
            )

        except Exception:
            continue

    if not secciones:
        secciones.append(
            "<p>No se generaron gráficos en esta sesión.</p>"
        )

    # ========================================
    # HTML FINAL
    # ========================================

    pagina = f"""
    <!DOCTYPE html>
    <html lang="es">

    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">

        <title>Aquino - Reporte de análisis</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 35px auto;
                max-width: 1100px;
                padding: 0 22px;
                color: #202938;
                line-height: 1.5;
            }}

            h1, h2 {{
                color: #243b53;
            }}

            h1 {{
                border-bottom: 3px solid #486581;
                padding-bottom: 12px;
            }}

            section {{
                margin: 30px 0;
                page-break-inside: avoid;
            }}

            table {{
                border-collapse: collapse;
                width: 100%;
                font-size: 12px;
            }}

            td, th {{
                border: 1px solid #ddd;
                padding: 7px;
            }}

            th {{
                background: #e9eef5;
            }}

            li {{
                margin: 15px 0;
            }}

            small {{
                color: #52606d;
            }}

            .resumen {{
                background: #f3f6f9;
                padding: 15px;
                border-radius: 8px;
            }}

            @media print {{
                body {{
                    margin: 12mm;
                }}
            }}
        </style>
    </head>

    <body>

        <h1>Aquino - Reporte de análisis</h1>

        <div class="resumen">
            <p><strong>Archivo:</strong> {escape(str(nombre))}</p>
            <p><strong>Fecha:</strong> {fecha}</p>
            <p><strong>Registros:</strong> {len(datos)}</p>
            <p><strong>Variables:</strong> {len(datos.columns)}</p>
        </div>

        <h2>Conclusiones automáticas</h2>
        <ul>
            {"".join(hallazgos)}
        </ul>

        <h2>Resultados de Machine Learning</h2>
        {"".join(resultados_ml)}

        {"".join(secciones)}

        <h2>Vista previa de los datos</h2>
        <p>Se muestran como máximo los primeros 100 registros.</p>
        {tabla}

        <footer>
            <p>Reporte generado automáticamente por Aquino.</p>
        </footer>

    </body>
    </html>
    """

    return pagina.encode("utf-8")


def reporte_pdf(
    nombre,
    datos,
    figuras,
    insights=None,
    outliers=None,
    clustering=None
):
    """Convierte el reporte HTML a PDF usando WeasyPrint."""

    contenido_html = reporte_html(
        nombre,
        datos,
        figuras,
        insights,
        outliers,
        clustering
    )

    try:
        from weasyprint import HTML

    except ImportError as error:
        raise RuntimeError(
            "Falta WeasyPrint. Instalalo con: "
            "pip install weasyprint"
        ) from error

    try:
        return HTML(
            string=contenido_html.decode("utf-8")
        ).write_pdf()

    except Exception as error:
        raise RuntimeError(
            f"No fue posible generar el PDF: {error}"
        ) from error
