"""Análisis de anomalías y agrupamiento para el Analizador de Datos.

Trabaja con el DataFrame devuelto por limpieza_general (en escala original).
No modifica el DataFrame recibido.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def seleccionar_columnas(df, columnas=None):
    """Selecciona variables numéricas válidas, excluyendo IDs y etiquetas codificadas."""
    excluidas = set(df.attrs.get("identificadoras", []))
    excluidas.update(df.attrs.get("categoricas", []))
    candidatas = columnas if columnas is not None else df.select_dtypes(include="number").columns
    elegidas = []
    for col in candidatas:
        if col not in df.columns:
            raise ValueError(f"No existe la columna: {col}")
        if col in excluidas or not pd.api.types.is_numeric_dtype(df[col]):
            continue
        # Nunca tratar identificadores como características; respeta los metadatos.
        if str(col).lower() == "id" or str(col).lower().startswith("id_") or str(col).lower().endswith("_id"):
            continue
        valores = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        if valores.nunique(dropna=True) > 1:
            elegidas.append(col)
    if not elegidas:
        raise ValueError("No hay columnas numéricas variables para analizar (sin IDs ni constantes).")
    return elegidas


def preparar_variables(df, columnas=None):
    """Imputa nulos con mediana y aplica StandardScaler solo a variables elegidas."""
    elegidas = seleccionar_columnas(df, columnas)
    datos = df[elegidas].replace([np.inf, -np.inf], np.nan).astype(float)
    datos = datos.fillna(datos.median())
    if datos.isna().any().any():
        raise ValueError("Hay columnas numéricas sin datos suficientes.")
    escalados = pd.DataFrame(StandardScaler().fit_transform(datos), index=df.index, columns=elegidas)
    return escalados, elegidas


def detectar_outliers(df, metodo="iqr", eliminar=False, columnas=None,
                      z_umbral=3.0, iqr_factor=1.5, contaminacion=0.05):
    """Identifica filas atípicas por Z-score, IQR o Isolation Forest.

    Devuelve (df_resultado, reporte). Si eliminar=False, df_resultado es una copia
    sin cambios; el reporte incluye los índices de filas atípicas.
    """
    if df.empty:
        raise ValueError("No hay registros para analizar.")
    x, cols = preparar_variables(df, columnas)
    metodo = metodo.strip().lower().replace("-", "_").replace(" ", "_")
    valores = df[cols].replace([np.inf, -np.inf], np.nan).astype(float)
    valores = valores.fillna(valores.median())

    if metodo in ("zscore", "z_score", "z"):
        if z_umbral <= 0:
            raise ValueError("El umbral Z debe ser positivo.")
        mask = x.abs().gt(z_umbral).any(axis=1)
        nombre = "Z-score"
    elif metodo == "iqr":
        if iqr_factor <= 0:
            raise ValueError("El factor IQR debe ser positivo.")
        q1, q3 = valores.quantile(0.25), valores.quantile(0.75)
        rango = q3 - q1
        # Si IQR=0, cualquier observación fuera de Q1=Q3 es atípica.
        # Las categorías codificadas se excluyen antes en seleccionar_columnas.
        mask = ((valores.lt(q1 - iqr_factor * rango)) |
                (valores.gt(q3 + iqr_factor * rango))).any(axis=1)
        nombre = "IQR"
    elif metodo in ("isolation_forest", "isolationforest", "isoforest"):
        if not 0 < contaminacion <= 0.5:
            raise ValueError("La contaminación debe estar entre 0 y 0.5 (inclusive).")
        if len(x) < 3:
            raise ValueError("Isolation Forest requiere al menos 3 registros.")
        modelo = IsolationForest(contamination=contaminacion, random_state=42, n_estimators=100)
        mask = pd.Series(modelo.fit_predict(x) == -1, index=df.index)
        nombre = "Isolation Forest"
    else:
        raise ValueError("Método desconocido. Usa zscore, iqr o isolation_forest.")

    resultado = df.loc[~mask].copy() if eliminar else df.copy()
    resultado.attrs = df.attrs.copy()
    reporte = {
        "metodo": nombre,
        "filas_originales": len(df),
        "outliers": int(mask.sum()),
        "porcentaje": round(100 * float(mask.mean()), 2),
        "eliminados": int(mask.sum()) if eliminar else 0,
        "filas_finales": len(resultado),
        "indices_outliers": df.index[mask].tolist(),
        "columnas": cols,
    }
    return resultado, reporte


def _silhouette_seguro(x, etiquetas, ignorar_ruido=False):
    if ignorar_ruido:
        validos = etiquetas != -1
        x = x[validos]
        etiquetas = etiquetas[validos]
    n_grupos = len(set(etiquetas))
    if len(x) < 3 or not 2 <= n_grupos < len(x):
        return None
    try:
        # Muestreo: evita calcular todas las distancias en CSV grandes.
        valor = silhouette_score(x, etiquetas, sample_size=min(len(x), 1000), random_state=42)
        return round(float(valor), 4)
    except ValueError:
        return None


def perfilar_clusters(df, etiquetas, columnas):
    """Resume tamaños y diferencias principales frente a la media general."""
    datos = df[columnas].astype(float)
    global_media = datos.mean()
    desviacion = datos.std(ddof=0).replace(0, np.nan)
    etiquetas = pd.Series(etiquetas, index=df.index)
    perfiles = []
    for grupo in sorted(etiquetas.unique()):
        idx = etiquetas == grupo
        medias = datos.loc[idx].mean()
        if grupo == -1:
            descripcion = "Ruido: registros sin clúster asignado"
        else:
            diferencias = ((medias - global_media) / desviacion).dropna()
            principales = diferencias.abs().sort_values(ascending=False).head(3).index
            fragmentos = [f"{col}: {'alto' if diferencias[col] > 0 else 'bajo'} "
                          f"(media {medias[col]:.2f})" for col in principales if abs(diferencias[col]) >= 0.15]
            descripcion = "; ".join(fragmentos) or "Perfil cercano al promedio general"
        perfiles.append({
            "cluster": int(grupo),
            "cantidad": int(idx.sum()),
            "porcentaje": round(100 * float(idx.mean()), 2),
            "caracteristicas": descripcion,
        })
    return pd.DataFrame(perfiles)


def _adjuntar_resultados(df, etiquetas):
    salida = df.copy()
    nombre = "cluster_ml"
    if nombre in salida.columns:
        raise ValueError("La columna cluster_ml ya existe: cambia su nombre antes de agrupar.")
    salida[nombre] = etiquetas
    salida.attrs = df.attrs.copy()
    return salida


def clustering_kmeans(df, columnas=None, max_clusters=8):
    """Elige K entre 2 y max_clusters maximizando el coeficiente silhouette."""
    if len(df) < 3:
        raise ValueError("K-Means requiere al menos 3 registros.")
    x, cols = preparar_variables(df, columnas)
    matriz = x.to_numpy()
    distintos = len(np.unique(matriz, axis=0))
    limite = min(max_clusters, len(df) - 1, distintos)
    if limite < 2:
        raise ValueError("No hay suficiente variedad en los datos para generar clústeres.")
    puntuaciones = {}
    modelos = {}
    for k in range(2, limite + 1):
        modelo = KMeans(n_clusters=k, n_init=10, random_state=42)
        etiquetas = modelo.fit_predict(matriz)
        puntuacion = _silhouette_seguro(matriz, etiquetas)
        if puntuacion is not None:
            puntuaciones[k] = puntuacion
            modelos[k] = (modelo, etiquetas)
    if not puntuaciones:
        raise ValueError("No se pudo calcular silhouette para los datos suministrados.")
    k_elegido = max(puntuaciones, key=lambda k: puntuaciones[k])
    _, etiquetas = modelos[k_elegido]
    salida = _adjuntar_resultados(df, etiquetas)
    reporte = {
        "metodo": "K-Means", "k_optimo": k_elegido,
        "silhouette": puntuaciones[k_elegido], "puntajes_por_k": puntuaciones,
        "columnas": cols,
        "perfiles": perfilar_clusters(df, etiquetas, cols),
    }
    return salida, reporte


def clustering_dbscan(df, columnas=None, eps=1.2, min_samples=5):
    """Agrupa por densidad y marca ruido con -1; escala primero con StandardScaler."""
    if len(df) < 2:
        raise ValueError("DBSCAN requiere al menos 2 registros.")
    if eps <= 0 or min_samples < 1:
        raise ValueError("eps debe ser positivo y min_samples debe ser >= 1.")
    x, cols = preparar_variables(df, columnas)
    matriz = x.to_numpy()
    etiquetas = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(matriz)
    grupos = len(set(etiquetas) - {-1})
    salida = _adjuntar_resultados(df, etiquetas)
    reporte = {
        "metodo": "DBSCAN", "numero_clusters": grupos,
        "registros_ruido": int((etiquetas == -1).sum()),
        "silhouette": _silhouette_seguro(matriz, etiquetas, ignorar_ruido=True),
        "eps": eps, "min_samples": min_samples, "columnas": cols,
        "perfiles": perfilar_clusters(df, etiquetas, cols),
    }
    return salida, reporte


def ejecutar_analisis_ml(df):
    """Punto de entrada para consola. No reemplaza el análisis estadístico del equipo."""
    print("\n=== IA / MACHINE LEARNING ===")
    if df.empty:
        print("No hay registros después de la limpieza.")
        return None
    try:
        opcion = input("Outliers: 1) Z-score  2) IQR  3) Isolation Forest: ").strip()
        metodos = {"1": "zscore", "2": "iqr", "3": "isolation_forest"}
        if opcion not in metodos:
            print("Opción no válida. Se cancela el análisis ML.")
            return None
        eliminar = input("¿Eliminar outliers antes de agrupar? (s/n): ").strip().lower() == "s"
        datos, reporte = detectar_outliers(df, metodo=metodos[opcion], eliminar=eliminar)
        print(f"\n{reporte['metodo']}: {reporte['outliers']} outliers "
              f"({reporte['porcentaje']} %). Filas restantes: {len(datos)}")
        print("Columnas utilizadas:", ", ".join(reporte["columnas"]))
        print("\nClustering: 1) K-Means automático  2) DBSCAN")
        algoritmo = input("Selecciona una opción: ").strip()
        if algoritmo == "1":
            salida, resumen = clustering_kmeans(datos)
            print(f"K óptimo = {resumen['k_optimo']} | Silhouette = {resumen['silhouette']}")
            print("Puntuación por K:", resumen["puntajes_por_k"])
        elif algoritmo == "2":
            eps_texto = input("Radio eps (Enter = 1.2): ").strip().replace(",", ".")
            minimo_texto = input("Mínimo de puntos (Enter = 5): ").strip()
            eps = float(eps_texto) if eps_texto else 1.2
            minimo = int(minimo_texto) if minimo_texto else 5
            salida, resumen = clustering_dbscan(datos, eps=eps, min_samples=minimo)
            print(f"Clústeres: {resumen['numero_clusters']} | "
                  f"Ruido: {resumen['registros_ruido']} | Silhouette: {resumen['silhouette']}")
        else:
            print("Opción no válida. Se cancela el clustering.")
            return None
        print("\n=== PERFIL DE CADA CLÚSTER ===")
        print(resumen["perfiles"].to_string(index=False))
        print("\nVista previa de asignación de clústeres:")
        print(salida[["cluster_ml"]].head(10).to_string())
        return salida
    except (ValueError, TypeError) as error:
        print(f"No fue posible completar el Machine Learning: {error}")
        return None
