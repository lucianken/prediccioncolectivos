# Ramales oficiales y prueba del giro

Desde la raíz del proyecto, en este orden:

1. `python "prediccion colectivos/experiments/fraccionados/oficiales/bajar_shapes.py"` (después de `git -C proyectoconsola fetch`): copia `data/line_shapes` de `origin/main` a `datos/line_shapes`.
2. `.../lista_ramales.py`: lista cerrada (`lista_ramales_oficiales.xlsx`, `datos/lista.json`). ~5 min.
3. `.../calibracion_39.py` y luego `.../informe_calibracion_39.py`: giros de la 39 en cada parada (`calibracion_39.xlsx`). ~2 min.
4. `.../aplicar_prueba.py`: prueba a los fraccionados con punto de corte y completa la lista. ~25 min; con `--solo-veredicto` rehace solo el veredicto con los eventos ya calculados (`datos/giros_fraccionados.pkl`).

Insumos: `arreglar OSM/fuentes_oficiales`, propuestas `official_ref_propuesto*.csv`, `proyectoconsola/ROUTE_AGENCY_MAP.json`, pings `data/ml/cache_dias/<día>/g1p/<línea>.pkl`. `giros.py` es el motor de la prueba (parámetros al inicio).
