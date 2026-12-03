## Ventana de historial: pasos reales <= 15 min y v0 en V <= 15 min (IC95 bootstrap por parada, pareado)

| ventana (min) | pasos <= 15 | en V % | fuera con ping % | fuera sin ping % | no anunciado v0 sobre todos los pasos % | filas V <= 15 | fantasma v0 micro % | fantasma v0 micro dif. vs control | no anunciado v0 micro % | no anunciado v0 micro dif. vs control | brier v0 | brier v0 dif. vs control |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15.0 | 218474 | 87.2 | 11.29 | 1.51 | 18.46 | 235171 | 11.11 | +0.00 [+0.00, +0.00] | 6.70 | +0.00 [+0.00, +0.00] | 0.110 | +0.0000 [+0.0000, +0.0000] |
| 20.0 | 218474 | 86.53 | 11.96 | 1.51 | 19.04 | 234476 | 11.47 | +0.37 [+0.23, +0.53] | 6.62 | -0.08 [-0.18, +0.01] | 0.112 | +0.0019 [+0.0009, +0.0030] |
| 40.0 | 218474 | 84.49 | 14.0 | 1.51 | 20.88 | 234180 | 13.17 | +2.06 [+1.29, +2.90] | 6.52 | -0.18 [-0.51, +0.15] | 0.124 | +0.0135 [+0.0077, +0.0200] |
| 60.0 | 218474 | 82.75 | 15.75 | 1.51 | 22.44 | 233985 | 14.68 | +3.57 [+2.41, +4.81] | 6.43 | -0.27 [-0.76, +0.21] | 0.135 | +0.0250 [+0.0155, +0.0351] |
| 120.0 | 218474 | 81.9 | 16.59 | 1.51 | 23.27 | 233961 | 15.47 | +4.36 [+2.94, +5.87] | 6.47 | -0.23 [-0.72, +0.29] | 0.142 | +0.0315 [+0.0200, +0.0436] |

## Pasos fuera de V con ping en control: cuantos entran a V con la ventana larga, por causa (parte 1)

| ventana (min) | fuera con ping (control) | pasan a V | pasan a V % | sentido: n / pasan % | sin_cand: n / pasan % | real_fuera: n / pasan % | atras: n / pasan % | cabecera: n / pasan % | otro: n / pasan % | en V (control) que salen de V | neto pasos en V |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20.0 | 24669 | 8 | 0.0 | 4121 / 0.0 | 5490 / 0.1 | 161 / 0.0 | 111 / 0.0 | 14770 / 0.0 | 16 / 0.0 | 1476 | -1468 |
| 40.0 | 24669 | 9 | 0.0 | 4121 / 0.0 | 5490 / 0.2 | 161 / 0.0 | 111 / 0.0 | 14770 / 0.0 | 16 / 0.0 | 5921 | -5912 |
| 60.0 | 24669 | 9 | 0.0 | 4121 / 0.0 | 5490 / 0.2 | 161 / 0.0 | 111 / 0.0 | 14770 / 0.0 | 16 / 0.0 | 9743 | -9734 |
| 120.0 | 24669 | 16 | 0.1 | 4121 / 0.0 | 5490 / 0.2 | 161 / 0.0 | 111 / 0.0 | 14770 / 0.0 | 16 / 0.0 | 11597 | -11581 |

## Pasos en V en control que salen de V con la ventana larga: causa con esa ventana (parte 1)

| ventana (min) | cat | sub | n | % de los que salen | detenido % |
|---|---|---|---|---|---|
| 20.0 | cabecera | entre_viajes | 266 | 18.0 | 88.0 |
| 20.0 | cabecera | fin_viaje_anterior | 12 | 0.8 | 50.0 |
| 20.0 | real_fuera | sentido_incoherente | 17 | 1.2 | 0.0 |
| 20.0 | sentido | historial | 204 | 13.8 | 19.8 |
| 20.0 | sin_cand | sentido_incoherente | 977 | 66.2 | 3.4 |
| 40.0 | cabecera | entre_viajes | 528 | 8.9 | 90.6 |
| 40.0 | cabecera | fin_viaje_anterior | 33 | 0.6 | 34.8 |
| 40.0 | real_fuera | sentido_incoherente | 79 | 1.3 | 0.0 |
| 40.0 | sentido | geometria | 14 | 0.2 | 100.0 |
| 40.0 | sentido | historial | 2417 | 40.8 | 5.4 |
| 40.0 | sin_cand | sentido_incoherente | 2850 | 48.1 | 1.3 |
| 60.0 | cabecera | entre_viajes | 555 | 5.7 | 90.0 |
| 60.0 | cabecera | fin_viaje_anterior | 35 | 0.4 | 40.0 |
| 60.0 | real_fuera | sentido_incoherente | 228 | 2.3 | 0.0 |
| 60.0 | sentido | geometria | 14 | 0.1 | 100.0 |
| 60.0 | sentido | historial | 3911 | 40.1 | 3.8 |
| 60.0 | sin_cand | sentido_incoherente | 5000 | 51.3 | 0.7 |
| 120.0 | cabecera | entre_viajes | 584 | 5.0 | 90.3 |
| 120.0 | cabecera | fin_viaje_anterior | 75 | 0.6 | 20.0 |
| 120.0 | real_fuera | sentido_incoherente | 319 | 2.8 | 0.0 |
| 120.0 | sentido | geometria | 164 | 1.4 | 8.5 |
| 120.0 | sentido | historial | 5112 | 44.1 | 2.9 |
| 120.0 | sin_cand | sentido_incoherente | 5343 | 46.1 | 0.8 |

## Costo de la identificacion sola (red.recorrido.recorrido_coche sin memoizar; media de las lineas)

| ventana_s | ms_por_coche | pings_hist_media | relativo al control |
|---|---|---|---|
| 900 | 1.43 | 11.48 | 1.0 |
| 1200 | 1.59 | 15.5 | 1.12 |
| 2400 | 2.11 | 31.13 | 1.48 |
| 3600 | 2.4 | 46.35 | 1.68 |
| 7200 | 2.67 | 89.96 | 1.87 |

## Costo de computo (replay completo de la linea-dia, un proceso)

| ventana_s | lineas_dia | seg_total | seg_mediana | seg_max | relativo al control |
|---|---|---|---|---|---|
| 900 | 15 | 1338.4 | 71.4 | 178.5 | 1.0 |
| 1200 | 15 | 1346.2 | 72.9 | 174.3 | 1.0 |
| 2400 | 15 | 1430.3 | 74.6 | 205.7 | 1.1 |
| 3600 | 15 | 1384.0 | 69.3 | 203.0 | 1.0 |
| 7200 | 15 | 1611.2 | 84.5 | 241.1 | 1.2 |
