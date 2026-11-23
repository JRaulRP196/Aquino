
from io import BytesIO
from datetime import datetime


def presentacion_pptx(
    nombre,
    datos,
    insights=None,
    outliers=None,
    clustering=None,
    figuras=None
):
    """Genera una presentación PowerPoint con los resultados de Aquino."""

    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt

    except ImportError as error:
        raise RuntimeError(
            "Falta python-pptx. Instalalo con: pip install python-pptx"
        ) from error

    presentacion = Presentation()

    presentacion.core_properties.title = (
        "Aquino - Presentación de resultados"
    )
    presentacion.core_properties.author = "Equipo Aquino"
    presentacion.core_properties.subject = (
        "Análisis exploratorio de datos"
    )

    # ========================================
    # FUNCIONES AUXILIARES
    # ========================================

    def crear_titulo(slide, texto, subtitulo=None):

        caja = slide.shapes.add_textbox(
            Inches(0.7),
            Inches(0.4),
            Inches(8.6),
            Inches(0.8)
        )

        parrafo = caja.text_frame.paragraphs[0]
        parrafo.text = str(texto)
        parrafo.font.size = Pt(30)
        parrafo.font.bold = True

        if subtitulo:

            caja_subtitulo = slide.shapes.add_textbox(
                Inches(0.7),
                Inches(1.25),
                Inches(8.6),
                Inches(0.6)
            )

            p = caja_subtitulo.text_frame.paragraphs[0]
            p.text = str(subtitulo)
            p.font.size = Pt(17)

    def crear_slide_lista(titulo, lineas):

        slide = presentacion.slides.add_slide(
            presentacion.slide_layouts[6]
        )

        crear_titulo(slide, titulo)

        caja = slide.shapes.add_textbox(
            Inches(0.9),
            Inches(1.5),
            Inches(8.2),
            Inches(5.3)
        )

        marco = caja.text_frame
        marco.word_wrap = True

        if not lineas:
            lineas = ["No hay información disponible."]

        for indice, linea in enumerate(lineas):

            parrafo = (
                marco.paragraphs[0]
                if indice == 0
                else marco.add_paragraph()
            )

            parrafo.text = str(linea)
            parrafo.font.size = Pt(19)
            parrafo.space_after = Pt(14)

        return slide

    # ========================================
    # PORTADA
    # ========================================

    portada = presentacion.slides.add_slide(
        presentacion.slide_layouts[6]
    )

    crear_titulo(
        portada,
        "AQUINO",
        "Presentación final - Análisis de datos"
    )

    # ========================================
    # INFORMACIÓN DEL ARCHIVO
    # ========================================

    crear_slide_lista(
        "Resumen del análisis",
        [
            f"Archivo analizado: {nombre}",
            f"Registros: {len(datos):,}",
            f"Variables: {len(datos.columns)}",
            (
                "Fecha de generación: "
                f"{datetime.now().strftime('%d/%m/%Y %H:%M')}"
            )
        ]
    )

    # ========================================
    # INSIGHTS
    # ========================================

    lineas = []

    for item in (insights or [])[:8]:

        if isinstance(item, dict):

            prioridad = item.get("prioridad", "N/D")
            categoria = item.get("categoria", "General")
            texto = item.get("texto", "")
            evidencia = item.get("evidencia", "")

            linea = (
                f"Prioridad {prioridad} - {categoria}: {texto}"
            )

            if evidencia:
                linea += f" Evidencia: {evidencia}"

            lineas.append(linea)

        else:
            lineas.append(str(item))

    if not lineas:
        lineas.append("No se generaron insights.")

    crear_slide_lista(
        "Hallazgos principales",
        lineas
    )

    # ========================================
    # OUTLIERS
    # ========================================

    lineas_outliers = []

    if isinstance(outliers, dict):

        lineas_outliers.append(
            f"Registros atípicos: {outliers.get('outliers', 0)}"
        )

        lineas_outliers.append(
            f"Porcentaje: {outliers.get('porcentaje', 0)}%"
        )

        lineas_outliers.append(
            f"Método: {outliers.get('metodo', 'No especificado')}"
        )

    else:
        lineas_outliers.append(
            "No se ejecutó la detección de valores atípicos."
        )

    crear_slide_lista(
        "Detección de valores atípicos",
        lineas_outliers
    )

    # ========================================
    # CLUSTERING
    # ========================================

    lineas_clusters = []

    if isinstance(clustering, dict):

        metodo = clustering.get("metodo", "No especificado")

        if clustering.get("k_optimo") is not None:
            grupos = clustering["k_optimo"]
        else:
            grupos = clustering.get("numero_clusters", 0)

        lineas_clusters.append(
            f"Algoritmo: {metodo}"
        )

        lineas_clusters.append(
            f"Agrupaciones detectadas: {grupos}"
        )

        silhouette = clustering.get("silhouette")

        if silhouette is not None:
            lineas_clusters.append(
                f"Coeficiente Silhouette: {silhouette}"
            )

        ruido = clustering.get("registros_ruido")

        if ruido is not None:
            lineas_clusters.append(
                f"Registros identificados como ruido: {ruido}"
            )

    else:
        lineas_clusters.append(
            "No se ejecutó el análisis de clustering."
        )

    crear_slide_lista(
        "Resultados de clustering",
        lineas_clusters
    )

    # ========================================
    # CONCLUSIONES
    # ========================================

    crear_slide_lista(
        "Conclusiones y recomendaciones",
        [
            "Analizar primero los hallazgos de prioridad alta.",

            "Investigar los registros atípicos antes de excluirlos.",

            "Interpretar las correlaciones como asociaciones, "
            "no como relaciones de causalidad.",

            "Revisar los perfiles de los grupos detectados.",

            "Actualizar los análisis cuando se incorporen "
            "nuevos datos."
        ]
    )

    # ========================================
    # GRÁFICOS
    # ========================================

    for titulo, figura in (figuras or [])[:5]:

        if figura is None:
            continue

        try:
            imagen = figura.to_image(
                format="png",
                width=1100,
                height=650,
                scale=1
            )

            slide = presentacion.slides.add_slide(
                presentacion.slide_layouts[6]
            )

            crear_titulo(slide, titulo)

            slide.shapes.add_picture(
                BytesIO(imagen),
                Inches(0.7),
                Inches(1.4),
                width=Inches(8.6)
            )

        except Exception:
            # Un gráfico que no pueda exportarse no detiene el PPTX.
            continue

    # ========================================
    # GUARDAR PRESENTACIÓN
    # ========================================

    salida = BytesIO()

    presentacion.save(salida)

    salida.seek(0)

    return salida.getvalue()
