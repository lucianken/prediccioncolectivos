# Línea 39: vara de la capa 1 con verdad de ramal de CuandoSubo (2026-12-11)

## Pregunta
La verdad de la capa 1 (ARQUITECTURA §5, «Verdad») cuenta un cruce firme como paso solo si el recorrido ex post del viaje (geo2 + geo3) tiene la parada en su lista: el ramal de la verdad sale de la misma geometría que se evalúa. En la 39 hay una verdad de ramal independiente (`../../prior_ramal_cabecera/verdad_39/`, route_id de la API CABA con la numeración de CuandoSubo). Con las filas, P y cruces de `../../ramal_bayes/v2_10d/` (recorridos g1p, 10 días):
1. ¿La mejora de F2-cal sobre v0 (A) en la 39 se sostiene con la verdad de CuandoSubo?
2. ¿Cuánto fantasma / no anunciado / Brier tiene el oráculo ex post (D) contra CuandoSubo? ¿Qué parte del error atribuido a identificación es error de la verdad?
3. ¿En qué estratos difieren?

## Criterio (fijado antes de mirar resultados contra CuandoSubo)
Conjunto 2–15 min, días con mapa «foto», mismas filas para las dos verdades, Brier / fantasma / no anunciado macro por parada. «La vara ex post no sirve en la 39» si se cumple cualquiera de:
1. El signo de Brier F2-cal − A cambia entre verdades y el IC95 contra CuandoSubo excluye 0 del lado opuesto (cambio de signo con IC que incluye 0: «no concluyente», se informa).
2. |(F2-cal − A)_CS − (F2-cal − A)_ex| > 0,01 de Brier (el umbral por línea del criterio de adopción), con IC95 pareado de esa diferencia que excluye 0.
3. Fantasma de D contra CuandoSubo > 2 × fantasma de D contra ex post, o no anunciado de D contra CuandoSubo > 2 × el de D contra ex post y > 2 puntos.
Si no se cumple ninguna: la vara ex post sirve en la 39 para decidir entre fuentes; las diferencias de nivel se informan como error de la verdad.

## Método
- **Filas y P** (sin re-correr el replay): las de `data/ml/replay/metricas_v2/e1_g1p_10d/{día}_39.parquet` (A = `pA`, D = `pD` con NaN → pA) y F2-cal de `data/ml/ramal_bayes/v2_10d/pF/`. Conjunto por `eta0` como en la capa 1. F2 no se re-ajustó; A y F2 no tienen 39D/E/F como candidatos.
- **Cruces** (`calcular.py`): las filas guardan coche y t, y `tp`, pero no el par de pings del cruce ni los cruces que el filtro ex post descartó. Se recalcularon de la caché del día (`data/ml/cache_dias/{día}/g1p/39.pkl`) con `core.crossings_v2` + `core.merge_crossings` antes del filtro por recorrido (~15 s por día). Filtrados por el ex post (`core._expost_filter`) reproducen el y de e1 en todas las filas de los 10 días (0 diferencias en 379 819).
- **Verdad CS** (`verdad_cs.py`, test `test_verdad_cs.py`): la misma definición con el recorrido real tomado de `verdad_39` en lugar del ex post. Emparejamiento cruce ↔ viaje: mismo coche, el viaje de `verdad_39` de mayor solapamiento con el par de pings que encierra el cruce (regla de `Veh.trip_shape_between`). Viaje `usable` cuyo recorrido (`ramal_cs` + `sentido_cs` → uno de los 12 de `proyectoconsola-39def` 632dee3, `a_chacarita` = ida) tiene la parada en su lista de paradas: cuenta; usable y no la tiene: se descarta; sin viaje o no usable: no verificable (como el cruce sin viaje ex post). Huecos con la misma regla. En las filas de la 39 todas las paradas tienen la misma lista en g1p y en la rama (la única parada nueva, `n14420562664`, no está en la muestra).
- **cs_r** («restringida», la del pedido original): y = 1 solo si el cruce que cuenta para la verdad ex post está en un viaje CS que sirve la parada; solo puede quitar pasos. **cs** (titular): además recupera los cruces que el filtro ex post descartó y CS acepta.
- **D_cs** (control): 1 si el viaje de `verdad_39` en curso al último ping (o el próximo a ≤ 20 min, como `true_shape`) es usable, su recorrido tiene la parada en su lista y la parada está por delante del coche (sobre el shape A/B/C del mismo sentido: 39D/E/F son tramos de esa geometría). Sin viaje CS usable → pA (2,9 % de las filas foto 2–15, 7,8 % inferido).
- **Filas comunes**: las tres verdades verificables (2–15 foto: 95 421 de 97 496; ex sola verificaría 97 323). Cobertura completa en `salidas/cobertura.csv`.
- **Agregado**: macro por parada (titular) y micro, bootstrap día → parada (`metricas.Boot` con una línea), B = 1000, mismos remuestreos para fuentes, verdades y estratos.
- **Días**: «foto» (titular, bloque 1932): 10-04, 10-05, 10-07, 10-08, 10-09, 10-10, 10-12. «Inferido» (bloques 1970 y 418): 09-15, 09-16, 09-19; el 09-15 tiene 6 572 de 12 177 cruces en viajes no usables (CS no verifica la mitad del día).
- Con las filas comunes de los días foto, la vara ex post reproduce la 39 de `v2_10d` (promedio simple, 10 días): Brier A / F2-cal / D 0,127 / 0,124 / 0,022.

## Titular: 2–15 min, días foto, macro por parada (n = 95 421; % y Brier; IC95)
| Fuente | Verdad | Fantasma | No anunciado | Brier |
|---|---|---|---|---|
| A (v0) | ex post | 23,4 [16,5, 30,4] | 24,1 [16,5, 32,2] | 0,127 [0,098, 0,155] |
| A (v0) | CS | 23,6 [16,6, 30,6] | 24,1 [16,5, 32,2] | 0,128 [0,100, 0,156] |
| F2-cal | ex post | 21,9 [15,4, 28,5] | 24,2 [17,1, 31,7] | 0,124 [0,095, 0,151] |
| F2-cal | CS | 22,1 [15,5, 28,7] | 24,2 [17,1, 31,7] | 0,125 [0,097, 0,151] |
| D (oráculo ex post) | ex post | 2,5 [1,5, 3,7] | 1,0 [0,5, 1,6] | 0,022 [0,012, 0,033] |
| D (oráculo ex post) | CS | 2,9 [1,8, 4,2] | 1,2 [0,6, 1,8] | 0,025 [0,014, 0,038] |
| D_cs (oráculo CS) | ex post | 2,6 [1,8, 3,4] | 1,4 [0,8, 2,1] | 0,022 [0,013, 0,030] |
| D_cs (oráculo CS) | CS | 2,5 [1,7, 3,3] | 1,0 [0,5, 1,6] | 0,018 [0,011, 0,026] |

- cs_r da lo mismo que cs a ±0,1 punto y ±0,001 de Brier en todas las celdas salvo D_cs no anunciado (1,0 contra ex 1,4) (`salidas/titular.csv`).
- Micro (mismo n): fantasma A / F2-cal / D / D_cs 16,0 / 15,0 / 2,9 / 2,5 % (ex) y 16,2 / 15,3 / 3,2 / 2,4 % (CS); no anunciado 16,2 / 17,3 / 0,8 / 1,2 (ex) y 16,2 / 17,3 / 0,9 / 0,8 (CS); Brier 0,127 / 0,124 / 0,023 / 0,022 (ex) y 0,129 / 0,125 / 0,027 / 0,019 (CS).

## Diferencias pareadas (2–15, foto, macro; IC95)
| | Fantasma (puntos) | No anunciado (puntos) | Brier |
|---|---|---|---|
| F2-cal − A, verdad ex post | −1,46 [−2,32, −0,75] | +0,10 [−1,95, +1,52] | −0,0035 [−0,0104, +0,0015] |
| F2-cal − A, verdad CS | −1,47 [−2,32, −0,75] | +0,09 [−1,96, +1,52] | −0,0035 [−0,0105, +0,0016] |
| F2-cal − A, verdad cs_r | −1,46 [−2,31, −0,75] | +0,09 [−1,97, +1,53] | −0,0034 [−0,0104, +0,0017] |
| (F2-cal − A)_CS − (F2-cal − A)_ex | −0,00 [−0,03, +0,02] | −0,01 [−0,03, +0,02] | −0,00006 [−0,00036, +0,00019] |
| A: CS − ex | +0,20 [+0,05, +0,40] | −0,01 [−0,02, +0,01] | +0,0012 [+0,0003, +0,0023] |
| D: CS − ex | +0,43 [+0,14, +0,79] | +0,16 [+0,03, +0,33] | +0,0037 [+0,0013, +0,0065] |
| D: CS / ex (razón) | 1,17 [1,06, 1,37] | 1,15 [1,03, 1,43] | 1,17 [1,06, 1,37] |
| D_cs − D, verdad CS | −0,47 | −0,16 | −0,0072 |
| Brecha A → D cerrada por F2-cal (Brier) | ex 3,3 % [−1,6, 9,1]; CS 3,4 % [−1,6, 9,2]; contra D_cs y verdad CS 3,2 % [−1,6, 9,0] | | |

- **< 2 min** (foto, n = 13 718): F2-cal − A Brier −0,0075 [−0,0105, −0,0044] (ex) y −0,0076 [−0,0106, −0,0046] (CS); diferencia entre verdades −0,0001. D: razón CS / ex 1,01 en Brier.
- **15–40 min** (foto, n = 143 618): F2-cal − A Brier +0,0020 [−0,0069, +0,0178] (ex) y +0,0020 [−0,0069, +0,0179] (CS); D: razón 1,03.
- **Días inferidos** (2–15, n = 37 847; se informan aparte, el mapeo usa geometría): F2-cal − A Brier −0,0052 [−0,0111, +0,0003] (ex) y −0,0053 [−0,0112, +0,0001] (CS); diferencia −0,0001 [−0,0005, 0,0000]; fantasma F2-cal − A −1,73 / −1,71 puntos; D: razón CS / ex 1,17 [1,00, 1,44] en Brier y fantasma; D_cs Brier 0,027 (CS) contra D 0,030.

## Estratos (2–15, foto, micro; ex post → CS)
| Estrato | n | Brier A | Brier F2-cal | Fantasma D | Fantasma D_cs | No anunciado D | Brier D | Brier D_cs |
|---|---|---|---|---|---|---|---|---|
| Tronco compartido | 52 046 | 0,068 → 0,071 | 0,067 → 0,070 | 3,3 → 3,6 | 2,3 → 2,3 | 0,5 → 0,5 | 0,032 → 0,035 | 0,025 → 0,023 |
| Tramo exclusivo | 43 375 | 0,198 → 0,199 | 0,191 → 0,191 | 2,0 → 2,5 | 2,9 → 2,7 | 1,6 → 1,8 | 0,012 → 0,017 | 0,019 → 0,014 |
| Ambiguo (0 < pA < 1) | 44 658 | 0,238 → 0,238 | 0,232 → 0,232 | 3,0 → 3,6 | 4,4 → 4,1 | 2,4 → 2,7 | 0,015 → 0,020 | 0,023 → 0,018 |
| Revelado (pA = 1) | 50 763 | 0,030 → 0,032 | 0,029 → 0,031 | 2,8 → 3,1 | 1,8 → 1,8 | 0,2 → 0,2 | 0,030 → 0,033 | 0,022 → 0,019 |
| ≤ 2 km, cabecera Chacarita (vuelta) | 6 858 | 0,123 → 0,123 | 0,139 → 0,139 | 3,3 → 3,4 | 3,8 → 3,7 | 3,7 → 3,7 | 0,042 → 0,043 | 0,044 → 0,043 |
| ≤ 2 km, cabecera Barracas (ida) | 0 | — | — | — | — | — | — | — |
| > 2 km de cabecera | 88 563 | 0,128 → 0,129 | 0,123 → 0,124 | 2,8 → 3,2 | 2,4 → 2,3 | 0,6 → 0,7 | 0,022 → 0,025 | 0,020 → 0,017 |
| Sentido ida (a Chacarita) | 40 231 | 0,134 → 0,134 | 0,131 → 0,131 | 1,7 → 2,0 | 2,2 → 2,1 | 0,3 → 0,4 | 0,013 → 0,016 | 0,018 → 0,015 |
| Sentido vuelta | 55 190 | 0,123 → 0,125 | 0,119 → 0,121 | 3,7 → 4,1 | 2,7 → 2,7 | 1,3 → 1,3 | 0,031 → 0,034 | 0,025 → 0,022 |
| Coche CS 39A | 18 531 | 0,094 → 0,098 | 0,099 → 0,103 | 1,0 → 2,6 | 1,0 → 1,0 | 0,6 → 0,6 | 0,009 → 0,018 | 0,018 → 0,009 |
| Coche CS 39B | 29 546 | 0,105 → 0,105 | 0,112 → 0,112 | 0,5 → 0,5 | 1,0 → 0,8 | 0,2 → 0,5 | 0,006 → 0,008 | 0,010 → 0,008 |
| Coche CS 39C | 32 460 | 0,140 → 0,140 | 0,121 → 0,121 | 0,4 → 0,4 | 0,4 → 0,4 | 0,2 → 0,2 | 0,005 → 0,005 | 0,005 → 0,005 |
| Coche CS 39D | 8 054 | 0,163 → 0,169 | 0,157 → 0,163 | 16,0 → 18,0 | 6,8 → 7,0 | 1,1 → 1,1 | 0,102 → 0,114 | 0,053 → 0,042 |
| Coche CS 39E | 1 924 | 0,127 → 0,127 | 0,131 → 0,131 | 2,7 → 2,7 | 1,1 → 1,1 | 1,2 → 1,2 | 0,031 → 0,031 | 0,017 → 0,017 |
| Coche CS 39F | 2 165 | 0,159 → 0,161 | 0,164 → 0,166 | 3,4 → 3,7 | 1,4 → 1,4 | 0,4 → 0,4 | 0,033 → 0,036 | 0,018 → 0,014 |
| Coche sin viaje CS usable | 2 741 | 0,304 → 0,305 | 0,317 → 0,318 | 66,2 → 66,1 | (= A) | 45,0 → 45,2 | 0,278 → 0,279 | (= A) |

- Ninguna parada de la muestra en 2–15 está a ≤ 2 km de la cabecera Barracas (la muestra de 40 paradas no tiene ninguna ahí con coches a 2–15 min).
- En ningún estrato F2-cal − A cambia de signo entre verdades; la mayor diferencia de Brier entre verdades en A o F2-cal es +0,006 (coche CS 39D; 39A +0,004).
- **Fraccionados**: con coche 39D (8,4 % de las filas) el oráculo ex post tiene 16–18 % de fantasma contra 6,8–7,0 % del oráculo CS, y Brier 0,10–0,11 contra 0,04–0,05: el ex post no tiene el 39D y le asigna A completo hasta Barracas. Es error de recorrido faltante en la geometría de la vara (y de A y F2, que tampoco lo tienen), y aparece igual con las dos verdades: la verdad ex post ya da y = 0 en las paradas de Barracas–Constitución porque el coche no las cruza. 39E y 39F pesan poco (2,0 y 2,3 % de las filas).

## Casos de discrepancia de la verdad (2–15, filas comunes; `salidas/discrepancias*.csv`)
Foto: 332 de 95 421 filas (0,35 %), 228 eventos coche–parada–día; inferido: 167 de 37 847 (0,44 %), 125 eventos. En los 3 días de fin de semana y feriado foto no hay ninguna.

| Tipo (foto) | Filas | Qué es |
|---|---|---|
| ex 1, CS 0: mismo ramal, otro sentido | 88 | el viaje de CS tiene el sentido opuesto al shape ex post (A vuelta → A ida); el cruce es real |
| ex 1, CS 0: otro ramal, mismo sentido | 77 | p. ej. ex post B, CS A en una parada de tramo exclusivo que A no tiene (74): el coche la cruzó en firme sobre un recorrido que la sirve; probable error de CS |
| ex 1, CS 0: CS fraccionado | 104 | CS dice 39D/E/F y el cruce es en una parada que su lista no tiene (68 mismo sentido, 36 otro); 37 son paradas de tramo exclusivo de B (ex post B) cruzadas por un coche que CS llama 39D |
| ex 0, CS 1: otro ramal, mismo sentido | 63 | ex post A, CS B (62) o C (1), parada exclusiva de B o C cruzada en firme: el filtro ex post descartó un paso real; error del ex post |

Inferido: 105 de 167 son «mismo ramal, otro sentido» (sobre todo el 09-15, 137 filas), 40 fraccionados, 18 otro ramal.
Oráculos: D y D_cs difieren en 1,1 % de las filas con viaje CS (996 foto); el 51 % son coches CS 39D con D = 1 y D_cs = 0 (parada de A fuera del 39D).

## Veredicto (criterio fijado antes)
1. Signo de F2-cal − A en Brier: igual con las dos verdades (−0,0035 en las dos; IC95 que incluye 0 en las dos). **No se cumple.**
2. |(F2-cal − A)_CS − (F2-cal − A)_ex| = 0,00006 [−0,00036, +0,00019], muy debajo de 0,01. **No se cumple.**
3. Fantasma de D: 2,5 → 2,9 % (razón 1,17 [1,06, 1,37]); no anunciado 1,0 → 1,2 % (razón 1,15). **No se cumple.**

**La vara ex post sirve en la 39.** Respuestas:
1. La comparación F2-cal contra v0 en la 39 es la misma con la verdad de CuandoSubo: fantasma −1,47 puntos [−2,32, −0,75], Brier −0,0035 [−0,0105, +0,0016]. Ya con la verdad ex post la mejora de Brier en la 39 no es significativa en estos 7 días; lo que se sostiene es la baja de fantasma; no anunciado sin cambio.
2. El oráculo ex post contra CS: fantasma 2,9 %, no anunciado 1,2 %, Brier 0,025 (contra 2,5 / 1,0 / 0,022 con su propia verdad). El error de la verdad ex post mueve A en +0,2 puntos de fantasma y +0,0012 de Brier (≈ 1 % de su Brier) y D en +0,4 puntos y +0,0037: de la brecha A − D de Brier (0,105), 0,002 es error de la verdad. El oráculo CS empata con el ex post medido con la verdad ex post (Brier 0,022 / 0,022) y le gana con la CS (0,018 / 0,025): la parte de error de «identificación» que el oráculo ex post no puede ver está en el oráculo (etiqueta del viaje, sobre todo 39D), no en la verdad.
3. Las diferencias están en el ramal del coche: 39D (oráculo ex post con 16–18 % de fantasma, sin 39D en la geometría) y 39A (Brier de D 0,009 → 0,018). Por clase de parada, sentido y cabecera las dos verdades difieren en ≤ 0,6 puntos.

## Salvedades
- Una sola línea: no se puede extrapolar el 0,35 % de filas con verdad distinta a otras líneas sin verdad independiente.
- CS no es infalible: en los casos de discrepancia en paradas exclusivas el cruce firme es evidencia física de qué tramo hizo el coche, y hay errores de los dos lados (77 + 37 probablemente de CS, 63 del ex post). Ninguna de las dos verdades es «la correcta» en esos casos; son el 0,2 % de las filas.
- El emparejamiento por solapamiento usa los mismos viajes geo2 de la verdad (los de `verdad_39` y los de la caché salen del mismo segmentador); no se verificó viaje a viaje que coincidan los límites, pero menos del 0,1 % de los cruces quedaron sin viaje CS (`cont_{día}.json`: `sin_viaje`).
- El fantasma y el no anunciado de la 39 son altos con las dos verdades (23 y 24 % macro) por las filas de coches ambiguos; no es tema de este informe.
- Días inferidos: el 09-15 pierde la mitad de los cruces por viajes no usables; esos días van aparte.

## Archivos
`verdad_cs.py` (funciones puras: emparejamiento, filtro, y en t, viaje en curso), `test_verdad_cs.py`, `calcular.py` (filas con las tres verdades y D_cs por día; ~30 s los 10 días con 5 procesos), `vara.py` (bootstrap, estratos, discrepancias; 10 s). Salidas: `salidas/titular.csv`, `diferencias.csv`, `cobertura.csv`, `discrepancias.csv`, `discrepancias_tipo.csv`, `oraculos_discrepan.csv`. Datos (fuera de git): `data/ml/vara_capa1/verdad_cs_39/filas/{día}.parquet`, `cont_{día}.json`.
