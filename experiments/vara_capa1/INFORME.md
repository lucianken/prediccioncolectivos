# Capa 1 — línea de base v0 (2026-12-03; recorridos G1, 2026-12-06)

Vara de la capa 1 de ARQUITECTURA §5 (ADR 0009 de `bondi`) aplicada a la identificación v0 y al oráculo de ramal. 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04), 40 paradas por línea, instantes cada 10 min de 6 a 23 h. Modelo `path_v4_l1_s1` con los recorridos vigentes en esos días (G1: proyectoconsola 89bdc9c, 652 shapes; huella en `salidas/meta.json`), `red` 0.2.0. Reemplaza a la versión del 2026-12-03, medida con los recorridos del 2026-11-26 (G2, `path_v4_l1_s1_r20261126`); registro de error en RESULTADOS.md y líneas que cambian al final.

Cifras con ETA del modelo ≤ 15 min (conjunto anterior, sin franja «llegando» aparte), commit 44ff5b8: fantasma 13,4 % contra 7,7 % del oráculo, no anunciado 7,7 % contra 0,7 %, Brier 0,118 contra 0,069 (micro).

## Método

- Filas: `data/ml/replay/metricas_v2/e1_g1/` (`experiments/servicio_recorrido/metricas_v2/replay_e1.py`). Unidad (coche, parada, t) de V: coche con ping vigente (≤ 10 min) con la parada por delante en algún candidato.
- **ETA para filtrar** = columna `eta0` de `replay_e1.py` = `eta0_s` de `red.recorrido`: `max(0, ETA del modelo − antigüedad del ping)`, antigüedad = t − ts del último ping. Ya descuenta la antigüedad y no incluye `CABA_TS_OFFSET_S` (los 60 s de la app están solo en `eta_s`, que la vara no usa). El piso en 0 viene de la referencia: un ETA consumido (el coche ya pasó dentro de la resolución del dato) y el estado «llegando» valen 0.
- Conjuntos por `eta0`: **2–15 min (principal)**: 120 s < ETA ≤ 900 s (n = 3 422 166); **15–40 min**: 900 s < ETA ≤ 2400 s (n = 5 365 277); **franja < 2 min («llegando»)**: 0 ≤ ETA ≤ 120 s, con el ETA consumido (n = 602 949). La franja se informa aparte y no entra en el bondi fantasma ni en el no anunciado titulares. Las filas con ETA > 40 min no se miden. 2–15 + < 2 reproduce el conjunto ≤ 15 min anterior (4 025 115 filas).
- P de v0 = `pA` = fracción de los candidatos del coche (los de sentido conocido o, si no hay, los provisionales) que tienen la parada en su lista y por delante. P del oráculo = `pD` = 1 si el recorrido ex post del viaje en curso tiene la parada por delante, 0 si no; sin viaje ex post (`pD` NaN) se usa `pA` (2,4 % de las filas de 2–15; tabla sin esas filas en `salidas/tablas.md`).
- y = cruce firme en (t, t + 40 min] (vara corregida); «ya pasó» = 0; no verificables fuera: 43 846 de 3 466 012 filas de 2–15 (1,3 %), 70 206 de 5 435 483 en 15–40 (1,3 %) y 17 083 de 620 032 en la franja (2,8 %).
- Macro: promedio entre líneas del promedio entre paradas de la línea (`metricas.Boot`). Micro: Σ num / Σ den. IC95: bootstrap por cluster línea → día → parada, B = 1000, mismos remuestreos para v0 y oráculo.
- «Un recorrido»: 42 líneas con un solo ramal (`n_ramales` = 1 en `experiments/prior_ramal_cabecera/etapa0_lineas.csv`); «multi-ramal»: las 87 restantes. No es el conjunto `unico` de la etapa 0 del prior (51 líneas sin cabecera multi-ramal, que incluye líneas con 2 ramales en cabeceras distintas).
- Código: `capa1.py` (conjuntos, métricas y causas, puro), `enriquecer.py` (datos ex post por fila para las causas), `correr.py` (tablas), `verificar_v0.py`; tests en `test_capa1.py`. Salidas en `salidas/`: `tablas.md` (todas las tablas), `titular.csv`, `estratos.csv`, `causas_fantasma.csv`, `causas_no_anunciado.csv`, `calibracion.csv`, `por_linea.csv`. Pasos fuera de V por conjunto: `fuera_de_v/conjunto.py` → `fuera_de_v/salidas/conjunto_2_15.md`.

**pA = v0** (verificado sobre la versión G2 del 2026-12-03). Contra la `p` de `red.grabacion` con `ReglaV0` (`data/ml/replay/recorrido/{día}_v0*.parquet`), sumada sobre los candidatos que tienen la parada por delante: coincide (|dif| ≤ 0,002) en el 99,89 % de las filas de la 39 del 2026-09-15 (n = 61 244) y en el 99,72 % de la 8 del 2026-10-04 (n = 23 513). Las diferencias son coches con ping de 7–10 min de edad a los que el replay les da otro conjunto de candidatos (historial de 15 min del replay contra el de `red.grabacion`). Sumando sobre los candidatos que tienen la parada en la lista sin exigir que esté por delante (texto de §5), la 8 coincide en el 99,21 %: un candidato que ya dejó atrás la parada no aporta a P en `pA`.

## Titular

Porcentajes; Brier en unidades de P². Entre corchetes, IC95. La franja < 2 min va aparte (no es parte del titular).

| Conjunto | Líneas | n | Fantasma v0 micro | Fantasma oráculo micro | No anunciado v0 micro | No anunciado oráculo micro | Brier v0 micro | Brier oráculo micro |
|---|---|---|---|---|---|---|---|---|
| 2–15 | todas | 3 422 166 | 11,1 [9,4, 12,9] | 5,1 [4,1, 6,2] | 8,3 [6,8, 9,8] | 0,7 [0,5, 0,8] | 0,098 [0,087, 0,109] | 0,046 [0,038, 0,055] |
| 2–15 | multi-ramal | 2 498 060 | 14,3 [12,2, 16,6] | 5,9 [4,6, 7,4] | 11,3 [9,6, 13,2] | 0,8 [0,6, 1,0] | 0,118 [0,107, 0,128] | 0,050 [0,040, 0,062] |
| 2–15 | un recorrido | 924 106 | 4,0 [3,0, 5,3] | 3,4 [2,4, 4,5] | 1,7 [1,2, 2,4] | 0,5 [0,3, 0,7] | 0,043 [0,034, 0,055] | 0,035 [0,027, 0,047] |
| 15–40 | todas | 5 365 277 | 24,4 [21,7, 27,2] | 16,4 [14,6, 18,4] | 12,5 [10,2, 14,7] | 0,5 [0,4, 0,6] | 0,179 [0,167, 0,191] | 0,130 [0,117, 0,145] |
| 15–40 | multi-ramal | 4 063 322 | 30,0 [27,2, 33,1] | 18,6 [16,3, 21,1] | 17,4 [14,8, 20,0] | 0,6 [0,4, 0,7] | 0,200 [0,188, 0,212] | 0,136 [0,120, 0,156] |
| 15–40 | un recorrido | 1 301 955 | 11,5 [9,8, 13,6] | 11,2 [9,5, 13,2] | 1,8 [1,2, 2,4] | 0,3 [0,2, 0,4] | 0,113 [0,097, 0,132] | 0,110 [0,094, 0,128] |
| *< 2 (aparte)* | todas | 602 949 | 24,4 [22,6, 26,7] | 20,8 [19,6, 22,7] | 3,7 [2,7, 5,0] | 0,7 [0,5, 1,2] | 0,224 [0,209, 0,244] | 0,194 [0,183, 0,211] |
| *< 2 (aparte)* | multi-ramal | 429 808 | 25,7 [23,5, 28,3] | 21,2 [19,4, 23,3] | 5,0 [3,6, 7,0] | 0,9 [0,5, 1,4] | 0,229 [0,211, 0,252] | 0,194 [0,179, 0,213] |
| *< 2 (aparte)* | un recorrido | 173 141 | 21,4 [19,3, 24,4] | 20,0 [18,3, 22,3] | 0,9 [0,5, 1,6] | 0,5 [0,2, 0,9] | 0,209 [0,190, 0,234] | 0,196 [0,181, 0,214] |

| Conjunto | Líneas | Fantasma v0 macro | Fantasma oráculo macro | No anunciado v0 macro | No anunciado oráculo macro | Brier v0 macro | Brier oráculo macro |
|---|---|---|---|---|---|---|---|
| 2–15 | todas | 14,8 [12,6, 16,9] | 6,1 [4,9, 7,3] | 11,6 [10,0, 13,4] | 1,0 [0,7, 1,3] | 0,097 [0,087, 0,107] | 0,049 [0,041, 0,056] |
| 2–15 | multi-ramal | 19,8 [17,2, 22,3] | 7,2 [5,8, 8,9] | 15,8 [13,9, 17,8] | 1,1 [0,8, 1,4] | 0,121 [0,110, 0,132] | 0,053 [0,044, 0,063] |
| 2–15 | un recorrido | 4,4 [3,1, 6,1] | 3,7 [2,5, 5,4] | 2,8 [1,9, 3,9] | 0,7 [0,5, 1,1] | 0,049 [0,037, 0,063] | 0,039 [0,028, 0,051] |
| 15–40 | todas | 27,2 [24,2, 30,0] | 15,3 [13,7, 17,0] | 18,0 [15,7, 20,8] | 1,0 [0,7, 1,2] | 0,169 [0,158, 0,180] | 0,119 [0,108, 0,130] |
| 15–40 | multi-ramal | 34,9 [31,7, 37,9] | 17,5 [15,4, 19,4] | 24,8 [22,2, 27,4] | 1,1 [0,8, 1,4] | 0,195 [0,184, 0,204] | 0,124 [0,111, 0,136] |
| 15–40 | un recorrido | 11,2 [9,1, 13,9] | 10,8 [8,8, 13,3] | 4,1 [2,8, 5,8] | 0,7 [0,4, 1,1] | 0,117 [0,100, 0,138] | 0,108 [0,089, 0,129] |
| *< 2 (aparte)* | todas | 24,2 [22,6, 25,5] | 20,7 [19,4, 21,4] | 4,5 [3,6, 5,5] | 0,6 [0,4, 0,7] | 0,210 [0,200, 0,217] | 0,188 [0,178, 0,194] |
| *< 2 (aparte)* | multi-ramal | 25,9 [24,0, 27,5] | 21,0 [19,5, 22,0] | 6,1 [4,9, 7,4] | 0,6 [0,4, 0,9] | 0,215 [0,202, 0,222] | 0,186 [0,174, 0,193] |
| *< 2 (aparte)* | un recorrido | 20,7 [18,7, 22,4] | 20,0 [18,1, 21,5] | 1,1 [0,6, 1,6] | 0,4 [0,2, 0,8] | 0,201 [0,184, 0,216] | 0,194 [0,178, 0,207] |

**Pasos reales (cruces firmes en (t, t + 40 min]) por conjunto, estén o no en V.** Un coche en V se asigna al conjunto por su ETA en t; un coche fuera de V (sin ETA) por el tiempo real de paso (`tp`). Los pasos de coches con ETA > 40 min en t no se cuentan.

| Conjunto | Pasos | En V | Fuera de V: sin ping vigente | Fuera de V: con ping, sin la parada adelante | No anunciado v0 sobre todos los pasos | Ídem oráculo |
|---|---|---|---|---|---|---|
| 2–15 | 3 148 035 | 89,7 % | 1,6 % | 8,7 % | 17,8 % | 10,9 % |
| 15–40 | 5 439 492 | 66,0 % | 5,2 % | 28,8 % | 42,3 % | 34,3 % |
| < 2 (aparte) | 455 387 | 97,1 % | 0,0 % | 2,9 % | 6,6 % | 3,7 % |

«Con ping, sin la parada adelante»: el coche tiene ping de ≤ 10 min pero ningún candidato con la parada por delante (estado `pasado`, `sin_candidatos` o `sin_sentido`). El oráculo no cambia el conjunto V, así que estos pasos quedan no anunciados también con él.

### Pasos fuera de V en 2–15 min (clasificación de `fuera_de_v/`)

Fuera de V con ping: 274 967 pasos (8,73 % de los pasos del conjunto). Causa por paso (primera que vale, `fuera_de_v/clasificar.py`; clasificación por paso sin cambios respecto de `fuera_de_v/INFORME.md`); los fuera de V se asignan por `tp` ∈ (120, 900] s. La última columna es la franja < 2 min (`tp` ≤ 120 s; 13 258 pasos con ping, 2,91 % de sus pasos).

| Causa | Detalle | % de los pasos de 2–15 | % de fuera con ping | Franja < 2: % de sus pasos |
|---|---|---|---|---|
| **b) cabecera / entre viajes** (el paso es del viaje siguiente) | **total** | **4,98** | **57,1** | 0,15 |
| | entre viajes | 2,81 | 32,2 | 0,11 |
| | fin del viaje anterior | 2,17 | 24,9 | 0,05 |
| **e) sin candidatos** | **total** | **2,59** | **29,6** | 1,91 |
| | coche fuera del recorrido | 1,87 | 21,4 | 1,26 |
| | sentido incoherente | 0,72 | 8,3 | 0,65 |
| **a) sentido equivocado** | **total** | **0,94** | **10,8** | 0,54 |
| | por geometría | 0,57 | 6,5 | 0,24 |
| | por historial | 0,37 | 4,2 | 0,30 |
| **d) recorrido real no candidato** | total | 0,17 | 2,0 | 0,19 |
| **c) parada justo atrás** | | 0,04 | 0,5 | 0,11 |
| **f) otro** | | 0,00 | 0,0 | 0,00 |

En la franja los fuera de V son sobre todo coches sin candidatos (1,9 puntos); en 2–15 domina el viaje siguiente (cabecera / entre viajes).

## Estratos (2–15 min, micro salvo indicación)

| Estrato | Valor | n | Fantasma v0 | Fantasma oráculo | Fantasma v0 macro | No anunciado v0 | No anunciado oráculo | Brier v0 | Brier oráculo |
|---|---|---|---|---|---|---|---|---|---|
| Banda ETA | 2–3 min | 273 878 | 7,8 [6,4, 9,5] | 4,1 [3,2, 5,2] | 9,6 [8,0, 11,3] | 5,1 [3,8, 6,5] | 0,6 [0,4, 0,9] | 0,076 | 0,041 |
| Banda ETA | 3–7 min | 1 075 333 | 9,5 [7,9, 11,1] | 4,5 [3,5, 5,6] | 12,1 [10,2, 14,1] | 7,1 [5,6, 8,6] | 0,7 [0,5, 0,9] | 0,087 | 0,042 |
| Banda ETA | 7–15 min | 2 072 955 | 12,4 [10,5, 14,5] | 5,6 [4,5, 6,8] | 16,4 [14,0, 18,8] | 9,4 [7,7, 11,1] | 0,6 [0,5, 0,8] | 0,106 | 0,049 |
| Parada | tronco compartido | 1 456 663 | 9,0 [7,2, 10,9] | 5,1 [4,0, 6,4] | 11,4 [9,0, 13,8] | 5,6 [4,2, 7,3] | 0,7 [0,5, 1,0] | 0,086 | 0,051 |
| Parada | tramo exclusivo | 872 061 | 28,8 [23,2, 35,5] | 7,7 [4,8, 11,4] | 37,2 [31,7, 42,1] | 26,9 [22,1, 32,0] | 0,7 [0,4, 1,1] | 0,177 | 0,047 |
| Parada | sentido con un recorrido | 1 093 442 | 4,8 [3,7, 6,2] | 3,7 [2,9, 4,8] | 6,1 [4,0, 8,9] | 2,3 [1,5, 3,4] | 0,6 [0,4, 0,8] | 0,051 | 0,039 |
| Cabecera | parada a ≤ 2 km | 155 952 | 17,2 [12,4, 22,7] | 11,1 [7,8, 15,1] | 15,1 [11,2, 19,8] | 17,4 [12,7, 22,7] | 3,6 [2,5, 4,9] | 0,181 | 0,112 |
| Cabecera | parada a > 2 km | 3 266 214 | 10,8 [9,1, 12,7] | 4,8 [3,8, 5,9] | 14,7 [12,4, 16,9] | 7,9 [6,4, 9,4] | 0,5 [0,4, 0,7] | 0,094 | 0,043 |
| Coche | ramal revelado (pA = 1) | 2 453 373 | 4,4 [3,7, 5,3] | 3,9 [3,2, 4,7] | 6,2 [4,9, 7,5] | 0,0 | 0,2 [0,1, 0,3] | 0,044 | 0,041 |
| Coche | ambiguo (0 < pA < 1) | 968 793 | 46,6 [41,1, 51,5] | 10,8 [7,4, 15,1] | 51,5 [46,7, 53,1] | 48,9 [47,1, 50,7] | 2,8 [2,1, 3,7] | 0,232 | 0,060 |

- Parada: clase de `core.classify_stop` (la muestra de 40 paradas es mitad compartidas y mitad exclusivas en las líneas con ramales). «Tramo exclusivo» = la sirve un solo recorrido de su sentido (después de la divergencia); «tronco compartido» = la sirven ≥ 2.
- «Ramal revelado» se define por P: pA = 1 (todos los candidatos del coche sirven la parada, incluido el caso de un solo candidato). La marca `revelado` de `replay_e1.py` (evento de la etapa 5a) solo existe en las líneas con prior y no se usa.
- Masa (2–15 min): los coches ambiguos tienen el 15,7 % de Σ P y el 66,2 % de la masa de fantasma; las paradas de tramo exclusivo, el 18,2 % de Σ P, el 47,4 % del fantasma y el 59,3 % del no anunciado; las paradas a ≤ 2 km de la cabecera, el 4,2 % de Σ P y el 6,6 % del fantasma.

Calibración por deciles de P (2–15 min, v0): P = 0,5 → y = 0,55 (n = 555 019); P ≈ 0,33 → 0,33; P ≈ 0,66 → 0,64; P = 1 → 0,96 (n = 2 453 373). En 15–40 min: P = 0,5 → 0,47; P = 1 → 0,86. En la franja < 2 min: P = 1 → 0,78 (n = 519 996). Tabla completa: `salidas/calibracion.csv`.

## De dónde sale el bondi fantasma de v0

Masa Σ pA·(1 − y) por causa, en puntos del fantasma (aporte = masa de la causa / Σ pA; los aportes suman el fantasma, salvo redondeo). Causa por fila, en este orden:
- **sin ex post:** `pD` NaN.
- **ya pasó:** cruzó la parada entre su último ping y t (con cualquier `pD`).
- **ramal** (`pD` = 0): *ramal*: el recorrido ex post es del mismo sentido y no sirve la parada; *sentido*: el recorrido ex post es del otro grupo de cabecera (`core.direction_groups`); *atrás*: lo sirve pero la parada le queda atrás.
- **no-ramal** (`pD` = 1): *espera*: el último ping cae entre dos viajes (el recorrido ex post es el del próximo); *se corta*: el viaje ex post termina antes de llegar a la parada; *después de 40*: el viaje llega a la parada después de t + 40 min; *sin cruce firme*: llega en 40 min pero la verdad no registra cruce firme.
- Cruzado con las anteriores: *detenido* = se movió < 50 m entre el último ping y uno de 4–10 min antes.

| Causa | 2–15 todas, micro | % | 2–15 todas, macro | % | 2–15 multi-ramal, micro | 2–15 un recorrido, micro | 15–40 todas, micro | % | *< 2 (aparte), micro* |
|---|---|---|---|---|---|---|---|---|---|
| **ramal (total)** | **6,5** | **59,2** | **9,8** | **66,5** | **9,2** | **0,7** | **10,3** | **42,3** | *4,6* |
| — ramal, mismo sentido | 4,6 [3,6, 5,8] | 41,8 | 7,1 [5,7, 8,7] | 48,1 | 6,7 [5,4, 8,1] | 0,0 | 7,6 [5,9, 9,5] | 31,4 | 1,7 |
| — otro sentido | 1,9 [1,4, 2,6] | 17,2 | 2,7 [1,8, 3,8] | 18,2 | 2,5 [1,7, 3,4] | 0,7 [0,5, 0,9] | 2,7 [1,8, 3,7] | 10,9 | 2,6 |
| — parada atrás | 0,0 | 0,2 | 0,0 | 0,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,3 |
| **no-ramal (total)** | **3,2** | **28,4** | **3,4** | **22,9** | **3,5** | **2,4** | **11,9** | **48,6** | *18,0* |
| — ya pasó | 0,05 | 0,5 | 0,1 | 0,4 | 0,1 | 0,0 | 0,0 | 0,0 | 14,9 |
| — viaje se corta antes | 2,2 [1,7, 2,9] | 20,0 | 2,4 [1,9, 3,0] | 16,4 | 2,4 [1,8, 3,2] | 1,7 [1,1, 2,6] | 4,2 [3,3, 5,2] | 17,2 | 1,8 |
| — sin cruce firme | 0,8 [0,6, 1,0] | 7,1 | 0,8 [0,6, 1,0] | 5,4 | 0,9 [0,7, 1,2] | 0,5 [0,3, 0,8] | 0,9 [0,7, 1,2] | 3,8 | 1,1 |
| — espera entre viajes | 0,0 | 0,4 | 0,1 | 0,3 | 0,0 | 0,0 | 1,3 [0,9, 1,7] | 5,2 | 0,2 |
| — llega después de 40 min | 0,0 | 0,4 | 0,1 | 0,4 | 0,0 | 0,0 | 5,5 [4,7, 6,4] | 22,4 | 0,0 |
| **sin ex post** | **1,4 [1,0, 1,8]** | **12,3** | **1,6 [1,2, 2,1]** | **10,6** | **1,6 [1,1, 2,1]** | **0,9 [0,6, 1,4]** | **2,2 [1,8, 2,7]** | **9,1** | *1,9* |
| *detenido (cruce)* | 1,4 [1,1, 1,8] | 12,8 | 1,6 [1,3, 2,0] | 11,0 | 1,7 [1,2, 2,2] | 0,8 [0,5, 1,3] | 2,5 [2,1, 3,0] | 10,4 | 2,1 |
| **Fantasma v0** | **11,1** | 100 | **14,8** | 100 | **14,3** | **4,0** | **24,4** | 100 | *24,4* |

### «Ya pasó» de la línea de base anterior: franja < 2 min contra 2–15 min

De los 2,5 puntos de «ya pasó» del conjunto ≤ 15 min anterior (2,46 sobre Σ pA de 2–15 + < 2: masa 85 556 en 3 474 337), **2,42 puntos (98,2 %) quedaron en la franja < 2 min** y **0,04 puntos (1,8 %, masa 1 511) siguen en 2–15 min**. Dentro de la franja, «ya pasó» es el 14,9 % de Σ pA (61 % de su fantasma); dentro de 2–15, el 0,05 %.

Antigüedad del ping (t − ts del último ping) de la masa de «ya pasó», % de la masa de cada conjunto:

| Antigüedad del ping | < 2 min (franja) | 2–15 min |
|---|---|---|
| 0–1 min | 67,3 | 0,6 |
| 1–2 min | 18,7 | 2,0 |
| 2–3 min | 3,0 | 6,0 |
| 3–5 min | 7,0 | 54,2 |
| 5–7,5 min | 3,9 | 36,8 |
| 7,5–10 min | 0,1 | 0,6 |

En la franja el ping es reciente (86 % de la masa con ≤ 2 min) y el ETA ya está consumido (ETA = 0 en el 69,8 % de la masa, 0–2 min en el 30,2 %). Lo que queda en 2–15 es un ping de 3–7,5 min (91 %) del que el modelo todavía predice 2–5 min (97 % de la masa): coches que pasaron antes de lo que el modelo anticipaba.

- En los coches con ramal revelado (pA = 1) la causa ramal aporta 0,8 puntos de su Σ P; en los ambiguos, 38 puntos (línea de base anterior, ≤ 15 min).
- El oráculo (fantasma 5,1) no es la suma de no-ramal + sin ex post de v0 (4,6): con `pD` = 1 un coche no-ramal pesa 1 en lugar de pA.
- En «un recorrido» la causa *otro sentido* viene de coches con candidatos provisionales (sentido sin confirmar: candidatos de ambos sentidos).

### No anunciado de v0 (dentro de V)

Masa Σ (1 − pA)·y por causa, en puntos del no anunciado:

| Causa | 2–15 todas | % | 2–15 multi-ramal | 2–15 un recorrido | 15–40 todas | % | *< 2 (aparte)* |
|---|---|---|---|---|---|---|---|
| ramal o sentido (`pD` = 1: el recorrido ex post la sirve; P < 1 por no saberlo) | 8,0 [6,5, 9,4] | 96,0 | 10,9 [9,3, 12,8] | 1,5 [1,0, 2,1] | 12,3 [10,0, 14,6] | 98,5 | 3,4 |
| `pD` = 0 y pasa igual (el viaje del ping no es el del cruce) | 0,2 [0,1, 0,2] | 2,1 | 0,2 | 0,1 | 0,2 | 1,2 | 0,2 |
| sin ex post | 0,2 [0,1, 0,2] | 1,8 | 0,2 | 0,1 | 0,0 | 0,3 | 0,2 |
| **No anunciado v0** | **8,3** | 100 | **11,3** | **1,7** | **12,5** | 100 | *3,7* |

A esto se suman los pasos fuera de V (tabla de arriba): 10,3 % de los pasos de 2–15 min (1,6 % sin ping vigente, 8,7 % con ping sin la parada adelante), que ni v0 ni el oráculo anuncian.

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
| 61 | 12 632 | 0,088 | 0,09 | 0,04 | 0,037 | 0,082 | 0,088 | 0,007 | 0,034 | 0,047 | 0,001 | 0,022 | 0,009 |

Peores 5 por fantasma v0 entre las 129: 136 (0,567 [0,450, 0,689]), 164 (0,524 [0,388, 0,648]), 86 (0,432 [0,294, 0,518]), 180 (0,425 [0,341, 0,509]) y 57 (0,415 [0,316, 0,533]). La 57 y la 86 no tienen aviso de calidad baja.

## Qué dice

- En 2–15 min, v0 tiene 11,1 % de bondi fantasma y 8,3 % de no anunciado (micro); saber el ramal (oráculo) los baja a 5,1 % y 0,7 %, y el Brier de 0,098 a 0,046. La franja < 2 min (602 949 filas, 15 % del conjunto ≤ 15 min anterior) queda con 24,4 % de fantasma (20,8 % con el oráculo) y 3,7 % de no anunciado; allí el oráculo de ramal ayuda poco porque el fantasma es «ya pasó».
- Del fantasma de v0, el 59 % (6,5 puntos; 66 % macro) es ramal o sentido y el 28 % (3,2 puntos) no es ramal: viaje que se corta antes de la parada (2,2) y paso sin cruce firme (0,8); «ya pasó» casi desapareció (0,05). El 12 % restante no tiene recorrido ex post. El no anunciado dentro de V es ramal casi entero (96 %).
- El ramal se concentra en las 87 líneas multi-ramal (fantasma 14,3 contra 5,9 del oráculo), en las paradas de tramo exclusivo (28,8 contra 7,7; 47 % del fantasma y 59 % del no anunciado) y en los coches ambiguos (16 % de Σ P, 66 % del fantasma). En las 42 líneas de un recorrido el oráculo casi no cambia nada (4,0 contra 3,4).
- Lo no-ramal es un piso que la identificación de ramal no toca: domina en los coches con ramal revelado (4,4 % de fantasma con pA = 1) y cerca de la cabecera (17,2 % / 11,1 %). Se ataca con Σ p < 1 (viaje que termina antes), no con el ramal.
- Fuera de V queda el 10,3 % de los pasos de 2–15 min (8,7 % con ping vigente pero sin la parada por delante en ningún candidato; 57,1 % de ese grupo es el viaje siguiente en cabecera o entre viajes): no lo arregla ni el oráculo de ramal.
- En 15–40 min el peso se invierte: no-ramal 49 % (llega después de 40 min 5,5 puntos, se corta 4,2), ramal 42 %.
- La v0 está calibrada en sus valores intermedios (P = 0,5 → y = 0,55); lo que falta es información para separar ramales, no recalibrar 1/n. Vale para el conjunto 2–15 min. E1 (`prior_ramal_cabecera/INFORME.md`) da que calibrar 1/n cierra 15,4 % de la brecha, pero sobre otra población: V con ETA 0–40 min, que incluye la franja < 2 min y 15–40 (ahí P = 1 pasa 0,86). Re-medición de E1 en 2–15 en curso (2026-12-06).

## Líneas que cambian contra la versión con G2 (2026-12-03)

Titular 2–15 casi igual (fantasma macro 14,9 → 14,8 %, no anunciado 11,6 → 11,6 %, Brier macro 0,098 → 0,097). Cambian > 1 punto 9 de 129 líneas (fantasma o no anunciado de v0, macro por parada; n = filas de V):

| Línea | n G2 → G1 | Fantasma v0 | Fantasma oráculo | No anunciado v0 | Brier v0 | Diferencia de recorridos G2 → G1 |
|---|---|---|---|---|---|---|
| 102 | 39 794 → 33 955 | 0,167 → 0,069 | 0,159 → 0,054 | 0,007 → 0,021 | 0,166 → 0,072 | G2 suma 14 paradas (OSM, 2026-11-26) y corre las puntas ~100 m; con G1 hay menos filas en V y los pasos fuera de V con ping suben 14,8 → 25,7 % (`fuera_de_v/`): parte de la mejora es masa que pasa de fantasma a no anunciado fuera de V |
| 84 | 24 216 → 24 590 | 0,076 → 0,015 | 0,035 → 0,014 | 0,002 → 0,001 | 0,077 → 0,015 | en G2 el trazado 7424513 termina ~6 km antes de la cabecera (mismas paradas): «otro sentido» 0,043 → 0,002 |
| 7 | 16 390 → 17 032 | 0,286 → 0,316 | 0,077 → 0,127 | 0,179 → 0,189 | 0,170 → 0,186 | G2 tiene 7A más largos (+95–105 puntos) y +12 / −3 paradas; con G1 «se corta» 0,017 → 0,043 |
| 106 | 66 477 → 68 428 | 0,169 → 0,148 | 0,035 → 0,028 | 0,183 → 0,154 | 0,120 → 0,103 | G2: +12 / −7 paradas; con G1 «sin candidatos» fuera de V 5,2 → 0,6 % |
| 50 | 28 875 → 29 023 | 0,172 → 0,152 | 0,053 → 0,054 | 0,097 → 0,099 | 0,114 → 0,113 | una parada cambiada en 50C; ramal 0,109 → 0,088 |
| 47 | 21 438 → 19 244 | 0,204 → 0,214 | 0,099 → 0,090 | 0,086 → 0,102 | 0,142 → 0,151 | G1 tiene los 8 recorridos (G2 sin 47C y 47NO): más ambigüedad real |
| 39 | 55 110 → 54 502 | 0,238 → 0,224 | 0,029 → 0,023 | 0,245 → 0,241 | 0,136 → 0,126 | G2: +2 paradas y trazados algo más largos |
| 42 | 33 550 → 36 197 | 0,259 → 0,247 | 0,182 → 0,189 | 0,133 → 0,140 | 0,120 → 0,108 | G2 tiene el trazado del Trambus (desde 2026-11-25); con G1 «sin candidatos» fuera de V 12,0 → 3,1 % |
| 132 | 64 201 → 62 268 | 0,174 → 0,185 | 0,014 → 0,014 | 0,178 → 0,188 | 0,105 → 0,116 | G1 tiene los 6 recorridos (G2 sin 132ME): más ambigüedad real |

76 cambia < 1 punto (0,031 → 0,027); 115 y 151 no cambian. Tabla de G2: `data/ml/auditoria_g2_salidas/vara_capa1_salidas/por_linea.csv`.
