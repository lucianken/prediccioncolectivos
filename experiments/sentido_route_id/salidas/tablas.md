# Etapa 0 — sentido por route_id: tablas

## 1. Cobertura

### Pings con route_id por fase del viaje (129 líneas × 4 días)

| fase | pings | % con route_id |
|---|---|---|
| inicio | 990488 | 54.2 |
| medio | 12621842 | 75.8 |
| fin | 965736 | 68.4 |
| entre_viajes | 929674 | 28.9 |
| fuera_de_viaje | 961651 | 38.2 |
| total | 16469391 | 69.2 |

Por día: 2026-09-15 38.7 %; 2026-09-16 85.9 %; 2026-09-19 84.7 %; 2026-10-04 83.3 %

### Líneas por cobertura de pings

| clase | líneas |
|---|---|
| a medias | 126 |
| nunca (< 1 %) | 3 |

Cuantiles de la fracción de pings con route_id por línea (P10/P25/P50/P75/P90): 0.583 / 0.685 / 0.716 / 0.741 / 0.759

Coche-día con algún route_id: 94.5 % de 27080. Viajes con route_id (>= 3 pings con route_id): 79.6 % de 217046.

Líneas sin route_id (< 1 % de pings): 124, 25, 4.

### Las 15 de menor cobertura y las 10 de mayor (fracciones)

| line | f_pings | f_coche_dia | f_viajes | f_inicio | f_medio | f_fin | f_entre_viajes | dia_min | dia_max | rids_por_dia |
|---|---|---|---|---|---|---|---|---|---|---|
| 124 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 25 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 84 | 0.113 | 0.899 | 0.359 | 0.023 | 0.061 | 0.336 | 0.435 | 0.058 | 0.155 | 1.25 |
| 102 | 0.27 | 0.952 | 0.422 | 0.037 | 0.318 | 0.413 | 0.06 | 0.167 | 0.341 | 1.25 |
| 151 | 0.353 | 0.968 | 0.606 | 0.232 | 0.432 | 0.215 | 0.069 | 0.174 | 0.501 | 4.75 |
| 129 | 0.478 | 0.957 | 0.696 | 0.395 | 0.521 | 0.546 | 0.273 | 0.233 | 0.831 | 26.25 |
| 184 | 0.534 | 0.917 | 0.814 | 0.585 | 0.573 | 0.634 | 0.416 | 0.25 | 0.766 | 6.0 |
| 118 | 0.553 | 0.979 | 0.719 | 0.339 | 0.721 | 0.563 | 0.063 | 0.295 | 0.691 | 3.0 |
| 61 | 0.557 | 0.947 | 0.627 | 0.459 | 0.688 | 0.403 | 0.14 | 0.269 | 0.814 | 1.75 |
| 193 | 0.569 | 0.884 | 0.835 | 0.458 | 0.775 | 0.579 | 0.196 | 0.346 | 0.683 | 16.0 |
| 195 | 0.578 | 0.968 | 0.705 | 0.3 | 0.744 | 0.399 | 0.063 | 0.312 | 0.741 | 16.5 |
| 62 | 0.581 | 0.871 | 0.71 | 0.449 | 0.719 | 0.675 | 0.103 | 0.28 | 0.821 | 2.0 |
| 86 | 0.583 | 0.884 | 0.756 | 0.359 | 0.731 | 0.514 | 0.222 | 0.349 | 0.773 | 18.5 |
| 133 | 0.595 | 0.907 | 0.835 | 0.61 | 0.684 | 0.79 | 0.416 | 0.38 | 0.807 | 8.75 |
| 166 | 0.761 | 0.949 | 0.837 | 0.703 | 0.818 | 0.665 | 0.389 | 0.435 | 0.927 | 7.75 |
| 164 | 0.762 | 0.947 | 0.821 | 0.72 | 0.783 | 0.81 | 0.492 | 0.431 | 0.962 | 8.75 |
| 2 | 0.763 | 0.989 | 0.825 | 0.643 | 0.789 | 0.782 | 0.471 | 0.423 | 0.957 | 4.5 |
| 1 | 0.764 | 0.989 | 0.83 | 0.648 | 0.803 | 0.824 | 0.433 | 0.443 | 0.932 | 2.5 |
| 130 | 0.773 | 0.973 | 0.842 | 0.75 | 0.805 | 0.684 | 0.16 | 0.442 | 0.945 | 5.0 |
| 136 | 0.776 | 1.0 | 0.822 | 0.752 | 0.788 | 0.809 | 0.786 | 0.422 | 0.969 | 9.5 |
| 110 | 0.779 | 0.976 | 0.84 | 0.747 | 0.809 | 0.755 | 0.265 | 0.455 | 0.954 | 5.0 |
| 127 | 0.781 | 0.969 | 0.84 | 0.553 | 0.805 | 0.824 | 0.435 | 0.49 | 0.955 | 13.25 |
| 93 | 0.787 | 0.955 | 0.848 | 0.773 | 0.822 | 0.794 | 0.365 | 0.44 | 0.945 | 5.75 |
| 85 | 0.789 | 0.992 | 0.845 | 0.715 | 0.809 | 0.804 | 0.292 | 0.443 | 0.975 | 9.5 |

## 2. Consistencia: ¿cada route_id apunta a un solo sentido? (sin 61 y 62)

Pureza = fracción del grupo de cabecera mayoritario del route_id (dentro de día y línea), ponderada por pings (pings en viaje) o por viajes (route_id mayoritario del viaje, >= 3 pings). El sentido es el del viaje ex post (geo2 + geo3): etiqueta aproximada.

| unidad | route_id (día-línea) | n | pureza ponderada | route_id con pureza < 0,9 (% de n) |
|---|---|---|---|---|
| pings | 4456 | 10731198 | 0.9502 | 13.7 |
| viajes | 3665 | 171788 | 0.9406 | 18.7 |

Por línea (pings): P10 0.882, P50 0.982, P90 0.997 (124 líneas con route_id y >= 2 grupos).

Líneas con pureza por pings < 0,9: 28 (0.74), 197 (0.74), 129 (0.76), 57 (0.76), 136 (0.78), 182 (0.80), 151 (0.81), 96 (0.82), 87 (0.84), 7 (0.86), 86 (0.87), 194 (0.88), 8 (0.88), 164 (0.88), 118 (0.88).

## 3. Vuelta en la cabecera: ¿cuándo cambia el route_id?

Vuelta = dos viajes ex post consecutivos del mismo coche, con recorrido, de grupos de cabecera distintos y separados <= 60 min. route_id de cada viaje = mayoría en su mitad central (>= 3 pings). Tiempos respecto del inicio del viaje nuevo (primer ping del viaje, geo2: salida de la cabecera); negativo = antes de salir. Resolución ~1 min (ts por lote).

| tipo | vueltas | % |
|---|---|---|
| cambia | 119876 | 72.8 |
| sin route_id en algun viaje | 42671 | 25.9 |
| mismo route_id en los dos sentidos | 2024 | 1.2 |

### Primer ping con el route_id nuevo (vueltas que cambian)

| momento | vueltas | % |
|---|---|---|
| antes de terminar el viaje anterior | 3424 | 2.9 |
| en la cabecera (entre viajes) | 32126 | 26.8 |
| al salir (<= 2 min) | 18904 | 15.8 |
| 2-10 min despues de salir | 48693 | 40.6 |
| > 10 min despues de salir | 15792 | 13.2 |
| no aparece | 937 | 0.8 |

| medida (min) | n | P10 | P50 | P90 | IC95 P50 (coche-día) |
|---|---|---|---|---|---|
| primer ping con el rid nuevo − salida | 118939 | -5.5 | 2.5 | 12.3 | [2.5, 2.8] |
| último ping con el rid viejo − salida | 118977 | -39.0 | -12.9 | 1.0 | [-13.0, -12.5] |
| primer ping con el rid nuevo − fin del viaje anterior | 118939 | 2.0 | 14.0 | 39.1 | [14.0, 14.1] |
| fin anterior → salida | 119876 | 0.0 | 12.0 | 35.0 | [12.0, 12.0] |

Fracción de pings sin route_id entre el fin del viaje anterior y la salida (media por vuelta): 0.65 (n = 85096).

Por línea (>= 20 vueltas que cambian: 122 líneas), P50 del primer ping con el rid nuevo − salida: P10 entre líneas 0.0 min, mediana 2.5, P90 5.5. Fracción de vueltas con el rid nuevo antes de salir: mediana entre líneas 0.29 (P10 0.05, P90 0.57).

Líneas donde el route_id NO distingue el sentido (>= 50 % de las vueltas con route_id en los dos viajes tienen el mismo): ninguna.

61 y 62 (aparte): 1 vueltas que cambian; P50 primer ping nuevo − salida -8.0 min.

## 4. Techo cubierto en la vara de la capa 1 (2–15 min, sin 61 y 62)

route_id del coche = el del último ping con route_id entre t − 15 min y t. Sentido del route_id: (día) grupo mayoritario del route_id con todos los pings del día de la línea; (causal) mayoría con pings de otros coches anteriores a t (>= 3, sin empate). Sentido real: fantasma → grupo del recorrido ex post (`sid_real`); fuera de V y pasos bien → grupo del viaje ex post del cruce.


### Variante dia

| clase | masa | correcto % | incorrecto % | sin_dato % |
|---|---|---|---|---|
| fantasma v0, causa otro sentido (masa pA·(1−y)) | 55409.7 | 55.6 | 23.0 | 21.5 |
| fuera de V a) sentido equivocado (pasos) | 29574.0 | 23.2 | 44.2 | 32.6 |
| fuera de V b) cabecera / entre viajes (pasos) | 155252.0 | 12.1 | 53.1 | 34.8 |
|   — entre_viajes | 87227.0 | 19.4 | 39.4 | 41.2 |
|   — fin_viaje_anterior | 68025.0 | 2.9 | 70.6 | 26.5 |
| **techo (F + a + b)** | 240235.7 | 23.5 | 45.0 | 31.4 |
| pasos hoy anunciados (P > 0, y = 1; masa P) | 2569380.8 | 72.2 | 3.8 | 24.0 |

Cubierto correcto: 23.5 % del techo [IC95 23.0, 24.0]; daño (pasos hoy anunciados que el route_id mandaría al otro sentido, masa P): 98103 = 40.8 % del techo [39.9, 41.8]; **neto -17.3 %** [-18.4, -16.3] (criterio: >= 25 %). IC95 bootstrap por coche-día (25229 coche-día, B = 1000).

Las 10 líneas con más techo cubierto neto (variante día; masa):

| line | techo | correcto | incorrecto | sin_dato | dano | neto | neto_% | f_pings_rid |
|---|---|---|---|---|---|---|---|---|
| 159 | 5405.5 | 2115.5 | 1101.5 | 2188.5 | 104.5 | 2011.0 | 37.2 | 0.7 |
| 98 | 2300.0 | 1628.7 | 286.3 | 385.0 | 371.4 | 1257.4 | 54.7 | 0.8 |
| 182 | 5840.0 | 2192.7 | 2535.7 | 1111.6 | 1163.3 | 1029.5 | 17.6 | 0.7 |
| 78 | 2631.5 | 1691.8 | 226.5 | 713.2 | 711.5 | 980.2 | 37.3 | 0.7 |
| 68 | 12321.5 | 1683.8 | 7923.8 | 2714.0 | 744.8 | 939.0 | 7.6 | 0.7 |
| 12 | 5555.8 | 1821.2 | 2510.8 | 1223.8 | 890.5 | 930.7 | 16.8 | 0.7 |
| 51 | 1562.8 | 896.0 | 207.2 | 459.5 | 16.5 | 879.5 | 56.3 | 0.7 |
| 166 | 2200.0 | 1360.5 | 227.5 | 612.0 | 485.7 | 874.8 | 39.8 | 0.8 |
| 136 | 2495.2 | 1631.3 | 371.2 | 492.7 | 853.0 | 778.3 | 31.2 | 0.8 |
| 150 | 1670.8 | 796.5 | 569.8 | 304.5 | 88.0 | 708.5 | 42.4 | 0.7 |

Neto sumado de las líneas con neto > 0: 17043; el top 10 es el 61 %. Líneas con neto > 0: 44; con neto < 0: 80.

61 y 62 (aparte): techo 1700, correcto 37.5 %, daño 18.

### Variante causal

| clase | masa | correcto % | incorrecto % | sin_dato % |
|---|---|---|---|---|
| fantasma v0, causa otro sentido (masa pA·(1−y)) | 55409.7 | 54.9 | 23.2 | 21.8 |
| fuera de V a) sentido equivocado (pasos) | 29574.0 | 23.0 | 44.2 | 32.9 |
| fuera de V b) cabecera / entre viajes (pasos) | 155252.0 | 12.0 | 53.0 | 35.0 |
|   — entre_viajes | 87227.0 | 19.2 | 39.4 | 41.5 |
|   — fin_viaje_anterior | 68025.0 | 2.8 | 70.5 | 26.7 |
| **techo (F + a + b)** | 240235.7 | 23.3 | 45.1 | 31.7 |
| pasos hoy anunciados (P > 0, y = 1; masa P) | 2569380.8 | 71.9 | 3.9 | 24.2 |

Cubierto correcto: 23.3 % del techo [IC95 22.8, 23.7]; daño (pasos hoy anunciados que el route_id mandaría al otro sentido, masa P): 100532 = 41.8 % del techo [40.9, 42.9]; **neto -18.6 %** [-19.7, -17.6] (criterio: >= 25 %). IC95 bootstrap por coche-día (25229 coche-día, B = 1000).

## 4b. Techo cubierto en la vara de la capa 1 (2–15 min, sin 61 y 62)

Días sanos (sin el 2026-09-15, sin route_id de 03 a 14 h): 2026-09-16, 2026-09-19, 2026-10-04.

- Variante dia: techo 164563; correcto 28.4 % [27.8, 29.1], incorrecto 54.8 %, sin dato 16.7 %; daño 79989 (4.6 % de la masa anunciada que pasa; 48.6 % del techo); **neto -20.2 %** [-21.6, -18.8].
- Variante causal: techo 164563; correcto 28.1 % [27.5, 28.7], incorrecto 54.9 %, sin dato 17.0 %; daño 81791 (4.7 % de la masa anunciada que pasa; 49.7 % del techo); **neto -21.6 %** [-23.1, -20.2].

Por minutos desde la salida del viaje en curso del coche en t (variante día; % de la masa de cada clase):

| clase | min desde la salida | % de la masa | correcto % | incorrecto % |
|---|---|---|---|---|
| fantasma sentido | 0-5 | 13.5 | 32.4 | 60.6 |
| fantasma sentido | 10-20 | 7.6 | 69.0 | 25.8 |
| fantasma sentido | 5-10 | 5.9 | 45.2 | 50.6 |
| fantasma sentido | > 20 | 60.1 | 83.9 | 13.8 |
| fantasma sentido | fuera de viaje | 12.8 | 39.0 | 43.4 |
| fuera a | 0-5 | 72.3 | 18.4 | 62.6 |
| fuera a | 10-20 | 3.5 | 46.2 | 37.2 |
| fuera a | 5-10 | 11.0 | 29.0 | 58.0 |
| fuera a | > 20 | 13.1 | 80.8 | 8.5 |
| fuera a | fuera de viaje | 0.0 | 100.0 | 0.0 |
| fuera b | 0-5 | 0.1 | 31.9 | 28.9 |
| fuera b | 10-20 | 0.6 | 11.8 | 76.8 |
| fuera b | 5-10 | 0.2 | 18.8 | 59.6 |
| fuera b | > 20 | 35.9 | 2.5 | 86.7 |
| fuera b | fuera de viaje | 63.1 | 21.7 | 52.1 |
| pasos anunciados | 0-5 | 4.9 | 63.3 | 18.3 |
| pasos anunciados | 10-20 | 13.9 | 90.4 | 3.2 |
| pasos anunciados | 5-10 | 6.7 | 83.4 | 7.5 |
| pasos anunciados | > 20 | 71.1 | 92.8 | 2.0 |
| pasos anunciados | fuera de viaje | 3.4 | 22.9 | 41.3 |

Del daño (variante día), 30.3 % cae en los primeros 10 min del viaje en curso y 29.9 % fuera de viaje.
