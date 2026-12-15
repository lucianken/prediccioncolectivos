# Tabla de confusión CuandoSubo x recorrido real, por línea (2026-12-13)

## Qué se midió
- 7 días de octubre de 2026 (10-04, 05, 07, 08, 09, 10, 12), 385 980 viajes de 129 líneas (`experiments/expost_extremos`, `data/ml/expost_extremos/oct7`). **Recorrido real = ex post nuevo** (`red.geo_assign.best_trip_shape`, rama `expost-extremos` sin commitear; ver `../expost_extremos/INFORME.md`, que estima 0,6–0,8 % de cambios espurios fuera de 34/39/132, intervalo 0,2–1,8 %).
- **CuandoSubo** = route_id de los pings de la API CABA (misma numeración), traducido a la terna `longName|shortName|description` con el `ROUTE_AGENCY_MAP.json` de proyectoconsola del 2026-11-13 (commit 8b313f3; regla de la app, `cs_app_capa1/regla.py`; 99A cuenta como 106). Esa foto rige en los 7 días para las 12 líneas del parche (`cs_app_capa1/mapeo.py`); **para las otras 117 no se verificó** la vigencia (indicio: 102 líneas tienen ≥ 90 % de pings con terna de la línea y ninguna route_id fuera del mapa, pero una rotación dentro de la línea, como la de la 39, no se vería; baja pureza puede ser eso).
- Categoría de ping: terna de la línea | `SIN_DATO` | `OTRA_LINEA:n` | `FUERA_MAPA`. Viaje: terna modal de sus pings (las de la línea primero). Ventana de salida: pings a ≤ 300 s de `t_ini`.
- Métricas por línea (`confusion.py`): cobertura (viajes y pings con terna útil), pureza P(recorrido | terna) = Σ_terna máx_recorrido n / n sobre viajes con terna, **ganancia** = logloss de P(R | terna, sentido) menos la de P(R | sentido), validación cruzada dejando un día afuera, en bits por viaje sobre todos los viajes de la línea (los sin terna aportan 0). El sentido de cada recorrido es aproximado (cercanía del origen al del recorrido más largo): mide información sobre el ramal, no sobre el sentido. H(R|sentido) es el máximo que se podría ganar. Información mutua plug-in en `salidas/resumen_lineas.csv` (`MI_plugin`; coincide con la ganancia salvo sobreajuste, ≤ 0,05 bits).
- «Terna sin recorrido»: ≥ 30 viajes (y ≥ 1 %) con pureza < 0,7 o recorrido ajustado a < 80 % del camino del viaje: candidata a recorrido faltante. «Recorrido sin terna»: ≥ 30 viajes y ninguna terna lo tiene como recorrido más frecuente.
- Archivos: `salidas/{línea}.csv` (tabla larga: unidad `viaje | viaje_post | viaje_ini | ping | ping_post | ping_ini`, recorrido, categoría, n), `salidas/resumen_lineas.csv`, `salidas/resumen_lineas.md`, `salidas/control_39*.csv`, `salidas/tabla_produccion.csv`. Scripts: `confusion.py`, `tabla_md.py`.

## Resultados
- **Cobertura**: 122 de 129 líneas tienen terna útil en ≥ 5 % de los viajes y 120 en ≥ 90 %; pings con terna útil ≥ 90 % en 102 líneas. Sin dato útil: **26** (79 % de los pings con route_id de la 132, 21 % sin route_id), **151** (50 % route_id de la 65, 50 % sin), 7 (91 % de otra línea), 84 (90 % sin route_id), **124**, 4 y 25 (sin route_id). La app ya descarta route_id de otra línea (`routeFor`).
- **Información sobre el ramal**: 52 líneas ganan > 0,5 bits por viaje; 54 < 0,05 (mayormente líneas con un solo ramal por sentido: H(R|sentido) = 0, nada que ganar; no son una falla de CuandoSubo). Las que más aportan: 57, 60, 197, 180, 98, 8, 178, 179, **39**, 176, 21, 96, 145, 28 (cifra y problemas abajo). De las 12 líneas del parche manual solo la 39 está entre las 10 primeras (puesto 9, 1,49 bits); 106 28.º, 168 38.º, 132 39.º, 92 45.º, 107 61.º, 42 77.º, 50 79.º, 108 108.º, 151/124/26 sin dato. **26 líneas fuera de la tabla manual ganan más que la 106 (la segunda de la tabla)**; en 57, 60, 176, 28 y 96 la pureza es 50–76 % (ternas sin recorrido, recorridos sin terna: ramales faltantes o ternas que no separan).
- **Ventana de salida**: en 302 875 viajes con terna en la ventana y en el resto, la terna de la ventana difiere de la del resto en 22,1 %. Si el route_id de la ventana es el del viaje anterior del coche (59 247 viajes, 19,6 %), difiere en 57,1 %; si no, en 13,5 % (la diferencia restante es de cambios reales, ruido de cabecera y ternas de otro ramal). Por línea: 57 (42 %), 176 (46 %), 60 (40 %), 8 (40 %), 28, 21, 96. En esos primeros 5 min la terna es sobre todo la del viaje anterior: la columna «Ventana ≠ resto» de la tabla.
- **Control en la 39** (5 054 viajes de octubre que empatan con verdad_39, `control_39.csv`): pureza y ganancia, estimadas contra el ex post anterior / el nuevo / verdad_39 (recorrido de `ramal_cs` + sentido): pureza 0,957 / 0,922 / 1,000; ganancia 1,35 / 1,63 / 2,00 bits; H(R|sentido) 1,59 / 2,08 / 1,99 (8 / 12 / 12 recorridos). verdad_39 sale del mismo route_id, así que su pureza es 1 por construcción: el control mide cuánto del vínculo terna–recorrido ve el ex post. **El ex post nuevo ve 82 % de la información que hay (anterior: 67 %)** y subestima la pureza 8 puntos. Sirve para ordenar líneas y detectar ternas sin recorrido, no para leer niveles absolutos: en las otras líneas la pureza y la ganancia son cotas inferiores y mezclan error del ex post con ternas que no separan.
- **Contra la tabla manual de producción** (`tabla_produccion.csv`; 34 ternas, 12 líneas): terna → recorrido modal del ex post: 39 (6 ternas) 87–97 % en el recorrido de la tabla; 106 (4, con 99A) 98,6–100 %; 168 (4) 92,5–97,9 %; 107 (2) 93,6–98,5 %; 108 (2) 99,4–99,7 %; 92 (2) 92,0–97,4 %; 132: 132A 99,9 / 93,0 %, 132B 84,4 / 81,0 % (ex post anterior 84,9 / 58,9 %); 50: 73,4 / 71,9 %; **42: 42A→3464448 42,8 %, 42B→3464655 solo 22,5 % (el modal es 3464448)**; 26, 124, 151: sin dato en estos días. Las entradas que fallan son las de 42 y, a medias, 50 y 132B.

## Lo que el usuario anticipó
- **42** (tres ramales, el de Parque de los Niños pegado a A/B): CuandoSubo da solo 2 ternas (42A, 42B «Alcorta - Cdad. Universitaria», `a Alcorta` / `a Cdad. Universitaria`, y la tabla manual usa dos entradas con ese mismo texto para 42A y 42B): pureza 0,46 y ganancia 0,024 bits (H(R|sentido) 1,48). Las ternas reparten sus viajes entre los tres ramales (3464362 / 20138153 / 20139530 en `a Alcorta`; 3464448 / 3464655 / 20131886 en `a Cdad. Universitaria`) y los 4 recorridos de B y C no son el modal de ninguna terna. Confirmado: CuandoSubo no separa al ramal de Parque de los Niños de A/B (coherente con `cs_app_capa1`: acuerdo 20–45 % de la tabla con el ex post). Además, 11 % de los pings no trae route_id.
- **106** (fusión con la 99): contrario a lo anticipado, CuandoSubo informa los dos: 4 ternas (106A `a Retiro` / `a Liniers`, 99A `a Correo Central` / `Velez Sarsfield`), pureza 99,4 %, ganancia 0,90 bits (28.º), cada terna cae en su recorrido (98,6–100 %). Se ve porque el mapa conserva 99A como terna y la regla de la app la cuenta como 106. Lo que no se midió es si la 99 aparece como línea aparte en el feed (sus coches con label de la 99).
- **132**: Flores / Carabobo sí (132A 99,9 / 93 %, B 84 / 81 %); final Retiro / Ministerio **no**: 132ME (10768848, 10768850; 302 viajes) es recorrido sin terna, sus viajes llevan la terna de 132B. Pureza 0,90, ganancia 0,72 bits.
- **50** (Cartel Rojo ex 6): CuandoSubo informa 50A (dos sentidos) y, en 433 pings, 50B Htal. Piñero. El recorrido 50C (1126183 / 1126196, 382 viajes) **no tiene terna propia**: toma la de 50A (`a Eva Peron` / `a Retiro`). Pureza 0,73, ganancia 0,009 bits.

## Tabla por línea (ordenada por ganancia; todas las líneas)
Pureza = % de viajes con terna cuyo recorrido es el modal de su terna. Ventana ≠ resto: % de viajes en que la terna de los primeros 5 min difiere de la del resto del viaje.

| Línea | Viajes | Recorridos | Ternas | Cob. viajes % | Cob. pings % | Pureza % | H(R\|sentido) bits | Ganancia bits/viaje | Ventana ≠ resto % | Problemas |
|---|---|---|---|---|---|---|---|---|---|---|
| 57 | 7156 | 25 | 32 | 98.1 | 92.2 | 55.1 | 4.22 | 2.349 | 42.4 | 15 terna(s) sin recorrido; 8 recorrido(s) sin terna |
| 60 | 14329 | 20 | 16 | 98.6 | 94.2 | 66.9 | 3.10 | 2.020 | 39.5 | 4 terna(s) sin recorrido; 4 recorrido(s) sin terna |
| 197 | 2869 | 15 | 14 | 98.7 | 95.6 | 89.4 | 2.57 | 2.015 | 15.7 | 3 terna(s) sin recorrido; 1 recorrido(s) sin terna |
| 180 | 4679 | 14 | 15 | 99.7 | 96.2 | 87.0 | 2.54 | 1.918 | 30.9 | 3 terna(s) sin recorrido |
| 98 | 6173 | 14 | 12 | 98.8 | 95.5 | 77.7 | 2.49 | 1.642 | 19.8 | 2 terna(s) sin recorrido; 6 recorrido(s) sin terna |
| 8 | 6354 | 11 | 14 | 98.1 | 91.0 | 80.0 | 2.32 | 1.597 | 39.9 | 5 terna(s) sin recorrido; 1 recorrido(s) sin terna |
| 178 | 2583 | 8 | 8 | 99.5 | 97.5 | 93.1 | 1.91 | 1.569 | 7.7 |  |
| 179 | 2329 | 6 | 6 | 99.8 | 97.0 | 98.0 | 1.60 | 1.495 | 5.7 |  |
| 39 | 5401 | 12 | 12 | 97.4 | 93.7 | 89.9 | 2.11 | 1.489 | 5.4 | 1 terna(s) sin recorrido |
| 176 | 8309 | 12 | 29 | 99.2 | 94.2 | 76.4 | 2.24 | 1.472 | 45.8 | 7 terna(s) sin recorrido |
| 21 | 7936 | 16 | 22 | 98.1 | 95.9 | 64.6 | 2.84 | 1.456 | 19.0 | 9 terna(s) sin recorrido; 4 recorrido(s) sin terna |
| 96 | 4765 | 21 | 52 | 94.8 | 91.6 | 58.6 | 3.14 | 1.339 | 39.8 | 14 terna(s) sin recorrido; 3 recorrido(s) sin terna |
| 145 | 2220 | 6 | 6 | 99.9 | 96.4 | 98.5 | 1.43 | 1.339 | 15.7 |  |
| 28 | 9908 | 18 | 24 | 95.3 | 87.5 | 49.9 | 3.04 | 1.259 | 51.6 | 15 terna(s) sin recorrido; 5 recorrido(s) sin terna |
| 85 | 3100 | 6 | 8 | 99.9 | 98.9 | 92.4 | 1.50 | 1.251 | 26.0 |  |
| 71 | 3414 | 6 | 6 | 98.8 | 95.4 | 95.8 | 1.49 | 1.221 | 15.4 |  |
| 33 | 3638 | 10 | 18 | 99.3 | 92.5 | 72.0 | 2.10 | 1.132 | 45.7 | 8 terna(s) sin recorrido |
| 174 | 3376 | 6 | 6 | 96.6 | 88.6 | 87.0 | 1.46 | 1.096 | 28.9 |  |
| 100 | 3136 | 6 | 6 | 98.5 | 95.3 | 91.3 | 1.43 | 1.040 | 15.3 |  |
| 164 | 2624 | 10 | 8 | 99.8 | 96.8 | 75.4 | 1.79 | 1.034 | 20.3 | 1 terna(s) sin recorrido |
| 188 | 3213 | 8 | 10 | 95.4 | 92.8 | 76.4 | 1.89 | 1.013 | 60.0 | 4 terna(s) sin recorrido; 1 recorrido(s) sin terna |
| 59 | 4257 | 10 | 8 | 99.5 | 97.1 | 89.9 | 1.60 | 0.996 | 6.4 | 1 recorrido(s) sin terna |
| 182 | 5620 | 8 | 7 | 93.1 | 90.9 | 66.1 | 1.81 | 0.983 | 27.2 | 2 terna(s) sin recorrido; 2 recorrido(s) sin terna |
| 169 | 1882 | 6 | 6 | 99.9 | 97.7 | 98.6 | 1.03 | 0.957 | 43.7 |  |
| 161 | 3404 | 4 | 4 | 98.6 | 94.7 | 98.6 | 1.00 | 0.949 | 13.1 |  |
| 129 | 2076 | 8 | 12 | 95.1 | 74.2 | 75.8 | 1.86 | 0.914 | 16.6 | 4 terna(s) sin recorrido |
| 110 | 2833 | 4 | 4 | 99.3 | 97.7 | 98.6 | 1.00 | 0.902 | 2.9 |  |
| 106 | 6299 | 4 | 4 | 99.0 | 92.0 | 99.4 | 0.96 | 0.902 | 29.2 |  |
| 185 | 1037 | 4 | 4 | 98.9 | 73.3 | 98.6 | 0.95 | 0.857 | 12.6 |  |
| 101 | 3605 | 4 | 4 | 97.4 | 95.5 | 97.0 | 0.91 | 0.844 | 28.1 |  |
| 24 | 3009 | 4 | 6 | 99.0 | 95.7 | 97.3 | 1.00 | 0.832 | 11.1 |  |
| 9 | 2470 | 6 | 6 | 98.5 | 92.8 | 94.2 | 1.16 | 0.812 | 1.6 |  |
| 172 | 1976 | 4 | 4 | 99.3 | 96.2 | 96.2 | 1.00 | 0.793 | 15.8 |  |
| 45 | 3405 | 4 | 6 | 99.4 | 96.3 | 96.5 | 0.95 | 0.790 | 19.7 |  |
| 20 | 1712 | 4 | 4 | 90.0 | 94.3 | 94.8 | 0.95 | 0.756 | 18.6 |  |
| 80 | 2434 | 5 | 10 | 98.7 | 96.0 | 94.8 | 1.02 | 0.738 | 25.3 |  |
| 105 | 2824 | 4 | 4 | 98.4 | 88.7 | 94.0 | 0.99 | 0.734 | 4.8 |  |
| 168 | 2623 | 4 | 6 | 99.6 | 96.0 | 95.6 | 0.99 | 0.732 | 6.8 |  |
| 132 | 5660 | 6 | 6 | 99.2 | 94.0 | 89.9 | 1.23 | 0.721 | 18.9 | 2 recorrido(s) sin terna |
| 166 | 3115 | 4 | 8 | 99.0 | 95.9 | 95.2 | 0.97 | 0.714 | 8.4 |  |
| 63 | 1977 | 4 | 4 | 99.1 | 95.7 | 93.5 | 1.00 | 0.690 | 25.7 |  |
| 37 | 4000 | 5 | 6 | 99.4 | 95.5 | 88.3 | 1.09 | 0.678 | 16.7 | 2 terna(s) sin recorrido |
| 93 | 1266 | 4 | 6 | 99.7 | 98.3 | 90.3 | 1.00 | 0.645 | 7.0 | 1 terna(s) sin recorrido |
| 51 | 1571 | 4 | 16 | 99.2 | 85.1 | 86.5 | 0.99 | 0.642 | 26.8 | 3 terna(s) sin recorrido |
| 92 | 3880 | 4 | 8 | 97.1 | 93.6 | 90.0 | 0.95 | 0.633 | 24.1 |  |
| 130 | 3404 | 5 | 4 | 98.9 | 96.8 | 84.7 | 1.19 | 0.612 | 7.7 | 1 terna(s) sin recorrido; 1 recorrido(s) sin terna |
| 31 | 4702 | 8 | 6 | 98.2 | 95.6 | 60.8 | 1.80 | 0.573 | 23.0 | 4 terna(s) sin recorrido; 3 recorrido(s) sin terna |
| 78 | 2727 | 4 | 6 | 96.9 | 80.3 | 88.7 | 1.00 | 0.571 | 1.5 |  |
| 126 | 3683 | 8 | 8 | 98.9 | 95.1 | 76.2 | 1.49 | 0.555 | 21.5 | 1 terna(s) sin recorrido; 1 recorrido(s) sin terna |
| 87 | 2392 | 4 | 6 | 98.0 | 89.9 | 82.1 | 0.81 | 0.527 | 39.6 | 2 terna(s) sin recorrido |
| 95 | 2384 | 4 | 4 | 98.3 | 91.8 | 88.6 | 1.00 | 0.525 | 44.1 |  |
| 34 | 5590 | 6 | 6 | 98.4 | 90.1 | 67.9 | 1.40 | 0.507 | 25.2 | 4 terna(s) sin recorrido |
| 150 | 2370 | 4 | 4 | 98.1 | 93.3 | 91.3 | 0.91 | 0.494 | 2.3 |  |
| 160 | 2300 | 10 | 21 | 98.5 | 93.7 | 64.2 | 1.54 | 0.470 | 26.0 | 7 terna(s) sin recorrido; 4 recorrido(s) sin terna |
| 55 | 2467 | 4 | 5 | 98.5 | 93.6 | 85.7 | 0.99 | 0.448 | 28.8 |  |
| 47 | 1660 | 8 | 4 | 99.1 | 92.7 | 69.0 | 1.58 | 0.419 | 29.5 | 2 terna(s) sin recorrido; 5 recorrido(s) sin terna |
| 86 | 2246 | 12 | 15 | 98.5 | 86.9 | 43.6 | 2.31 | 0.412 | 47.4 | 14 terna(s) sin recorrido; 4 recorrido(s) sin terna |
| 113 | 2037 | 4 | 4 | 99.5 | 97.2 | 82.1 | 0.95 | 0.379 | 35.2 | 1 terna(s) sin recorrido |
| 181 | 2007 | 4 | 4 | 99.2 | 93.7 | 80.2 | 1.00 | 0.377 | 69.7 | 2 terna(s) sin recorrido |
| 29 | 2910 | 6 | 6 | 99.4 | 95.7 | 78.6 | 1.12 | 0.364 | 5.8 | 2 recorrido(s) sin terna |
| 107 | 2407 | 3 | 4 | 98.0 | 93.4 | 98.3 | 0.46 | 0.360 | 10.0 |  |
| 46 | 1646 | 4 | 5 | 99.5 | 89.5 | 73.7 | 1.00 | 0.327 | 58.5 | 2 terna(s) sin recorrido |
| 195 | 3255 | 4 | 18 | 92.7 | 84.2 | 72.1 | 0.96 | 0.288 | 36.4 | 7 terna(s) sin recorrido |
| 53 | 2778 | 4 | 4 | 99.9 | 96.9 | 89.6 | 0.67 | 0.287 | 18.8 | 1 terna(s) sin recorrido |
| 117 | 2436 | 4 | 5 | 95.9 | 91.9 | 87.5 | 0.72 | 0.286 | 37.8 | 1 recorrido(s) sin terna |
| 143 | 1411 | 4 | 12 | 99.9 | 95.9 | 92.6 | 0.44 | 0.250 | 45.6 | 1 terna(s) sin recorrido |
| 194 | 3555 | 6 | 11 | 97.1 | 92.0 | 54.0 | 1.54 | 0.241 | 21.7 | 6 terna(s) sin recorrido |
| 118 | 4869 | 4 | 4 | 91.1 | 80.1 | 80.3 | 0.78 | 0.211 | 16.4 | 2 recorrido(s) sin terna |
| 91 | 2712 | 4 | 6 | 99.3 | 97.0 | 95.4 | 0.33 | 0.206 | 20.9 | 1 terna(s) sin recorrido |
| 88 | 1672 | 5 | 20 | 98.2 | 91.7 | 79.2 | 0.71 | 0.179 | 44.5 | 5 terna(s) sin recorrido |
| 64 | 3111 | 3 | 6 | 98.4 | 96.4 | 96.9 | 0.31 | 0.155 | 10.8 |  |
| 136 | 1781 | 4 | 8 | 99.3 | 97.7 | 86.8 | 0.46 | 0.142 | 36.9 | 2 terna(s) sin recorrido; 2 recorrido(s) sin terna |
| 15 | 2663 | 8 | 23 | 99.8 | 96.1 | 81.6 | 0.92 | 0.110 | 30.1 | 1 terna(s) sin recorrido; 5 recorrido(s) sin terna |
| 152 | 5407 | 4 | 6 | 99.0 | 94.3 | 99.4 | 0.14 | 0.102 | 13.9 |  |
| 114 | 1770 | 6 | 6 | 98.9 | 90.6 | 79.2 | 0.94 | 0.095 | 16.8 | 2 recorrido(s) sin terna |
| 127 | 1863 | 4 | 2 | 98.1 | 95.4 | 63.5 | 0.95 | 0.036 | 9.7 | 2 terna(s) sin recorrido; 2 recorrido(s) sin terna |
| 42 | 2794 | 6 | 4 | 98.0 | 88.8 | 45.9 | 1.48 | 0.024 | 18.7 | 3 terna(s) sin recorrido; 4 recorrido(s) sin terna |
| 62 | 1002 | 2 | 1 | 98.1 | 91.4 | 86.3 | 0.60 | 0.010 | 0.0 | 1 recorrido(s) sin terna |
| 50 | 2816 | 4 | 3 | 99.5 | 94.6 | 72.6 | 0.84 | 0.009 | 24.9 | 1 recorrido(s) sin terna |
| 12 | 5284 | 4 | 4 | 98.4 | 91.3 | 90.7 | 0.44 | 0.004 | 1.6 | 2 recorrido(s) sin terna |
| 115 | 3542 | 4 | 2 | 97.8 | 90.4 | 92.5 | 0.29 | 0.004 | 13.1 | 2 recorrido(s) sin terna |
| 154 | 731 | 2 | 2 | 99.9 | 85.0 | 100.0 | 0.00 | 0.002 | 25.2 | un solo ramal por sentido |
| 7 | 1535 | 4 | 0 | 0.0 | 0.0 | — | 0.90 | 0.002 | — | sin dato útil (91% route_id de otra línea); 4 recorrido(s) sin terna |
| 153 | 857 | 2 | 2 | 98.1 | 90.2 | 99.5 | 0.00 | 0.002 | 10.8 | un solo ramal por sentido |
| 49 | 907 | 2 | 2 | 100.0 | 97.7 | 99.4 | 0.00 | 0.002 | 20.6 | un solo ramal por sentido |
| 193 | 888 | 2 | 6 | 90.8 | 52.2 | 99.9 | 0.00 | 0.002 | 1.0 | un solo ramal por sentido |
| 61 | 1034 | 2 | 1 | 91.4 | 88.1 | 95.2 | 0.00 | 0.002 | 0.0 | 1 recorrido(s) sin terna; un solo ramal por sentido |
| 74 | 1135 | 2 | 2 | 99.2 | 96.0 | 100.0 | 0.00 | 0.002 | 18.6 | un solo ramal por sentido |
| 4 | 2420 | 4 | 0 | 0.0 | 0.0 | — | 0.98 | 0.001 | — | sin dato útil (100% sin route_id); 4 recorrido(s) sin terna |
| 79 | 1274 | 2 | 4 | 92.3 | 82.5 | 99.1 | 0.00 | 0.001 | 6.7 | un solo ramal por sentido |
| 32 | 1306 | 2 | 2 | 97.9 | 90.7 | 99.8 | 0.00 | 0.001 | 12.9 | un solo ramal por sentido |
| 56 | 1312 | 2 | 2 | 96.3 | 92.2 | 99.1 | 0.00 | 0.001 | 30.6 | un solo ramal por sentido |
| 97 | 1309 | 2 | 2 | 99.4 | 97.5 | 99.8 | 0.00 | 0.001 | 13.6 | un solo ramal por sentido |
| 119 | 1302 | 2 | 2 | 98.1 | 92.4 | 99.8 | 0.00 | 0.001 | 8.0 | un solo ramal por sentido |
| 1 | 1412 | 2 | 2 | 98.6 | 95.8 | 99.4 | 0.00 | 0.001 | 26.2 | un solo ramal por sentido |
| 22 | 1468 | 2 | 2 | 99.3 | 94.5 | 99.7 | 0.00 | 0.001 | 4.0 | un solo ramal por sentido |
| 123 | 1517 | 2 | 2 | 97.5 | 92.5 | 99.9 | 0.00 | 0.001 | 13.0 | un solo ramal por sentido |
| 184 | 1578 | 2 | 2 | 99.9 | 96.5 | 99.9 | 0.00 | 0.001 | 20.5 | un solo ramal por sentido |
| 111 | 1606 | 2 | 3 | 98.6 | 95.7 | 99.9 | 0.00 | 0.001 | 4.7 | un solo ramal por sentido |
| 177 | 1620 | 2 | 4 | 98.9 | 93.2 | 99.7 | 0.00 | 0.001 | 19.0 | un solo ramal por sentido |
| 25 | 1624 | 2 | 0 | 0.0 | 0.0 | — | 0.00 | 0.001 | — | sin dato útil (100% sin route_id); 2 recorrido(s) sin terna |
| 19 | 1764 | 2 | 2 | 99.9 | 98.2 | 99.8 | 0.00 | 0.001 | 3.7 | un solo ramal por sentido |
| 103 | 1749 | 2 | 5 | 98.6 | 95.7 | 99.1 | 0.00 | 0.001 | 6.6 | un solo ramal por sentido |
| 133 | 1807 | 2 | 4 | 96.6 | 69.4 | 99.4 | 0.00 | 0.001 | 11.9 | un solo ramal por sentido |
| 140 | 1910 | 2 | 2 | 99.5 | 96.4 | 99.2 | 0.00 | 0.001 | 7.6 | un solo ramal por sentido |
| 134 | 1967 | 2 | 2 | 99.2 | 96.8 | 99.9 | 0.00 | 0.001 | 2.8 | un solo ramal por sentido |
| 151 | 3907 | 4 | 0 | 0.0 | 0.0 | — | 0.56 | 0.001 | — | sin dato útil (50% route_id de otra línea); 4 recorrido(s) sin terna |
| 108 | 2158 | 2 | 2 | 99.5 | 95.2 | 99.3 | 0.00 | 0.001 | 15.8 | un solo ramal por sentido |
| 109 | 2250 | 2 | 4 | 99.3 | 92.7 | 99.8 | 0.00 | 0.001 | 49.6 | un solo ramal por sentido |
| 70 | 2276 | 2 | 4 | 99.1 | 95.4 | 99.4 | 0.00 | 0.001 | 13.2 | un solo ramal por sentido |
| 124 | 2264 | 2 | 0 | 0.0 | 0.0 | — | 0.00 | 0.001 | — | sin dato útil (100% sin route_id); 2 recorrido(s) sin terna |
| 158 | 2320 | 2 | 2 | 99.5 | 92.6 | 99.4 | 0.00 | 0.001 | 41.6 | un solo ramal por sentido |
| 10 | 2406 | 2 | 2 | 98.6 | 93.9 | 99.7 | 0.00 | 0.001 | 4.0 | un solo ramal por sentido |
| 128 | 2582 | 2 | 2 | 98.7 | 89.9 | 99.8 | 0.00 | 0.001 | 8.4 | un solo ramal por sentido |
| 41 | 2627 | 2 | 2 | 98.9 | 94.9 | 100.0 | 0.00 | 0.001 | 4.0 | un solo ramal por sentido |
| 146 | 2653 | 2 | 2 | 98.5 | 93.3 | 98.0 | 0.00 | 0.001 | 38.8 | un solo ramal por sentido |
| 76 | 2656 | 2 | 4 | 99.0 | 96.7 | 98.7 | 0.00 | 0.001 | 19.1 | un solo ramal por sentido |
| 84 | 2751 | 2 | 0 | 0.0 | 0.0 | — | 0.00 | 0.001 | — | sin dato útil (90% sin route_id); 2 recorrido(s) sin terna |
| 2 | 2711 | 2 | 4 | 98.7 | 96.1 | 99.9 | 0.00 | 0.001 | 4.8 | un solo ramal por sentido |
| 135 | 2730 | 2 | 2 | 99.0 | 94.2 | 99.8 | 0.00 | 0.001 | 21.7 | un solo ramal por sentido |
| 67 | 2983 | 2 | 2 | 98.7 | 94.7 | 99.9 | 0.00 | 0.001 | 2.1 | un solo ramal por sentido |
| 65 | 3071 | 2 | 4 | 99.5 | 96.8 | 99.7 | 0.00 | 0.001 | 23.4 | un solo ramal por sentido |
| 44 | 3088 | 2 | 2 | 99.2 | 96.3 | 99.6 | 0.00 | 0.001 | 31.3 | un solo ramal por sentido |
| 102 | 3417 | 2 | 1 | 52.6 | 38.0 | 93.0 | 0.00 | 0.001 | 0.0 | 1 recorrido(s) sin terna; un solo ramal por sentido |
| 26 | 3518 | 2 | 0 | 0.0 | 0.0 | — | 0.00 | 0.000 | — | sin dato útil (79% route_id de otra línea); 2 recorrido(s) sin terna |
| 17 | 3694 | 2 | 2 | 98.8 | 94.0 | 99.8 | 0.00 | 0.000 | 13.6 | un solo ramal por sentido |
| 159 | 5527 | 2 | 22 | 99.8 | 96.9 | 94.7 | 0.00 | 0.000 | 12.3 | 3 terna(s) sin recorrido; un solo ramal por sentido |
| 68 | 5784 | 2 | 4 | 98.6 | 92.3 | 100.0 | 0.00 | 0.000 | 5.2 | un solo ramal por sentido |
| 163 | 475 | 4 | 4 | 96.8 | 92.8 | 98.3 | 0.12 | -0.099 | 21.2 |  |

## Limitaciones
- El ex post es una estimación (ver control de la 39); pureza y ganancia son cotas inferiores.
- Vigencia del mapa route_id → terna solo verificada para las 12 líneas del parche; el resto depende de que la foto del 2026-11-13 valga en octubre.
- El sentido de cada recorrido es aproximado; fragmentos de viaje (< 15 pings) cuentan como viaje.
- Nada de esto se aplicó a producción.
