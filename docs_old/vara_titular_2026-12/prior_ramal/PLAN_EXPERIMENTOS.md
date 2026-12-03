# Plan de experimentos: identificador de ramal (prior de cabecera) generalizable

Fecha: 2026-12-01. Objetivo: decidir si el prior de cabecera sirve en producción y con qué parámetros, escalando de lo barato a lo caro. Cada experimento deja `INFORME.md`-style en su carpeta/sección y un veredicto de una línea (sigue / se descarta). `red` instalado: 0.2.0 (sin extra `referencia`).

Pregunta de fondo: la ganancia medida (acc 0,579 → 0,703 en 29 líneas) usa los ramales de los despachos previos conocidos (techo). Con pings ≤ t solo se recupera ~46 % (14 líneas, D = 5 min). Hay que saber (1) cuánto techo hay con más contexto, (2) cuánto se recupera en causal en todas las líneas, (3) qué parámetros lo mejoran.

## Etapa 0 — Clasificación de las 129 líneas (barato, minutos)
Por línea y cabecera, a partir de los shapes del export `path_v4_l1_s1`: n de ramales distintos por cabecera, solapamiento de trazados (fracción del largo donde dos ramales de la misma cabecera están a ≤ 45 m), distancia a la primera divergencia. Salida: `etapa0_lineas.csv` con nivel por línea: `unico` (un ramal por cabecera), `separable` (divergen pronto), `compartido` (divergen tarde o nunca), y la lista de líneas con cabecera multi-ramal (insumo de la etapa 1).

## Etapa 1 — Prior causal en todas las líneas multi-ramal (costo medio)
Extender `causal/eventos.py`, `modelo.py`, `evalua.py` de 14 líneas a todas las de la etapa 0 (parametrizar `LINES`, sin copiar reglas de `red`). Mismos días (train 2026-07-20→09-14, test 09-15→10-14), D = 0, 120, 300, 600, 1200, 2400 s, modo `token`. Reportar por línea: freq / techo / causal, % del techo recuperado, tiempo de revelación del propio coche, y la tabla de líneas por nivel. Veredicto: en cuántas líneas el causal le gana a freq por ≥ 0,05 de logloss.

## Etapa 2 — Cuánto techo hay con más contexto (barato, usa etiquetas ex post, paralelo a la 1)
Sobre `trips48.parquet` con `prior.py` (techo): variar el contexto que ve el experto de secuencia y el de cuotas.
- Largo de secuencia: 1, 2, 3, 4, 6, 8, 12 despachos previos.
- Ventana de tiempo: 30 min, 90 min (actual), 3 h, 6 h, 24 h (cuotas = conteos de ramales en esa ventana; hora × día con tablas del día anterior / mismos días de la semana previos).
- Hiperparámetros del suavizado por validación cruzada por bloques de días, como hoy.
Salida: curva acc/logloss del techo contra el contexto, por línea y agregada, y el contexto mínimo que alcanza el 95 % de la ganancia máxima. Veredicto: ¿ventana larga o 90 min?

## Etapa 3 — Parámetros causales (costo medio; depende de 1 y 2)
Con el contexto ganador de la etapa 2, en causal: ventana de revelación (hoy 100 min), umbrales del detector de salidas (250 m, 150 m, 30 min), `token` contra `cadena`, y probar la etapa sin los previos aún no revelados contra con ellos propagados hacia atrás (un coche que se revela informa a los que salieron antes que él). Salida: tabla de parámetros y recuperación del techo.

## Etapa 4 — Evidencia que ya existe en el lote (barato, cuando haya CuandoSubo por línea)
Medir cuánto agrega el ramal informado por CuandoSubo y los ya-revelados de la flota entera encima del prior. Depende de que `ramal_cuandosubo.json` cubra más líneas; si no, queda bloqueado y se documenta.

## Etapa 5 — Función en línea y vara de producto (caro)
`PriorCabecera` implementando `red.ramal.IdentificadorRamal` en `experiments/servicio_recorrido/prior_online.py`: detector de salidas y revelación en línea con el historial de `ContextoLote`, tablas como JSON del paquete. Medir con `python -m red.grabacion` sobre días de test contra `ReglaV0`, y con el replay (P(pasa por la parada)). Veredicto final: se promueve a `bondi/red` o no.

## Orden y paralelismo
0 → (1 ‖ 2) → 3 → (4) → 5. Cada etapa solo arranca si la anterior no descarta el prior. Los agentes no cambian de rama, no commitean y no tocan `prediccion/requirements-train.txt`; salidas en `experiments/prior_ramal_cabecera/` y `data/ml/replay/prior/`. Entrenar/medir: Python313; si algo usa la GPU, verificar antes `CUDAExecutionProvider`.
