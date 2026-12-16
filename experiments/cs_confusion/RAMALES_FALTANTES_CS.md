# Ramales que CuandoSubo informa y OSM no tiene (2026-12-14)

## Qué es
Líneas donde CuandoSubo informa más ramales que los que tienen los recorridos en producción (`proyectoconsola/data/line_shapes`, 660 ramales, base OSM + capa propia). Es una lista de candidatos a ramal faltante para la investigación de fraccionados y ramales faltantes. No es una prueba: hay que confirmar cada caso.

## Cómo se calculó
- Datos: viajes ex post de los 7 días de octubre (2026-10-04, 05, 07, 08, 09, 10, 12) con la regla ex post de extremos (`../expost_extremos/`), y la terna de CuandoSubo de sus pings (`confusion.py`, salidas en `salidas/<línea>.csv`, unidad «viaje»).
- Mapa route_id → terna: foto del `ROUTE_AGENCY_MAP.json` del 2026-11-13 (`../cs_app_capa1/mapeo.py`); verificado solo en las 12 líneas del parche de producción.
- Ramal de CuandoSubo = `shortName` de la terna (agrupa los dos sentidos). Se ignoran `SIN_DATO` y route_id de otra línea. % sobre los viajes con terna; se listan los ramales con ≥ 1 %.
- Ramales OSM = valores distintos de `officialRef` (o `shortName` si falta) de la línea. Son refs locales heterogéneos: la comparación de cantidades es aproximada (una relación OSM puede cubrir más de un ramal oficial y al revés).
- Entra una línea si los ramales de CuandoSubo con ≥ 3 % superan a los ramales OSM y hay ≥ 30 viajes con terna. Orden: por número de línea.
- Expresos y semirrápidos (texto «Expreso», «S-Rápido»): fuera de alcance por regla (no se resuelven expresos); se marcan y no se proponen.

## Consecuencia para la medición
En las líneas con un solo ramal OSM, el ex post asigna todo a ese recorrido: la capa 1 probablemente subestima el error (el coche del ramal faltante no se ve), y la planilla `aprobacion_lineas.xlsx` daba «No va» por «un solo ramal». Desde 2026-12-14 esas líneas pasan a «Revisar» si CuandoSubo ve 2 o más ramales con el segundo ≥ 3 %: 193, 79, 177, 133, 109, 70, 76, 2, 65, 159, 68, 163.

## Tabla

| Línea | Ramales de CuandoSubo (% de viajes con terna) | Ramales OSM | Viajes con terna | Nota |
|---|---|---|---|---|
| 2 | 2 Aduana 81 % · 2 Cdad. deportiva 19 % | 1: 2 | 2 677 | |
| 15 | 15B 30 % · 15A 23 % · 15E 19 % · 15C 15 % · 15D 8 % · 15F 2 % · 15G 1 % | 4: 15B, 15P, 15SB, 15SP | 2 657 | |
| 24 | 24 2 Lynch 51 % · 24 1 Cem. Avellaneda 46 % · 24 3 Barracas 3 % | 2: 24-1, 24-2 | 2 980 | |
| 51 | 51A 28 % · 51G 26 % · 51B 24 % · 51H 11 % · 51C 5 % · 51E 2 % · 51D 2 % · 51F 2 % | 2: 51EC, 51ESV | 1 558 | |
| 65 | 65A 84 % · 65B 16 % | 1: 65A | 3 057 | |
| 70 | 70 V. Alsina 89 % · 70 Pompeya 11 % | 1: 70 | 2 256 | |
| 76 | 76A 94 % · 76B 6 % | 1: 76A | 2 630 | |
| 78 | 78C 49 % · 78A 32 % · 78B 20 % | 2: 78LH, 78PM | 2 642 | |
| 79 | 79A 72 % · 79B 28 % | 1: 79 | 1 176 | |
| 85 | 85 A 31 % · 85 I 29 % · 85 G 27 % · 85 A - P. Alsina 12 % | 3: 85A, 85G, 85I | 3 097 | |
| 86 | 86C 27 % · 86A 19 % · 86H 17 % · 86B 14 % · 86D 9 % · 86G 8 % · 86E 3 % · 86F 2 % | 6: 86R21, 86R3, 86S9J, 86SLB, 86SPJx21, 86SPJx3 | 2 212 | |
| 87 | 87A 73 % · 87C 23 % · 87B 4 % | 2: 87, 87F | 2 343 | |
| 88 | 88B 20 % · 88H 19 % · 88A 19 % · 88D 16 % · 88C 14 % · 88G 10 % | 3: 88LxA, 88LxR, 88M | 1 642 | línea no habilitada en la app |
| 91 | 91 Barrio Sarmiento 87 % · 91 Expreso 7 % · 91 Villegas 6 % | 2: 91, 91S | 2 693 | 91 Expreso: fuera de alcance por regla |
| 92 | 92A 57 % · 92B 36 % · 92C 6 % | 2: 92, 92B | 3 768 | |
| 93 | 93 Sívori 48 % · 93 Chacarita 34 % · 93 19 % | 2: 93M, 93S | 1 262 | |
| 109 | 109A 55 % · 109C 45 % | 1: 109A | 2 234 | 109C = C-Expreso: fuera de alcance por regla |
| 129 | 129 (D) 35 % · 129 (F) 34 % · 129 (B) 16 % · 129 (A) 10 % · 129 (E) 4 % | 4: 129AO, 129AR, 129CO, 129CR | 1 975 | |
| 133 | 133 57 % · 133 Pte. Saavedra 43 % | 1: 133 | 1 745 | |
| 136 | 136B 65 % · 136A 28 % · 136C 5 % · 136D 1 % | 2: 136N, 136SAP | 1 769 | |
| 159 | 159 2 22 % · S-Rápido Begui 16 % · S-Rápido Hudson 14 % · S-Rápid Marítimo 10 % · L roja 10 % · 159 1 8 % · BG 7 % · S-Rápido Urquiza 6 % · L azul 5 % | 1: 159E2 | 5 515 | semirrápidos: fuera de alcance por regla; el resto (1, 2, L roja, L azul, BG) son candidatos |
| 166 | 166 x Gaona 42 % · 166 x Est Haedo 34 % · 166 x Aeroparque 23 % | 2: 166G, 166H | 3 083 | |
| 176 | 176I 14 % · 176N 14 % · 176E 12 % · 176F 10 % · 176K 9 % · 176B 7 % · 176L 7 % · 176Ñ 6 % · 176G 5 % · 176A 4 % · 176M 4 % · 176D 3 % · 176J 2 % · 176C 1 % | 6: 176E, 176ET, 176F, 176FE, 176P, 176V | 8 245 | |
| 177 | 177B 51 % · 177A 49 % | 1: 177-1 | 1 602 | |
| 193 | 193C 77 % · 193A 12 % · 193B 11 % | 1: 193 | 806 | |
| 194 | 194E 42 % · 194F 17 % · 194A 16 % · 194G 11 % · 194D 9 % · 194C 4 % · 194B 2 % | 3: 194C, 194E, 194S | 3 451 | el usuario anticipó ramales efectivos faltantes |
| 195 | 195C 28 % · 195H 20 % · 195B 17 % · 195A 11 % · 195D 10 % · 195G 10 % · 195I 3 % · 195E 1 % | 2: 195C, 195S | 3 017 | |

## Salvedades
- 7 días; mapa route_id → terna verificado solo en las 12 líneas del parche: en las demás, una terna mal mapeada puede inventar o esconder un ramal.
- CuandoSubo puede «pegar» viajes a ramales conocidos (caso 42): un ramal de CuandoSubo no prueba que el coche lo haya hecho, y un ramal faltante puede no aparecer.
- Variantes de horario o letras de CuandoSubo pueden no ser recorridos distintos en la calle (p. ej. 176, 86 con muchas letras).
