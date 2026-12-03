# Capa 1 — línea de base v0 (2026-12-03)

Vara de la capa 1 de ARQUITECTURA §5 (ADR 0009 de `bondi`) aplicada a la identificación v0 y al oráculo de ramal. 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04), 40 paradas por línea, instantes cada 10 min de 6 a 23 h. Modelo `path_v4_l1_s1_r20261126`, `red` 0.2.0.

## Método

- Filas: `data/ml/replay/metricas_v2/e1/` (`experiments/servicio_recorrido/metricas_v2/replay_e1.py`). Unidad (coche, parada, t) de V: coche con ping vigente (≤ 10 min) con la parada por delante en algún candidato.
- P de v0 = `pA` = fracción de los candidatos del coche (los de sentido conocido o, si no hay, los provisionales) que tienen la parada en su lista y por delante. P del oráculo = `pD` = 1 si el recorrido ex post del viaje en curso tiene la parada por delante, 0 si no; sin viaje ex post (`pD` NaN) se usa `pA` (2,5 % de las filas ≤ 15 min; tabla sin esas filas en `salidas/tablas.md`).
- y = cruce firme en (t, t + 40 min] (vara corregida); «ya pasó» = 0; no verificables fuera: 60 838 de 4 087 585 filas ≤ 15 min (1,5 %) y 69 743 de 5 439 974 en 15–40 (1,3 %).
- Conjuntos por ETA del modelo sin el corrimiento de 60 s (`eta0`): ≤ 15 min (principal, n = 4 026 747) y 15–40 min (n = 5 370 231).
- Macro: promedio entre líneas del promedio entre paradas de la línea (`metricas.Boot`). Micro: Σ num / Σ den. IC95: bootstrap por cluster línea → día → parada, B = 1000, mismos remuestreos para v0 y oráculo.
- «Un recorrido»: 42 líneas con un solo ramal (`n_ramales` = 1 en `experiments/prior_ramal_cabecera/etapa0_lineas.csv`); «multi-ramal»: las 87 restantes.
- Código: `capa1.py` (métricas y causas, puro), `enriquecer.py` (datos ex post por fila para las causas), `correr.py` (tablas), `verificar_v0.py`; tests en `test_capa1.py`. Salidas en `salidas/`: `tablas.md` (todas las tablas), `titular.csv`, `estratos.csv`, `causas_fantasma.csv`, `causas_no_anunciado.csv`, `calibracion.csv`, `por_linea.csv`.

**pA = v0.** Contra la `p` de `red.grabacion` con `ReglaV0` (`data/ml/replay/recorrido/{día}_v0*.parquet`), sumada sobre los candidatos que tienen la parada por delante: coincide (|dif| ≤ 0,002) en el 99,89 % de las filas de la 39 del 2026-09-15 (n = 61 244) y en el 99,72 % de la 8 del 2026-10-04 (n = 23 513). Las diferencias son coches con ping de 7–10 min de edad a los que el replay les da otro conjunto de candidatos (historial de 15 min del replay contra el de `red.grabacion`). Sumando sobre los candidatos que tienen la parada en la lista sin exigir que esté por delante (texto de §5), la 8 coincide en el 99,21 %: un candidato que ya dejó atrás la parada no aporta a P en `pA`.

## Titular

Porcentajes; Brier en unidades de P². Entre corchetes, IC95.

| Conjunto | Líneas | n | Fantasma v0 micro | Fantasma oráculo micro | No anunciado v0 micro | No anunciado oráculo micro | Brier v0 micro | Brier oráculo micro |
|---|---|---|---|---|---|---|---|---|
| ≤ 15 | todas | 4 026 747 | 13,4 [11,8, 15,0] | 7,7 [6,7, 8,7] | 7,7 [6,3, 9,2] | 0,7 [0,5, 0,9] | 0,118 [0,108, 0,127] | 0,069 [0,062, 0,078] |
| ≤ 15 | multi-ramal | 2 925 486 | 16,1 [14,3, 18,2] | 8,3 [7,1, 9,7] | 10,4 [8,8, 12,4] | 0,8 [0,6, 1,0] | 0,134 [0,124, 0,145] | 0,071 [0,062, 0,082] |
| ≤ 15 | un recorrido | 1 101 261 | 7,2 [5,9, 9,1] | 6,3 [5,2, 7,8] | 1,6 [1,1, 2,2] | 0,5 [0,3, 0,8] | 0,074 [0,062, 0,091] | 0,064 [0,054, 0,078] |
| 15–40 | todas | 5 370 231 | 24,6 [22,0, 27,5] | 16,7 [14,8, 18,7] | 12,4 [10,2, 14,6] | 0,5 [0,4, 0,6] | 0,181 [0,169, 0,193] | 0,132 [0,119, 0,147] |
| 15–40 | multi-ramal | 4 052 594 | 30,0 [27,0, 33,2] | 18,6 [16,5, 21,2] | 17,3 [14,7, 20,0] | 0,5 [0,4, 0,7] | 0,200 [0,189, 0,211] | 0,136 [0,120, 0,155] |
| 15–40 | un recorrido | 1 317 637 | 12,5 [10,2, 15,5] | 12,2 [9,9, 15,2] | 1,8 [1,2, 2,4] | 0,4 [0,2, 0,7] | 0,123 [0,101, 0,152] | 0,121 [0,099, 0,150] |

| Conjunto | Líneas | Fantasma v0 macro | Fantasma oráculo macro | No anunciado v0 macro | No anunciado oráculo macro | Brier v0 macro | Brier oráculo macro |
|---|---|---|---|---|---|---|---|
| ≤ 15 | todas | 16,8 [14,9, 18,8] | 8,8 [7,6, 9,8] | 10,5 [9,0, 12,2] | 0,9 [0,7, 1,1] | 0,118 [0,109, 0,127] | 0,072 [0,064, 0,079] |
| ≤ 15 | multi-ramal | 21,2 [18,8, 23,5] | 9,7 [8,2, 11,2] | 14,4 [12,7, 16,2] | 1,0 [0,7, 1,3] | 0,137 [0,127, 0,147] | 0,073 [0,065, 0,081] |
| ≤ 15 | un recorrido | 7,7 [6,3, 9,9] | 6,9 [5,5, 8,8] | 2,4 [1,7, 3,4] | 0,8 [0,5, 1,1] | 0,079 [0,065, 0,096] | 0,069 [0,057, 0,084] |
| 15–40 | todas | 27,3 [24,4, 30,1] | 15,4 [13,7, 17,0] | 18,0 [15,5, 20,7] | 1,0 [0,7, 1,2] | 0,171 [0,159, 0,182] | 0,120 [0,108, 0,131] |
| 15–40 | multi-ramal | 34,9 [31,7, 37,9] | 17,4 [15,3, 19,3] | 24,7 [22,1, 27,4] | 1,0 [0,8, 1,4] | 0,195 [0,185, 0,204] | 0,123 [0,110, 0,135] |
| 15–40 | un recorrido | 11,7 [9,6, 14,5] | 11,2 [9,2, 13,9] | 4,0 [2,7, 5,8] | 0,9 [0,4, 1,4] | 0,121 [0,103, 0,144] | 0,114 [0,095, 0,138] |

**Pasos de coches que no están en V** (todos los cruces firmes, por tiempo real de paso, estén o no en V):

| Paso real en | Pasos | En V | Fuera de V: sin ping vigente | Fuera de V: con ping, sin la parada adelante | No anunciado v0 sobre todos los pasos | Ídem oráculo |
|---|---|---|---|---|---|---|
| (t, t + 15] | 3 437 675 | 90,3 % | 1,4 % | 8,3 % | 16,1 % | 10,0 % |
| (t + 15, t + 40] | 5 695 979 | 67,8 % | 5,1 % | 27,2 % | 40,9 % | 32,8 % |

«Con ping, sin la parada adelante»: el coche tiene ping de ≤ 10 min pero ningún candidato con la parada por delante (estado `pasado`, `sin_candidatos` o `sin_sentido`: en (t + 15, t + 40] son sobre todo coches en la otra punta que todavía no dieron la vuelta). El oráculo no cambia el conjunto V, así que estos pasos quedan no anunciados también con él.

## Estratos (≤ 15 min, micro salvo indicación)

| Estrato | Valor | n | Fantasma v0 | Fantasma oráculo | Fantasma v0 macro | No anunciado v0 | No anunciado oráculo | Brier v0 | Brier oráculo |
|---|---|---|---|---|---|---|---|---|---|
| Banda ETA | 0–3 min | 874 138 | 19,3 [17,7, 21,2] | 15,6 [14,5, 17,2] | 19,8 [18,2, 21,2] | 4,3 [3,2, 5,6] | 0,7 [0,5, 1,0] | 0,178 | 0,146 |
| Banda ETA | 3–7 min | 1 076 103 | 9,6 [8,2, 11,3] | 4,6 [3,6, 5,7] | 12,2 [10,4, 14,0] | 7,1 [5,7, 8,8] | 0,7 [0,5, 0,9] | 0,088 | 0,043 |
| Banda ETA | 7–15 min | 2 076 506 | 12,6 [10,8, 14,7] | 5,8 [4,6, 7,0] | 16,5 [14,1, 18,9] | 9,4 [7,8, 11,0] | 0,7 [0,5, 0,8] | 0,108 | 0,050 |
| Parada | tronco compartido | 1 725 381 | 11,5 [9,7, 13,5] | 7,7 [6,5, 9,1] | 13,6 [11,4, 15,9] | 5,1 [3,7, 6,7] | 0,7 [0,5, 1,0] | 0,109 | 0,075 |
| Parada | tramo exclusivo | 999 644 | 28,9 [23,9, 34,7] | 9,8 [7,0, 13,5] | 36,9 [31,4, 41,7] | 25,0 [20,2, 29,9] | 0,8 [0,4, 1,2] | 0,184 | 0,062 |
| Parada | sentido con un recorrido | 1 301 722 | 7,9 [6,6, 9,6] | 6,6 [5,5, 8,0] | 9,3 [7,2, 12,0] | 2,2 [1,4, 3,1] | 0,6 [0,4, 0,9] | 0,079 | 0,067 |
| Cabecera | parada a ≤ 2 km | 231 763 | 22,7 [18,2, 27,7] | 16,0 [13,0, 19,7] | 21,8 [17,7, 25,9] | 16,1 [11,8, 21,3] | 4,1 [2,8, 5,7] | 0,216 | 0,153 |
| Cabecera | parada a > 2 km | 3 794 984 | 12,8 [11,3, 14,6] | 7,2 [6,2, 8,3] | 16,4 [14,4, 18,4] | 7,2 [5,9, 8,6] | 0,5 [0,4, 0,6] | 0,112 | 0,064 |
| Coche | ramal revelado (pA = 1) | 2 977 522 | 7,7 [6,8, 8,7] | 6,9 [6,1, 7,8] | 11,0 [9,5, 12,1] | 0,0 | 0,2 [0,2, 0,3] | 0,077 | 0,071 |
| Coche | ambiguo (0 < pA < 1) | 1 049 225 | 47,1 [42,0, 52,0] | 11,7 [8,6, 15,7] | 52,8 [48,4, 54,5] | 48,7 [46,9, 50,5] | 3,0 [2,2, 4,0] | 0,233 | 0,065 |

- Parada: clase de `core.classify_stop` (la muestra de 40 paradas es mitad compartidas y mitad exclusivas en las líneas con ramales). «Tramo exclusivo» = la sirve un solo recorrido de su sentido (después de la divergencia); «tronco compartido» = la sirven ≥ 2.
- «Ramal revelado» se define por P: pA = 1 (todos los candidatos del coche sirven la parada, incluido el caso de un solo candidato). La marca `revelado` de `replay_e1.py` (evento de la etapa 5a) solo existe en las líneas con prior y no se usa.
- Masa (≤ 15 min): los coches ambiguos tienen el 14 % de Σ P y el 50,5 % de la masa de fantasma; las paradas de tramo exclusivo, el 18 % de Σ P, el 39 % del fantasma y el 60 % del no anunciado; las paradas a ≤ 2 km de la cabecera, el 9 % del fantasma.

Calibración por deciles de P (≤ 15 min, v0): P = 0,5 → y = 0,54 (n = 621 967); P ≈ 0,33 → 0,32; P ≈ 0,66 → 0,64; P = 1 → 0,92 (n = 2 977 522). En 15–40 min: P = 0,5 → 0,47; P = 1 → 0,85. La v0 está calibrada en los valores intermedios; el error de P = 1 es el fantasma no-ramal. Tabla completa: `salidas/calibracion.csv`.

## De dónde sale el bondi fantasma de v0

Masa Σ pA·(1 − y) por causa, en puntos del fantasma (aporte = masa de la causa / Σ pA; los aportes suman el fantasma). Causa por fila, en este orden:
- **sin ex post:** `pD` NaN.
- **ya pasó:** cruzó la parada entre su último ping y t (con cualquier `pD`).
- **ramal** (`pD` = 0): *ramal*: el recorrido ex post es del mismo sentido y no sirve la parada; *sentido*: el recorrido ex post es del otro grupo de cabecera (`core.direction_groups`); *atrás*: lo sirve pero la parada le queda atrás.
- **no-ramal** (`pD` = 1): *espera*: el último ping cae entre dos viajes (el recorrido ex post es el del próximo); *se corta*: el viaje ex post termina antes de llegar a la parada; *después de 40*: el viaje llega a la parada después de t + 40 min; *sin cruce firme*: llega en 40 min pero la verdad no registra cruce firme.
- Cruzado con las anteriores: *detenido* = se movió < 50 m entre el último ping y uno de 4–10 min antes.

| Causa | ≤ 15 todas, micro | % | ≤ 15 todas, macro | % | ≤ 15 multi-ramal, micro | ≤ 15 un recorrido, micro | 15–40 todas, micro | % |
|---|---|---|---|---|---|---|---|---|
| **ramal (total)** | **6,2** | **46,8** | **9,3** | **55,2** | **8,7** | **1,0** | **10,3** | **41,6** |
| — ramal, mismo sentido | 4,1 [3,2, 5,1] | 30,9 | 6,4 [5,2, 7,8] | 38,3 | 6,0 [4,8, 7,2] | 0,0 | 7,6 [5,9, 9,4] | 30,7 |
| — otro sentido | 2,0 [1,5, 2,7] | 15,3 | 2,8 [1,9, 3,7] | 16,5 | 2,6 [1,8, 3,4] | 0,9 [0,6, 1,3] | 2,7 [1,8, 3,7] | 10,8 |
| — parada atrás | 0,1 [0,0, 0,2] | 0,6 | 0,1 | 0,4 | 0,1 | 0,1 | 0,0 | 0,1 |
| **no-ramal (total)** | **5,6** | **42,1** | **5,9** | **35,6** | **5,9** | **5,0** | **12,1** | **49,0** |
| — ya pasó | 2,4 [2,3, 2,6] | 18,3 | 2,7 [2,5, 2,9] | 16,2 | 2,4 | 2,5 | 0,0 | 0,0 |
| — viaje se corta antes | 2,2 [1,7, 2,9] | 16,6 | 2,3 [1,8, 2,9] | 13,7 | 2,4 | 1,9 | 4,4 [3,4, 5,6] | 17,7 |
| — sin cruce firme | 0,9 [0,7, 1,1] | 6,4 | 0,8 [0,7, 1,0] | 5,0 | 1,0 | 0,6 | 1,0 [0,8, 1,3] | 3,9 |
| — espera entre viajes | 0,1 [0,0, 0,1] | 0,5 | 0,1 | 0,4 | 0,1 | 0,0 | 1,3 [1,0, 1,8] | 5,4 |
| — llega después de 40 min | 0,0 [0,0, 0,1] | 0,3 | 0,0 | 0,3 | 0,0 | 0,0 | 5,4 [4,6, 6,4] | 22,0 |
| **sin ex post** | **1,5 [1,1, 2,1]** | **11,2** | **1,6** | **9,3** | **1,7** | **1,1** | **2,3 [1,8, 2,8]** | **9,4** |
| *detenido (cruce)* | 1,6 [1,2, 2,0] | 11,7 | 1,6 | 9,7 | 1,8 | 0,9 | 2,6 [2,1, 3,1] | 10,6 |
| **Fantasma v0** | **13,4** | 100 | **16,8** | 100 | **16,1** | **7,2** | **24,6** | 100 |

- En los coches con ramal revelado (pA = 1) la causa ramal aporta 0,8 puntos de su Σ P; en los ambiguos, 38 puntos.
- El oráculo (fantasma 7,7) no es la suma de no-ramal + sin ex post de v0 (7,1): con `pD` = 1 un coche no-ramal pesa 1 en lugar de pA.
- En «un recorrido» la causa *otro sentido* viene de coches con candidatos provisionales (sentido sin confirmar: candidatos de ambos sentidos).

### No anunciado de v0 (dentro de V)

Masa Σ (1 − pA)·y por causa, en puntos del no anunciado:

| Causa | ≤ 15 todas | % | ≤ 15 multi-ramal | ≤ 15 un recorrido | 15–40 todas | % |
|---|---|---|---|---|---|---|
| ramal o sentido (`pD` = 1: el recorrido ex post la sirve; P < 1 por no saberlo) | 7,4 [6,0, 8,8] | 95,7 | 10,1 [8,5, 11,9] | 1,4 [0,9, 1,9] | 12,2 [10,1, 14,5] | 98,5 |
| `pD` = 0 y pasa igual (el viaje del ping no es el del cruce) | 0,2 [0,1, 0,2] | 2,2 | 0,2 | 0,1 | 0,1 | 1,2 |
| sin ex post | 0,2 [0,1, 0,2] | 2,0 | 0,2 | 0,1 | 0,0 | 0,3 |
| **No anunciado v0** | **7,7** | 100 | **10,4** | **1,6** | **12,4** | 100 |

A esto se suman los pasos fuera de V (tabla de arriba): 9,7 % de los pasos reales en ≤ 15 min, que ni v0 ni el oráculo anuncian.

## Líneas peores

Las 22 con aviso de calidad baja (ARQUITECTURA §6.1) + 164, 61 y 88, ≤ 15 min, macro por parada dentro de la línea (fracciones). Ramal = ramal + otro sentido + parada atrás. Tabla de las 129 con IC95: `salidas/por_linea.csv`.

| Línea | n | Fantasma v0 | Fantasma oráculo | No anun. v0 | No anun. oráculo | Brier v0 | Brier oráculo | Fant. ramal | Fant. no-ramal | Fant. sin ex post | ya pasó | se corta | sin cruce firme |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 136 | 9 301 | 0,578 | 0,217 | 0,292 | 0,009 | 0,289 | 0,121 | 0,456 | 0,115 | 0,006 | 0,022 | 0,085 | 0,007 |
| 164 | 14 721 | 0,530 | 0,475 | 0,173 | 0,027 | 0,206 | 0,188 | 0,282 | 0,165 | 0,083 | 0,020 | 0,114 | 0,029 |
| 180 | 30 840 | 0,415 | 0,090 | 0,367 | 0,001 | 0,170 | 0,046 | 0,349 | 0,046 | 0,020 | 0,020 | 0,005 | 0,018 |
| 28 | 72 094 | 0,412 | 0,277 | 0,276 | 0,068 | 0,145 | 0,077 | 0,307 | 0,078 | 0,026 | 0,024 | 0,046 | 0,007 |
| 96 | 24 796 | 0,383 | 0,145 | 0,254 | 0,022 | 0,153 | 0,077 | 0,302 | 0,064 | 0,018 | 0,020 | 0,038 | 0,006 |
| 197 | 24 487 | 0,358 | 0,105 | 0,289 | 0,017 | 0,164 | 0,060 | 0,280 | 0,063 | 0,015 | 0,024 | 0,025 | 0,014 |
| 194 | 38 976 | 0,351 | 0,262 | 0,204 | 0,008 | 0,205 | 0,186 | 0,149 | 0,169 | 0,033 | 0,018 | 0,116 | 0,034 |
| 188 | 27 857 | 0,340 | 0,083 | 0,260 | 0,005 | 0,202 | 0,059 | 0,274 | 0,058 | 0,008 | 0,020 | 0,030 | 0,008 |
| 159 | 15 973 | 0,329 | 0,295 | 0,091 | 0,009 | 0,251 | 0,218 | 0,040 | 0,170 | 0,118 | 0,033 | 0,097 | 0,037 |
| 182 | 22 538 | 0,305 | 0,080 | 0,200 | 0,009 | 0,166 | 0,068 | 0,243 | 0,061 | 0,001 | 0,032 | 0,027 | 0,002 |
| 21 | 66 116 | 0,301 | 0,107 | 0,245 | 0,005 | 0,170 | 0,055 | 0,241 | 0,046 | 0,014 | 0,024 | 0,015 | 0,007 |
| 145 | 22 897 | 0,299 | 0,143 | 0,162 | 0,002 | 0,220 | 0,128 | 0,165 | 0,130 | 0,003 | 0,020 | 0,099 | 0,011 |
| 8 | 30 221 | 0,295 | 0,104 | 0,200 | 0,051 | 0,199 | 0,113 | 0,210 | 0,070 | 0,015 | 0,028 | 0,027 | 0,015 |
| 55 | 38 887 | 0,275 | 0,089 | 0,252 | 0,019 | 0,151 | 0,048 | 0,179 | 0,032 | 0,064 | 0,022 | 0,005 | 0,003 |
| 45 | 38 788 | 0,233 | 0,096 | 0,175 | 0,003 | 0,173 | 0,081 | 0,148 | 0,080 | 0,006 | 0,021 | 0,045 | 0,014 |
| 100 | 41 013 | 0,233 | 0,064 | 0,187 | 0,007 | 0,154 | 0,054 | 0,179 | 0,048 | 0,006 | 0,027 | 0,014 | 0,006 |
| 95 | 33 882 | 0,231 | 0,047 | 0,202 | 0,012 | 0,140 | 0,042 | 0,188 | 0,034 | 0,010 | 0,027 | 0,002 | 0,004 |
| 98 | 48 380 | 0,229 | 0,095 | 0,181 | 0,002 | 0,146 | 0,074 | 0,153 | 0,074 | 0,003 | 0,026 | 0,008 | 0,039 |
| 80 | 35 238 | 0,170 | 0,059 | 0,173 | 0,001 | 0,130 | 0,052 | 0,113 | 0,043 | 0,014 | 0,026 | 0,010 | 0,005 |
| 118 | 50 279 | 0,166 | 0,116 | 0,130 | 0,026 | 0,138 | 0,095 | 0,064 | 0,064 | 0,039 | 0,024 | 0,008 | 0,024 |
| 166 | 28 355 | 0,153 | 0,110 | 0,078 | 0,006 | 0,109 | 0,093 | 0,062 | 0,063 | 0,027 | 0,028 | 0,030 | 0,005 |
| 88 | 15 663 | 0,132 | 0,100 | 0,040 | 0,008 | 0,109 | 0,088 | 0,037 | 0,078 | 0,017 | 0,029 | 0,042 | 0,005 |
| 160 | 21 700 | 0,124 | 0,077 | 0,058 | 0,002 | 0,102 | 0,069 | 0,053 | 0,064 | 0,007 | 0,024 | 0,027 | 0,011 |
| 29 | 34 615 | 0,115 | 0,061 | 0,200 | 0,008 | 0,146 | 0,062 | 0,053 | 0,047 | 0,015 | 0,023 | 0,013 | 0,009 |
| 61 | 15 667 | 0,112 | 0,109 | 0,038 | 0,026 | 0,101 | 0,101 | 0,008 | 0,047 | 0,057 | 0,025 | 0,015 | 0,006 |

Peores 5 por fantasma v0 entre las 129: 136 (0,578 [0,468, 0,700]), 164 (0,530 [0,399, 0,650]), 57 (0,425 [0,326, 0,539]), 86 (0,419 [0,280, 0,501]) y 180 (0,415 [0,336, 0,499]). La 57 y la 86 no tienen aviso de calidad baja.

## Qué dice

- En ≤ 15 min, v0 tiene 13,4 % de bondi fantasma y 7,7 % de no anunciado (micro); saber el ramal (oráculo) los baja a 7,7 % y 0,7 %, y el Brier de 0,118 a 0,069.
- Del fantasma de v0, el 47 % (6,2 puntos; 55 % macro) es ramal o sentido y el 42 % (5,6 puntos) no es ramal: coche que ya pasó (2,4), viaje que se corta antes de la parada (2,2) y paso sin cruce firme (0,9). El 11 % restante no tiene recorrido ex post. El no anunciado dentro de V es ramal casi entero (96 %).
- El ramal se concentra en las 87 líneas multi-ramal (fantasma 16,1 contra 8,3 del oráculo), en las paradas de tramo exclusivo (28,9 contra 9,8; 39 % del fantasma y 60 % del no anunciado) y en los coches ambiguos (14 % de Σ P, 50 % del fantasma). En las 42 líneas de un recorrido el oráculo casi no cambia nada (7,2 contra 6,3).
- Lo no-ramal es un piso que la identificación de ramal no toca: domina en los coches con ramal revelado (7,7 % de fantasma con pA = 1), en la banda 0–3 min (19,3 % v0, 15,6 % oráculo) y cerca de la cabecera (22,7 % / 16,0 %). Se ataca con Σ p < 1 (coche que ya pasó, viaje que termina antes), no con el ramal.
- Fuera de V queda el 9,7 % de los pasos reales en ≤ 15 min (8,3 % con ping vigente pero sin la parada por delante en ningún candidato): no lo arregla ni el oráculo de ramal.
- En 15–40 min el peso se invierte: no-ramal 49 % (llega después de 40 min 5,4 puntos, se corta 4,4), ramal 42 %.
- La v0 está calibrada en sus valores intermedios (P = 0,5 → y = 0,54); lo que falta es información para separar ramales, no recalibrar 1/n.
