# Línea 152: ramales oficiales contra OSM (2026-12-07)

Período de validación 2026-09-15 → 10-14, 25 días con grabación (hueco 09-27 → 10-01): 17 hábiles, 4 sábados, 4 domingos / feriado (10-12, lunes feriado, 357 viajes contra ~950 de un hábil; 09-26 es parcial, 370 viajes). Recorridos G1 (`data/ml/recorridos/89bdc9c/line_shapes/152.json`, idéntico a `backup_line_shapes_2026-11-26`). 20 060 viajes ex post.

## 1. Ramales oficiales y recorridos OSM

Fuentes: CNRT `arreglar OSM/fuentes_oficiales/152/CNRT_recorrido_2026-11-24.pdf` (`ramales.json`) y GeoJSON epok de GCBA (`GCBA_shape_epok_geojson_2026-11-26.json`). Jurisdicción nacional, Empresa Tandilense.

| Ramal oficial | Modalidad | Cabeceras | Largo ida / vuelta (GCBA) | Relación OSM (G1) | Fuera del OSM a > 45 m |
|---|---|---|---|---|---|
| 152A | común | La Boca (Pedro de Mendoza y Alte. Brown) – Olivos (Warnes y José Ingenieros) | 24,6 / 24,3 km | 2499214 / 2499200 «Línea 152» (24,8 / 24,3 km) | 0,0 / 0,2 % |
| **152B** | común | La Boca – **Estación Bartolomé Mitre** (Juan B. Alberdi y Av. Maipú, Vicente López) | 21,7 / 21,5 km | **ninguna** | — |
| 152C | expreso | La Boca – Olivos por Au. Illia | 25,3 / 25,4 km | 13945386 / 13945387 «152 – Semirápido» (25,5 / 25,4 km) | 1,2 / 0,2 % |

- 152B figura en `arreglar OSM/ramales_oficiales_sin_osm.csv` y `_NACION.csv`. Las 4 relaciones OSM tienen `official_ref` ambiguo en `official_refs.csv` («conflicto en grupo: 152A vs 152C»).
- **152B es 152A cortado antes del final.** Comparado con 2499214, el trazado oficial de la ida no se aparta en ningún tramo de ≥ 200 m (0,9 % de los puntos a > 45 m, el lazo Ricardo Gutiérrez – Córdoba – Alberdi para girar) y termina en el km 21,67, a 1 959 m de la Terminal Olivos. La vuelta arranca en el km 2,83 de 2499200, a 2 023 m de la terminal. Lo que falta son los últimos ~2 km: Av. Maipú desde Alberdi, Carlos Gardel, Warnes y Bermúdez (`salidas/oficial_vs_osm.csv`).
- Separación común / semirrápido (muestreo cada 50 m, > 45 m sostenido 200 m): ida km 7,0 → 18,2 de 2499214 (Santa Fe y 9 de Julio → General Paz); vuelta km 6,5 → 18,2 de 2499200 (`salidas/separaciones_osm.csv`). 152B no tiene separación propia de 152A: se distingue recién en el km 21,7 de la ida (87 % del recorrido); en la vuelta, desde el inicio.

## 2. Lo que hacen los coches

Viaje clasificado por lo que se ve, no por la etiqueta ex post: ida (La Boca → Olivos) según dónde termina; vuelta (Olivos → La Boca) según dónde arranca; vía según pings en movimiento a ≤ 45 m de un solo recorrido (común o semirrápido) dentro del tramo separado (≥ 3 pings). «B» = el extremo de Olivos queda a ≤ 400 m de la cabecera oficial del 152B y no en la Terminal Olivos (`fraccionados_152.py`, `salidas/salidas_por_servicio*.csv`).

| Viajes observados | Ida hábil | Ida sáb. | Ida dom./fer. | Vuelta hábil | Vuelta sáb. | Vuelta dom./fer. |
|---|---|---|---|---|---|---|
| A común, Terminal Olivos | 6 952 (87,3 %) | 1 007 (91,0 %) | 914 (93,4 %) | 6 634 (83,5 %) | 1 058 (95,6 %) | 924 (95,8 %) |
| C semirrápido (Illia), Terminal Olivos | 91 (1,1 %) | 1 | 0 | 349 (4,4 %) | 0 | 0 |
| **B corto, Est. Bartolomé Mitre** | **306 (3,8 %)** | 5 (0,5 %) | 2 (0,2 %) | **314 (4,0 %)** | 1 (0,1 %) | 1 (0,1 %) |
| Terminal Olivos, sin pings en el tramo separado | 131 (1,6 %) | 14 | 22 | 135 (1,7 %) | 19 | 11 |
| Se pierde / cortado en otro punto | 479 (6,0 %) | 79 (7,1 %) | 41 (4,2 %) | 512 (6,4 %) | 29 (2,6 %) | 29 (3,0 %) |
| Total | 7 959 | 1 106 | 979 | 7 944 | 1 107 | 965 |

- **152B: ~18 salidas por sentido por día hábil (12–27), 3,8–4,0 % de las salidas hábiles; 4,6–4,9 % entre las 6 y las 18 h.** Ida de 6 a 18 h y 8 viajes a las 22 h; vuelta de 7 a 20 h (`salidas/B_por_hora.csv`). Fin de semana: prácticamente no existe (9 viajes en 8 días).
- Son servicios completos desde la otra cabecera: el 93 % de los B de ida arranca en La Boca y el 93 % de los B de vuelta llega a La Boca. Todos van por el común (Cabildo); uno solo por Illia.
- Etiqueta ex post: 2499214 / 2499200 (común) en 628 de los 629. La verdad espera que siga a la Terminal Olivos; es el mismo problema que el corto de la 34 a menor escala.
- 152C se ve en hábiles y sobre todo hacia La Boca (349 vuelta contra 91 ida). Está en OSM.

## 3. Puntos de fin / inicio concentrados

Fines de ida a ≥ 1,5 km del final y arranques de vuelta a ≥ 1,5 km del inicio, en celdas de ~400 m (`salidas/concentraciones.csv`):

| Punto | Viajes | % de los que no llegan a la cabecera | Km mediano | A la cabecera oficial 152B |
|---|---|---|---|---|
| Fin de ida, Maipú y Alberdi (−34,51052, −58,49054) | 183 + 117 (celda vecina) | 35,7 % | 21,76 / 21,72 | **34 m** / 121 m |
| Inicio de vuelta, mismo punto (−34,51064, −58,49058) | 189 + 107 | 33,4 % | 2,85 / 2,89 | **28 m** / 120 m |
| Inicio de vuelta, Bermúdez y Maipú (−34,50316, −58,49534) | 70 | 7,9 % | 1,85 | 919 m |
| Inicio de vuelta a 340 m (mismo giro) | 38 | 4,3 % | 2,48 | 340 m |
| Resto (Santa Fe y 9 de Julio, Malaver, etc.) | ≤ 26 por celda | ≤ 3,1 % | | |

El giro observado coincide con la cabecera oficial del 152B (28–34 m). El arranque en Bermúdez y Maipú (0,4 % de las vueltas) no es cabecera de ningún ramal oficial; no lo investigué.

Antecedente: `../../caballitos/salidas/generaliza_viajes_recorridos.csv` (2 hábiles) ya mostraba en 2499214 fin temprano 6,1 % con 34,5 % concentrado y en 2499200 inicio tardío 8,0 % con 33,8 % concentrado; no se marcó como patrón porque exige ≥ 15 % de los viajes. Vueltas cortas de la 152: 0,3 % (`generaliza_vueltas_cortas.csv`).

## 4. Qué falta cargar

- **152B La Boca – Estación Bartolomé Mitre**, ida y vuelta, `official_ref` 152B. Fuente: CNRT (Res. CNRT 176/2014, anexo actualizado al 12/08/2019) y GCBA epok (`l_r_s` 152BIDA / 152BVUELTA). Trazado = 152A hasta Av. Maipú y Ricardo Gutiérrez; giro por Ricardo Gutiérrez, Córdoba y Juan B. Alberdi hasta Av. Maipú; la vuelta sale de Alberdi y Maipú por Av. Maipú. Punto de giro observado: −34,5105, −58,4905, a 28–34 m del oficial (−34,51061, −58,49089).
- No falta ningún otro ramal oficial: 152A y 152C están en OSM y coinciden con GCBA (≤ 1,2 % de puntos a > 45 m).

## 5. Para OSM Argentina

La 152 tiene tres ramales oficiales (CNRT y GCBA): A común y C semirrápido La Boca – Olivos, que están en OSM, y B La Boca – Estación Bartolomé Mitre (Juan B. Alberdi y Av. Maipú, Vicente López), que no. Los GPS de la flota muestran el ramal B en servicio: ~18 salidas por sentido por día hábil (4 % de las salidas, 5 % entre 6 y 18 h), girando a 30 m de la cabecera oficial. Proponemos agregar las relaciones 152B ida y vuelta (A hasta Av. Maipú y Ricardo Gutiérrez más el lazo Gutiérrez – Córdoba – Alberdi) con `official_ref=152B`.

## 6. Método y limitaciones

- Los viajes salen de `prediccion.replay.run.load_day` (segmentador geo2 + geo3, igual que la vara) leyendo la grabación de la línea 152 sola (~14 s por día; `viajes_dia.py` → `salidas/dias/`, fuera de git).
- **El daily v4 (`data/ml/v4/daily`) no sirve para esto**: tiene pares muestreados por viaje (`rows.py`, `sample_pairs` / paradas objetivo), no todos los pings, y su segmentación no coincide con la de la vara. En 09-15/16, de 28 viajes B de ida emparejados, 14 tienen en v4 objetivos más allá del km 22, y los B de vuelta arrancan en v4 en el km ≈ 0. Con v4 el 152B no se ve.
- «B» = extremo a ≤ 400 m de la cabecera oficial: un coche A que pierde señal justo ahí contaría como B. El error es chico: el 93 % de los B son viajes enteros desde / hasta La Boca y casi no hay B en fin de semana, cuando la señal es la misma.
- No medí el efecto en la capa 1 (fantasma / no anunciado de la 152).

## Archivos

`fraccionados_152.py` (geometría, separaciones, clasificación, tablas), `viajes_dia.py` (viajes por día). `salidas/`: `oficial_vs_osm.csv`, `separaciones_osm.csv`, `salidas_por_servicio.csv`, `salidas_por_servicio_pct.csv`, `concentraciones.csv`, `B_por_hora.csv`.
