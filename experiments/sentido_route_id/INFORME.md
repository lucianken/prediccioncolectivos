# Sentido de marcha por `route_id` — etapa 0 (2026-12-07): NO PASA

Pregunta: el `route_id` de los pings CABA (misma numeración que CuandoSubo) ¿sirve para el **sentido** del coche (a qué cabecera va), sobre todo en la cabecera y en el coche que recién dio la vuelta? Es exploración: la línea sigue saliendo solo del sufijo del label (`LABEL_LINE_MAP`), `route_id` y CuandoSubo no son entrada del producto, y el ítem 15 de «No repetir» (ramal por `route_id`) es sobre el ramal, no sobre el sentido. `direction_id` no se usa.

**Criterio fijado antes de mirar:** si lo cubierto con el sentido correcto, neto del daño, es < 25 % del techo de sentido + cabecera de la capa 1, la idea se corta en la etapa 0.

**Veredicto: no pasa.** Neto −17,3 % del techo [IC95 −18,4, −16,3] (variante día) y −18,6 % (causal). Ni con daño cero llega: lo cubierto correcto es 23,5 % [23,0, 24,0]; en los 3 días sanos 28,4 % bruto pero −20,2 % neto. No se recomienda la etapa 1.

## Datos y método

- 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04), recorridos G1 (proyectoconsola 89bdc9c, export `path_v4_l1_s1`), `red` 0.2.0. Cada día se copió de `Z:/grabaciones` una vez a `data/ml/sentido_route_id/raw/`; pings y viajes ex post (segmentador geo2 + asignación geo3, `run.load_day`) en `data/ml/sentido_route_id/cache/` (`cache.py`).
- `route_id` por ping = el del estado del feed al ping (`read_day`; los cambios de `route_id` llegan como `upd` y se ven en el ping siguiente, ≤ ~1 min). ts del ping tal cual (lote, ~1/min); sin `CABA_TS_OFFSET_S`.
- **Sentido** = grupo de cabecera de salida del recorrido ex post del viaje (`core.direction_groups`, el mismo que usa la causa «otro sentido» de la capa 1). Es una etiqueta geométrica ex post: la pureza y el techo miden el acuerdo del `route_id` con esa etiqueta, no con una verdad independiente (circularidad). Chequeo en la 39 contra el sentido de CuandoSubo de `verdad_39` (viajes usables de los 4 días): acuerdo 0,998 con mapa de foto (n = 458) y 0,992 con mapa inferido (n = 1 930) (`salidas/chequeo_39.txt`). En la 39 la etiqueta de sentido es casi exacta; no se verificó en otras líneas.
- 61 y 62 (circulares invertidas) quedan fuera de las cifras de consistencia, vuelta y techo; se informan aparte.
- **Fase del ping:** en viaje, `inicio` (primeros 5 min), `fin` (últimos 5 min), `medio`; fuera de viaje, `entre_viajes` (entre dos viajes del coche separados ≤ 60 min) o `fuera_de_viaje`.
- **Vuelta en la cabecera:** dos viajes ex post consecutivos del mismo coche, con recorrido, de grupos distintos, separados ≤ 60 min. `route_id` de cada viaje = mayoría en su mitad central por tiempo (≥ 3 pings con `route_id`). Se miden, respecto de la salida del viaje nuevo (su primer ping; geo2 lo ancla a la salida de la cabecera): primer ping con el `route_id` nuevo y último con el viejo (entre los centros de los dos viajes).
- **Techo** (vara de la capa 1, conjunto 2–15 min; filas de `vara_capa1`: `e1_g1` + `enr`, y pasos de `fuera_de_v`, sin rehacer la vara):
  - F: fantasma de v0 con causa «otro sentido» (`capa1.causa_fantasma` = `sentido`), masa Σ pA·(1 − y). Sentido real = grupo de `sid_real`.
  - a: pasos fuera de V con ping, «sentido equivocado» (`tp` ∈ (120, 900] s), 1 por paso. b: ídem «cabecera / entre viajes». Sentido real = grupo del viaje ex post que contiene el cruce (como `clasificar.py`).
  - Daño: pasos hoy anunciados (en V, 2–15, y = 1, pA > 0), masa pA, cuyo `route_id` apunta a otro grupo que el del viaje del cruce: con la regla perderían el anuncio.
  - `route_id` del coche en t = el del último ping con `route_id` en [t − 15 min, t] (causal). Sentido del `route_id`: **día** = grupo mayoritario del `route_id` con todos los pings en viaje del día y la línea (ex post, incluye al propio coche); **causal** = mayoría con pings de otros coches con ts < t (≥ 3, sin empate). Resultado: correcto / incorrecto / sin dato (sin `route_id` en 15 min o sin mapeo).
  - Neto = (F + a + b correctos − daño) / (F + a + b). Mezcla masa de fantasma (F) con pasos no anunciados (a, b, daño); a, b y daño están en la misma unidad (no anunciado). IC95: bootstrap por coche-día (25 229 coche-día, B = 1 000).
  - No se mide el fantasma nuevo que crearía un `route_id` equivocado en coches hoy fuera de V (las filas de la vara solo guardan coches fuera de V que cruzan): el daño informado es una cota inferior.
- Código: `logica.py` (puro; tests en `test_logica.py`), `cache.py`, `analisis.py` (por día-línea → `data/ml/sentido_route_id/res/`), `tablas.py` (→ `salidas/tablas.md`, `cobertura_por_linea.csv`, `pureza_por_linea.csv`, `vueltas_por_linea.csv`, `techo_por_linea_{dia,causal}.csv`), `chequeo_39.py`, `lanzar.ps1` (Python313 + `keep_awake`).

## 1. Cobertura

| Fase | Pings | % con `route_id` |
|---|---|---|
| inicio | 990 488 | 54,2 |
| medio | 12 621 842 | 75,8 |
| fin | 965 736 | 68,4 |
| entre viajes | 929 674 | 28,9 |
| fuera de viaje | 961 651 | 38,2 |
| total | 16 469 391 | 69,2 |

- **El 2026-09-15 no tiene `route_id` de 03 a 14 h en ninguna línea** (38,7 % del día; los otros días 83–86 %). Es un defecto del dato de ese día, no de las líneas; por eso el techo se repite sin ese día (§4b). En todos los días el `route_id` baja a ~37 % de 01 a 02 h y a ~6 % de 02 a 03 h.
- Por línea: ninguna lo trae siempre (≥ 90 % de pings); 126 a medias, P10/P50/P90 entre líneas 0,58 / 0,72 / 0,76 (con el 09-15). **Sin `route_id`: 4, 25 y 124** (0 %; las mismas que no tienen `trip_id`). Muy bajas: 84 (0,11), 102 (0,27), 151 (0,35), 129 (0,48). Tabla: `salidas/cobertura_por_linea.csv`.
- Coche-día con algún `route_id`: 94,5 % de 27 080. Viajes con `route_id` (≥ 3 pings): 79,6 % de 217 046.
- **Depende del momento del viaje:** falta sobre todo en la cabecera (entre viajes 28,9 %) y al arrancar (inicio 54,2 % contra medio 75,8 %).

## 2. Consistencia: un `route_id`, un sentido

| Unidad | `route_id` (día-línea) | n | Pureza ponderada | n en `route_id` con pureza < 0,9 |
|---|---|---|---|---|
| pings en viaje | 4 456 | 10 731 198 | 0,950 | 13,7 % |
| viajes (`route_id` mayoritario) | 3 665 | 171 788 | 0,941 | 18,7 % |

- Por línea (pings; 124 líneas con `route_id` y ≥ 2 grupos): P10 0,882, P50 0,982, P90 0,997. Por debajo de 0,9: 28 y 197 (0,74), 129 y 57 (0,76), 136 (0,78), 182 (0,80), 151 (0,81), 96 (0,82), 87 (0,84), 7 (0,86), 86 (0,87), 194, 8, 164, 118 (0,88). 39: 0,996; 132: 0,960; 42: 0,931; 168: 0,962.
- Sí: cada `route_id` es en esencia un ramal × sentido (en ninguna línea con ≥ 10 vueltas el `route_id` se repite en los dos sentidos en ≥ 50 % de las vueltas; global 1,2 %). La impureza del 5 % sale sobre todo de las puntas de los viajes (arrastre, §3) y de las líneas de arriba.

## 3. Vuelta en la cabecera: cuándo cambia el `route_id` (pregunta central)

164 571 vueltas: cambia 72,8 %; sin `route_id` en alguno de los dos viajes 25,9 %; mismo `route_id` en los dos sentidos 1,2 %.

Primer ping con el `route_id` nuevo, en las 119 876 vueltas que cambian:

| Momento | % |
|---|---|
| antes de terminar el viaje anterior | 2,9 |
| en la cabecera (entre viajes) | 26,8 |
| al salir (≤ 2 min) | 15,8 |
| 2–10 min después de salir | 40,6 |
| > 10 min después de salir | 13,2 |
| no aparece | 0,8 |

| Medida (min) | n | P10 | P50 | P90 | IC95 del P50 (coche-día) |
|---|---|---|---|---|---|
| primer ping con el `route_id` nuevo − salida | 118 939 | −5,5 | 2,5 | 12,3 | [2,5, 2,8] |
| último ping con el `route_id` viejo − salida | 118 977 | −39,0 | −12,9 | 1,0 | [−13,0, −12,5] |
| primer ping con el `route_id` nuevo − fin del viaje anterior | 118 939 | 2,0 | 14,0 | 39,1 | [14,0, 14,1] |
| fin del viaje anterior → salida | 119 876 | 0,0 | 12,0 | 35,0 | [12,0, 12,0] |

- Lo típico: el `route_id` viejo desaparece al llegar a la cabecera (último ping viejo ~13 min antes de salir, que es lo que dura la espera), **en la cabecera el coche no tiene `route_id`** (65 % de los pings entre viajes vacíos) y el nuevo aparece **~2,5 min después de salir** (P90 12 min). Solo en el 30 % de las vueltas el nuevo aparece antes de salir. Arrastrar el viejo es raro (último ping viejo después de salir: P90 +1 min).
- Por línea (122 líneas con ≥ 20 vueltas que cambian): P50 entre líneas 0,0 / 2,5 / 5,5 min (P10 / mediana / P90); fracción de vueltas con el nuevo antes de salir: mediana 0,29 (P10 0,05, P90 0,57). Hay líneas que lo cambian antes (100: P50 −7 min, 72 % antes de salir; 39: P50 0,0, 69 %). Tabla: `salidas/vueltas_por_linea.csv`.
- 61 y 62: 1 vuelta entre grupos distintos (el sentido no se define igual en las circulares).

## 4. Techo cubierto en la capa 1 (2–15 min, sin 61 y 62)

Variante día, 4 días:

| Clase | Masa | Correcto % | Incorrecto % | Sin dato % |
|---|---|---|---|---|
| fantasma v0, causa otro sentido (Σ pA·(1 − y)) | 55 410 | 55,6 | 23,0 | 21,5 |
| fuera de V a) sentido equivocado (pasos) | 29 574 | 23,2 | 44,2 | 32,6 |
| fuera de V b) cabecera / entre viajes (pasos) | 155 252 | 12,1 | 53,1 | 34,8 |
| — b, entre viajes | 87 227 | 19,4 | 39,4 | 41,2 |
| — b, fin del viaje anterior | 68 025 | 2,9 | 70,6 | 26,5 |
| **techo (F + a + b)** | **240 236** | **23,5** | **45,0** | **31,4** |
| pasos hoy anunciados (P > 0, y = 1; masa P) | 2 569 381 | 72,2 | 3,8 | 24,0 |

| Variante | Días | Correcto (% del techo) | Daño (% del techo) | **Neto** | Daño (% de lo anunciado que pasa) |
|---|---|---|---|---|---|
| día | 4 | 23,5 [23,0, 24,0] | 40,8 [39,9, 41,8] | **−17,3 [−18,4, −16,3]** | 3,8 |
| causal | 4 | 23,3 [22,8, 23,7] | 41,8 [40,9, 42,9] | **−18,6 [−19,7, −17,6]** | 3,9 |
| día | 3 sanos | 28,4 [27,8, 29,1] | 48,6 | **−20,2 [−21,6, −18,8]** | 4,6 |
| causal | 3 sanos | 28,1 [27,5, 28,7] | 49,7 | **−21,6 [−23,1, −20,2]** | 4,7 |

- **La cabecera no la cubre:** en b) *fin del viaje anterior* el `route_id` todavía es el del viaje que termina (correcto para el movimiento actual, equivocado para el paso, que es del viaje siguiente): 70,6 % incorrecto. En *entre viajes* el coche casi nunca tiene `route_id` (41 % sin dato) y, si lo tiene, es más a menudo el viejo (39,4 %) que el nuevo (19,4 %). Es lo que predice §3: el nuevo aparece después de salir.
- **El recién dado vuelta tampoco:** fuera de V a) es en un 72 % coche con ≤ 5 min de viaje, y ahí el `route_id` es correcto en 18 % e incorrecto en 63 % (días sanos).
- Donde sí acierta es en el fantasma por sentido de coches con > 20 min de viaje (60 % de esa masa; 84 % correcto): coches que v0 manda al otro sentido a mitad de viaje. Es ~14 % del techo (días sanos).
- **Daño:** 3,8–4,7 % de la masa anunciada que pasa recibe un `route_id` del otro sentido; por el volumen (2,57 M) eso equivale al 41–50 % del techo. en días sanos, 30 % del daño cae en los primeros 10 min del viaje (el `route_id` nuevo todavía no apareció) y 30 % con el coche fuera de viaje; con > 20 min de viaje el `route_id` contradice el sentido en 2,0 % de lo anunciado (impureza del §2).
- Variante causal ≈ variante día (diferencia ≤ 1,3 pts): el mapeo `route_id` → sentido no es el problema; el problema es el momento en que el coche tiene el `route_id` correcto.
- Por línea (variante día): neto > 0 en 44 líneas, < 0 en 80. Las 10 de más neto (masa): 159 (2 011; 37 % de su techo), 98 (1 257; 55 %), 182 (1 030; 18 %), 78 (980; 37 %), 68 (939; 8 %), 12 (931; 17 %), 51 (880; 56 %), 166 (875; 40 %), 136 (778; 31 %), 150 (709; 42 %); son el 61 % del neto de las líneas con neto > 0. Tablas: `salidas/techo_por_linea_{dia,causal}.csv`.
- 61 y 62 (aparte): techo 1 700, correcto 37,5 %, daño 18.

## Qué dice

- El `route_id` es casi un identificador de ramal × sentido (pureza 0,95; 0,98 mediana por línea), pero **no está cuando hace falta**: en la cabecera el coche no tiene `route_id` y el nuevo aparece ~2,5 min después de salir (P90 12 min). Lo que hoy falla por cabecera o vuelta (b y a) es justamente ese intervalo.
- Contra el techo de sentido + cabecera de la capa 1 cubre bien 23,5 % (28,4 % en días sanos) y el daño sobre los pasos hoy anunciados se come más que eso: neto −17 a −22 %. **Se corta en la etapa 0.** Cerrar el daño con reglas (usar el `route_id` solo pasados N min del viaje, solo con pureza alta) deja afuera justamente la cabecera y el recién dado vuelta, que eran el motivo.
- Además el dato tiene huecos de día completo (09-15, 03–14 h, todas las líneas), 3 líneas sin `route_id` (4, 25, 124) y rotación de numeración (`docs_old/research_direction_routeid.md`).
- Sorpresa: el 09-15, uno de los 4 días de la vara, no tiene `route_id` medio día. No afecta a la vara (no lo usa) pero sí a cualquier medición que se apoye en el `route_id` de ese día.
