# Posterior blando contra la verdad de la 39 (2026-12-06)

## Pregunta
La etiqueta ex post de `ramal_bayes` elige el shape de menor error perpendicular, casi lo mismo que mide la evidencia blanda. ¿La ganancia de logloss del posterior se sostiene contra una verdad que no sale de la geometría? La única disponible es `../../prior_ramal_cabecera/verdad_39/` (ramal desde el `route_id` de la API CABA). Antes se verificó su mapeo por fecha.

## 1. Mapeo por fecha de verdad_39
Verificado contra los route_id de los pings (`rids_por_dia.py` → `rids_por_dia.csv/.txt`; `verificar_mapeo.py` → `verificar_mapeo_out.txt`; cache de `extraer.py`, 186 días, 8,28 M pings con route_id).
- **Calendario:** en 184 de 186 días todos los route_id caen en los bloques del `CALENDARIO`, y cada bloque asignado aparece. Los 11 días de cambio de bloque tienen dos bloques sin solapamiento en el tiempo: el viejo solo en la noche (último ping 00:54–01:10), el nuevo desde las 03:01; el 06-25, 08:29 → 08:31. Ningún día con route_id de un bloque no previsto, salvo los dos errores de abajo.
- **Errores (corregidos en `construir.py`, parquet regenerado):**
  - 06-11: 210 pings del bloque 1947 (23:43–01:08, 12 coches) fuera del calendario; 12 viajes.
  - 06-27: 312 pings del bloque 2304 (23:43–01:09, 24 coches) fuera del calendario; 24 viajes.
  - 07-02: 2.412 pings con route_id comunes a 2021 y 2027 (03:01–05:38) quedaban ambiguos por la regla de transición; 62 viajes. Ahora el corte va en el hueco más largo entre el último ping exclusivo del bloque viejo y el primero del nuevo (la pausa nocturna).
  - Efecto: 98 viajes cambian; 67 viajes más son `usable` (112.229 → 112.296). **Ningún viaje usable antes y después cambió de ramal**: los errores costaban cobertura, no etiquetas. Quedan 15 pings sin bloque (07-02 y 07-23, mismo segundo que el primer ping exclusivo del bloque nuevo). Ninguno de esos días está en el test de ramal_bayes.
- **Fotos:** 1329 (`a0591c7`, 03-28), 1947 (`84d3a82`, 05-31), 2027 (`6969ccd`, 07-11) y 1989 (`75cd601`, 08-02) se tomaron dentro de los días del bloque. **El 1932 (`8b313f3`, 11-13) no**: es tres días posterior al último día leído (11-10, que todavía usa 1932; sin grabación entre el 10-16 y el 11-09). El `route-map-watcher` empezó el 11-13: no hay un registro anterior. Respaldo: el orden coincide con la geometría en los 12 route_id (19 días sanos, 13.596 viajes), es el mismo que el de las fotos 1947, 2027 y 1989, y el bloque 1989 tuvo el mismo orden en marzo (`e63c0c1`) y en agosto. Las fotos 1989 tienen un solo día sano (08-13, 28 viajes nocturnos): la firma 4/6 del README viene de días defectuosos.
- **Inferidos:** la firma geométrica, recalculada solo en días sanos y por cada tramo del bloque (el 2021 se usó dos veces: 06-11..06-18 y 06-27..07-02), da para el orden elegido 6/6 ramales completos y 12/12 route_id, y para el otro orden 1/6 y 2/12. Pasa en los 8 bloques inferidos (9 tramos). 418 usa el orden del 1329; los demás, el del 1932.
- **Días defectuosos:** el cambio es por día completo (06-11 sano → 06-12 defectuoso; 08-25 defectuoso → 08-26 sano; en todos los casos sin cambio a mitad del día). En esos días los route_id «a Chacarita» mezclan A, B y C (pisa B ~0,33 y pisa C ~0,33 en el mismo id). Ningún orden de mapeo lo explica: es un defecto del dato, y ya quedaban fuera de `usable`.

**Veredicto del mapeo:** confiable para evaluar, con la salvedad de la foto del 1932. Esa foto es la que cubre todos los días «foto» del test de abajo.

## 2. Circularidad (`circularidad.py` → `circularidad.csv`, `circularidad_out.txt`)
- **Conjunto:** salidas de la 39 (Barracas y Chacarita) de test de ramal_bayes con etiqueta ex post: 14.425. Se emparejan con el viaje de verdad_39 del mismo coche que contiene `det_ts`: todas, 8 por inicio a ≤ 600 s. Quedan las `usable` con mapa de foto: **9.492 salidas, 09-23 → 10-14, 17 días, todas del bloque 1932**. Se excluyen 4.000 salidas inferidas (09-15 → 09-22). Control: el sentido de verdad_39 coincide con la cabecera de salida en 0,9988.
- **Modelo:** el de `../analisis.py` sin reajustar (ruido y τ = 0,2 de `../ajuste.json`, freq de fit, P_token de la etapa 1). Reproduce la fila de la 39 del INFORME de ramal_bayes (D = 300: freq 1,094, causal 0,918, post freq 0,950, post causal 0,822 en este subconjunto, contra 1,093 / 0,905 / 0,941 / 0,807 en las 14.425).
- **Ex post contra verdad_39 en el conjunto:** acuerdo 0,977. 220 discrepan: 187 son «verdad B/C, ex post A».
- **Ganancia** = logloss del prior − logloss del posterior, por salida. IC 95 % por bootstrap de días.

Lado a lado (acc / logloss; duro y blando ≥ 0,9 en % de salidas, correcto / error confiado):

| Conjunto | D | etiqueta | n | duro ok / err | blando causal ok / err | freq | causal | post freq | post causal | ganancia freq | ganancia causal |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Todas | 300 | ex post | 9492 | 10.4 / 0.1 | 10.9 / 0.1 | 0.365 / 1.094 | 0.530 / 0.918 | 0.462 / 0.950 | 0.575 / 0.822 | +0.144 [0.136, 0.153] | +0.095 [0.087, 0.107] |
| Todas | 300 | verdad39 | 9492 | 10.2 / 0.3 | 10.9 / 0.2 | 0.371 / 1.091 | 0.525 / 0.929 | 0.466 / 0.949 | 0.569 / 0.836 | +0.141 [0.134, 0.150] | +0.093 [0.084, 0.105] |
| Todas | 1200 | ex post | 9492 | 48.8 / 0.2 | 54.8 / 0.1 | 0.365 / 1.094 | 0.572 / 0.849 | 0.720 / 0.489 | 0.731 / 0.470 | +0.605 [0.591, 0.617] | +0.379 [0.366, 0.391] |
| Todas | 1200 | verdad39 | 9492 | 48.6 / 0.4 | 54.7 / 0.1 | 0.371 / 1.091 | 0.567 / 0.858 | 0.725 / 0.491 | 0.726 / 0.484 | +0.599 [0.585, 0.612] | +0.373 [0.360, 0.387] |
| Discrepan | 300 | ex post | 220 | 8.2 / 0.9 | 1.4 / 0.0 | 0.014 / 1.221 | 0.464 / 0.998 | 0.086 / 1.178 | 0.477 / 0.951 | +0.043 [0.024, 0.061] | +0.046 [0.027, 0.063] |
| Discrepan | 300 | verdad39 | 220 | 0.9 / 8.2 | 0.0 / 1.4 | 0.277 / 1.073 | 0.245 / 1.466 | 0.277 / 1.133 | 0.232 / 1.523 | −0.060 [−0.099, −0.026] | −0.057 [−0.097, −0.021] |
| Discrepan | 1200 | ex post | 220 | 11.4 / 1.8 | 5.5 / 3.6 | 0.014 / 1.221 | 0.427 / 1.061 | 0.141 / 1.073 | 0.477 / 0.919 | +0.149 [0.093, 0.196] | +0.141 [0.074, 0.205] |
| Discrepan | 1200 | verdad39 | 220 | 1.4 / 11.8 | 3.6 / 5.5 | 0.277 / 1.073 | 0.236 / 1.421 | 0.364 / 1.182 | 0.250 / 1.538 | −0.109 [−0.243, 0.008] | −0.117 [−0.275, 0.020] |
| Sin tramo excl. B/C | 300 | ex post | 2998 | 2.4 / 0.2 | 5.4 / 0.3 | 0.007 / 1.215 | 0.352 / 1.063 | 0.031 / 1.118 | 0.410 / 0.973 | +0.097 [0.090, 0.104] | +0.090 [0.075, 0.114] |
| Sin tramo excl. B/C | 300 | verdad39 | 2998 | 1.9 / 0.7 | 5.3 / 0.4 | 0.027 / 1.203 | 0.337 / 1.096 | 0.046 / 1.114 | 0.392 / 1.014 | +0.090 [0.082, 0.097] | +0.082 [0.067, 0.103] |
| Sin tramo excl. B/C | 1200 | ex post | 2998 | 35.1 / 0.4 | 53.9 / 0.3 | 0.007 / 1.215 | 0.368 / 0.989 | 0.561 / 0.554 | 0.597 / 0.546 | +0.661 [0.640, 0.676] | +0.443 [0.414, 0.484] |
| Sin tramo excl. B/C | 1200 | verdad39 | 2998 | 34.4 / 1.1 | 53.8 / 0.4 | 0.027 / 1.203 | 0.355 / 1.015 | 0.579 / 0.557 | 0.581 / 0.586 | +0.647 [0.625, 0.666] | +0.429 [0.400, 0.470] |

«Sin tramo excl. B/C»: el viaje completo pisa menos de 3 pings exclusivos de B y menos de 3 de C (casi todos son A). Las seis D, el blando unif y el blando freq están en `circularidad_out.txt`.

- En todas las D y en el conjunto completo, la ganancia contra verdad_39 queda a ≤ 0,015 de la ganancia contra ex post, con IC que se solapan. Los aciertos se mueven ≤ 0,006.
- En las 220 discrepantes (2,3 %), el posterior sigue a la etiqueta ex post: gana contra ex post y pierde contra la verdad (−0,06 de logloss a 5 min; a 20 min −0,11, con IC que toca 0). Esa es la circularidad, y su peso en el total es la diferencia de la primera fila.
- El error confiado contra la verdad es mayor que contra ex post, pero en las mismas magnitudes: duro 0,3 contra 0,1 % a 5 min; blando causal 0,2 contra 0,1 %.

## Veredicto
**La ganancia del posterior se sostiene contra la verdad independiente.** En la 39, a 5 min, post causal mejora al causal en 0,093 de logloss contra verdad_39 y en 0,095 contra ex post. A 20 min, 0,373 contra 0,379.
La circularidad existe, pero queda acotada a los viajes donde la etiqueta geométrica se equivoca (2,3 %, sobre todo parciales B/C que la etiqueta manda a A). Ahí el posterior hereda ese error.
Es un chequeo de **una sola línea**, con 17 días y un solo bloque de mapa (la foto 1932, posterior a esos días). No se generaliza a las líneas de ramales casi iguales que señala el INFORME de ramal_bayes (47, 180, 98, 33).
