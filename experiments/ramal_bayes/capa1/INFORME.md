# Filtro de ramal como fuente de la capa 1 (2026-12-06)

## Pregunta
¿La `p` por candidato del filtro de ramal de `../INFORME.md` (prior × evidencia blanda de los pings) mejora la vara de la capa 1 (ARQUITECTURA §5) respecto de v0?

## Criterio (fijado antes de mirar los resultados)
F sigue si, en 2–15 min, 129 líneas:
1. Brier macro F − A < 0 con IC95 < 0;
2. bondi fantasma y bondi no anunciado, macro y micro, no empeoran: el IC95 de F − A no queda entero por encima de 0;
3. ninguna línea empeora el Brier (macro por parada dentro de la línea) en más de 0,01.

Se informan además la fracción de la brecha A → D que cierra F, por estrato (multi-ramal / un recorrido) y por línea, y 15–40 min aparte.

## Método
- **Filas, verdad, conjuntos y bootstrap:** los de `../../vara_capa1/INFORME.md` sin cambios: filas de `data/ml/replay/metricas_v2/e1_g1/` (129 líneas × 2026-09-15, 09-16, 09-19, 10-04, G1, `path_v4_l1_s1`), conjunto por `eta0`, bootstrap línea → día → parada con B = 1000 y los mismos remuestreos para A, F y D (diferencias pareadas). No se re-corrió el replay: F se calcula sobre las filas guardadas. A y D dan idénticos a `vara_capa1/salidas/titular.csv` (puntos e IC95).
- **A** = v0 (`pA`), **D** = oráculo (`pD`; sin ex post, `pA`), **F** = filtro de ramal (`fuente_f.py`, una función para todas las líneas, sin reglas por línea, paradas ni expresos):
  - Candidatos: los de v0 de cada (coche, t), leídos de `red.grabacion --identificador v0 --cada 600` (`data/ml/replay/recorrido_g1/`, 78 líneas; las 9 multi-ramal sin cabecera multi-ramal — 115, 118, 136, 143, 166, 53, 61, 87, 92 — corridas con el mismo comando en `data/ml/ramal_bayes/capa1/grab9/`), lote ≤ t a ≤ 90 s. Si no coinciden con la fila (otro número de candidatos que `n_comp` o no contienen a los que pasan), F = pA: 0,19 % de las filas de 2–15.
  - Regla dura: si todos los candidatos son de un mismo ramal (`short_name`), F = pA. Incluye las 42 líneas de un recorrido y los coches con un candidato (39,8 % de las filas de 2–15).
  - Prior: si el coche tiene salida de cabecera de la etapa 1 con `det_ts` ≤ t a ≤ 40 min y todos sus candidatos salen de esa cabecera: con el ramal ya revelado por la regla dura desde la salida (`reveal_ts` ≤ t) y entre los candidatos, toda la masa a ese ramal («revelado», 3,0 %); si no, el prior causal `token` de la etapa 1 tal cual, a la mayor D ≤ t − det_ts («causal», 17,5 %). Si no, freq del recorrido en días fit (viajes ex post de `data/ml/v4/daily`, 2026-07-20 → 09-14, cuenta + 1), restringida a los candidatos («freq», 39,6 %).
  - Evidencia: pings del coche en [max(det_ts, t − 40 min), t] (sin salida aplicable: [t − 40 min, t]); `bayes.dist_shape` con sentido de marcha, ruido y τ = 0,2 de `../ajuste.json` (ajustados en días fit; no se re-ajustó nada en estos días).
  - p = softmax(log prior + τ · S) sobre los candidatos (Σ p = 1, como v0); P(parada) = Σ p de los candidatos que la tienen por delante (los mismos que suman en pA).
- **Cambio hecho después de mirar un día:** la salida valía como prior hasta 3 h; en la 39 del 2026-09-15 el 3 % de las filas «revelado» tomaba el ramal de una salida anterior de la misma cabecera (viaje nuevo cuya salida no se detectó). Se bajó a 40 min (el rango de D de la etapa 1) antes de correr las 129 líneas. No se tocó nada más.
- Código: `fuente_f.py` (funciones; tests en `test_fuente_f.py`), `calcular.py` (pF por fila, `data/ml/ramal_bayes/capa1/pF/`), `vara.py` (tablas), `lanzar.ps1`. Salidas en `salidas/`: `titular.csv`, `diferencias.csv` (F − A y brecha cerrada con IC95), `estratos.csv`, `por_linea.csv`, `tipos.csv`, `calibracion.csv`, `criterio.json`, `tablas.md`.

## Titular 2–15 min (129 líneas, n = 3 422 166; % y Brier; IC95)
| | Fantasma macro | Fantasma micro | No anunciado macro | No anunciado micro | Brier macro | Brier micro |
|---|---|---|---|---|---|---|
| A (v0) | 14,8 [12,6, 16,9] | 11,1 [9,4, 12,9] | 11,6 [10,0, 13,4] | 8,3 [6,8, 9,8] | 0,097 [0,087, 0,107] | 0,098 [0,087, 0,109] |
| F (filtro) | 12,6 [10,7, 14,7] | 9,3 [7,8, 10,9] | 9,4 [8,0, 11,0] | 5,7 [4,7, 6,7] | 0,095 [0,085, 0,105] | 0,091 [0,079, 0,102] |
| D (oráculo) | 6,1 [4,9, 7,3] | 5,1 [4,1, 6,2] | 1,0 [0,7, 1,3] | 0,7 [0,5, 0,8] | 0,049 [0,041, 0,056] | 0,046 [0,038, 0,055] |
| F − A | −2,1 [−3,0, −1,6] | −1,8 [−2,4, −1,2] | −2,2 [−3,1, −1,5] | −2,7 [−3,9, −1,6] | −0,002 [−0,007, 0,002] | −0,007 [−0,013, −0,001] |
| Brecha A → D cerrada por F | 25 % [19, 31] | 29 % [22, 36] | 21 % [14, 27] | 35 % [24, 45] | 4 % [−4, 14] | 13 % [2, 24] |

Multi-ramal (87 líneas): fantasma macro 19,8 → 16,6 % (D 7,2), no anunciado macro 15,8 → 12,6 % (D 1,1), Brier macro 0,121 → 0,117 [F − A: −0,003 (−0,010, 0,004)] (D 0,053); micro Brier 0,118 → 0,108. Un recorrido (42): F = A por construcción.
Coches ambiguos (0 < pA < 1, 2–15, micro): fantasma 46,6 → 34,0 % (D 10,8), no anunciado 48,9 → 33,3 % (D 2,8), Brier 0,232 → 0,208 (D 0,060).

**15–40 min (aparte, n = 5 365 277):** fantasma macro 27,2 → 24,8 % (D 15,3), no anunciado macro 18,0 → 15,1 % (D 1,0), Brier macro 0,169 → 0,172 [F − A: +0,003 (−0,003, +0,007)], micro 0,179 → 0,173. Franja < 2 min: fantasma macro 24,2 → 23,3, no anunciado 4,5 → 3,0, Brier micro 0,224 → 0,228.

**Calibración de F (2–15):** P < 0,1 (media 0,009, n = 204 082) pasa en el 22,3 % de los casos; P en [0,8, 0,9) acierta 58 %. F reparte bien la masa media (por eso baja fantasma y no anunciado) pero pone P casi 0 a coches que pasan: el Brier pierde lo que ganan las tasas.

## Por línea (2–15, macro por parada; 87 multi-ramal)
46 mejoran el Brier, 41 empeoran; 23 con IC95 de F − A < 0 y 13 con IC95 > 0. Mediana de la brecha de Brier cerrada: 3 %.

| Más ganan | Brier A → F (D) | F − A [IC95] | Brecha cerrada |
|---|---|---|---|
| 188 | 0,191 → 0,116 (0,045) | −0,075 [−0,113, −0,027] | 51 % |
| 45 | 0,160 → 0,088 (0,065) | −0,072 [−0,103, −0,046] | 76 % |
| 95 | 0,128 → 0,071 (0,022) | −0,057 [−0,091, −0,025] | 54 % |
| 21 | 0,159 → 0,106 (0,037) | −0,054 [−0,072, −0,036] | 44 % |
| 85 | 0,103 → 0,050 (0,022) | −0,053 [−0,078, −0,028] | 65 % |

| Más pierden | Brier A → F (D) | F − A [IC95] |
|---|---|---|
| 151 | 0,063 → 0,160 (0,038) | +0,097 [+0,038, +0,161] |
| 20 | 0,083 → 0,125 (0,052) | +0,042 [+0,010, +0,088] |
| 34 | 0,147 → 0,187 (0,149) | +0,040 [−0,002, +0,089] |
| 194 | 0,196 → 0,236 (0,172) | +0,040 [−0,005, +0,098] |
| 57 | 0,220 → 0,255 (0,151) | +0,035 [−0,015, +0,093] |

Empeoran > 0,01: 24 líneas (4, 9, 12, 20, 29, 31, 34, 42, 55, 57, 61, 62, 78, 93, 96, 114, 117, 151, 152, 164, 176, 181, 194, 195). La pérdida está en las filas con prior freq (sin salida en los últimos 40 min): 151 freq Brier 0,064 → 0,130 con 9,5 % de filas con P ≤ 0,1 que pasan; 20 freq 0,115 → 0,164. En la 34 empeora también con prior causal (0,109 → 0,145; el oráculo también da 0,145: servicio corto sin recorrido, `caballitos/`). Las que ganan lo hacen en freq, causal y revelado (188 revelado 0,276 → 0,051).

## Criterio
1. Brier macro F − A = −0,002 [−0,007, +0,002]: **no se cumple** (el IC cruza 0).
2. Fantasma y no anunciado, macro y micro: mejoran con IC95 < 0: **se cumple**.
3. 24 líneas empeoran el Brier > 0,01 (peor: 151, +0,097): **no se cumple**.

**F no sigue.** Baja fantasma y no anunciado (cierra 21–35 % de la brecha A → D), pero no el Brier macro y empeora 24 líneas: la evidencia de 40 min con prior freq queda confiada y equivocada (P < 0,1 con 22 % de pasos). El filtro calibrado por salida (`../INFORME.md`, ECE 0,003–0,006) no queda calibrado aplicado a cualquier coche en cualquier momento.

## Salvedad: circularidad de la verdad
La verdad (pasa / no pasa, a través del recorrido ex post) y el oráculo D salen del recorrido ex post del viaje, elegido por menor error perpendicular mediano: la misma información geométrica que usa la evidencia de F. Parte de lo que F gana puede ser acertar el desempate geométrico de la etiqueta y no el ramal real (sobre todo en ramales casi iguales: 21, 98, 180, 47). Lo chequea otro agente en la 39 contra CuandoSubo (`../verdad39/`); acá no se duplicó. La salvedad juega a favor de F: aun con esa ventaja posible, F no cumple el criterio.
