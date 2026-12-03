# Capa 1 — línea de base v0 (2026-12-03)

Vara de la capa 1 de ARQUITECTURA §5 (ADR 0009 de `bondi`) aplicada a la identificación v0 y al oráculo de ramal. 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04), 40 paradas por línea, instantes cada 10 min de 6 a 23 h. Modelo `path_v4_l1_s1_r20261126`, `red` 0.2.0.

Cifras con ETA del modelo ≤ 15 min (conjunto anterior, sin franja «llegando» aparte), commit 44ff5b8: fantasma 13,4 % contra 7,7 % del oráculo, no anunciado 7,7 % contra 0,7 %, Brier 0,118 contra 0,069 (micro).

## Método

- Filas: `data/ml/replay/metricas_v2/e1/` (`experiments/servicio_recorrido/metricas_v2/replay_e1.py`). Unidad (coche, parada, t) de V: coche con ping vigente (≤ 10 min) con la parada por delante en algún candidato.
- **ETA para filtrar** = columna `eta0` de `replay_e1.py` = `eta0_s` de `red.recorrido`: `max(0, ETA del modelo − antigüedad del ping)`, antigüedad = t − ts del último ping. Ya descuenta la antigüedad y no incluye `CABA_TS_OFFSET_S` (los 60 s de la app están solo en `eta_s`, que la vara no usa). El piso en 0 viene de la referencia: un ETA consumido (el coche ya pasó dentro de la resolución del dato) y el estado «llegando» valen 0.
- Conjuntos por `eta0`: **2–15 min (principal)**: 120 s < ETA ≤ 900 s (n = 3 425 979); **15–40 min**: 900 s < ETA ≤ 2400 s (n = 5 370 231); **franja < 2 min («llegando»)**: 0 ≤ ETA ≤ 120 s, con el ETA consumido (n = 600 768). La franja se informa aparte y no entra en el bondi fantasma ni en el no anunciado titulares. Las filas con ETA > 40 min no se miden. 2–15 + < 2 reproduce el conjunto ≤ 15 min anterior (4 026 747 filas).
- P de v0 = `pA` = fracción de los candidatos del coche (los de sentido conocido o, si no hay, los provisionales) que tienen la parada en su lista y por delante. P del oráculo = `pD` = 1 si el recorrido ex post del viaje en curso tiene la parada por delante, 0 si no; sin viaje ex post (`pD` NaN) se usa `pA` (2,5 % de las filas de 2–15; tabla sin esas filas en `salidas/tablas.md`).
- y = cruce firme en (t, t + 40 min] (vara corregida); «ya pasó» = 0; no verificables fuera: 43 729 de 3 469 708 filas de 2–15 (1,3 %), 69 743 de 5 439 974 en 15–40 (1,3 %) y 17 109 de 617 877 en la franja (2,8 %).
- Macro: promedio entre líneas del promedio entre paradas de la línea (`metricas.Boot`). Micro: Σ num / Σ den. IC95: bootstrap por cluster línea → día → parada, B = 1000, mismos remuestreos para v0 y oráculo.
- «Un recorrido»: 42 líneas con un solo ramal (`n_ramales` = 1 en `experiments/prior_ramal_cabecera/etapa0_lineas.csv`); «multi-ramal»: las 87 restantes.
- Código: `capa1.py` (conjuntos, métricas y causas, puro), `enriquecer.py` (datos ex post por fila para las causas), `correr.py` (tablas), `verificar_v0.py`; tests en `test_capa1.py`. Salidas en `salidas/`: `tablas.md` (todas las tablas), `titular.csv`, `estratos.csv`, `causas_fantasma.csv`, `causas_no_anunciado.csv`, `calibracion.csv`, `por_linea.csv`. Pasos fuera de V por conjunto: `fuera_de_v/conjunto.py` → `fuera_de_v/salidas/conjunto_2_15.md`.

**pA = v0.** Contra la `p` de `red.grabacion` con `ReglaV0` (`data/ml/replay/recorrido/{día}_v0*.parquet`), sumada sobre los candidatos que tienen la parada por delante: coincide (|dif| ≤ 0,002) en el 99,89 % de las filas de la 39 del 2026-09-15 (n = 61 244) y en el 99,72 % de la 8 del 2026-10-04 (n = 23 513). Las diferencias son coches con ping de 7–10 min de edad a los que el replay les da otro conjunto de candidatos (historial de 15 min del replay contra el de `red.grabacion`). Sumando sobre los candidatos que tienen la parada en la lista sin exigir que esté por delante (texto de §5), la 8 coincide en el 99,21 %: un candidato que ya dejó atrás la parada no aporta a P en `pA`.

## Titular

Porcentajes; Brier en unidades de P². Entre corchetes, IC95. La franja < 2 min va aparte (no es parte del titular).

| Conjunto | Líneas | n | Fantasma v0 micro | Fantasma oráculo micro | No anunciado v0 micro | No anunciado oráculo micro | Brier v0 micro | Brier oráculo micro |
|---|---|---|---|---|---|---|---|---|
| 2–15 | todas | 3 425 979 | 11,2 [9,6, 13,1] | 5,2 [4,2, 6,3] | 8,3 [6,8, 9,8] | 0,7 [0,5, 0,8] | 0,099 [0,089, 0,110] | 0,047 [0,039, 0,056] |
| 2–15 | multi-ramal | 2 497 187 | 14,3 [12,3, 16,6] | 5,9 [4,7, 7,4] | 11,3 [9,6, 13,3] | 0,7 [0,6, 1,0] | 0,118 [0,107, 0,129] | 0,050 [0,041, 0,062] |
| 2–15 | un recorrido | 928 792 | 4,5 [3,3, 6,5] | 3,8 [2,7, 5,5] | 1,7 [1,1, 2,4] | 0,5 [0,3, 0,8] | 0,049 [0,037, 0,068] | 0,040 [0,030, 0,055] |
| 15–40 | todas | 5 370 231 | 24,6 [22,0, 27,5] | 16,7 [14,8, 18,7] | 12,4 [10,2, 14,6] | 0,5 [0,4, 0,6] | 0,181 [0,169, 0,193] | 0,132 [0,119, 0,147] |
| 15–40 | multi-ramal | 4 052 594 | 30,0 [27,0, 33,2] | 18,6 [16,5, 21,2] | 17,3 [14,7, 20,0] | 0,5 [0,4, 0,7] | 0,200 [0,189, 0,211] | 0,136 [0,120, 0,155] |
| 15–40 | un recorrido | 1 317 637 | 12,5 [10,2, 15,5] | 12,2 [9,9, 15,2] | 1,8 [1,2, 2,4] | 0,4 [0,2, 0,7] | 0,123 [0,101, 0,152] | 0,121 [0,099, 0,150] |
| *< 2 (aparte)* | todas | 600 768 | 24,4 [22,6, 26,6] | 20,8 [19,6, 22,7] | 3,8 [2,8, 5,1] | 0,7 [0,5, 1,2] | 0,224 [0,209, 0,242] | 0,194 [0,184, 0,210] |
| *< 2 (aparte)* | multi-ramal | 428 299 | 25,7 [23,6, 28,4] | 21,2 [19,7, 23,2] | 5,0 [3,7, 7,0] | 0,9 [0,5, 1,5] | 0,230 [0,212, 0,252] | 0,194 [0,180, 0,212] |
| *< 2 (aparte)* | un recorrido | 172 469 | 21,4 [19,4, 24,2] | 19,9 [18,4, 22,1] | 1,0 [0,5, 1,6] | 0,5 [0,2, 0,9] | 0,209 [0,190, 0,233] | 0,194 [0,181, 0,211] |

| Conjunto | Líneas | Fantasma v0 macro | Fantasma oráculo macro | No anunciado v0 macro | No anunciado oráculo macro | Brier v0 macro | Brier oráculo macro |
|---|---|---|---|---|---|---|---|
| 2–15 | todas | 14,9 [12,8, 17,1] | 6,2 [5,0, 7,3] | 11,6 [10,0, 13,4] | 1,0 [0,7, 1,3] | 0,098 [0,088, 0,108] | 0,049 [0,042, 0,056] |
| 2–15 | multi-ramal | 19,8 [17,3, 22,3] | 7,2 [5,6, 8,8] | 15,8 [14,0, 17,7] | 1,1 [0,8, 1,4] | 0,121 [0,110, 0,132] | 0,053 [0,044, 0,062] |
| 2–15 | un recorrido | 4,8 [3,3, 6,7] | 4,0 [2,6, 5,9] | 2,8 [1,9, 3,9] | 0,8 [0,5, 1,2] | 0,052 [0,040, 0,068] | 0,042 [0,031, 0,057] |
| 15–40 | todas | 27,3 [24,4, 30,1] | 15,4 [13,7, 17,0] | 18,0 [15,5, 20,7] | 1,0 [0,7, 1,2] | 0,171 [0,159, 0,182] | 0,120 [0,108, 0,131] |
| 15–40 | multi-ramal | 34,9 [31,7, 37,9] | 17,4 [15,3, 19,3] | 24,7 [22,1, 27,4] | 1,0 [0,8, 1,4] | 0,195 [0,185, 0,204] | 0,123 [0,110, 0,135] |
| 15–40 | un recorrido | 11,7 [9,6, 14,5] | 11,2 [9,2, 13,9] | 4,0 [2,7, 5,8] | 0,9 [0,4, 1,4] | 0,121 [0,103, 0,144] | 0,114 [0,095, 0,138] |
| *< 2 (aparte)* | todas | 24,3 [22,6, 25,5] | 20,7 [19,4, 21,4] | 4,5 [3,6, 5,5] | 0,6 [0,4, 0,8] | 0,211 [0,200, 0,218] | 0,189 [0,179, 0,194] |
| *< 2 (aparte)* | multi-ramal | 25,9 [23,9, 27,4] | 21,0 [19,5, 22,1] | 6,1 [4,9, 7,3] | 0,6 [0,4, 0,9] | 0,215 [0,203, 0,224] | 0,186 [0,174, 0,193] |
| *< 2 (aparte)* | un recorrido | 20,9 [18,9, 22,7] | 20,0 [18,2, 21,5] | 1,1 [0,7, 1,7] | 0,5 [0,3, 0,8] | 0,203 [0,184, 0,216] | 0,195 [0,179, 0,206] |

**Pasos reales (cruces firmes en (t, t + 40 min]) por conjunto, estén o no en V.** Un coche en V se asigna al conjunto por su ETA en t; un coche fuera de V (sin ETA) por el tiempo real de paso (`tp`). Los pasos de coches con ETA > 40 min en t no se cuentan.

| Conjunto | Pasos | En V | Fuera de V: sin ping vigente | Fuera de V: con ping, sin la parada adelante | No anunciado v0 sobre todos los pasos | Ídem oráculo |
|---|---|---|---|---|---|---|
| 2–15 | 3 143 792 | 89,8 % | 1,6 % | 8,7 % | 17,7 % | 10,8 % |
| 15–40 | 5 421 740 | 66,1 % | 5,3 % | 28,5 % | 42,1 % | 34,2 % |
| < 2 (aparte) | 454 549 | 96,9 % | 0,0 % | 3,1 % | 6,8 % | 3,8 % |

«Con ping, sin la parada adelante»: el coche tiene ping de ≤ 10 min pero ningún candidato con la parada por delante (estado `pasado`, `sin_candidatos` o `sin_sentido`). El oráculo no cambia el conjunto V, así que estos pasos quedan no anunciados también con él.

### Pasos fuera de V en 2–15 min (clasificación de `fuera_de_v/`)

Fuera de V con ping: 272 062 pasos (8,65 % de los pasos del conjunto). Causa por paso (primera que vale, `fuera_de_v/clasificar.py`; clasificación por paso sin cambios respecto de `fuera_de_v/INFORME.md`); los fuera de V se asignan por `tp` ∈ (120, 900] s. La última columna es la franja < 2 min (`tp` ≤ 120 s; 13 921 pasos con ping, 3,06 % de sus pasos).

| Causa | Detalle | % de los pasos de 2–15 | % de fuera con ping | Franja < 2: % de sus pasos |
|---|---|---|---|---|
| **b) cabecera / entre viajes** (el paso es del viaje siguiente) | **total** | **4,81** | **55,6** | 0,17 |
| | entre viajes | 2,79 | 32,2 | 0,11 |
| | fin del viaje anterior | 2,02 | 23,4 | 0,06 |
| **e) sin candidatos** | **total** | **2,71** | **31,3** | 2,04 |
| | coche fuera del recorrido | 1,99 | 23,0 | 1,45 |
| | sentido incoherente | 0,72 | 8,3 | 0,59 |
| **a) sentido equivocado** | **total** | **0,91** | **10,5** | 0,54 |
| | por geometría | 0,58 | 6,7 | 0,27 |
| | por historial | 0,33 | 3,8 | 0,27 |
| **d) recorrido real no candidato** | total | 0,17 | 2,0 | 0,20 |
| **c) parada justo atrás** | | 0,04 | 0,5 | 0,11 |
| **f) otro** | | 0,00 | 0,0 | 0,00 |

En la franja los fuera de V son sobre todo coches sin candidatos (2,0 puntos); en 2–15 domina el viaje siguiente (cabecera / entre viajes).

## Estratos (2–15 min, micro salvo indicación)

| Estrato | Valor | n | Fantasma v0 | Fantasma oráculo | Fantasma v0 macro | No anunciado v0 | No anunciado oráculo | Brier v0 | Brier oráculo |
|---|---|---|---|---|---|---|---|---|---|
| Banda ETA | 2–3 min | 273 370 | 7,9 [6,6, 9,5] | 4,1 [3,3, 5,3] | 9,7 [8,1, 11,4] | 5,2 [3,9, 6,7] | 0,6 [0,4, 0,9] | 0,076 | 0,041 |
| Banda ETA | 3–7 min | 1 076 103 | 9,6 [8,2, 11,3] | 4,6 [3,6, 5,7] | 12,2 [10,4, 14,0] | 7,1 [5,7, 8,8] | 0,7 [0,5, 0,9] | 0,088 | 0,043 |
| Banda ETA | 7–15 min | 2 076 506 | 12,6 [10,8, 14,7] | 5,8 [4,6, 7,0] | 16,5 [14,1, 18,9] | 9,4 [7,8, 11,0] | 0,7 [0,5, 0,8] | 0,108 | 0,050 |
| Parada | tronco compartido | 1 449 437 | 8,9 [7,1, 10,9] | 5,2 [4,0, 6,4] | 11,3 [8,9, 13,8] | 5,5 [4,0, 7,2] | 0,7 [0,5, 0,9] | 0,086 | 0,051 |
| Parada | tramo exclusivo | 878 747 | 28,9 [23,2, 35,1] | 7,7 [4,7, 11,9] | 37,1 [31,4, 42,0] | 27,1 [22,2, 31,9] | 0,8 [0,4, 1,3] | 0,177 | 0,047 |
| Parada | sentido con un recorrido | 1 097 795 | 5,3 [3,9, 7,1] | 4,1 [3,0, 5,5] | 6,5 [4,4, 9,4] | 2,3 [1,5, 3,4] | 0,6 [0,4, 0,9] | 0,055 | 0,043 |
| Cabecera | parada a ≤ 2 km | 162 815 | 18,5 [13,5, 24,0] | 11,7 [8,4, 15,8] | 16,6 [12,1, 21,5] | 18,2 [13,1, 24,5] | 3,6 [2,6, 5,0] | 0,190 | 0,115 |
| Cabecera | parada a > 2 km | 3 263 164 | 10,9 [9,3, 12,7] | 4,9 [3,9, 6,0] | 14,7 [12,6, 17,0] | 7,9 [6,4, 9,3] | 0,5 [0,4, 0,7] | 0,095 | 0,044 |
| Coche | ramal revelado (pA = 1) | 2 459 566 | 4,7 [3,9, 5,7] | 4,1 [3,3, 4,9] | 6,4 [5,0, 7,6] | 0,0 | 0,2 [0,2, 0,3] | 0,047 | 0,043 |
| Coche | ambiguo (0 < pA < 1) | 966 413 | 46,5 [41,4, 51,6] | 10,7 [7,3, 14,7] | 51,6 [46,9, 53,3] | 49,0 [47,2, 50,7] | 2,8 [2,1, 3,7] | 0,232 | 0,059 |

- Parada: clase de `core.classify_stop` (la muestra de 40 paradas es mitad compartidas y mitad exclusivas en las líneas con ramales). «Tramo exclusivo» = la sirve un solo recorrido de su sentido (después de la divergencia); «tronco compartido» = la sirven ≥ 2.
- «Ramal revelado» se define por P: pA = 1 (todos los candidatos del coche sirven la parada, incluido el caso de un solo candidato). La marca `revelado` de `replay_e1.py` (evento de la etapa 5a) solo existe en las líneas con prior y no se usa.
- Masa (2–15 min): los coches ambiguos tienen el 15,7 % de Σ P y el 64,7 % de la masa de fantasma; las paradas de tramo exclusivo, el 18,3 % de Σ P, el 47,0 % del fantasma y el 60,0 % del no anunciado; las paradas a ≤ 2 km de la cabecera, el 4,4 % de Σ P y el 7,2 % del fantasma.

Calibración por deciles de P (2–15 min, v0): P = 0,5 → y = 0,54 (n = 570 451); P ≈ 0,33 → 0,32; P ≈ 0,66 → 0,65; P = 1 → 0,95 (n = 2 459 566). En 15–40 min: P = 0,5 → 0,47; P = 1 → 0,85. En la franja < 2 min: P = 1 → 0,78 (n = 517 956). Tabla completa: `salidas/calibracion.csv`.

## De dónde sale el bondi fantasma de v0

Masa Σ pA·(1 − y) por causa, en puntos del fantasma (aporte = masa de la causa / Σ pA; los aportes suman el fantasma, salvo redondeo). Causa por fila, en este orden:
- **sin ex post:** `pD` NaN.
- **ya pasó:** cruzó la parada entre su último ping y t (con cualquier `pD`).
- **ramal** (`pD` = 0): *ramal*: el recorrido ex post es del mismo sentido y no sirve la parada; *sentido*: el recorrido ex post es del otro grupo de cabecera (`core.direction_groups`); *atrás*: lo sirve pero la parada le queda atrás.
- **no-ramal** (`pD` = 1): *espera*: el último ping cae entre dos viajes (el recorrido ex post es el del próximo); *se corta*: el viaje ex post termina antes de llegar a la parada; *después de 40*: el viaje llega a la parada después de t + 40 min; *sin cruce firme*: llega en 40 min pero la verdad no registra cruce firme.
- Cruzado con las anteriores: *detenido* = se movió < 50 m entre el último ping y uno de 4–10 min antes.

| Causa | 2–15 todas, micro | % | 2–15 todas, macro | % | 2–15 multi-ramal, micro | 2–15 un recorrido, micro | 15–40 todas, micro | % | *< 2 (aparte), micro* |
|---|---|---|---|---|---|---|---|---|---|
| **ramal (total)** | **6,5** | **58,4** | **9,9** | **66,3** | **9,2** | **0,7** | **10,3** | **41,6** | *4,6* |
| — ramal, mismo sentido | 4,6 [3,6, 5,7] | 40,8 | 7,1 [5,7, 8,6] | 47,6 | 6,7 [5,3, 8,0] | 0,0 | 7,6 [5,9, 9,4] | 30,7 | 1,7 |
| — otro sentido | 1,9 [1,4, 2,6] | 17,3 | 2,8 [1,9, 3,8] | 18,5 | 2,5 [1,8, 3,4] | 0,7 [0,5, 1,1] | 2,7 [1,8, 3,7] | 10,8 | 2,6 |
| — parada atrás | 0,0 | 0,3 | 0,0 | 0,2 | 0,0 | 0,0 | 0,0 | 0,1 | 0,3 |
| **no-ramal (total)** | **3,2** | **29,0** | **3,6** | **23,0** | **3,4** | **2,6** | **12,1** | **49,0** | *18,0* |
| — ya pasó | 0,05 | 0,5 | 0,1 | 0,3 | 0,1 | 0,0 | 0,0 | 0,0 | 14,9 |
| — viaje se corta antes | 2,3 [1,8, 3,0] | 20,5 | 2,5 [1,9, 3,1] | 16,5 | 2,4 [1,8, 3,2] | 2,0 [1,2, 3,3] | 4,4 [3,4, 5,6] | 17,7 | 1,8 |
| — sin cruce firme | 0,8 [0,6, 1,0] | 7,2 | 0,8 [0,6, 1,0] | 5,5 | 0,9 [0,7, 1,1] | 0,6 [0,4, 0,9] | 1,0 [0,8, 1,3] | 3,9 | 1,1 |
| — espera entre viajes | 0,0 | 0,4 | 0,1 | 0,3 | 0,0 | 0,0 | 1,3 [1,0, 1,8] | 5,4 | 0,2 |
| — llega después de 40 min | 0,0 | 0,4 | 0,1 | 0,4 | 0,0 | 0,0 | 5,4 [4,6, 6,4] | 22,0 | 0,0 |
| **sin ex post** | **1,4 [1,1, 1,9]** | **12,7** | **1,6 [1,2, 2,1]** | **10,7** | **1,6 [1,1, 2,2]** | **1,0 [0,6, 1,5]** | **2,3 [1,8, 2,8]** | **9,4** | *1,9* |
| *detenido (cruce)* | 1,5 [1,1, 1,8] | 12,9 | 1,6 [1,3, 2,0] | 11,0 | 1,7 [1,3, 2,2] | 0,9 [0,6, 1,3] | 2,6 [2,1, 3,1] | 10,6 | 2,1 |
| **Fantasma v0** | **11,2** | 100 | **14,9** | 100 | **14,3** | **4,5** | **24,6** | 100 | *24,4* |

### «Ya pasó» de la línea de base anterior: franja < 2 min contra 2–15 min

De los 2,4 puntos de «ya pasó» del conjunto ≤ 15 min anterior (2,45 sobre Σ pA de 2–15 + < 2: masa 85 172 en 3 476 726), **2,41 puntos (98,2 %) quedaron en la franja < 2 min** y **0,04 puntos (1,8 %, masa 1 508) siguen en 2–15 min**. Dentro de la franja, «ya pasó» es el 14,9 % de Σ pA (61 % de su fantasma); dentro de 2–15, el 0,05 %.

Antigüedad del ping (t − ts del último ping) de la masa de «ya pasó», % de la masa de cada conjunto:

| Antigüedad del ping | < 2 min (franja) | 2–15 min |
|---|---|---|
| 0–1 min | 67,3 | 0,7 |
| 1–2 min | 18,7 | 1,9 |
| 2–3 min | 3,0 | 6,0 |
| 3–5 min | 7,0 | 54,5 |
| 5–7,5 min | 3,9 | 36,4 |
| 7,5–10 min | 0,1 | 0,6 |

En la franja el ping es reciente (86 % de la masa con ≤ 2 min) y el ETA ya está consumido (ETA = 0 en el 69,8 % de la masa, 0–2 min en el 30,2 %). Lo que queda en 2–15 es un ping de 3–7,5 min (91 %) del que el modelo todavía predice 2–5 min (97 % de la masa): coches que pasaron antes de lo que el modelo anticipaba.

- En los coches con ramal revelado (pA = 1) la causa ramal aporta 0,8 puntos de su Σ P; en los ambiguos, 38 puntos (línea de base anterior, ≤ 15 min).
- El oráculo (fantasma 5,2) no es la suma de no-ramal + sin ex post de v0 (4,6): con `pD` = 1 un coche no-ramal pesa 1 en lugar de pA.
- En «un recorrido» la causa *otro sentido* viene de coches con candidatos provisionales (sentido sin confirmar: candidatos de ambos sentidos).

### No anunciado de v0 (dentro de V)

Masa Σ (1 − pA)·y por causa, en puntos del no anunciado:

| Causa | 2–15 todas | % | 2–15 multi-ramal | 2–15 un recorrido | 15–40 todas | % | *< 2 (aparte)* |
|---|---|---|---|---|---|---|---|
| ramal o sentido (`pD` = 1: el recorrido ex post la sirve; P < 1 por no saberlo) | 8,0 [6,6, 9,5] | 96,1 | 10,9 [9,3, 12,8] | 1,5 [1,0, 2,1] | 12,2 [10,1, 14,5] | 98,5 | 3,4 |
| `pD` = 0 y pasa igual (el viaje del ping no es el del cruce) | 0,2 [0,1, 0,2] | 2,0 | 0,2 | 0,1 | 0,1 | 1,2 | 0,2 |
| sin ex post | 0,2 [0,1, 0,2] | 1,9 | 0,2 | 0,1 | 0,0 | 0,3 | 0,2 |
| **No anunciado v0** | **8,3** | 100 | **11,3** | **1,7** | **12,4** | 100 | *3,8* |

A esto se suman los pasos fuera de V (tabla de arriba): 10,2 % de los pasos de 2–15 min (1,6 % sin ping vigente, 8,7 % con ping sin la parada adelante), que ni v0 ni el oráculo anuncian.

## Líneas peores

Las 22 con aviso de calidad baja (ARQUITECTURA §6.1) + 164, 61 y 88, 2–15 min, macro por parada dentro de la línea (fracciones). Ramal = ramal + otro sentido + parada atrás. Tabla de las 129 con IC95: `salidas/por_linea.csv`.

| Línea | n | Fantasma v0 | Fantasma oráculo | No anun. v0 | No anun. oráculo | Brier v0 | Brier oráculo | Fant. ramal | Fant. no-ramal | Fant. sin ex post | ya pasó | se corta | sin cruce firme |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 136 | 7 814 | 0,567 | 0,183 | 0,297 | 0,013 | 0,278 | 0,106 | 0,465 | 0,096 | 0,006 | 0,000 | 0,088 | 0,006 |
| 164 | 11 815 | 0,524 | 0,469 | 0,192 | 0,03 | 0,18 | 0,171 | 0,277 | 0,148 | 0,099 | 0,000 | 0,114 | 0,03 |
| 180 | 27 422 | 0,425 | 0,075 | 0,398 | 0,001 | 0,162 | 0,035 | 0,372 | 0,028 | 0,024 | 0,000 | 0,005 | 0,02 |
| 28 | 64 615 | 0,41 | 0,262 | 0,305 | 0,072 | 0,135 | 0,062 | 0,326 | 0,057 | 0,026 | 0,000 | 0,049 | 0,007 |
| 96 | 21 805 | 0,387 | 0,137 | 0,288 | 0,025 | 0,147 | 0,066 | 0,32 | 0,048 | 0,019 | 0,001 | 0,04 | 0,006 |
| 197 | 21 753 | 0,367 | 0,082 | 0,323 | 0,019 | 0,155 | 0,043 | 0,314 | 0,038 | 0,016 | 0,000 | 0,024 | 0,013 |
| 194 | 33 594 | 0,34 | 0,246 | 0,212 | 0,008 | 0,196 | 0,172 | 0,152 | 0,154 | 0,034 | 0,000 | 0,118 | 0,035 |
| 188 | 23 068 | 0,324 | 0,059 | 0,274 | 0,003 | 0,191 | 0,045 | 0,275 | 0,043 | 0,006 | 0,000 | 0,035 | 0,008 |
| 159 | 11 187 | 0,303 | 0,275 | 0,122 | 0,006 | 0,227 | 0,191 | 0,029 | 0,149 | 0,125 | 0,001 | 0,108 | 0,038 |
| 182 | 19 175 | 0,296 | 0,046 | 0,222 | 0,01 | 0,15 | 0,045 | 0,264 | 0,032 | 0,001 | 0,001 | 0,029 | 0,002 |
| 21 | 57 938 | 0,296 | 0,087 | 0,27 | 0,006 | 0,159 | 0,037 | 0,259 | 0,022 | 0,016 | 0,000 | 0,015 | 0,006 |
| 145 | 19 380 | 0,295 | 0,12 | 0,179 | 0,003 | 0,211 | 0,114 | 0,181 | 0,111 | 0,003 | 0,000 | 0,1 | 0,01 |
| 8 | 25 364 | 0,289 | 0,077 | 0,217 | 0,045 | 0,189 | 0,09 | 0,227 | 0,045 | 0,017 | 0,001 | 0,03 | 0,013 |
| 55 | 33 552 | 0,272 | 0,07 | 0,273 | 0,018 | 0,137 | 0,028 | 0,192 | 0,011 | 0,069 | 0,000 | 0,007 | 0,003 |
| 98 | 42 291 | 0,228 | 0,076 | 0,201 | 0,002 | 0,135 | 0,058 | 0,172 | 0,053 | 0,003 | 0,000 | 0,009 | 0,043 |
| 95 | 29 349 | 0,224 | 0,02 | 0,219 | 0,013 | 0,128 | 0,022 | 0,206 | 0,007 | 0,011 | 0,000 | 0,002 | 0,004 |
| 45 | 33 535 | 0,219 | 0,075 | 0,186 | 0,003 | 0,16 | 0,065 | 0,152 | 0,061 | 0,006 | 0,001 | 0,047 | 0,013 |
| 100 | 34 277 | 0,213 | 0,038 | 0,201 | 0,006 | 0,135 | 0,034 | 0,182 | 0,025 | 0,006 | 0,001 | 0,018 | 0,005 |
| 80 | 29 476 | 0,159 | 0,035 | 0,185 | 0,001 | 0,118 | 0,031 | 0,125 | 0,023 | 0,011 | 0,001 | 0,016 | 0,005 |
| 118 | 43 430 | 0,146 | 0,097 | 0,141 | 0,027 | 0,12 | 0,076 | 0,063 | 0,041 | 0,043 | 0,001 | 0,009 | 0,021 |
| 166 | 24 264 | 0,135 | 0,09 | 0,086 | 0,007 | 0,093 | 0,074 | 0,066 | 0,038 | 0,031 | 0,001 | 0,032 | 0,004 |
| 88 | 13 483 | 0,112 | 0,078 | 0,043 | 0,008 | 0,087 | 0,066 | 0,039 | 0,055 | 0,017 | 0,001 | 0,048 | 0,005 |
| 160 | 18 389 | 0,102 | 0,053 | 0,064 | 0,002 | 0,082 | 0,046 | 0,055 | 0,041 | 0,005 | 0,000 | 0,029 | 0,011 |
| 29 | 29 705 | 0,099 | 0,039 | 0,208 | 0,008 | 0,137 | 0,043 | 0,057 | 0,024 | 0,017 | 0,001 | 0,014 | 0,009 |
| 61 | 12 301 | 0,087 | 0,089 | 0,037 | 0,033 | 0,081 | 0,086 | 0,006 | 0,035 | 0,046 | 0,001 | 0,023 | 0,009 |

Peores 5 por fantasma v0 entre las 129: 136 (0,567 [0,450, 0,689]), 164 (0,524 [0,388, 0,648]), 86 (0,432 [0,294, 0,518]), 180 (0,425 [0,341, 0,509]) y 57 (0,415 [0,316, 0,533]). La 57 y la 86 no tienen aviso de calidad baja.

## Qué dice

- En 2–15 min, v0 tiene 11,2 % de bondi fantasma y 8,3 % de no anunciado (micro); saber el ramal (oráculo) los baja a 5,2 % y 0,7 %, y el Brier de 0,099 a 0,047. La franja < 2 min (600 768 filas, 15 % del conjunto ≤ 15 min anterior) queda con 24,4 % de fantasma (20,8 % con el oráculo) y 3,8 % de no anunciado; allí el oráculo de ramal ayuda poco porque el fantasma es «ya pasó».
- Del fantasma de v0, el 58 % (6,5 puntos; 66 % macro) es ramal o sentido y el 29 % (3,2 puntos) no es ramal: viaje que se corta antes de la parada (2,3) y paso sin cruce firme (0,8); «ya pasó» casi desapareció (0,05). El 13 % restante no tiene recorrido ex post. El no anunciado dentro de V es ramal casi entero (96 %).
- El ramal se concentra en las 87 líneas multi-ramal (fantasma 14,3 contra 5,9 del oráculo), en las paradas de tramo exclusivo (28,9 contra 7,7; 47 % del fantasma y 60 % del no anunciado) y en los coches ambiguos (16 % de Σ P, 65 % del fantasma). En las 42 líneas de un recorrido el oráculo casi no cambia nada (4,5 contra 3,8).
- Lo no-ramal es un piso que la identificación de ramal no toca: domina en los coches con ramal revelado (4,7 % de fantasma con pA = 1) y cerca de la cabecera (18,5 % / 11,7 %). Se ataca con Σ p < 1 (viaje que termina antes), no con el ramal.
- Fuera de V queda el 10,2 % de los pasos de 2–15 min (8,7 % con ping vigente pero sin la parada por delante en ningún candidato; 55,6 % de ese grupo es el viaje siguiente en cabecera o entre viajes): no lo arregla ni el oráculo de ramal.
- En 15–40 min el peso se invierte: no-ramal 49 % (llega después de 40 min 5,4 puntos, se corta 4,4), ramal 42 %.
- La v0 está calibrada en sus valores intermedios (P = 0,5 → y = 0,54); lo que falta es información para separar ramales, no recalibrar 1/n.
