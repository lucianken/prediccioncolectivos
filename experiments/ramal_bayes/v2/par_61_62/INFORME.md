# F2 por vehículo para el par declarado 61/62, con probabilidad de salida de cabecera (2026-12-08)

## Pregunta
Con la unidad = patente y los candidatos de las dos líneas del par (decisión del usuario, 2026-12-08), ¿una fuente en vivo con la forma de F2-cal (historial de 4 h, viaje anterior deducido en vivo, evidencia de pings) más una probabilidad de salida para el coche detenido en la cabecera mejora a v0 por línea (A0) en 61/62, y en particular en Constitución, donde `../unidad_61_62/` ubicó el cuello?

## Método
- **Par declarado:** `comun_par.PARES = [("61", "62")]`; nada más del código es propio de 61/62. Coche = patente, pings y viajes ex post de todos sus vehicle id unidos (`../unidad_61_62/comun.cargar_dia`, sin cambios). Pseudo-línea con los 4 recorridos G1 (61A `9263959`, 61B `19526096`, 62A `9263981`, 62B `19526097`); cabeceras = orígenes de los shapes: Constitución (61A, 62A, 62B) y Retiro (61B).
- **Filas, verdad, bootstrap:** las de `../unidad_61_62/` (replay por patente, paradas de los muestreos E1 de 61 y 62, un instante cada 10 min, verdad por patente a 40 min, conjunto 2–15 por ETA del modelo − antigüedad, filas «principal», bootstrap día → parada por línea del label, B = 1000, pareado; macro = promedio de las 2 líneas). Días: los 10 de `../../v2_10d/` (09-15, 09-16, 09-19, 10-04, 10-05, 10-07, 10-08, 10-09, 10-10, 10-12). 10-08 y 10-09 se corrieron con el mismo replay (`replay_dias.py`, importa `replay_par` sin cambios); los otros 8 se leen de `data/ml/ramal_bayes/v2/unidad_61_62/`. Geometría G1 (la 34A no toca a 61/62).
- **Features en vivo** (`features.py`): `vivo.Coche` sin cambios sobre los pings unidos de la patente (≤ t), H = 4 h. Agregado general: **coche detenido en cabecera** = último ping a ≤ 150 m (R_IN) del centro de una cabecera y los anteriores a ≤ 250 m (R_OUT) sin hueco > 10 min desde la llegada. Para el detenido, el viaje anterior en vivo = pings desde la última salida hasta el primer ping a ≤ R_IN de la llegada, etiquetados con geo3 sobre esos pings. Diferencia con `vivo.py`: allí la llegada se busca solo en una cabecera distinta de la de salida, y un circular (61A, 62A: Constitución → Constitución) nunca «llega»; acá la vuelta a la misma cabecera también cuenta. Test (`test_par.py`): el estado a la hora t es idéntico con y sin los pings posteriores a t.
- **F2-par0** (`modelo_par.py`): forma y parámetros globales de F2-cal (`../salidas/ajuste.json`: T por grupo, π = 0,036, τ = 0,2, peso 1 de la memoria, H = 4 h, Hev = 1 h). Tablas del par ajustadas en sus días fit (2026-07-20 → 09-14, 14 días; 09-12 sin datos del par): freq = 3 980 viajes ex post por recorrido; memoria (forma de `../modelo.tablas_memoria`) con 3 114 salidas de Constitución, viaje anterior en vivo por patente. Sin prior token (las tablas de la etapa 1 son por línea): revelado (regla dura desde la salida, sobre los candidatos que salen de esa cabecera) > freq. Candidatos = los compatibles de los 4 (los de A1); coche detenido: solo los que salen de su cabecera, sin evidencia. Ping de más de 10 min o sin consulta: A1.
- **F2-par** = F2-par0 salvo el detenido: p(R) = P(sale en ≤ N) · softmax(z / T_g)(R), y la masa restante es «todavía no sale» (Σ p ≤ 1; reemplaza a π para ese coche). N = 40 min − ETA del modelo de la fila.
- **Probabilidad de salida** (`salida.py`, general: la cabecera es una clave más con respaldo): P(W ≤ N | cabecera, tiempo parado (0–2, 2–5, 5–10, 10–20, 20–40, > 40 min), hora (< 7, 7–10, 10–13, 13–16, 16–20, ≥ 20), recorrido anterior en vivo o «sin»), W = tiempo hasta la próxima salida detectada de esa cabecera (∞ si no sale en el día). Frecuencia empírica con respaldo jerárquico (… → (cabecera, parado) → (parado) → ()) y 20 pseudo-cuentas. Ajustada con el coche detenido cada 2 min en los días fit.
- **Fuentes, mismas filas:** A0 (v0 por línea del label), A1 (1/n entre los 4), P (prior por vehículo de `../unidad_61_62/`, viaje anterior ex post: referencia, cota alta), F2-par0, F2-par, D (oráculo por vehículo).

## Probabilidad de salida, días de medición (`salidas/calibracion_salida.csv`)
| N | Cabecera | n | P media | observado | Brier | Brier sin claves | Brier «siempre sale» |
|---|---|---|---|---|---|---|---|
| 10 min | Constitución | 21 627 | 0,341 | 0,346 | 0,204 | 0,227 | 0,654 |
| 20 min | Constitución | 21 627 | 0,560 | 0,577 | 0,215 | 0,244 | 0,423 |
| 30 min | Constitución | 21 627 | 0,685 | 0,718 | 0,163 | 0,204 | 0,283 |
| 30 min | Retiro | 1 492 | 0,847 | 0,877 | 0,038 | 0,145 | 0,123 |

Calibrada (algo baja, 1–3 pts) y mejor que sin claves, pero poco filosa en Constitución: con tiempo parado, hora y recorrido anterior, a 30 min sale el 72 % y no se sabe cuál de los coches.

## Resultado 2–15 min, 10 días, filas «principal» (micro; % y Brier, IC95; `salidas/medicion_10d.csv`)
| | n | Brier | Fantasma % | No anunciado % |
|---|---|---|---|---|
| A0 (v0 por línea) | 69 673 | 0,0728 [0,0386; 0,1107] | 6,83 [3,49; 10,91] | 3,57 [1,74; 6,22] |
| A1 (4 candidatos, 1/n) | | 0,0740 | 5,67 | 5,96 |
| P (prior ex post, referencia) | | 0,0669 | 5,87 | 7,45 |
| F2-par0 (sin p de salida) | | 0,0736 | 6,78 | 2,89 |
| **F2-par** | | **0,0689** [0,0390; 0,1004] | **5,58** [2,53; 9,44] | **4,59** [2,01; 7,63] |
| D (oráculo por vehículo) | | 0,0574 | 5,75 | 1,13 |
| F2-par − A0 | | −0,0039 [−0,0156; +0,0070] | −1,25 [−2,13; −0,60] | +1,02 [−2,11; +3,67] |
| F2-par − F2-par0 | | −0,0047 [−0,0096; −0,0005] | −1,21 [−1,93; −0,60] | +1,70 [+0,45; +3,61] |
| F2-par − P | | +0,0020 [−0,0037; +0,0063] | −0,30 [−0,80; +0,19] | −2,86 [−5,46; −1,00] |
| P − A0 | | −0,0059 [−0,0179; +0,0050] | −0,95 [−1,59; −0,34] | +3,88 [+2,43; +5,29] |
| D − A0 | | −0,0153 [−0,0300; −0,0026] | −1,07 [−1,98; −0,29] | −2,44 [−5,30; −0,47] |

**Por zona (micro):**
| | Constitución (n = 9 188): Brier / fantasma / no anunciado | Resto (n = 60 485): Brier / fantasma / no anunciado |
|---|---|---|
| A0 | 0,216 / 24,3 / 23,0 | 0,0510 / 4,83 / 1,31 |
| A1 | 0,253 / 20,6 / 41,8 | 0,0468 / 4,43 / 1,78 |
| P | 0,187 / 20,9 / 35,0 | 0,0487 / 4,43 / 4,24 |
| F2-par0 | 0,217 / 23,7 / 19,1 | 0,0518 / 4,77 / 1,00 |
| **F2-par** | **0,184** / **15,8** / **34,8** | 0,0514 / 4,69 / 1,06 |
| D | 0,114 / 14,4 / 7,6 | 0,0489 / 4,71 / 0,37 |
| F2-par − A0 | −0,032 [−0,112; +0,012] / −8,5 [−23,8; −4,0] / +11,9 [−5,9; +17,2] | +0,0004 [−0,0077; +0,0091] / −0,14 [−0,48; +0,10] / −0,24 [−2,03; +1,32] |
| F2-par − F2-par0 | −0,033 [−0,091; −0,003] / −7,9 [−19,1; −4,2] / +15,7 [+8,0; +18,7] | −0,0004 / −0,08 / +0,06 |

- **Macro** (promedio de las 2 líneas), principal, Brier: A0 0,0992, P 0,0980, F2-par0 0,1090, F2-par 0,1033, D 0,0872; F2-par − A0 +0,0040 [−0,0253; +0,0297]. La 61 pesa la mitad con menos filas en Constitución, y ahí F2-par0 empeora (Brier macro Constitución 0,364 contra A0 0,265).
- **Por día** (`salidas/por_dia_10d.csv`): F2-par < A0 en Brier en 8 de 10 días (no en 10-10 y 10-12); P < A0 en 8 de 10.
- **Coche detenido en cabecera** (n = 9 073, 13 % de las filas, 82 % en Constitución): P(sale) media 0,68, pasa 0,72. F2-par contra F2-par0: Brier 0,211 → 0,175, fantasma 23,7 → 15,1 %, no anunciado 17,5 → 34,2 %.

## Lectura
- **En vivo se llega a lo que daba el prior ex post, con otro reparto del error.** F2-par queda en Brier entre A0 y P (0,0689 contra 0,0728 y 0,0669; ninguna diferencia con A0 con IC95 fuera de 0), con fantasma por debajo de A0 (−1,25 pts, IC < 0) y no anunciado sin diferencia significativa (+1,0), cuando P subía el no anunciado +3,9. Fuera de Constitución F2-par = A0 (la identidad del recorrido en ruta ya estaba resuelta).
- **La probabilidad de salida es la que aporta** (F2-par − F2-par0: Brier −0,0047 con IC < 0 en todas las filas, −0,033 en Constitución) y lleva el fantasma de Constitución al del oráculo (15,8 contra 14,4 %). Lo hace pasando masa a «todavía no sale»: el no anunciado de Constitución sube de 19 % (F2-par0) a 35 % (como P), contra 7,6 % del oráculo.
- **El cuello sigue siendo cuándo sale el coche, y ya no se arregla con estas claves.** La distribución de la espera está calibrada, pero tiempo parado + hora + recorrido anterior no separan al coche que sale en 5 min del que espera 40: a 30 min sale el 72 % y el modelo dice 69 % a casi todos. Lo que falta es una señal de orden de despacho (posición del coche en la cola de la cabecera, cuántos coches del par llegaron antes y siguen ahí), que no está en esta medición.
- **Elegir entre F2-par0 y F2-par es elegir qué error se paga en la cabecera:** F2-par0 da casi la misma masa a todo coche detenido (bajo no anunciado, alto fantasma); F2-par baja Brier y fantasma y sube el no anunciado. Con el criterio de capas, F2-par contra A0 no empeora ninguna métrica con IC entero > 0 (criterio 2) pero su Brier no mejora con IC < 0 (criterio 1: −0,0039 [−0,0156; +0,0070]); F2-par0 no mejora nada.

## Propuesta para `bondi/red` (no es código)
Dato declarado: lista de pares de líneas cuyo coche es uno solo, hoy `[["61", "62"]]`, versionada con fecha de vigencia junto a los datos de líneas. Para un coche de una línea de un par: (1) la clave del historial (4 h) es la patente, y el historial une los pings de los vehicle id de las dos líneas (reglas de borde de `../patente_61_62/`: sin patente → id; pings simultáneos a > 1 km → no unir); (2) los candidatos son los recorridos de las dos líneas, y el servicio de estado puede devolver para un coche con label 62 masa sobre recorridos de la 61 (la app de la 61 lo muestra); (3) las tablas del filtro (freq por recorrido, memoria del viaje anterior por cabecera) se ajustan sobre el par, no por línea; (4) **probabilidad de salida en cabecera**, regla general para cualquier cabecera de cualquier línea: coche detenido (último ping a ≤ 150 m de la cabecera, sin salir de 250 m desde la llegada) → candidatos = recorridos que salen de esa cabecera, sin evidencia de pings, y su masa total = P(sale en ≤ N | cabecera, tiempo parado, hora, recorrido anterior), con N = horizonte − ETA; el resto es «todavía no sale» (Σ p ≤ 1). Esa tabla es un dato ajustado por cabecera con respaldo a lo global, versionado como la memoria. Antes de llevarla a todas las cabeceras hay que medirla en las 129 líneas (acá solo se midió en 61/62) y buscar la señal de orden de despacho.

## Límites
- Un solo par, 10 días; IC anchos (Constitución: 9 188 filas, 2 líneas). P es ex post y vale solo como referencia.
- Los parámetros globales vienen de F2-cal (ajustado por línea en 87 líneas); no se re-ajustó T ni π para el par. Sin prior token para el par.
- El replay usa G1 y su compatibilidad por línea (la de `../unidad_61_62/`); la verdad y D vienen del ex post por id (un cambio de label a mitad de viaje lo parte).
- W cuenta como «no sale» al coche que deja de pinguear o se retira en el día; las filas de espera de un mismo coche (cada 2 min) están correlacionadas.
- `calibracion_salida.csv` mide la tabla en todos los coches detenidos de 05 a 24 h cada 2 min, no solo en las filas de la vara.

## Archivos
`comun_par.py` (lista de pares, días, rutas), `replay_dias.py` (filas de 10-08 y 10-09), `features.py` (features en vivo, detención en cabecera, salidas, esperas), `salida.py` (probabilidad de salida, general), `modelo_par.py` (F2-par0 / F2-par), `medir_par.py` (vara y calibración), `test_par.py`. `salidas/`: `medicion_10d.csv` (conjuntos principal, Constitucion, resto, detenido en cabecera, Constitucion + detenido, todo), `por_dia_10d.csv`, `calibracion_salida.csv`, `info.json`. Datos fuera de git en `data/ml/ramal_bayes/v2/par_61_62/` (`feat/`, filas y estados de 10-08 y 10-09, logs). Sin cambios en `../` ni en `../unidad_61_62/`.
