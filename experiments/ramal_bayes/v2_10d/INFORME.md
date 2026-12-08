# Fuente F2 en 10 días con G1 + 34A, medida con la capa 1 (2026-12-08)

## Pregunta
¿Los modelos de F2 ya ajustados en `../v2/` (`../v2/salidas/ajuste.json`, sin re-ajustar nada) pasan el criterio de la capa 1 cuando se miden en 10 días del período de validación, con los recorridos G1 más el 34A de la capa propia? Principal: **F2-cal**. Sensibilidad: **F2-mlb**; F2-mla y F2-mlc salen en la misma corrida y se informan.

## Criterio (fijado antes de mirar los resultados; el mismo de `../v2/`)
Conjunto 2–15 min, 129 líneas × 10 días. F sigue si:
1. Brier macro F − A < 0 con IC95 < 0;
2. bondi fantasma y bondi no anunciado, macro y micro, no empeoran: el IC95 de F − A no queda entero por encima de 0;
3. ninguna línea empeora el Brier (macro por parada dentro de la línea) en más de 0,01. Se informa de dos formas: (3a) todas las líneas; (3b) sin las líneas donde el oráculo no mejora a v0 (Brier D − A con IC95 que no queda < 0), que se listan. Cuál de las dos vale lo decide el usuario.

Se evalúa con el agregado ponderado por tipo de día y con el promedio simple; los dos se informan.

## Método
- **Días** (verificados por pings por hora, `data/ml/cache_dias/{día}/cobertura.json`): hábiles 09-15, 09-16, 10-05, 10-07, **10-08**, **10-09**; sábados 09-19, 10-10; domingo 10-04; feriado 10-12 (lunes). Reemplazos: **09-18 → 10-09** (de 16 a 17 h solo 44 mil pings contra ~210 mil del resto del día) y **09-24 → 10-08** (de 10 a 12 h 89 mil y mil pings: corte de grabación). Mismo día de la semana en los dos reemplazos (viernes, jueves). Huecos parciales que quedan (una hora con 46–59 % de la mediana del día): 09-15 15 h, 09-16 12 h, 10-09 13 h.
- **Recorridos (g1p)**: `data/ml/recorridos/g1_mas_propios/line_shapes` = G1 (`89bdc9c`) con la 34 = sus 4 recorridos G1 + `propio_34A_ida` y `propio_34A_vuelta` (capa propia de proyectoconsola, vigente en todas las fechas). Armado con la función `armar` de `proyectoconsola/lib/recorridos_propios.js` sobre la base G1 (`armar_g1p.js`; sin conflictos ni candidatos a `en_osm`); las otras 128 líneas se copian byte a byte de G1 y `index.json` solo cambia en la 34 (6 ramales). Export `data/ml/export/path_v4_l1_s1_g1p` con `export_path_onnx --reshape` (checkpoint `path_lr2e-3_s1`, mismos pesos): `path_eta.onnx` idéntico al de `path_v4_l1_s1`, 128 `lines/*.json` idénticos, la 34 con los 4 shapes de G1 idénticos más los 2 del 34A (654 shapes, 87 964 celdas). Todas las líneas y días se miden con g1p.
- **Pipeline** (`lanzar.ps1`): caché (`cache_dias.py`) → `red.grabacion` v0 (`grab.ps1`, 87 multi-ramal, lotes cada 10 min 06–23 h, igual que la capa 1) → `replay_e1 --cache` (129 líneas, sin prior: pC = pA, no se usa) → `extraer --medicion --cache` (features en vivo de F2) → `aplicar.py` (modelos de `../v2`) → `vara.py` → `distribucion.py`.
- **Modelos sin re-ajuste** (`aplicar.py`): parámetros de `ajuste.json`; tablas de memoria, descriptores de línea (F2-mlb) y lista de líneas de F2-mlc recalculados como en `../v2/correr.py` con los mismos datos fit. Verificación: aplicado a los 4 días de `../v2` reproduce `data/ml/ramal_bayes/v2/pF` con diferencia máxima 0 en los 4 modelos.
- **El 34A en F2**: la memoria, el prior token (etapa 1) y freq se ajustaron con G1, sin 34A. El 34A entra como candidato (v0 lo cuenta), pero F2 le da prior casi nulo: freq 0 + 1 contra 15 342–15 963 de los 34B, token sin dato (masa mínima), sin memoria. Es la consecuencia de no re-ajustar.
- **Agregados**: simple = `../v2/vara.py` (bootstrap línea → día → parada, B = 1000). Ponderado: hábil 5/7, sábado 1/7, domingo o feriado 1/7; peso de las filas del día d = W_tipo / (n_tipo de la línea × filas verificables del día en el conjunto), así cada tipo aporta su W sin importar el volumen; bootstrap con el mismo árbol remuestreando días dentro de cada tipo. Verificado: con las sumas de `../v2` el simple reproduce su titular.
- **Validación de la caché**: `replay_e1 --cache` de la 24 el 09-15 da las mismas 64 218 filas que `e1_g1` (todas las columnas salvo pC / revelado, que dependen del prior no corrido).

## Titular 2–15 min, ponderado por tipo de día (129 líneas, n = 9 117 684; % y Brier; IC95)
| | Fantasma macro | Fantasma micro | No anunciado macro | No anunciado micro | Brier macro | Brier micro |
|---|---|---|---|---|---|---|
| A (v0) | 14,9 [12,8, 17,2] | 11,0 [9,3, 12,4] | 11,7 [10,1, 13,5] | 8,3 [6,8, 9,8] | 0,097 [0,088, 0,108] | 0,097 [0,086, 0,106] |
| **F2-cal** | 12,4 [10,5, 14,5] | 9,1 [7,7, 10,5] | 10,0 [8,6, 11,6] | 7,0 [6,0, 8,0] | 0,083 [0,074, 0,092] | 0,079 [0,071, 0,088] |
| F2-mlb | 12,1 [10,3, 14,1] | 8,7 [7,4, 10,0] | 9,6 [8,2, 11,2] | 6,2 [5,3, 7,2] | 0,082 [0,074, 0,091] | 0,078 [0,070, 0,087] |
| F2-mla | 12,2 [10,4, 14,2] | 8,7 [7,4, 10,1] | 9,8 [8,5, 11,4] | 6,4 [5,5, 7,4] | 0,083 [0,075, 0,092] | 0,079 [0,070, 0,088] |
| F2-mlc | 12,0 [10,2, 14,0] | 8,6 [7,3, 10,0] | 9,2 [7,9, 10,8] | 6,0 [5,1, 6,9] | 0,082 [0,074, 0,091] | 0,078 [0,070, 0,087] |
| D (oráculo) | 6,1 [5,0, 7,3] | 5,1 [4,1, 6,0] | 1,0 [0,8, 1,4] | 0,7 [0,6, 0,9] | 0,049 [0,042, 0,056] | 0,046 [0,038, 0,054] |
| F2-cal − A | −2,5 [−3,2, −1,9] | −1,9 [−2,5, −1,3] | −1,7 [−2,5, −1,0] | −1,3 [−2,6, −0,4] | −0,015 [−0,019, −0,011] | −0,017 [−0,024, −0,011] |
| F2-mlb − A | −2,8 [−3,5, −2,1] | −2,3 [−2,9, −1,6] | −2,1 [−3,0, −1,3] | −2,1 [−3,4, −1,1] | −0,015 [−0,020, −0,011] | −0,018 [−0,025, −0,011] |
| Brecha A → D cerrada, F2-cal | 28 % [23, 33] | 32 % [23, 39] | 16 % [10, 22] | 18 % [6, 29] | 31 % [25, 36] | 34 % [25, 43] |
| Brecha cerrada, F2-mlb | 31 % [26, 37] | 38 % [30, 45] | 20 % [13, 26] | 28 % [17, 38] | 31 % [24, 38] | 36 % [26, 45] |

**Promedio simple** (mismo n): A Brier macro 0,098 [0,089, 0,108], F2-cal 0,083 [0,074, 0,092], F2-mlb 0,083 [0,075, 0,092], D 0,049 [0,043, 0,057]; F2-cal − A −0,0147 [−0,0195, −0,0107], F2-mlb − A −0,0149 [−0,0200, −0,0105]; fantasma macro A / F2-cal / F2-mlb / D 14,9 / 12,5 / 12,2 / 6,2 %; no anunciado macro 11,6 / 10,0 / 9,6 / 1,1 %. Las diferencias con el ponderado son ≤ 0,1 punto y ≤ 0,001 de Brier en todas las celdas (`salidas/titular.csv`, `diferencias.csv`).

- **Contra los 4 días de `../v2`** (G1 sin 34A): F2-cal Brier macro 0,082 → 0,083, F2-cal − A −0,016 → −0,015; las cifras se sostienen en 10 días.
- **Multi-ramal (87 líneas), ponderado**: Brier macro A 0,121 → F2-cal 0,099 / F2-mlb 0,098 (D 0,054); fantasma macro 19,9 → 16,2 / 15,8 % (D 7,3); no anunciado macro 15,9 → 13,4 / 12,8 % (D 1,2).
- **15–40 min, ponderado**: Brier macro A 0,169 → F2-cal 0,153 / F2-mlb 0,151 (D 0,118); fantasma macro 27,2 → 24,1 / 23,6 %; no anunciado macro 18,2 → 14,9 / 14,7 %.
- **Filas** (2–15): 59,8 % con consulta de F2 (`f2`), 40,1 % con candidatos de un ramal (F = A), 0,14 % sin candidatos consistentes (F = A) (`salidas/tipos.csv`).
- **Por línea (ponderado, 87 multi-ramal)**: F2-cal mejora el Brier en 75 y empeora en 12; IC95 < 0 en 59, IC95 > 0 en 4 (34, 92, 93, 117). F2-mlb 72 / 15; IC95 > 0 en 20, 34, 93, 117.

## Criterio
Líneas donde el oráculo no mejora a v0 (Brier D − A con IC95 que no queda < 0): ponderado 28 (2, 10, 17, 22, 25, **34**, 41, **42**, 49, **61**, **62**, 74, 79, 84, **92**, 102, **114**, **117**, 133, **143**, 146, 154, 158, **164**, **166**, 177, 184, **194**; en negrita las 11 multi-ramal; las otras 17 son de un recorrido, donde F = A). Simple: las mismas más 111 y 153 (30).

| Fuente | 1. Brier macro IC < 0 | 2. fantasma y no anunciado | 3a. todas las líneas | 3b. sin oráculo-no-mejora | Sigue (3a) | Sigue (3b) |
|---|---|---|---|---|---|---|
| **F2-cal**, ponderado | sí (−0,0148 [−0,0194, −0,0110]) | sí (los 4 con IC < 0) | no: 34 +0,058, 62 +0,010 | **sí** (ninguna) | no | **sí** |
| F2-cal, simple | sí (−0,0147 [−0,0195, −0,0107]) | sí | no: 34 +0,057, 62 +0,010 | **sí** | no | **sí** |
| **F2-mlb**, ponderado | sí (−0,0150 [−0,0200, −0,0108]) | sí | no: 34 +0,063, 62 +0,019, 93 +0,012, 151 +0,011, 117 +0,011 | no: 93 +0,012, 151 +0,011 | no | no |
| F2-mlb, simple | sí | sí | no (las mismas) | no: 93 +0,012, 151 +0,011 | no | no |
| F2-mla, ponderado | sí | sí | no: 34, 62, 117 | sí | no | sí |
| F2-mla, simple | sí | sí | no: 34, 62, 117, 151 (+0,0100) | no: 151 | no | no |
| F2-mlc, ponderado / simple | sí | sí | no: 34, 93, 62, 24, 61 | no: 93 +0,031, 24 +0,012 | no | no |

**F2-cal pasa el criterio en la forma 3b, con los dos agregados, y no en la 3a** (lo rompen 34 y 62, dos líneas donde el oráculo tampoco mejora a v0). F2-mlb no pasa ninguna de las dos (93 y 151, donde el oráculo sí mejora: D 0,053 y 0,032 contra A 0,164 y 0,062). La 62 queda justo en el borde (+0,0102 / +0,0104). La decisión entre 3a y 3b es del usuario.

## La 34 (Brier macro por parada; 2–15 min)
| Corrida | A | F2-cal | F2-mlb | D | F2-cal − A [IC95] | F2-mlb − A [IC95] | D − A [IC95] |
|---|---|---|---|---|---|---|---|
| antes: G1 sin 34A, 4 días (`../v2`) | 0,147 | 0,173 | 0,180 | 0,149 | +0,027 | +0,033 | +0,003 |
| ahora: G1 + 34A, 10 días, ponderado | 0,106 | 0,164 | 0,169 | 0,138 | +0,058 [+0,023, +0,093] | +0,063 [+0,021, +0,107] | +0,032 [−0,011, +0,076] |
| ahora, simple | 0,106 | 0,164 | 0,169 | 0,138 | +0,057 [+0,023, +0,092] | +0,063 [+0,020, +0,105] | +0,031 [−0,012, +0,074] |

Fantasma (antes → ahora ponderado): A 36,7 → 35,8 %, F2-cal 34,9 → 36,1 %, F2-mlb 35,3 → 34,8 %, D 21,3 → 22,3 %. No anunciado: A 15,0 → 20,1 %, F2-cal 16,0 → 16,8 %, F2-mlb 15,5 → 16,5 %, D 0,3 → 0,9 %.
Con el 34A, v0 baja el Brier de la 34 de 0,147 a 0,106 (reparte entre los 3 ramales), y F2 empeora más que antes (+0,058): F2 no tiene prior ni memoria para el 34A (ver Método) y le asigna masa casi nula al ramal que hace el 55 % de las salidas de Liniers hacia el norte. El oráculo sigue sin mejorar a v0 en la 34 (D − A +0,032, IC que incluye 0). Las cifras «antes» son de 4 días y «ahora» de 10: la comparación mezcla el cambio de recorridos con el de días.

## Lo que queda después del filtro (residuo por línea; 2–15, 10 días, masas sin ponderar; `salidas/distribucion_*.csv`)
Residuo = masa de la fuente − masa del oráculo, por línea. n50 / n80 = líneas (de mayor a menor) que hacen el 50 / 80 % del residuo positivo; referencia por filas de V: 41 / 82.

| Residuo | masa total | n50 | n80 | top 15: % del residuo / % de las filas | top 15 (residuo / filas, %) |
|---|---|---|---|---|---|
| Brier A − D | 461 615 | 22 | 47 | 39,3 / 19,9 | 68 (4,4/1,9), 21, 132, 106, 39, 28, 59, 71, 180, 45, 98, 55, 60, 100, 188 |
| Brier F2-cal − D | 304 117 | 23 | 51 | 38,9 / 18,1 | 132 (4,7/1,9), 39 (4,7/1,6), 21 (3,5/1,6), 55 (2,9/0,9), 28, 59, 71, 180, 106, 57, 100, 33, 181, 78, 63 |
| Brier F2-mlb − D | 294 354 | 23 | 52 | 37,6 / 19,3 | 39 (5,0/1,6), 132, 55, 21, 59, 71, 180, 34, 57, 176, 181, 106, 28, 78, 100 |
| Fantasma A − D | 451 104 | 23 | 47 | 38,0 / 18,7 | 28 (4,1/1,9), 21, 132, 39, 106, 8, 59, 180, 60, 188, 45, 71, 98, 63, 100 |
| Fantasma F2-cal − D | 300 392 | 21 | 49 | 41,3 / 17,6 | 34 (4,8/2,2), 28 (4,8/1,9), 132 (4,4/1,9), 39 (3,9/1,6), 21 (3,4/1,6), 59, 180, 57, 71, 136, 182, 63, 55, 100, 33 |
| Fantasma F2-mlb − D | 274 047 | 22 | 49 | 40,3 / 18,3 | 34, 39, 132, 28, 21, 71, 180, 59, 57, 78, 37, 176, 100, 181, 55 |
| No anunciado A − D | 570 641 | 21 | 48 | 40,7 / 20,9 | 68 (7,1/1,9), 21, 106, 39, 152, 126, 59, 132, 28, 98, 71, 180, 45, 194, 29 |
| No anunciado F2-cal − D | 471 267 | 26 | 56 | 34,5 / 20,6 | 132 (3,9/1,9), 39 (3,6/1,6), 126, 21, 59, 55, 28, 106, 71, 194, 180, 34, 60, 100, 31 |
| No anunciado F2-mlb − D | 414 132 | 25 | 55 | 35,4 / 20,1 | 39, 132, 21, 55, 59, 106, 28, 63, 194, 71, 34, 180, 126, 60, 80 |

- F2-cal se lleva el 34 % del residuo de Brier de v0 (461 615 → 304 117), el 33 % del de fantasma y el 17 % del de no anunciado.
- El residuo **no se concentra más** que el de v0: el 50 % sigue en 21–26 líneas y el 80 % en 49–56 (v0: 21–23 y 47–48); el top 15 hace 35–41 % del residuo con 18–21 % de las filas, igual que v0. Cambia quién está arriba: la 68, primera en Brier y no anunciado con v0, sale del top 15 (F2 resuelve casi todo su residuo); suben 132 y 39 (Brier, no anunciado) y 34 y 28 (fantasma).
- Líneas con residuo negativo (la fuente mejor que el oráculo): 7 en Brier, 1 en fantasma, 7 en no anunciado; masa despreciable (−1 053 de Brier en F2-cal).
- Para reglas propias en pocas líneas: con 15 líneas se ataca ~39 % del residuo de Brier de F2-cal y con 23 la mitad; no hay un puñado de líneas que concentre el problema.

## Tiempos reales (para futuras corridas)
PC de 16 núcleos y 32 GB, compartida con otra corrida de otro agente durante todo el proceso.
| Paso | Paralelismo | Tiempo |
|---|---|---|
| `armar_g1p.js` + `export_path_onnx --reshape` | 1 | < 10 s |
| Caché por día (copia de Z: + `load_day` g1p de 129 líneas + pickles por línea) | 1 solo: 289 s; 5 a la vez: 360–455 s por día; 2 a la vez con carga: 605–615 s | ~2,1 GB de RAM por proceso; 186 MB de caché por día hábil |
| `red.grabacion` v0, 87 líneas, 103 lotes | 4 días a la vez × 2 procesos | lectura 46–216 s, 13–39 s por lote (p50); 30–65 min por día; 3,6 h los 10 días |
| `replay_e1 --cache`, 129 líneas × 10 días | 8 procesos (400–600 MB cada uno) | 26 209 s (7,3 h); lectura por tarea 2 s (antes 24–45 s desde Z:) |
| `extraer --medicion --cache` | 5 procesos | 1 326 s (lectura 10–39 s por día; antes 57–174 s) |
| `aplicar.py` (4 modelos, GPU) | 1 | 1 204 s |
| `vara.py` (acumular 1 290 archivos + 2 agregados, B = 1000) | 8 procesos | 49 s |
| `distribucion.py` | 1 | 1 s |
El cuello es `replay_e1` (73 % del total); con la caché la lectura dejó de pesar. La cadena completa, de la caché a la vara, tardó ~8,5 h de reloj.

## Salvedades
- Mismas salvedades de `../v2/INFORME.md` (circularidad de la etiqueta ex post; prior token dentro de muestra en fit).
- El 34A está en la geometría de la vara (candidatos, verdad, oráculo) pero no en los modelos de F2 (ajustados con G1): el resultado de la 34 mide F2 sin conocimiento del 34A, no un F2 re-ajustado.
- Los días 09-18 y 09-24 se reemplazaron por cortes de grabación; quedan tres días con una hora a ~50 %.
- La línea 62 está en el umbral del criterio 3 (+0,0102 / +0,0104 con F2-cal).

## Archivos
`armar_g1p.js` (recorridos g1p), `cache_dias.py` / `cache.ps1` (caché), `grab.ps1`, `aplicar.py`, `vara.py`, `distribucion.py`, `lanzar.ps1`. Opciones nuevas, sin cambiar el comportamiento por defecto: `replay_e1 --cache/--geom`; `v2/extraer.py --medicion/--e1/--grabs/--export/--shapes-dir/--cache/--geom`; `capa1/calcular.candidatos_dia(grabs=)`. Salidas en `salidas/`: `titular.csv`, `diferencias.csv`, `criterio.json`, `por_linea_{simple,ponderado}.csv`, `linea_34.csv`, `tipos.csv`, `calibracion.csv`, `distribucion_{por_linea,concentracion,top15}.csv`. Datos (fuera de git): `data/ml/cache_dias/`, `data/ml/recorridos/g1_mas_propios/`, `data/ml/export/path_v4_l1_s1_g1p/`, `data/ml/replay/metricas_v2/e1_g1p_10d/`, `data/ml/ramal_bayes/v2_10d/` (`grab/`, `feat/`, `pF/`, sumas, logs).
