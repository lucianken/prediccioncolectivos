# Parche de ramal CuandoSubo de producción (CS-app) medido con la capa 1 (2026-12-12)

## Pregunta
¿Cuánto cierra la brecha v0 → oráculo de la capa 1 el parche de ramal de CuandoSubo tal como corre hoy en producción (proyectoconsola), en las 12 líneas donde está activo (26, 39, 42, 50, 92, 106, 107, 108, 124, 132, 151, 168)? Hasta ahora solo se había medido con la vara del titular, superada (`docs_old/vara_titular_2026-12/replay/FILTRO_RAMAL_CS.md`).

## Criterio (fijado antes de mirar resultados)
Criterio de adopción de ARQUITECTURA §5, CS-app contra A (v0), conjunto 2–15 min, las 12 líneas × los días medidos, agregado simple (línea → día → parada, B = 1000, pareado). CS-app pasa si:
1. Brier macro CS-app − A < 0 con IC95 < 0;
2. bondi fantasma y bondi no anunciado, macro y micro, no empeoran: el IC95 de CS-app − A no queda entero por encima de 0;
3. ninguna línea empeora el Brier (macro por parada) en más de 0,01, excluyendo las líneas donde el oráculo no mejora a v0 en estos días (Brier D − A con IC95 que no queda < 0), que se listan. También se informa sin excluir.
Las líneas sin dato CS en los días medidos entran con CS-app = A (es lo que hace la app). Se informa además el resultado sobre las líneas con cobertura.

## Método
- **Fuente CS-app = la regla de la app, replicada** (`regla.py`, test `test_regla.py`, 8 casos: sin dato, terna fuera de tabla, intersección vacía, restricción, `sin_sentido` forzado, incoherente no forzado y coche sin candidatos, route_id posterior a t ignorado, terna de otra línea / 99A → 106). Leída de proyectoconsola (solo lectura): `lib/vehicles.js` (`lineOfShortName`, `routeFor`, `csRamalOf`) y `public/prediccion/core.js` (`ramalCsShapes`, `predictFromRaw` con `onlyShapes`); tabla `public/config/ramal_cuandosubo.json` (34 ternas, generada 2026-11-16). En t: route_id del **último ping del coche ≤ t** → terna `longName|shortName|description` (espacios colapsados; solo si el número del shortName es la línea del coche) → `shape_ids` de la terna ∩ compatibles por `geo_assign` con la posición del último ping. Intersección no vacía: candidatos = esos shapes, los `sin_sentido` pasan a sentido conocido, los `sentido_incoherente` quedan fuera (si todos lo son, el coche queda sin candidatos y P = 0, como en la app). Sin route_id, rid fuera del mapa o de otra línea, terna fuera de la tabla o intersección vacía: idéntico a v0. P = 1/n entre los candidatos que tienen la parada en su lista y por delante (la regla de `pA`). La identificación de v0 se rehace con `red.recorrido.recorrido_coche` (red 0.2.0, último ping, historial de 15 min); reproduce `pA` en el 100 % de las filas de V de las 84 línea-día (|dif| ≤ 0,002).
- **Mapa route_id → terna por fecha** (`mapeo.py`, `salidas/mapeo.csv`): los route_id del feed CABA de la caché (`Veh.rid`, por ping) contra las dos fotos de `ROUTE_AGENCY_MAP.json` en la historia de proyectoconsola (75cd601, 2026-08-02; 8b313f3, 2026-11-13, igual al archivo actual). Validez: acuerdo del recorrido de la terna con el recorrido ex post del viaje del ping. La foto del 2026-11-13 rige en los 7 días de octubre (bloque 1932 de la 39, vigente 09-23 → ≥ 11-13 según el calendario de `prior_ramal_cabecera/verdad_39/construir.py`; acuerdo 94–99 % en 39, 92, 106, 107, 108, 168 todos los días). En los 3 días de septiembre ninguna foto rige (terna de la línea en ≤ 37 % de los pings en una sola línea-día): **se miden solo los 7 días de octubre** (Opción A restringida): hábiles 10-05, 10-07, 10-08, 10-09; sábado 10-10; domingo 10-04; feriado 10-12. No hizo falta la Opción B.
- **Cobertura del mapa por línea** (7 días, % de pings; acuerdo con ex post mín–máx por día):

| Línea | con route_id | terna de la línea | terna en la tabla | acuerdo terna ↔ ex post |
|---|---|---|---|---|
| 26 | 76,5 | 0 | 0 | — (los coches traen route_id de la 132) |
| 39 | 90,1 | 90,1 | 82,6 | 95,4–98,4 |
| 42 | 75,7 | 75,7 | 37,2 | **20,3–45,3** |
| 50 | 89,9 | 89,9 | 89,7 | 67,5–85,3 |
| 92 | 88,5 | 88,5 | 61,1 | 95,1–97,0 |
| 106 | 85,0 | 85,0 | 85,0 | 93,9–96,4 |
| 107 | 90,5 | 88,5 | 42,0 | 95,9–98,1 |
| 108 | 89,4 | 89,4 | 89,4 | 98,0–99,0 |
| 124 | 0 | 0 | 0 | — (sin route_id en el feed) |
| 132 | 89,4 | 89,4 | 89,3 | 85,4–98,4 |
| 151 | 45,9 | 0 | 0 | — (los coches traen route_id de la 65) |
| 168 | 93,2 | 93,2 | 89,7 | 91,2–97,3 |

  En 26, 124 y 151 el parche no actúa en estos días (en la app sería igual: `routeFor` descarta la ruta de otra línea; sin route_id no hay dato). Entran al agregado de 12 líneas con CS-app = A. En la 42 los route_id sí son de la 42 (1980–1983, mismos que en la foto), así que el bajo acuerdo no es de fecha del mapa sino de la tabla o del ex post (ver «Errores del parche»).
- **Filas, conjunto y verdad**: las de `ramal_bayes/v2_10d` (e1 g1p, 40 paradas por línea, t cada 10 min de 6 a 23 h), conjunto por `eta0` de v0, verdad ex post vigente, «ya pasó» = 0, no verificables fuera. CS-app se mide sobre el mismo V que A, F2-cal y D (como D). Las filas que CS-app agregaría a V (parada por delante solo en un candidato que v0 no tenía, por el sentido forzado) se cuentan aparte: 2 684 contra 2,29 M filas de V en todos los conjuntos (0,12 %; 2 037 en la 108, 352 en la 50; 729 de ellas con paso en 40 min) y quedan fuera, porque no tienen `eta0` de v0.
- **Fuentes**: A = `pA`; F2-cal = `pF` de `v2_10d` (NaN → pA); CS-app; D = `pD` (NaN → pA). En la 39, además, con la verdad CS y el oráculo CS (`D_cs`) de `vara_capa1/verdad_cs_39` (filas comunes, días foto: las mismas 95 421 filas 2–15, que reproducen A / F2-cal / D 0,127 / 0,124 / 0,022 de ese informe).
- **Agregado**: simple (`metricas.Boot`, línea → día → parada, B = 1000, los mismos remuestreos para todas las fuentes). En la 39 sola: día → parada. No se calculó el ponderado por tipo de día.
- **Estratos**: tronco / exclusivo (`stop_class`); v0 ambiguo (0 < pA < 1) / no ambiguo (pA = 1); ramal revelado por los pings (evento de salida de `prior_ramal_cabecera`, etapa 1: `reveal_ts` ≤ t; hay eventos en 39, 42, 50, 106, 107, 132, 151, 168); parada a ≤ 2 km de la cabecera (`cab_m`); **salida de cabecera ≤ 5 min** (`det_ts` del mismo detector) con route_id igual al último del viaje ex post anterior del coche o con otro; dato CS (restringe / sin terna / terna fuera de la tabla / intersección vacía); sentido forzado o no.
- Tiempo: `calcular.py` 186 s (84 línea-día, 6 procesos); `vara.py` ~5 min. Sin corridas largas.

## Titular: 2–15 min, 12 líneas × 7 días (n = 845 428; % y Brier; IC95)
| Fuente | Fantasma macro | Fantasma micro | No anunciado macro | No anunciado micro | Brier macro | Brier micro |
|---|---|---|---|---|---|---|
| A (v0) | 12,2 [7,9, 16,9] | 9,4 [5,7, 13,5] | 10,1 [6,1, 14,6] | 7,2 [3,8, 11,4] | 0,080 [0,058, 0,101] | 0,085 [0,058, 0,112] |
| F2-cal | 10,5 [6,6, 15,0] | 7,8 [4,5, 12,0] | 10,6 [6,4, 15,3] | 7,9 [4,6, 11,5] | 0,072 [0,052, 0,093] | 0,074 [0,050, 0,099] |
| **CS-app** | 7,5 [4,4, 11,6] | 6,3 [3,5, 10,1] | 5,7 [3,2, 9,0] | 3,8 [1,8, 6,7] | 0,063 [0,042, 0,087] | 0,065 [0,040, 0,096] |
| D (oráculo ex post) | 4,2 [2,0, 7,6] | 3,7 [1,8, 7,1] | 1,2 [0,5, 2,2] | 0,9 [0,5, 1,5] | 0,038 [0,022, 0,060] | 0,035 [0,020, 0,058] |
| CS-app − A | −4,7 [−8,3, −1,8] | −3,1 [−6,0, −0,8] | −4,4 [−8,0, −1,3] | −3,4 [−6,2, −1,1] | **−0,0168 [−0,0364, +0,0010]** | −0,0199 [−0,0426, −0,0007] |
| F2-cal − A | −1,7 [−3,6, −0,5] | −1,6 [−3,1, −0,4] | +0,5 [−1,7, +2,2] | +0,7 [−1,3, +2,2] | −0,0079 [−0,0178, −0,0009] | −0,0111 [−0,0235, −0,0015] |
| Brecha A → D cerrada, CS-app | 59 % [38, 73] | 54 % [25, 75] | 49 % [22, 70] | 54 % [25, 76] | **40 % [−4, 66]** | 40 % [3, 68] |
| Brecha cerrada, F2-cal | 21 % [8, 41] | 27 % [8, 53] | −5 % [−30, 18] | −11 % [−56, 17] | 19 % [3, 39] | 22 % [4, 45] |

- **Las 9 líneas con dato CS** (n = 643 153): Brier macro A / F2-cal / CS-app / D 0,092 / 0,080 / 0,069 / 0,042; CS-app − A −0,0224 [−0,0485, −0,0004], brecha cerrada 45 % [1, 71]; fantasma macro 15,1 → 8,8 % (D 4,7), no anunciado macro 12,0 → 6,2 % (D 1,3).
- **15–40 min** (12 líneas, n = 1 285 071): Brier macro A 0,149, F2-cal 0,135, CS-app 0,127, D 0,104; CS-app − A −0,0216 [−0,0454, −0,0010], brecha 48 % [5, 77]; fantasma macro 22,7 → 16,2 %, no anunciado 15,3 → 8,0 %.
- **< 2 min** (aparte, n = 156 509): Brier macro A 0,249, F2-cal 0,241, CS-app 0,248, D 0,234 (CS-app − A −0,0016 [−0,0080, +0,0054]); fantasma 27,5 → 26,5 %, no anunciado 2,9 → 1,8 %.
- Cobertura: el parche restringe en el 59,4 % de las filas 2–15 de las 12 líneas (78 % en las 9 con dato) y cambia P en el 15,2 %. En el 85 % restante P = pA: o no hay dato, o el coche ya estaba revelado (restringe a lo que v0 ya sabía).

## Por línea (2–15, Brier macro por parada; IC95 de CS-app − A)
| Línea | n | % restringe | % P cambiada | A | F2-cal | CS-app | D | CS-app − A [IC95] | Brecha cerrada | Fantasma A → CS-app (D) | No anunciado A → CS-app (D) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 75 872 | 0 | 0 | 0,033 | 0,033 | 0,033 | 0,024 | 0 | 0 % | 2,5 → 2,5 (2,2) | 2,9 → 2,9 (0,5) |
| 39 | 97 323 | 74,4 | 31,1 | 0,127 | 0,124 | 0,057 | 0,022 | −0,071 [−0,099, −0,047] | 67 % | 23,1 → 8,7 (2,5) | 24,1 → 7,7 (1,0) |
| 42 | 67 775 | 30,0 | 12,8 | 0,107 | 0,107 | 0,132 | 0,122 | **+0,025 [+0,003, +0,052]** | — (D > A) | 23,9 → 23,9 (17,6) | 14,2 → 14,1 (4,6) |
| 50 | 53 579 | 88,6 | 22,8 | 0,107 | 0,082 | 0,111 | 0,048 | +0,005 [−0,006, +0,013] | −8 % | 14,7 → 9,0 (5,0) | 10,1 → 8,7 (0,1) |
| 92 | 55 723 | 70,1 | 1,5 | 0,032 | 0,034 | 0,032 | 0,028 | +0,000 [−0,004, +0,003] | −3 % | 3,0 → 2,9 (2,4) | 1,3 → 0,9 (0,4) |
| 106 | 120 458 | 74,5 | 14,7 | 0,098 | 0,056 | 0,093 | 0,024 | −0,006 [−0,016, +0,002] | 8 % | 14,3 → 10,3 (2,4) | 15,6 → 12,6 (1,6) |
| 107 | 44 734 | 94,9 | 13,1 | 0,081 | 0,069 | 0,035 | 0,013 | −0,045 [−0,070, −0,022] | 67 % | 16,5 → 5,9 (1,4) | 12,2 → 2,5 (0,3) |
| 108 | 42 368 | 92,7 | 3,2 | 0,082 | 0,082 | 0,085 | 0,072 | +0,003 [−0,003, +0,009] | −34 % | 8,1 → 7,9 (6,7) | 1,7 → 1,6 (1,9) |
| 124 | 52 897 | 0 | 0 | 0,035 | 0,035 | 0,035 | 0,026 | 0 | 0 % | 2,8 → 2,8 (2,5) | 2,3 → 2,3 (0,4) |
| 132 | 117 095 | 95,0 | 34,6 | 0,116 | 0,111 | 0,048 | 0,025 | −0,069 [−0,101, −0,039] | 75 % | 18,6 → 5,8 (1,7) | 18,8 → 7,0 (1,8) |
| 151 | 73 506 | 0 | 0 | 0,062 | 0,071 | 0,062 | 0,029 | 0 | 0 % | 5,2 → 5,2 (2,7) | 8,1 → 8,1 (1,3) |
| 168 | 44 098 | 91,9 | 24,3 | 0,074 | 0,055 | 0,029 | 0,021 | −0,044 [−0,069, −0,024] | 84 % | 14,2 → 5,0 (3,0) | 9,9 → 0,7 (0,03) |

- Oráculo que no mejora a v0 en estos días: solo la **42** (D − A +0,015 [−0,015, +0,048]).
- El parche cierra 67–84 % de la brecha en 39, 107, 132 y 168 (las cuatro con IC95 < 0); en 106 cierra 8 % (F2-cal, 57 %); en 50 baja el fantasma 5,7 puntos pero no el Brier; en 92 y 108 casi no cambia P (un ramal o coche ya revelado; solo informa el sentido).

## Línea 39 con la verdad de CuandoSubo (2–15, días foto, n = 95 421, macro por parada; IC95)
| Fuente | Verdad | Fantasma | No anunciado | Brier |
|---|---|---|---|---|
| A (v0) | ex post | 23,4 [16,5, 30,4] | 24,1 [16,5, 32,2] | 0,127 [0,098, 0,155] |
| A (v0) | CS | 23,6 [16,6, 30,6] | 24,1 [16,5, 32,2] | 0,128 [0,100, 0,156] |
| F2-cal | CS | 22,1 [15,5, 28,7] | 24,2 [17,1, 31,7] | 0,125 [0,097, 0,151] |
| **CS-app** | ex post | 8,7 [5,3, 12,3] | 7,2 [4,3, 10,7] | 0,054 [0,039, 0,068] |
| **CS-app** | CS | 8,7 [5,3, 12,4] | 7,0 [4,1, 10,4] | 0,053 [0,038, 0,067] |
| D (oráculo ex post) | CS | 2,9 [1,8, 4,2] | 1,2 [0,6, 1,8] | 0,025 [0,014, 0,038] |
| D_cs (oráculo CS) | CS | 2,5 [1,7, 3,3] | 1,0 [0,5, 1,6] | 0,018 [0,011, 0,026] |

- CS-app − A, verdad CS: Brier −0,0757 [−0,1012, −0,0528]; fantasma −14,9 puntos [−19,9, −10,1]; no anunciado −17,1 [−23,1, −11,5]. Brecha cerrada en Brier: A → D 73,5 % [66,1, 81,6]; **A → D_cs 68,7 % [59,6, 77,8]** (con verdad ex post y D: 69,5 %).
- **Tramo exclusivo** (n = 43 375), verdad CS: Brier A 0,183, CS-app 0,060, D 0,017, D_cs 0,014 (cierra 74 % de A → D, 73 % de A → D_cs). Tronco: A 0,074, CS-app 0,045, D_cs 0,022.
- v0 ambiguo (0 < pA < 1; n = 44 658), verdad CS: Brier A 0,244, CS-app 0,123, D_cs 0,057 (cierra 65 % de A → D_cs); no ambiguo: sin cambio (0,024 → 0,024).
- Lo que queda (0,053 contra 0,018): coches sin route_id o con terna fuera de la tabla (39D/E/F, 13 % de las filas con terna de la 39 en estos días) o sin ex post / CS, que siguen con v0; ver estratos.
- < 2 min: Brier 0,237 → 0,219 (D_cs 0,210); 15–40: 0,206 → 0,123 (D_cs 0,061).

## Estratos (2–15, 12 líneas, micro; Brier y %)
| Estrato | n | Brier A | F2-cal | CS-app | D | CS-app − A [IC95] | Fantasma A / CS-app / D | No anunciado A / CS-app / D |
|---|---|---|---|---|---|---|---|---|
| Tronco compartido | 619 682 | 0,048 | 0,048 | 0,048 | 0,039 | +0,000 [−0,008, +0,009] | 4,5 / 4,2 / 3,3 | 2,2 / 1,7 / 0,8 |
| Tramo exclusivo | 225 746 | 0,187 | 0,145 | 0,112 | 0,026 | −0,075 [−0,145, −0,016] | 31,8 / 15,8 / 5,3 | 30,1 / 13,5 / 1,3 |
| v0 ambiguo (0 < pA < 1) | 207 620 | 0,250 | 0,206 | 0,167 | 0,046 | −0,083 [−0,154, −0,006] | 52,2 / 27,4 / 9,1 | 53,7 / 27,9 / 4,1 |
| v0 no ambiguo (pA = 1) | 637 808 | 0,032 | 0,031 | 0,032 | 0,032 | +0,001 [−0,000, +0,001] | 3,2 / 3,1 / 2,8 | 0,0 / 0,1 / 0,4 |
| Ramal no revelado por pings (con salida detectada) | 274 504 | 0,099 | 0,088 | 0,056 | 0,023 | −0,043 [−0,093, +0,010] | 12,1 / 5,5 / 2,1 | 10,3 / 3,1 / 0,8 |
| Ramal revelado por pings | 257 477 | 0,074 | 0,055 | 0,059 | 0,032 | −0,015 [−0,032, −0,003] | 7,9 / 5,4 / 3,2 | 5,9 / 3,1 / 0,7 |
| Sin salida detectada | 313 447 | 0,082 | 0,078 | 0,078 | 0,050 | −0,003 [−0,016, +0,001] | 8,3 / 7,7 / 5,4 | 5,7 / 5,0 / 1,2 |
| ≤ 2 km de cabecera | 42 468 | 0,194 | 0,191 | 0,188 | 0,102 | −0,007 [−0,038, +0,015] | 16,8 / 14,3 / 8,3 | 23,1 / 21,5 / 5,3 |
| > 2 km de cabecera | 802 960 | 0,079 | 0,068 | 0,059 | 0,032 | −0,021 [−0,043, −0,001] | 9,0 / 5,9 / 3,5 | 6,4 / 2,9 / 0,7 |
| Salida ≤ 5 min, route_id del viaje anterior | 2 306 | 0,090 | 0,081 | 0,049 | 0,196 | −0,041 [−0,133, +0,043] | 10,7 / 3,7 / 0,3 | 9,3 / 4,7 / 23,6 |
| Salida ≤ 5 min, otro route_id | 34 103 | 0,118 | 0,094 | 0,046 | 0,016 | −0,073 [−0,133, −0,003] | 15,7 / 4,9 / 0,8 | 14,3 / 3,3 / 1,4 |
| Salida hace > 5 min | 495 572 | 0,085 | 0,070 | 0,058 | 0,027 | −0,027 [−0,057, +0,004] | 9,6 / 5,5 / 2,7 | 7,7 / 3,1 / 0,6 |
| Con dato CS que restringe | 502 559 | 0,082 | 0,067 | 0,049 | 0,023 | −0,033 [−0,066, −0,003] | 9,2 / 4,0 / 2,4 | 7,3 / 1,6 / 0,3 |
| Sin terna (sin route_id o de otra línea) | 271 532 | 0,087 | 0,082 | = A | 0,048 | 0 | 8,9 / 8,9 / 5,2 | 7,6 / 7,6 / 1,7 |
| Terna fuera de la tabla | 60 234 | 0,083 | 0,080 | = A | 0,061 | 0 | 10,7 / 10,7 / 5,4 | 5,2 / 5,2 / 1,9 |
| Terna en la tabla, intersección vacía | 11 103 | 0,185 | 0,181 | = A | 0,135 | 0 | 21,6 / 21,6 / 13,0 | 2,4 / 2,4 / 5,5 |
| Restringe con sentido forzado | 9 560 | 0,232 | 0,249 | 0,149 | 0,077 | −0,083 [−0,153, +0,041] | 44,8 / 17,7 / 11,6 | 52,0 / 11,4 / 5,9 |

- **Coche que acaba de salir con el route_id del viaje anterior**: 2 306 filas (0,27 % del conjunto; 6,3 % de las filas con salida ≤ 5 min). En la salida el route_id casi siempre ya cambió o falta (coherente con `sentido_route_id`: en la cabecera el coche no tiene route_id). Ahí CS-app baja el Brier de 0,090 a 0,049, pero el oráculo ex post da 0,196 (no anunciado 23,6 %): en esas filas el viaje ex post todavía es el anterior; el estrato es chico y su verdad, dudosa.
- Todo el efecto está en el tramo exclusivo y en los coches ambiguos para v0: en el tronco y con pA = 1 el parche no cambia nada (no puede: P ya es 1). Cerca de la cabecera (≤ 2 km) casi no ayuda (−0,007): el coche que recién sale todavía no tiene route_id útil.
- Con dato que restringe, CS-app deja el Brier en 0,049 contra 0,023 del oráculo: cierra 56 % de la brecha en las filas donde actúa; el resto del cierre que falta en el titular es cobertura (40 % de las filas sin dato o con terna fuera de la tabla).

## Errores del parche (2–15, filas donde restringe y hay recorrido ex post)
| Línea | Restringe, ex post en la terna | Otro ramal, mismo sentido | Otro ramal, otro sentido | Mismo ramal, otro sentido | % error | Sin ex post |
|---|---|---|---|---|---|---|
| 39 | 69 749 | 1 889 | 153 | 260 | 3,2 | 377 |
| 42 | 7 126 | 12 925 | 131 | 122 | **64,9** | 49 |
| 50 | 37 284 | 9 969 | 64 | 12 | **21,2** | 155 |
| 92 | 37 599 | 0 | 1 248 | 175 | 3,6 | 35 |
| 106 | 85 120 | 4 153 | 325 | 123 | 5,1 | 31 |
| 107 | 41 678 | 655 | 35 | 68 | 1,8 | 16 |
| 108 | 38 304 | 0 | 0 | 639 | 1,6 | 318 |
| 132 | 99 488 | 6 764 | 4 656 | 226 | 10,5 | 92 |
| 168 | 38 899 | 1 551 | 57 | 24 | 4,0 | 15 |
| Total | 455 247 | 37 906 | 6 669 | 1 649 | 9,2 (5,3 sin 42 y 50) | 1 088 |

Por (coche, t): 136 721 correctos, 11 879 otro ramal mismo sentido, 1 880 otro ramal otro sentido, 453 mismo ramal otro sentido (`salidas/errores_coche_t.csv`).
- Con error, el Brier de CS-app es peor que el de v0: otro ramal mismo sentido 0,355 contra 0,132 de A; mismo ramal otro sentido (route_id que no cambió en la vuelta) 0,632 contra 0,218. Son el 5,5 % de las filas 2–15 de las 12 líneas.
- **42**: los route_id son de la 42, pero la tabla tiene solo las dos ternas «a Cdad. Universitaria» (42A → 3464448, 42B → 3464655) y el ex post discrepa en el 65 % de las filas restringidas (las ternas «a Alcorta» están fuera de la tabla: 31 020 filas). En la 42 el oráculo tampoco mejora a v0, así que no se puede separar error de la tabla de error del ex post; queda excluida por la regla 3.
- **50**: 21 % «otro ramal, mismo sentido»: la tabla manda los 50A a los recorridos 4750851 / 4750949, y el ex post asigna parte de esos viajes al Cartel Rojo ex 6 (1126183 / 1126196), que no está en la tabla. Sin verdad independiente no se sabe cuál de los dos acierta.
- **132**: 10,5 % (6 764 otro ramal mismo sentido, 4 656 otro sentido); los hábiles más que los fines de semana (acuerdo terna ↔ ex post 85–89 % contra 96–98 %).
- **39 contra la verdad CS** (`salidas/linea39_errores_ex_vs_cs.csv`, filas comunes): el parche restringe a un recorrido que no es el del viaje CS en 444 filas de 70 458 con viaje CS (0,6 %). De las 1 889 que el ex post marca «otro ramal, mismo sentido», CS confirma 987 como correctas: en la 39 la mitad de los «errores» medidos con el ex post son error del ex post.
- Ninguna fila restringida queda con un recorrido fuera de la geometría g1p.

## Salvedades
- **Días**: 7 días de octubre de 2026, los únicos de `v2_10d` con un mapa route_id → terna verificable (foto 8b313f3). En los 3 de septiembre ninguna foto rige; no se infirió el mapa por geometría (sería circular con el ex post).
- **Fragilidad del dato**: (1) el route_id rota cada ~3 semanas; la app depende del `ROUTE_AGENCY_MAP.json` que mantiene el `route-map-watcher` (desde 2026-11-13, una corrida diaria, testigo la 39): si una línea rota y la 39 no, o el watcher queda en `PENDIENTE`/`RECHAZADO`, el parche se apaga o, peor, restringe con una terna equivocada hasta que se corrija; (2) la tabla de ternas se arma a mano (`mapping_cuandosubo_osm/TABLA_MAPEO.csv` → `build_ramal_cuandosubo.js`) y deja de coincidir si CuandoSubo cambia longName, shortName o description; (3) cobertura real: 26, 124 y 151 sin dato en estos días (route_id de otra línea o ausente), 42 y 107 con la mitad de las ternas fuera de la tabla, 39D/E/F fuera de la tabla; (4) CuandoSubo no es entrada del producto nuevo (`bondi`): esto mide el parche de proyectoconsola, no una fuente disponible en el servicio v1.
- El route_id viene del feed CABA (el mismo que lee la app), no de una consulta a CuandoSubo: la medición replica lo que ve la app con el map al día.
- Los recorridos de la medición son g1p (G1 + 34A), los de la fecha; producción hoy usa `r20261211` (con 39D/E/F). La tabla no tiene ternas de 39D/E/F, así que en producción esos coches tampoco se restringen.
- Errores medidos contra el ex post: en 42 y 50 no hay verdad independiente; en la 39 la mitad de los errores ex post son del ex post.
- Las 2 684 filas que CS-app agregaría a V quedan fuera (0,12 %).
- Agregado simple únicamente; con 12 líneas el IC95 del macro es ancho (el bootstrap remuestrea líneas, y 3 de las 12 tienen diferencia 0 por construcción).

## Veredicto (criterio fijado antes)
1. Brier macro CS-app − A = −0,0168 [−0,0364, +0,0010]: **no se cumple** (el IC95 toca 0). Micro −0,0199 [−0,0426, −0,0007]. Sobre las 9 líneas con dato, −0,0224 [−0,0485, −0,0004] (se cumpliría).
2. Fantasma y no anunciado, macro y micro: los cuatro bajan con IC95 < 0. **Se cumple.**
3. Línea que empeora > 0,01: solo la **42** (+0,025 [+0,003, +0,052]), donde el oráculo no mejora a v0 → excluida por regla; sin excluir, no se cumple. **3b se cumple, 3a no.**

**CS-app no pasa el criterio de adopción en las 12 líneas × 7 días**: falla por el (1), por poco, con un IC95 de Brier que incluye 0 (+0,0010). En las mismas filas F2-cal sí pasa los tres (Brier −0,0079 [−0,0178, −0,0009]), con la mitad del efecto.
Respuesta a la pregunta: el parche, tal como corre hoy, cierra el **40 % [−4, 66] de la brecha A → D de Brier macro** en las 12 líneas (45 % en las 9 con dato), el 59 % de la de fantasma y el 49 % de la de no anunciado. Donde la tabla es buena (39, 107, 132, 168) cierra 67–84 %; en la 39 con la verdad de CuandoSubo, 69 % de la brecha hasta el oráculo CS (Brier 0,128 → 0,053, oráculo 0,018), casi todo en el tramo exclusivo (0,183 → 0,060). Donde el mapeo de la tabla discrepa del ex post (42, 50) no mejora o empeora, y en 26, 124 y 151 no actúa. Lo que limita el resultado es la tabla y la cobertura, no la regla.

## Archivos
`regla.py` (réplica pura de la regla), `test_regla.py`, `mapeo.py` (cobertura y validez del mapa por día), `calcular.py` (P de CS-app y columnas de estrato por fila de e1), `vara.py` (capa 1, criterio, estratos, errores, 39 con verdad CS). Salidas en `salidas/`: `mapeo.csv`, `titular.csv`, `diferencias.csv`, `criterio.json`, `por_linea.csv`, `estratos.csv`, `errores_por_linea.csv`, `errores_coche_t.csv`, `cobertura_linea_dia.csv`, `dato_por_linea.csv`, `filas_nuevas.csv`, `linea39_verdad_cs.csv`, `linea39_errores_ex_vs_cs.csv`. Datos (fuera de git): `data/ml/cs_app_capa1/pcs/{día}_{línea}.parquet` (una fila por fila de e1) y `nuevas_{día}_{línea}.parquet`.
  `python -m experiments.cs_app_capa1.mapeo`; `python -m experiments.cs_app_capa1.calcular --workers 6`; `python -m experiments.cs_app_capa1.vara` (desde `prediccion colectivos`, `PYTHONPATH=.`, Python313).
