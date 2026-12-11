# Verdad de ramal, línea 39 (desde el route_id con numeración de CuandoSubo)

Es verdad de **evaluación**. No cambia la regla: la línea de un coche sale solo del sufijo del label.

## Cómo se armó
- **Fuente:** el `route_id` de cada ping en las grabaciones de la API CABA (`Z:\grabaciones`), que usa la misma numeración que CuandoSubo. No son capturas de CuandoSubo: `grabaciones_cuandosubo` empieza el 2026-11-13 y es hold-out. Solo se leyeron días <= 2026-11-10.
- **Viajes:** los del pipeline (`geo2`), con su shape ex post (`geo3`, `red` 0.2.0). Reproducen v4: mismo shape en 99,99 % de 56.371 viajes emparejados.
- **Mapa por día:** la 39 usa un bloque de 12 route_id consecutivos que rota. El calendario de bloques se leyó de los datos (`CALENDARIO` en `construir.py`). El cambio de bloque cae siempre en la pausa nocturna (último ping del bloque viejo entre 00:54 y 01:10, primero del nuevo desde 03:01), salvo el 06-25 (08:29 → 08:31). Verificado día por día contra los route_id de los pings en `../../ramal_bayes/verdad39/verificar_mapeo_out.txt`.
- **Corrección 2026-12-06:** el `CALENDARIO` no tenía el bloque viejo en la noche del 06-11 (1947) ni del 06-27 (2304), y el 07-02 los route_id comunes a 2021 y 2027 entre 03:01 y 05:38 quedaban ambiguos. 98 viajes (06-11: 12, 06-27: 24, 07-02: 62) quedaban con menos pings con ramal; ahora 67 más son usables. Ningún viaje usable antes y después cambió de ramal. Quedan 15 pings sin bloque (07-02 y 07-23, mismo segundo que el primer ping del bloque nuevo). El resultado, por bloque, está en `mapas_39.json` (clave estable `longName|shortName|description`).
  - `mapa_fuente = foto`: hay un `ROUTE_AGENCY_MAP` con ese bloque (commits de proyectoconsola): bloques 1329, 1947, 2027, 1989 y 1932. Los de 1329, 1947, 2027 y 1989 se tomaron dentro de los días del bloque. El del 1932 (`8b313f3`) es del 2026-11-13, tres días después del último día leído (11-10, todavía con 1932; sin grabación del 10-16 al 11-09): su orden coincide con la geometría en los 12 route_id y con el de las fotos 1947, 2027 y 1989, pero no es una foto tomada en esos días.
  - `mapa_fuente = inferido`: sin foto (418, 1970, 1973, 2005, 2021, 2035, 2274, 2304). Se probaron los dos órdenes internos vistos en las fotos contra la geometría (sentido y tramos exclusivos de B y C). En cada bloque uno da 6/6 en los ramales completos y el otro 1/6. El 418 usa el orden del 1329; los demás, el del 1932. **No es del todo independiente de la geometría.**
- **Ramal del viaje:** mayoría de los pings con ramal. 39D, 39E y 39F (fraccionados a Constitución) cuentan como A, B y C; el detalle queda en `ramal_cs`. `shape_id` sale de `ramal_cuandosubo.json`: solo existe para 39A, B y C.
- **Días defectuosos (`dia_defectuoso`):** más del 20 % de los viajes cambian de ramal por la mitad (normal ~5 %, en estos >= 50 %). Son 35 días: 06-12 a 06-16, 07-24 a 08-12 y 08-14 a 08-25. Quedan fuera de `usable`. El umbral se fijó mirando estos datos; la separación es amplia.
- **`usable`:** >= 3 pings con ramal, >= 80 % del mismo ramal y día no defectuoso.
- No se filtró ningún «K1» (no existe). No se usó la geometría ni la descripción de calles de CuandoSubo (Talcahuano / 9 de Julio no afecta).

## Archivos
- `verdad_39.parquet`: una fila por viaje. `day, vehicle_id, label, t_ini, t_fin` (unix), `ramal` (A/B/C), `ramal_cs` (39A–39F), `sentido_cs`, `shape_id`, `terna`, `route_id`, `mapa_fuente`, `usable`, `dia_defectuoso`, `frac_ramal`, `cambio` (inicio/medio/fin), `pipe_shape_id`, `pipe_ramal`, `exc_A/B/C` (pings en tramo exclusivo; A no tiene), `geo_confirma`, `geo_contradice`, `n_pings`, `n_pings_ramal`.
- `extraer.py <cache>` y `construir.py <cache>` (un proceso; desde `prediccion colectivos`, Python313). El cache de pings no se guarda en el repo; rehacerlo lleva unos 30–40 min.
- `construir_out.txt`: salida completa (firma por bloque y route_id, matrices).

## Cobertura
- 186 días leídos, 03-28 a 11-10, con los huecos de la grabación. 07-25 se omitió (gzip truncado).
- 145.708 viajes. Con algún ramal: 97,2 %. **Usables: 112.296 (77,1 %)** en 151 días; 74.995 con foto y 37.301 con mapa inferido.
- En los 151 días sanos: 94,5 % de 118.765 viajes. El 11-10 (único día tras la vuelta de la API): 98,2 % de 388.
- Usables por `ramal_cs`: 39A 22.485, 39B 35.840, 39C 37.741, 39D 9.575, 39E 3.149, 39F 3.506.

## Etiqueta ex post del pipeline contra esta verdad (usables)

| Conjunto | n | Acuerdo | A | B | C |
|---|---|---|---|---|---|
| Todos | 112.287 | 0,959 | 0,973 | 0,939 | 0,967 |
| Mapa de foto | 74.990 | 0,961 | 0,972 | 0,943 | 0,969 |
| Mapa inferido | 37.297 | 0,955 | 0,973 | 0,932 | 0,963 |
| Foto, >= 15 pings | 74.107 | 0,966 | 0,972 | 0,950 | 0,978 |
| Contra la etiqueta v4 guardada (07-20 a 10-14) | 30.757 | 0,961 | 0,976 | 0,939 | 0,970 |

A, B y C: fracción de los viajes con ese ramal según CuandoSubo en que el pipeline coincide. Al revés (de lo que el pipeline llama X, cuánto confirma CuandoSubo), todos: A 0,895, B 0,978, C 0,998.

Matriz, todos (filas CuandoSubo, columnas pipeline). Los recuentos de desacuerdos de abajo y del filtro estricto son de antes de la corrección del 2026-12-06 (pueden moverse en unos pocos viajes):

| | A | B | C |
|---|---|---|---|
| A | 31.174 | 834 | 47 |
| B | 2.331 | 36.623 | 34 |
| C | 1.335 | 8 | 39.901 |

De los 4.575 desacuerdos, 3.587 no tienen ningún ping en un tramo exclusivo de B o C. De los 3.652 «CuandoSubo B/C, pipeline A», 3.527 nunca pisan el tramo propio: son sobre todo viajes parciales (mediana 32 pings en los desacuerdos, contra 61 en general) que el pipeline manda a A. En los 50.465 viajes B/C de foto confirmados por tramo exclusivo el acuerdo es 1,000.

### Con los 12 recorridos de la 39 (2026-12-11; `acuerdo_12.py`, `acuerdo_12_out.txt`)
Etiqueta ex post recalculada (geo2 + geo3, misma receta que `extraer.py`, `red` 0.2.0) en los 186 días, con dos juegos de recorridos de la rama `recorridos-39DEF` de proyectoconsola (632dee3): **6** = 39A/B/C ida y vuelta; **12** = los 6 más `propio_39D/E/F_ida/vuelta` (Plaza Constitución – Chacarita). Con 6 recorridos la etiqueta es idéntica a `pipe_shape_id` (138 375 de 138 375 viajes con shape). Con 12 cambia la segmentación de 10 252 viajes (Constitución pasa a ser cabecera); se comparan los 104 296 usables que empatan (coche, `t_ini`, `t_fin`) en los dos juegos.

| Usables que empatan | n | Ramal A/B/C (D/E/F como A/B/C), 6 rec | Ídem, 12 rec | A | B | C | Ramal A–F, 12 rec |
|---|---|---|---|---|---|---|---|
| Todos | 104 296 | 0,960 | 0,960 | 0,974 | 0,940 | 0,968 | 0,859 |
| Mapa de foto | 69 667 | 0,962 | 0,962 | 0,974 | 0,944 | 0,970 | 0,864 |
| Mapa inferido | 34 629 | 0,956 | 0,956 | 0,975 | 0,933 | 0,964 | 0,848 |

A, B, C: fracción de los viajes con ese ramal base según CuandoSubo en que el ex post coincide (igual con 6 y 12). Al revés, todos: A 0,888, B 0,981, C 0,998.
- **Los 12 recorridos no cambian el acuerdo en el ramal base** (0,9599 con los dos juegos). geo3 casi nunca elige un fraccionado: de los viajes que CuandoSubo llama 39D / 39E / 39F, el ex post dice 39D / 39E / 39F en 1,0 / 0,1 / 0,1 % (6 131 / 2 321 / 2 580 viajes); el resto lo etiqueta A, B o C. El fraccionado recorre un tramo de la geometría de su ramal completo y geo3 elige entre recorridos compatibles por ajuste (`best_shape_for_trip`), que no los separa. Cuando el ex post dice 39D (65 viajes), CuandoSubo coincide en 92 %.
- Contando 39D/E/F como ramales propios el acuerdo es 0,859; de lo que el ex post llama 39A, CuandoSubo confirma 0,698 (la mayor parte del resto es 39D).
- Matriz (todos, filas CuandoSubo, columnas ex post con 12): 39A 21 312 / 389 / 39 / 5 / 0 / 0; 39B 2 099 / 32 699 / 33 / 0 / 1 / 0; 39C 1 210 / 7 / 35 461 / 0 / 0 / 1; 39D 5 790 / 276 / 5 / 60 / 0 / 0; 39E 79 / 2 239 / 1 / 0 / 2 / 0; 39F 33 / 0 / 2 543 / 0 / 0 / 3 (columnas 39A–39F).
- Datos (fuera de git): `data/ml/verdad_39_12/{6,12}/{día}.parquet` (un viaje por fila). Cómputo: 186 días, 4 procesos, ~12 min.

## Contra la afirmación «no tiene error»
No vale para todos los días, y fuera de los días malos queda un residuo chico.

| | 151 días sanos | 35 días defectuosos |
|---|---|---|
| Viajes con cambio de ramal (corridas >= 3 pings de dos ramales) | 5.296 de 115.209 (4,6 %) | 16.206 de 26.200 (61,9 %) |
| de ellos, en el medio del viaje | 2.937 | 8.087 |
| Viajes que pasan el filtro y pisan >= 3 pings exclusivos de otro ramal | 467 de 112.296 (0,42 %) | 963 de 18.162 (5,3 %) |
| Acuerdo con el pipeline de esos viajes | 0,959 | 0,775 |

- En días sanos, los viajes con cambio coinciden con el pipeline solo en 0,435. La mayoría no llega al 80 % y queda fuera; quedan 2.403 usables con algún cambio (107 en el medio).
- Entre usables, la contradicción geométrica está sobre todo en CS = A: 422 de 32.047 (1,3 %) pisan tramo exclusivo de B o C. En B: 37 de 38.961. En C: 8 de 41.221.
- Sentido de CuandoSubo contra el sentido del shape del pipeline: distinto en 0,5 % de 95.991.
- Los cambios ya están en el `route_id` crudo (p. ej. el 08-05, 1992 y después 1994 dentro de un mismo viaje). La causa no se determinó y, al ser grabaciones de la API CABA, no se puede decir si CuandoSubo mostraba lo mismo.
- El bloque 1989 tiene foto, pero sus días puros caen todos en la ventana defectuosa.

## Para usarla
- Filtro normal: `usable`. Solo mapas reales: además `mapa_fuente == 'foto'`.
- Filtro estricto: `usable & cambio == '' & ~geo_contradice` (109.718 con shape del pipeline, acuerdo 0,966). Usa geometría: no sirve para medir de forma independiente al etiquetador geométrico.
