from tkinter import Tk, filedialog
from pathlib import Path
from Analyzer.loader import leerArchivo
from Analyzer.cleaner import limpieza_general, tratamiento_variables
from Analyzer.stats import estadisticas_descriptivas, matriz_correlacion, eta2
from Analyzer.machine_learning import ejecutar_analisis_ml

while True:
    menu = """
    ---- OPCIONES ----
    1. Analizar archivo
    2. Salir
    DIGITA UNA OPCIÓN VÁLIDA: """

    try:
        opt = int(input(menu))

        match opt:
            case 1:
                raiz = Tk()
                raiz.withdraw()
                try:
                    ruta = filedialog.askopenfilename(
                        title="Elegí un archivo",
                        filetypes=[("CSV", "*.csv"), ("Excel", "*.xlsx")]
                    )
                finally:
                    raiz.destroy()

                if ruta:
                    path = Path(ruta)
                    df = leerArchivo(path)
                    df = limpieza_general(df)
                    print(df)
                    estadisticas_descriptivas(df)

                    # Conservamos los datos originales para el perfil de clústeres.
                    df_ml = df.copy()
                    df_ml.attrs = df.attrs.copy()

                    # Análisis estadístico ya implementado por el equipo.
                    df = tratamiento_variables(df)
                    eta2(df)
                    matriz_correlacion(df)

                    # Nuevo módulo opcional: IA / Machine Learning.
                    respuesta = input("\n¿Ejecutar Machine Learning? (s/n): ").strip().lower()
                    if respuesta == "s":
                        ejecutar_analisis_ml(df_ml)

            case 2:
                break

            case _:
                print("Opción no válida")

    except ValueError:
        print("La opción solo acepta números")
