# Capa 1 — pasos fuera de V con ping vigente y ventana de historial (2026-12-03; parte 1 con recorridos G1, 2026-12-06)

Diagnóstico del 8,4 % de los pasos reales en (t, t + 15 min] que son de coches con ping vigente (≤ 10 min) fuera de V (ningún candidato del servicio tiene la parada por delante), sobre la línea de base de la capa 1 (`../INFORME.md`, commit 44ff5b8): 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04), 40 paradas por línea, instantes cada 10 min de 6 a 23 h. Parte 1: modelo `path_v4_l1_s1` con los recorridos G1 (proyectoconsola 89bdc9c, los vigentes en esos días; `../salidas/meta.json`), `red` 0.2.0, filas de `data/ml/replay/metricas_v2/e1_g1/`, intermedios en `data/ml/vara_capa1_g1/fuera_de_v/`. **Parte 2 no se re-corrió: es con `path_v4_l1_s1_r20261126` y los recorridos G2 del 2026-11-26** (comparación pareada con la misma geometría en los dos brazos: la conclusión relativa vale, los absolutos no; ver `../../AUDITORIA_2026-12-05.md`).

Las cifras de este informe son del conjunto ≤ 15 min anterior (paso real en (t, t + 15 min]); con el conjunto 2–15 min y la franja < 2 min vigentes, ver `../INFORME.md` y `salidas/conjunto_2_15.md`.

## Método

- Filas: `data/ml/replay/metricas_v2/e1_g1/` (parte 1; la parte 2, `e1/` con G2) (`replay_e1.py`, guarda también los coches que cruzan la parada en 40 min sin estar en V). Paso real = cruce firme en (t, t + 15 min] (`tp` ≤ 900 s).
- Estado del servicio en t: `red.recorrido.recorrido_coche` con la misma entrada que el replay (último ping ≤ t, historial de 15 min). Recorrido real = el del viaje ex post (`run.load_day`, segmentador geo2 + geo3) que contiene la hora del cruce.
- Causa por paso, la primera que vale (`clasificar.py`):
  - **b) cabecera / entre viajes**: el viaje del cruce arranca después del último ping. *fin_viaje_anterior*: el ping cae dentro del viaje anterior; *entre_viajes*: fuera de todo viaje.
  - **e) sin candidatos**: motivo del servicio (*coche_fuera_del_recorrido*: perpendicular > tolerancia en todos; *sentido_incoherente*: el historial contradice todos los compatibles).
  - **a) sentido equivocado**: sentido confirmado y ningún candidato del grupo de cabecera del recorrido real (`core.direction_groups`); detalle = fuente del sentido (geometría o historial).
  - **c) parada justo atrás**: algún candidato tiene la parada en su lista, detrás de la posición proyectada.
  - **d) recorrido real no candidato**: detalle = su motivo en el servicio.
  - **f) otro**.
- Ventana de historial: la fijan dos constantes que se cambian juntas en tiempo de ejecución (`historial.ventana`, sin editar archivos): `prediccion/replay/core.py` `HISTORY_S` (pings que recibe el coche, y los otros coches para «coche de adelante») y `red.geo_assign.HISTORY_WINDOW_S` (`direction_from_history` descarta los pings más viejos; la usan también `red/ramal.py` y `red/recorrido.py`). Con una sola de las dos no cambia nada: `red.grabacion --historial 1200` (los «20 min» del servicio) también da 15 min de sentido, porque la regla corta en 900 s. Control = 900 s: reproduce la línea de base fila por fila (`in_v`, `pA`, `eta0`, `tp` idénticos en las 15 líneas, n = 869 248 filas). Ventanas: 1200 (la del servidor), 2400, 3600 y 7200 s.
- Muestra de la parte 2: 2026-09-15, las 15 líneas con más pasos de sentido equivocado en los 4 días (68, 135, 118, 44, 102, 182, 151, 152, 115, 34, 26, 146, 24, 78, 42). Bondi fantasma y no anunciado de v0 en V con ETA ≤ 15 min (definición de la línea de base); IC95 bootstrap por parada (línea, día, parada), B = 1000, pareado contra el control.
- Código: `clasificar.py` (puro), `diagnostico.py` (parte 1), `tablas.py`, `historial.py` (parte 2: replay, causa de los que salen de V, costo, tablas); tests en `test_fuera_de_v.py`. Salidas en `salidas/`: `parte1.md`, `por_linea.csv`, `lineas_sentido.csv`, `historial.md`, `historial_titular.csv`, `historial_transiciones.csv`. Intermedios en `data/ml/vara_capa1_g1/fuera_de_v/` (parte 1) y `data/ml/vara_capa1/historial/` (parte 2, G2).

## Parte 1 — qué son (recorridos G1, 2026-12-06)

Pasos reales en (t, t + 15]: 3 445 221; en V 90,20 %; sin ping vigente 1,43 %; **fuera con ping 288 225 (8,37 %)**.

**Definición de V.** Con «algún candidato tiene la parada en su lista» (sin exigir que esté por delante) entran 3 391 pasos (1,2 % de los de fuera con ping): fuera con ping pasa de 8,37 % a 8,27 %. La definición no explica el 8,4 %.

| Causa | Detalle | n | % de los pasos | % de fuera con ping | Detenido % | Viaje del paso empezó ≤ 10 min antes del ping % |
|---|---|---|---|---|---|---|
| **b) cabecera / entre viajes** | **total** | **157 619** | **4,58** | **54,7** | | |
| | entre viajes | 89 015 | 2,58 | 30,9 | 46,9 | — |
| | fin del viaje anterior | 68 604 | 1,99 | 23,8 | 2,7 | — |
| **e) sin candidatos** | **total** | **90 217** | **2,62** | **31,3** | | |
| | coche fuera del recorrido | 64 577 | 1,87 | 22,4 | 9,7 | 40,7 |
| | sentido incoherente | 25 640 | 0,74 | 8,9 | 8,3 | 80,2 |
| **a) sentido equivocado** | **total** | **32 043** | **0,93** | **11,1** | | |
| | por geometría | 19 107 | 0,55 | 6,6 | 22,2 | 75,6 |
| | por historial | 12 936 | 0,38 | 4,5 | 14,7 | 96,6 |
| **d) recorrido real no candidato** | **total** | **6 390** | **0,19** | **2,2** | | |
| | sentido incoherente | 3 164 | 0,09 | 1,1 | 14,2 | 92,3 |
| | fuera del recorrido (perp.) | 3 049 | 0,09 | 1,1 | 4,3 | 22,3 |
| | sin sentido (otro sí) | 177 | 0,01 | 0,1 | 5,1 | 6,2 |
| **c) parada justo atrás** | | **1 834** | **0,05** | **0,6** | 4,7 | 29,5 |
| **f) otro** | | 122 | 0,00 | 0,0 | | |

- **b)** Espera desde el último ping hasta que arranca el viaje del paso: mediana 352 s (P10 114, P90 664). En *fin del viaje anterior*, al coche le faltan 1 230 m (mediana; P25 484, P90 6 412) para el final del recorrido: da la vuelta antes de la cabecera o el viaje termina corto. 62 % de *entre viajes* y 58 % de *fin del viaje anterior* son paradas a ≤ 2 km de la cabecera. Ningún historial dice qué recorrido va a empezar el coche.
- **Recién dio la vuelta.** En a), en e) *sentido incoherente* y en d) *sentido incoherente*, el viaje del paso empezó ≤ 10 min antes del ping en el 76–97 % de los casos (mediana: 62 s antes, en a por historial). El historial de 15 min es del viaje anterior, en el otro sentido: confirma el sentido viejo (a) o contradice el nuevo (e, d).
- **a) por geometría:** el recorrido real queda a > 45 m del ping en el 77 % (perpendicular mediana 94 m). En la terminal o al salir, el coche está sobre la calle de un recorrido del otro sentido y el real va por otra.
- **e) fuera del recorrido:** perpendicular mediana al recorrido real 180 m; 46 % a > 200 m (desvío, garaje, calle que el recorrido no tiene). 41 % al arrancar un viaje.
- **c)** n = 1 834; a ≤ 10 m 9,8 %, ≤ 30 m 13,8 %, ≤ 100 m 19,7 %; mediana 759 m. El efecto «coche encima de la parada» es despreciable (≤ 0,01 % de los pasos).

### Estratos (% de los pasos reales del estrato)

| Estrato | Valor | Pasos | Fuera con ping | b) cabecera | e) sin cand. | a) sentido | c) atrás | d) real no cand. |
|---|---|---|---|---|---|---|---|---|
| Líneas | multi-ramal | 2 357 279 | 8,41 | 4,42 | 2,79 | 0,88 | 0,07 | 0,26 |
| Líneas | un recorrido | 1 087 942 | 8,26 | 4,91 | 2,25 | 1,04 | 0,02 | 0,03 |
| Cabecera | parada a ≤ 2 km | 289 522 | 42,83 | 32,75 | 5,60 | 3,80 | 0,32 | 0,33 |
| Cabecera | parada a > 2 km | 3 155 699 | 5,20 | 1,99 | 2,35 | 0,67 | 0,03 | 0,17 |
| ETA real | 0–3 min | 689 836 | 3,21 | 0,31 | 2,01 | 0,59 | 0,11 | 0,19 |
| ETA real | 3–7 min | 920 133 | 6,14 | 2,22 | 2,68 | 0,97 | 0,06 | 0,20 |
| ETA real | 7–15 min | 1 835 252 | 11,42 | 7,36 | 2,82 | 1,04 | 0,03 | 0,17 |

Las paradas a ≤ 2 km de la cabecera (8 % de los pasos) tienen el 43 % de sus pasos fuera de V con ping y concentran el 60 % de la causa b. La ramalidad casi no cambia nada (8,4 contra 8,3 %).

### Las 20 líneas con más pasos fuera de V con ping (% de sus pasos)

| Línea | Pasos | Fuera con ping | b) cabecera | e) sin cand. | a) sentido | c) atrás | d) real no cand. |
|---|---|---|---|---|---|---|---|
| 159 | 18 471 | 40,11 | 26,31 | 12,33 | 1,46 | 0,00 | 0,00 |
| 177 | 7 147 | 31,50 | 12,98 | 13,33 | 4,62 | 0,00 | 0,56 |
| 158 | 4 066 | 28,41 | 20,31 | 5,61 | 2,34 | 0,00 | 0,15 |
| 102 | 49 536 | 25,65 | 13,67 | 7,48 | 4,48 | 0,01 | 0,00 |
| 182 | 17 365 | 22,98 | 15,36 | 2,42 | 4,49 | 0,00 | 0,69 |
| 62 | 15 378 | 20,69 | 7,68 | 7,61 | 0,00 | 0,38 | 5,01 |
| 68 | 82 781 | 18,05 | 11,76 | 2,57 | 3,71 | 0,00 | 0,01 |
| 51 | 9 468 | 17,89 | 15,45 | 2,40 | 0,04 | 0,00 | 0,00 |
| 164 | 8 219 | 17,64 | 9,78 | 4,89 | 0,95 | 0,71 | 1,25 |
| 154 | 4 892 | 17,17 | 14,47 | 0,14 | 2,47 | 0,04 | 0,00 |
| 7 | 15 313 | 17,13 | 7,43 | 7,03 | 1,10 | 0,00 | 1,57 |
| 161 | 26 726 | 16,83 | 7,87 | 6,85 | 1,20 | 0,00 | 0,91 |
| 12 | 65 232 | 14,92 | 7,39 | 6,00 | 0,80 | 0,01 | 0,72 |
| 179 | 16 799 | 14,83 | 8,72 | 4,07 | 1,89 | 0,02 | 0,12 |
| 115 | 32 901 | 14,61 | 8,77 | 3,79 | 1,99 | 0,00 | 0,05 |
| 118 | 44 166 | 14,03 | 4,87 | 5,71 | 2,09 | 0,72 | 0,65 |
| 146 | 34 431 | 13,44 | 7,59 | 4,06 | 1,75 | 0,01 | 0,01 |
| 151 | 50 158 | 13,32 | 9,32 | 2,51 | 1,47 | 0,01 | 0,01 |
| 107 | 25 615 | 12,67 | 3,99 | 7,86 | 0,80 | 0,00 | 0,02 |
| 195 | 13 581 | 12,50 | 6,20 | 4,93 | 0,86 | 0,19 | 0,32 |

Tabla de las 129: `salidas/por_linea.csv`. Contra G2: la 42 sale de la lista (16,4 → 8,7 %; sin candidatos 12,0 → 3,1: en septiembre los coches iban por el trazado previo al Trambus) y la 106 baja 8,3 → 2,4 %; la 102 sube 14,8 → 25,7 % (G1 no tiene las 14 paradas que OSM agregó el 2026-11-26 y sus puntas difieren ~100 m) y la 132 4,1 → 7,6 %.

## Parte 2 — ventana de historial (recorridos G2, sin re-correr)

Muestra: 218 474 pasos reales ≤ 15 min (fuera con ping en control 11,29 %, n = 24 669: b 14 770, e 5 490, a 4 121, d 161, c 111).

| Ventana | En V % | Fuera con ping % | No anunciado v0 sobre todos los pasos % | Fantasma v0 micro % | Dif. vs control [IC95] | No anunciado v0 micro % (en V) | Dif. vs control [IC95] | Brier v0 |
|---|---|---|---|---|---|---|---|---|
| 15 min (control) | 87,20 | 11,29 | 18,46 | 11,11 | — | 6,70 | — | 0,110 |
| 20 min | 86,53 | 11,96 | 19,04 | 11,47 | +0,37 [+0,23, +0,53] | 6,62 | −0,08 [−0,18, +0,01] | 0,112 |
| 40 min | 84,49 | 14,00 | 20,88 | 13,17 | +2,06 [+1,29, +2,90] | 6,52 | −0,18 [−0,51, +0,15] | 0,124 |
| 60 min | 82,75 | 15,75 | 22,44 | 14,68 | +3,57 [+2,41, +4,81] | 6,43 | −0,27 [−0,76, +0,21] | 0,135 |
| 120 min | 81,90 | 16,59 | 23,27 | 15,47 | +4,36 [+2,94, +5,87] | 6,47 | −0,23 [−0,72, +0,29] | 0,142 |

- **Entran a V:** de los 24 669 pasos fuera con ping en control, entran 8 (20 min), 9 (40), 9 (60) y 16 (120); 0 de los 4 121 de sentido equivocado y 0 de los 14 770 de cabecera.
- **Salen de V:** pasos en V en control que quedan fuera: 1 476 (20 min), 5 921 (40), 9 743 (60), 11 597 (120). Causa con la ventana larga: sentido incoherente sin candidatos 66 / 48 / 51 / 46 %, sentido equivocado por historial 14 / 41 / 40 / 44 %, entre viajes 18 / 9 / 6 / 5 %. El historial del viaje anterior (o de la vuelta anterior por la misma calle) contradice el sentido del viaje en curso.
- El fantasma sube porque los coches con el sentido viejo confirmado entran a V para las paradas del sentido contrario.
- **Costo.** Identificación sola (`recorrido_coche` sin memoizar, 400 coches por línea en 68, 118 y 182): 1,43 ms por coche con 15 min (11,5 pings de historial), 1,59 (20 min; ×1,12), 2,11 (40; ×1,48), 2,40 (60; ×1,68), 2,67 (120; ×1,87, 90 pings). Replay completo de la línea-día: 1 338 s en total con 15 min, 1 346 s (×1,0) con 20, 1 430 s (×1,1) con 40, 1 384 s (×1,0) con 60 y 1 611 s (×1,2) con 120 (5 procesos en paralelo; la verdad y el modelo dominan).

## Qué dice

- El 8,4 % no es un artefacto de la definición de V: «parada en la lista» en lugar de «adelante» lo baja solo a 8,3 %, y el coche encima de la parada (c) pesa 0,05 %.
- La mitad (4,6 % de los pasos, 55 %) son pasos del viaje siguiente: el coche está terminando el viaje anterior o parado entre viajes, a una espera mediana de 6 min, sobre todo a ≤ 2 km de la cabecera (43 % de los pasos de esas paradas). Ningún historial dice qué recorrido va a empezar.
- Un tercio (2,6 %) no tiene candidatos: 1,9 % fuera del recorrido (perpendicular mediana 180 m: desvío, garaje, calle que el recorrido no tiene) y 0,7 % con sentido incoherente.
- El sentido equivocado (0,9 %) y el sentido incoherente (0,8 % entre e y d) son casi siempre coches que acaban de dar la vuelta (76–97 % con el viaje empezado hace ≤ 10 min): el historial de 15 min es del viaje anterior.
- Más historial no arregla nada y empeora todo: con 20 min entran 8 de 24 669 pasos fuera de V y salen 1 476 de V; el fantasma de v0 sube 0,4 puntos (20 min), 2,1 (40), 3,6 (60) y 4,4 (120). Costo de la identificación ×1,1 a ×1,9.
- Recomendación: dejar la ventana de sentido en 15 min (`HISTORY_WINDOW_S` = 900) aunque el servidor guarde 20 min o más; lo que falta es cortar el historial en la vuelta (descartar los pings anteriores al último paso por la cabecera o al último cambio de sentido) y, para el viaje siguiente (b), un prior de qué recorrido arranca el coche en la terminal (`prior_ramal_cabecera`), no más historial.
