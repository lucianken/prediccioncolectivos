# Sentido de marcha por `route_id` (2026-12-08): NO PASA

Pregunta: ¿el `route_id` de los pings CABA (misma numeración que CuandoSubo) sirve para el **sentido** del coche (a qué cabecera va), sobre todo en la cabecera y en el coche que recién dio la vuelta, donde la geometría de v0 no sabe el sentido o arrastra el del viaje anterior? Es medición: la línea sale solo del sufijo del label (`LABEL_LINE_MAP`), `route_id` y CuandoSubo no son entrada del producto, y el ítem 15 de «No repetir» (ramal por `route_id`) es sobre el ramal, no sobre el sentido. `direction_id` no se usa.

**Criterio:** una regla de `route_id` sigue si lo que cubre con el sentido correcto, neto del daño, es ≥ 25 % del techo de sentido + cabecera de la capa 1.

**Veredicto: no pasa ninguna regla.** La mejor (R3) da neto 3,5 % [2,7, 4,2]; sin daño cubriría 21,8 %. R1 (sin arrastre) da −0,4 % [−1,4, 0,6]. El `route_id` nuevo aparece cuando el coche ya salió (P50 2,4 min después de la salida), casi a la par que la geometría de v0 (P50 1,9 min). En la cabecera el coche no tiene `route_id` y, al final del viaje anterior, el que tiene es el de ese viaje.

## Datos

- 129 líneas × 4 días: 2026-09-16 (miércoles), 2026-09-17 (jueves), 2026-09-19 (sábado), 2026-10-04 (domingo). Período de validación, recorridos G1 (proyectoconsola 89bdc9c, export `path_v4_l1_s1`), `red` 0.2.0.
- 2026-09-15 excluido: sin `route_id` de 03 a 14 h.
- **2026-09-17**, hábil, reemplaza al 09-15. Cobertura de `route_id` por hora (todas las líneas, NDJSON crudo, `elegir_dia.py` → `salidas/elegir_dia.txt`): iguala al 09-16 hora por hora (diferencia ≤ 0,03, salvo 0,08 a la 01 h). De los otros candidatos revisados, 09-18 y 09-23 también eran normales; el 09-22 no tiene `route_id` de 00 a 08 h.
- Vara de la capa 1 del 09-17 con el mismo código y la misma configuración que los otros días (`replay_e1`, `enriquecer`, `fuera_de_v.diagnostico`, `correr`; `vara_dia.ps1`). Salida en `data/ml/sentido_route_id/vara/`, aparte de `data/ml/replay/metricas_v2/e1_g1`, para no cambiar las cifras de `vara_capa1`. 2–15 min, n = 1 097 909. Bondi fantasma micro: v0 12,9 % contra 6,9 % del oráculo. No anunciado: 8,1 % contra 0,6 %. 8,1 % de los pasos queda fuera de V con ping (`salidas/vara_capa1_2026-09-17_titular.csv`). Sin pC: no hay grabación con prior de ese día, y pC no lo usan ni la vara ni este experimento.
- Pings y viajes: cada día se copió de `Z:/grabaciones` una vez a `data/ml/sentido_route_id/raw/`. El cache (`cache.py`) tiene pings con `route_id` y viajes ex post (segmentador geo2 + asignación geo3, `run.load_day`) con su grupo de cabecera.
- `route_id` por ping = el del estado del feed al ping. Los cambios llegan como `upd` y se ven en el ping siguiente (≤ ~1 min). ts del ping tal cual (lote, ~1/min), sin `CABA_TS_OFFSET_S`.

## Método

- **Sentido** = grupo de cabecera de salida del recorrido (`core.direction_groups`, el de la causa «otro sentido» de la capa 1). El sentido real de un viaje es el de su recorrido ex post. Es una etiqueta geométrica ex post: pureza y techo miden acuerdo con ella. En la 39 coincide con el sentido de CuandoSubo de `verdad_39` en 0,998 (mapa de foto, n = 458 viajes) y 0,997 (mapa inferido, n = 2 382) en estos 4 días (`salidas/chequeo_39.txt`). No se verificó en otras líneas.
- 61 y 62 (circulares invertidas) quedan fuera de pureza, vueltas y techo; se informan aparte.
- **Fase del ping:**
  - en viaje: `inicio` (primeros 5 min), `fin` (últimos 5 min) o `medio`;
  - fuera de viaje: `entre_viajes` (entre dos viajes del coche separados ≤ 60 min) o `fuera_de_viaje`.
- **Vuelta:** dos viajes ex post consecutivos del mismo coche, con recorrido, de grupos distintos y separados ≤ 60 min. Salida = primer ping del viaje nuevo (geo2 lo ancla a la salida de la cabecera). `route_id` de un viaje = mayoría en su mitad central (≥ 3 pings).
  - t_rid = primer ping desde el fin del viaje anterior cuyo `route_id` mapea (mayoría del día) al grupo nuevo.
  - t_geo = primer ping desde la salida en que la regla vigente de v0 tiene sentido confirmado y todos los candidatos del grupo nuevo. Es la regla de la vara: `red.recorrido.recorrido_coche` con historial de 15 min, vía `fuera_de_v.diagnostico.estado_servicio`. Se busca hasta el fin del viaje o 40 min.
  - Estado de v0 por ping: `correcto` (confirmado, todos del grupo nuevo), `viejo` (confirmado, ninguno del grupo nuevo) o `sin` (sin sentido, sin candidatos o de los dos grupos).
- **Reglas de `route_id` del coche en t** (todas causales, solo pings con ts ≤ t):
  - **R0**: último ping con `route_id` en [t − 15 min, t].
  - **R1**: el `route_id` del último ping; vacío → sin dato.
  - **R2**: último ping con `route_id` en [t − 3 min, t], solo si ningún ping posterior vino vacío. Difiere de R1 solo cuando el último ping tiene más de 3 min: en este feed un ping sin `route_id` es un ping vacío.
  - **R3**: R1, salvo que la racha de ese `route_id` (pings consecutivos con el mismo valor hasta el último) haya empezado antes de la entrada a la última visita del coche a una cabecera. Visita = racha de pings a ≤ 300 m del primer punto de algún recorrido de la línea. Detecta la vuelta de forma causal sin usar los viajes ex post. Una racha que nace en la cabecera o después vale.
- **Sentido que da el `route_id`:**
  - día: grupo mayoritario del `route_id` con todos los pings en viaje del día y la línea (ex post, incluye al propio coche);
  - causal: mayoría con pings de otros coches con ts < t (≥ 3, sin empate).
  - Resultado: correcto / incorrecto / sin dato (sin `route_id` o sin mapeo).
- **Techo** (capa 1, conjunto 2–15 min; filas de `vara_capa1`, sin rehacer la vara):
  - F: fantasma de v0 con causa «otro sentido» (`capa1.causa_fantasma` = `sentido`), masa Σ pA·(1 − y). Sentido real = grupo de `sid_real`.
  - a, b: pasos fuera de V con ping, «sentido equivocado» y «cabecera / entre viajes» (`tp` ∈ (120, 900] s), 1 por paso. Sentido real = grupo del viaje ex post del cruce, como `clasificar.py`.
- **Daño:** pasos hoy anunciados (en V, 2–15, y = 1, pA > 0; masa pA) cuyo `route_id` apunta a otro grupo que el del viaje del cruce: con la regla perderían el anuncio. Es una cota inferior, porque no se mide el fantasma nuevo en coches que hoy están fuera de V y no cruzan.
- **Neto** = (correcto en F + a + b − daño) / (F + a + b). a, b y daño son masa de no anunciado; F, de fantasma. IC95: bootstrap por coche-día (25 260 coche-día, B = 1 000).
- **Código:**
  - `logica.py`: puro (fases, `route_id` de viaje, vuelta, R0–R3, mapeos, estado de v0); tests de comportamiento en `test_logica.py`.
  - `cache.py`, `analisis.py` (por día-línea → `data/ml/sentido_route_id/res/`), `tablas.py` (→ `salidas/tablas.md` y csv por línea), `chequeo_39.py`, `elegir_dia.py`.
  - `vara_dia.ps1` y `lanzar.ps1`: Python313 + `keep_awake`.

## 1. Cobertura

| Fase | Pings | % con `route_id` |
|---|---|---|
| inicio | 974 891 | 66,6 |
| medio | 12 147 460 | 93,9 |
| fin | 941 424 | 81,8 |
| entre viajes | 901 134 | 35,6 |
| fuera de viaje | 947 043 | 46,6 |
| total | 15 911 952 | 85,4 |

- Por día: 83,3–86,2 %. En el feed crudo (todos los coches, `elegir_dia.txt`) el `route_id` baja cada noche a 25–33 % de 01 a 02 h y a ~10 % de 02 a 03 h.
- **Por línea:** 49 lo traen en ≥ 90 % de los pings y 77 a medias. P10 / P50 / P90 entre líneas: 0,75 / 0,89 / 0,94.
  - **Sin `route_id`: 4, 25 y 124** (0 %; las mismas que no tienen `trip_id`).
  - Bajas: 84 (0,14), 102 (0,33), 151 (0,44), 129 (0,59).
  - Tabla: `salidas/cobertura_por_linea.csv`.
- Coche-día con algún `route_id`: 95,8 % de 27 089. Viajes con `route_id` (≥ 3 pings): 95,3 % de 215 143.
- **Depende del momento del viaje:** está en el 94 % de los pings del medio del viaje, en el 67 % del inicio y en el 36 % de los pings entre viajes (cabecera).

## 2. Pureza: un `route_id`, un sentido

| Unidad | `route_id` (día-línea) | n | Pureza ponderada | n en `route_id` con pureza < 0,9 |
|---|---|---|---|---|
| pings en viaje | 4 589 | 12 784 217 | 0,951 | 13,4 % |
| viajes (`route_id` mayoritario) | 3 756 | 203 888 | 0,941 | 18,4 % |

- Por línea (pings; 124 líneas con `route_id` y ≥ 2 grupos): P10 0,884, P50 0,982, P90 0,997.
  - Bajo 0,9: 197 (0,73), 28 (0,74), 129 y 136 (0,77), 57 y 151 (0,78), 182 (0,80), 96 (0,82), 87 (0,84), 7 (0,86), 194 (0,87), 164 y 118 (0,88), 86 (0,89).
  - Referencias: 39 0,997; 132 0,961; 42 0,930; 168 0,965. Tabla: `salidas/pureza_por_linea.csv`.
- El mismo `route_id` en los dos sentidos de una vuelta aparece en el 1,5 % de las vueltas. Cada `route_id` es en esencia un ramal × sentido.

## 3. Vuelta en la cabecera: `route_id` contra la geometría de v0

163 093 vueltas: cambia de `route_id` 90,0 %; sin `route_id` en alguno de los dos viajes 8,5 %; mismo `route_id` 1,5 %.

Primer ping con el `route_id` nuevo (146 800 vueltas que cambian): antes de terminar el viaje anterior 2,8 %; en la cabecera 27,3 %; al salir (≤ 2 min) 15,1 %; 2–10 min después 40,6 %; > 10 min después 13,4 %; no aparece 0,8 %.

| Medida (min, respecto de la salida) | n | P10 | P50 | P90 | IC95 P50 (coche-día) |
|---|---|---|---|---|---|
| primer ping con el `route_id` nuevo (vueltas que cambian) | 145 586 | −5,4 | 2,5 | 12,5 | [2,5, 2,6] |
| último ping con el `route_id` viejo (vueltas que cambian) | 145 571 | −40,9 | −13,0 | 1,0 | [−13,0, −12,6] |
| fin del viaje anterior (todas, con signo cambiado) | 163 093 | 0,0 | 11,5 | 35,0 | [11,4, 11,9] |

- El `route_id` viejo desaparece al llegar a la cabecera. Mientras espera, el coche casi no tiene `route_id` (64 % de esos pings vacíos). El nuevo aparece ~2,5 min después de salir.

**Geometría de v0 contra `route_id`** (todas las vueltas):

| Medida (min, respecto de la salida) | n con dato | % sin dato | P10 | P50 | P90 | IC95 P50 |
|---|---|---|---|---|---|---|
| t_geo: v0 confirma el sentido nuevo | 151 735 | 7,0 | 0,0 | 1,9 | 8,0 | [1,6, 1,9] |
| t_rid: aparece el `route_id` nuevo | 150 989 | 7,4 | −5,0 | 2,4 | 10,5 | [2,1, 2,5] |
| t_rid − t_geo (los dos con dato) | 142 605 | | −10,0 | 0,0 | 6,0 | [0,0, 0,0] |

- **v0 en el primer ping del viaje nuevo:** correcto 23,8 %, sin sentido 48,3 %, todavía en el sentido viejo 27,9 %.
- **Cuándo confirma v0 el sentido nuevo:** ≤ 2 min de la salida en el 53,9 %, ≤ 5 min en el 76,1 %; no lo confirma en el viaje o en 40 min en el 7,0 %. Con el sentido viejo confirmado pasa en promedio 0,87 min (31,0 % de las vueltas tiene algún tiempo así).
- **Quién llega primero:** el `route_id` en el 32,5 % de las vueltas, con una ventaja P10 / P50 / P90 de 1,0 / 4,4 / 22,0 min; la geometría en el 40,8 %; los dos en el mismo ping en el 14,2 %. Hay `route_id` sin confirmación geométrica en el viaje en el 5,1 %.
- Referencia: a ~5 min de salir el **ramal** está resuelto en ~10–13 % de las salidas (`ramal_bayes`). El **sentido** lo está en el 76 %. Por línea: `salidas/vueltas_por_linea.csv`.

**Pasos de la capa 1 (2–15) entre la salida y t_geo** (sin confirmación: hasta el fin del viaje o 40 min; variante día):

| Clase | Masa en el intervalo | % de la clase | R1 correcto % | R1 incorrecto % | R1 sin dato % | R0 incorrecto % |
|---|---|---|---|---|---|---|
| fantasma por otro sentido | 10 965 | 19,9 | 35,4 | 47,1 | 17,5 | 60,3 |
| fuera de V a) sentido equivocado | 22 743 | 78,5 | 17,9 | 24,8 | 57,3 | 66,0 |
| fuera de V b) cabecera / entre viajes | 412 | 0,3 | 24,8 | 55,1 | 20,1 | 63,6 |
| pasos hoy anunciados | 61 711 | 2,4 | 66,0 | 20,6 | 13,4 | 27,4 |

- El intervalo concentra el 78,5 % de a) (el coche que recién dio la vuelta). Ahí R1 acierta 17,9 % y se equivoca 24,8 %; el resto no tiene `route_id`.
- b) casi no cae en el intervalo: son pasos del viaje siguiente con el coche todavía antes de salir.

## 4. Techo cubierto en la capa 1 (2–15 min, sin 61 y 62)

Techo F + a + b = 237 391. Pasos hoy anunciados: masa 2 533 383.

| Regla | Variante | Correcto % [IC95] | Incorrecto % | Sin dato % | Daño (% techo) | Daño (% anunciado) | Neto % [IC95] | ≥ 25 % |
|---|---|---|---|---|---|---|---|---|
| R0 | día | 28,2 [27,7, 28,7] | 55,0 | 16,8 | 49,8 | 4,7 | −21,6 [−22,8, −20,4] | no |
| R0 | causal | 27,9 [27,4, 28,4] | 55,1 | 17,1 | 50,7 | 4,8 | −22,9 [−24,1, −21,7] | no |
| R1 | día | 27,1 [26,6, 27,6] | 33,3 | 39,5 | 27,5 | 2,6 | −0,4 [−1,4, 0,6] | no |
| R1 | causal | 26,8 [26,3, 27,3] | 33,5 | 39,8 | 28,5 | 2,7 | −1,7 [−2,7, −0,7] | no |
| R2 | día | 25,1 [24,7, 25,6] | 30,2 | 44,7 | 26,3 | 2,5 | −1,2 [−2,2, −0,2] | no |
| R2 | causal | 24,8 [24,4, 25,3] | 30,3 | 44,9 | 27,3 | 2,6 | −2,5 [−3,5, −1,6] | no |
| R3 | día | 21,8 [21,4, 22,2] | 20,1 | 58,1 | 18,3 | 1,7 | 3,5 [2,7, 4,2] | no |
| R3 | causal | 21,6 [21,1, 22,0] | 20,2 | 58,2 | 19,0 | 1,8 | 2,6 [1,8, 3,3] | no |

Por clase, variante día (% de la masa de la clase: correcto / incorrecto / sin dato):

| Clase | Masa | R0 | R1 | R2 | R3 |
|---|---|---|---|---|---|
| fantasma por otro sentido (Σ pA·(1 − y)) | 55 033 | 66,9 / 27,5 / 5,6 | 63,1 / 23,7 / 13,2 | 59,5 / 21,5 / 18,9 | 46,3 / 16,3 / 37,4 |
| fuera de V a) sentido equivocado | 28 973 | 28,2 / 54,4 / 17,3 | 27,5 / 21,6 / 50,9 | 27,0 / 20,3 / 52,7 | 22,1 / 7,5 / 70,4 |
| fuera de V b) cabecera / entre viajes | 153 385 | 14,3 / 65,0 / 20,7 | 14,1 / 39,0 / 46,8 | 12,4 / 35,1 / 52,4 | 12,9 / 23,9 / 63,2 |
| — b, entre viajes | 85 457 | 23,1 / 48,2 / 28,7 | 22,8 / 12,5 / 64,6 | 20,1 / 10,1 / 69,7 | 21,1 / 4,4 / 74,5 |
| — b, fin del viaje anterior | 67 928 | 3,2 / 86,0 / 10,7 | 3,2 / 72,4 / 24,5 | 2,8 / 66,5 / 30,7 | 2,7 / 48,4 / 48,9 |
| pasos hoy anunciados (masa P) | 2 533 383 | 88,0 / 4,7 / 7,3 | 87,7 / 2,6 / 9,8 | 86,2 / 2,5 / 11,3 | 77,5 / 1,7 / 20,8 |

La variante causal difiere de la del día en ≤ 1 punto por clase (`salidas/tablas.md`).

- **Sacar el arrastre (R1, R2) convierte errores en «sin dato», no en aciertos.** El correcto queda en 25–27 % para todas las reglas. El daño baja de 4,7 % a 2,5–2,6 % de lo anunciado. En b) *entre viajes* el incorrecto cae de 48 % a 10–13 %, pero el correcto sigue en 20–23 %: en la cabecera el coche no tiene `route_id`.
- **b) *fin del viaje anterior* no lo resuelve ninguna regla** (correcto ≤ 3,2 %). El último ping del coche todavía es del viaje que termina, y su `route_id` es el de ese viaje: correcto para el movimiento actual, equivocado para un paso que es del viaje siguiente. Solo en el 2,8 % de las vueltas el `route_id` nuevo aparece antes de terminar el viaje anterior. R3 baja ese incorrecto a 48 % porque el coche ya entró a la zona de cabecera con el `route_id` viejo, pero no lo convierte en correcto.
- **R3** es la regla con menos daño (1,7 % de lo anunciado) y la de mejor neto, pero descarta también `route_id` buenos: el correcto en lo anunciado baja de 88 % a 77 %, y en el fantasma por sentido de 67 % a 46 %.
- **Por línea (R3, día):** neto > 0 en 86 líneas, < 0 en 38; ≥ 25 % de su propio techo en 31.
  - Las 10 de más neto (masa; % de su techo): 34 (2 136; 33 %), 159 (2 092; 40 %), 12 (1 801; 33 %), 98 (1 711; 75 %), 68 (1 501; 12 %), 78 (1 203; 46 %), 51 (1 136; 77 %), 166 (994; 45 %), 33 (947; 28 %), 8 (919; 17 %).
  - Tabla: `salidas/techo_por_linea_R3.csv`.
- 61 y 62 (aparte, R3, día): techo 1 620, correcto 26,4 %, daño 10.

## Conclusión

- El `route_id` es casi un identificador de ramal × sentido (pureza 0,95; mediana por línea 0,98). Pero **no llega antes que la geometría**: el nuevo aparece P50 2,4 min después de la salida y v0 confirma el sentido P50 1,9 min después. Llega primero en un tercio de las vueltas; la geometría, en el 41 %.
- En la cabecera, que es lo que motivaba la medición, el coche casi no tiene `route_id`. Al final del viaje anterior tiene el de ese viaje, que es correcto para su movimiento pero no para el paso.
- Contra el techo de sentido + cabecera de la capa 1, ninguna regla llega al 25 % neto: R0 −21,6 %, R1 −0,4 %, R2 −1,2 %, R3 3,5 %. Ni con daño cero: el correcto bruto es ≤ 28,2 %, y la parte de b) *fin del viaje anterior* (29 % del techo) no la cubre ninguna regla. Se descarta.
- El dato tiene, además:
  - huecos de medio día en todas las líneas (2026-09-15, de 03 a 14 h; 2026-09-22, de 00 a 08 h);
  - 3 líneas sin `route_id` (4, 25 y 124);
  - rotación de la numeración (`docs_old/research_direction_routeid.md`).
