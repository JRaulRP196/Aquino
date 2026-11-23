from datetime import datetime
from html import escape


def reporte_html(nombre, datos, figuras):
    """Genera un reporte HTML con los gráficos del análisis."""

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")

    tabla = datos.head(100).to_html(index=False, escape=True, border=0)

    secciones = []

    for indice, (titulo, figura) in enumerate(figuras):
        html_grafico = figura.to_html(full_html=False, include_plotlyjs=(indice == 0))

        secciones.append(f"<section><h2>{escape(titulo)}</h2>{html_grafico}</section>")

    if not secciones:
        secciones.append("<p>No se generaron gráficos.</p>")

    pagina = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="utf-8">
        <title>Reporte Aquino</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 40px auto;
                max-width: 1100px;
                color: #17202a;
            }}

            section {{
                margin: 30px 0;
            }}

            table {{
                border-collapse: collapse;
                width: 100%;
            }}

            td, th {{
                border: 1px solid #ddd;
                padding: 8px;
            }}

            th {{
                background: #e9eef5;
            }}
        </style>
    </head>

    <body>
        <h1>Aquino - Reporte de análisis</h1>

        <p>Archivo: {escape(nombre)}</p>
        <p>Generado: {fecha}</p>

        <p>Registros analizados: {len(datos)}</p>
        <p>Variables: {len(datos.columns)}</p>

        {"".join(secciones)}

        <h2>Vista previa de datos</h2>
        {tabla}
    </body>
    </html>
    """

    return pagina.encode("utf-8")
