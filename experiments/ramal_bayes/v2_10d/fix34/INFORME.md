# La 34 con el 34A en las tablas de F2, y por qué el oráculo no mejora a v0 (2026-12-08)

## Pregunta
En `../INFORME.md` (147859c) la 34 empeora con F2-cal (Brier +0,058 sobre v0) porque las tablas de datos de F2 se armaron con G1, sin el 34A. (1) Con las tablas de la 34 recalculadas con g1p (G1 + 34A) en los mismos días fit, sin re-ajustar los parámetros globales, ¿cuánto se arregla? (2) ¿Por qué el oráculo D tampoco mejora a v0 en la 34 (D − A +0,032)?

## Método
- **Días fit**: los 14 de `../../v2/salidas/ajuste.json` (07-20, 07-23, 07-28, 07-31, 08-03, 08-06, 08-09, 08-12, 08-30, 09-01, 09-02, 09-12, 09-13, 09-14), solo la 34, re-segmentados con g1p (`fit.ps1`: `cache_dias` con `load_day` geo2 + geo3 sobre `data/ml/recorridos/g1_mas_propios/line_shapes`; candidatos v0 con `red.grabacion` y el export `path_v4_l1_s1_g1p`, lotes cada 20 min, como `../../v2/grab_fit.ps1`). El 34A rige en esas fechas (confirmado por el usuario el 2026-12-08).
- **Tablas de la 34 recalculadas** (`fix34.py`), el resto igual:
  - freq: viajes ex post g1p por recorrido en los 14 días (antes: 07-20 → 09-14 con G1). Liniers: 34-B 0,796, 34A 0,043, 34TB-C 0,161.
  - prior causal token (etapa 1): salidas y ramal revelado con la geometría g1p (`causal/eventos.py: detect, reveal`), etiqueta = recorrido ex post g1p del viaje que arranca en la cabecera; `causal/modelo.py: run_group` entrenado en los 14 días fit (antes: 07-20 → 09-14). Una cabecera multi-ramal: Liniers {34-B, 34A, 34TB-C}, 4 926 salidas de entrenamiento, 3 765 de los 10 días.
  - memoria del viaje anterior: tablas por cabecera con las 7 365 salidas fit extraídas con g1p (34-B 5 865, 34TB-C 1 188, 34A 312).
  - descriptores de F2-mlb de la 34: etapa 0 sobre el export g1p (3 ramales, solapamiento 0,999, divergencia 15 050 m), entropía y fuerza de memoria de las tablas nuevas.
- **Fijos** (de `ajuste.json`): ruido GPS, τ, T por grupo y π de F2-cal, pesos de F2-ml, λ, normalización de descriptores, coeficientes por línea de F2-mlc.
- **Medición**: los 10 días de `../` (caché g1p, candidatos v0 de `../grab`, filas E1 de `e1_g1p_10d`); features en vivo y pF recalculados solo para la 34; vara de `../vara.py` (mismo `sumas_todo`, mismos remuestreos B = 1000) solo para la 34.
- **Verificación**: con freq y etapa 1 originales, la extracción de la 34 reproduce `v2_10d/feat` (09-15 y 09-16: 2 553 y 2 544 consultas, todas las columnas iguales); la vara con el pF de `../` reproduce sus sumas y su fila de la 34.
- Variante de control: tablas nuevas salvo la memoria de la 34 (vacía).

## La 34, 2–15 min, Brier macro por parada (ponderado por tipo de día; IC95)
| Corrida | A | F2-cal | F2-mlb | D | F2-cal − A | F2-mlb − A | D − A |
|---|---|---|---|---|---|---|---|
| antes (`../`: tablas G1) | 0,106 | 0,164 | 0,169 | 0,138 | +0,058 [+0,023, +0,093] | +0,063 [+0,021, +0,107] | +0,032 [−0,011, +0,076] |
| **después (tablas g1p)** | 0,106 | **0,150** | 0,159 | 0,138 | **+0,044 [+0,015, +0,074]** | +0,053 [+0,015, +0,090] | +0,032 [−0,011, +0,076] |
| después, sin memoria de la 34 | 0,106 | 0,152 | 0,154 | 0,138 | +0,046 [+0,017, +0,077] | +0,048 [+0,014, +0,083] | igual |

Simple: F2-cal 0,164 → 0,150 (+0,044 [+0,015, +0,073]), F2-mlb 0,169 → 0,158 (+0,052 [+0,016, +0,089]).
Fantasma (ponderado; A 35,8 %, D 22,3 %): F2-cal 36,1 → 35,8 % (F2-cal − A −0,0 [−0,7, +0,6]), F2-mlb 34,8 → 34,6 %. No anunciado (A 20,1 %, D 0,9 %): F2-cal 16,8 → 17,4 %, F2-mlb 16,5 → 17,6 %.

**Las tablas g1p bajan el exceso de F2-cal en la 34 de +0,058 a +0,044, con IC95 todavía > 0.** La 34 sigue rompiendo el criterio 3 (umbral 0,01). No alcanza porque las tablas aprenden de la etiqueta ex post, y la etiqueta ex post casi nunca dice 34A (ver abajo): freq le da 4 %, la memoria lo ve en 312 de 7 365 salidas.

## Por qué el oráculo no mejora a v0 en la 34
Filas 2–15 con verdad, 10 días: 202 508; Brier micro A 0,103, D 0,138; exceso neto de D sobre A = Σ[(pD − y)² − (pA − y)²] = 6 972 (`salidas/oraculo_exceso.csv`).

| Dónde | Exceso de D | % del neto |
|---|---|---|
| Fantasma del oráculo (pD = 1, y = 0), todo | +18 255 | 262 % |
| ⤷ parada ≥ km 13,8, viaje ex post 34-B | **+15 914** | **228 %** |
| ⤷ parada ≥ km 13,8, viaje ex post 34TB-C | +626 | 9 % |
| Paradas < km 13,8 (todo: 34-B vs C, 34A, etc.) | +302 | 4 % |
| Coche en la cabecera de Liniers (≤ 600 m) | +248 | 4 % (541 de no anunciado: el coche esperando) |
| Coche en el lazo de CU (≤ 1,5 km del final del 34B) | 0 | 0 % |
| Aciertos del oráculo | −11 954 | −171 % |

Viajes ex post de Liniers hacia el norte en los 10 días (`salidas/oraculo_largo_viajes.csv`): geo3 etiqueta 3 218 como 34-B y **2 203 de ellos (68 %) nunca pasan del km 13,5 del 34B**; solo 181 viajes salen etiquetados 34A. El recorrido 34A no está mal dibujado: en el tronco común queda a 2,8 m (mediana) del 34B y tiene 0,01 km a más de 45 m de él (`salidas/oraculo_fidelidad_34A.csv`).

1. El exceso del oráculo es casi entero bondi fantasma en paradas del km 13,8 en adelante con el viaje ex post etiquetado 34-B: el coche es un corto (34A) que no llega ahí.
2. La causa es la etiqueta ex post: el 34A es un prefijo geométrico del 34B, un viaje corto es compatible con los dos y geo3 (menor error perpendicular mediano) elige el 34B; 68 % de los «34-B» hacia el norte no pasan del km 13,5.
3. La verdad está bien (el coche no cruza esas paradas, y y = 0); lo que falla es pD, que usa el recorrido ex post.
4. Lo demás pesa poco: 34-B contra C antes del km 13,8, +302 (4 %); la cabecera de Liniers, +248 (4 %, el coche esperando su próximo viaje); el lazo de CU, 0.
5. La misma etiqueta entrena freq, token y memoria de F2, así que el arreglo de tablas no puede dar más prior al 34A mientras geo3 no separe recorridos que son prefijo uno de otro (por ejemplo, por hasta dónde llega el viaje).

## Salvedades
- freq y token se reentrenaron solo con los 14 días fit (antes, todos los días de 07-20 a 09-14); la etiqueta de la etapa 1 toma `label_start_unknown` = falso (los viajes ex post de la caché no lo traen; la ventana de arranque [det − 900, det + 60] ya exige salir de la cabecera).
- El token en fit es dentro de muestra, como en `../../v2`.
- Mientras la etiqueta ex post confunda 34A con 34B, D de la 34 mide contra una verdad de recorrido equivocada en dos de cada tres salidas al norte; la regla 3b (excluir líneas donde el oráculo no mejora a v0) sigue sacando a la 34 por esa razón.

## Archivos
`fit.ps1` (caché y candidatos v0 de la 34 en días fit, g1p), `fix34.py` (pasos `eventos`, `token`, `freq`, `extraer`, `verificar`, `aplicar`, `aplicar_sin_memoria`, `vara`), `oraculo34.py`. Salidas en `salidas/`: `linea_34.csv` (A, F2-cal, F2-mla, F2-mlb, F2-mlc, D y diferencias con IC95, ponderado y simple, las tres corridas), `oraculo_exceso.csv`, `oraculo_largo_viajes.csv`, `oraculo_fidelidad_34A.csv`, `oraculo_revelado_vs_expost.csv`. Datos (fuera de git) en `data/ml/ramal_bayes/v2_10d/fix34/`: `cache/` (pickles de la 34 por día fit; las copias de los `.ndjson.gz` se borraron), `grab_fit/`, `etapa1/`, `freq34.json`, `feat/`, `feat_orig/` (verificación), `pF/`, `pF_sin_memoria/` (con `meta.json`: tablas y descriptor de la 34), `e1_34/`.
