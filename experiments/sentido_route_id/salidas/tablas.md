# Sentido por route_id: tablas

## 1. Cobertura

### Pings con route_id por fase del viaje (129 líneas × 4 días)

| fase | pings | % con route_id |
|---|---|---|
| inicio | 974891 | 66.6 |
| medio | 12147460 | 93.9 |
| fin | 941424 | 81.8 |
| entre_viajes | 901134 | 35.6 |
| fuera_de_viaje | 947043 | 46.6 |
| total | 15911952 | 85.4 |

Por día: 2026-09-16 85.9 %; 2026-09-17 86.2 %; 2026-09-19 84.7 %; 2026-10-04 83.3 %

### Líneas por cobertura de pings

| clase | líneas |
|---|---|
| a medias | 77 |
| siempre (>= 90 %) | 49 |
| nunca (< 1 %) | 3 |

Fracción de pings con route_id por línea, P10 / P50 / P90: 0.753 / 0.888 / 0.94.

Coche-día con algún route_id: 95.8 % de 27089. Viajes con route_id (>= 3 pings): 95.3 % de 215143.

Líneas sin route_id (< 1 % de pings): 124, 25, 4.

### Las 12 de menor cobertura (fracciones)

| line | f_pings | f_coche_dia | f_viajes | f_inicio | f_medio | f_fin | f_entre_viajes | dia_min | dia_max | rids_por_dia |
|---|---|---|---|---|---|---|---|---|---|---|
| 124 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 25 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 84 | 0.144 | 0.942 | 0.444 | 0.034 | 0.079 | 0.416 | 0.557 | 0.136 | 0.155 | 1.25 |
| 102 | 0.327 | 0.958 | 0.505 | 0.05 | 0.386 | 0.487 | 0.074 | 0.3 | 0.342 | 1.25 |
| 151 | 0.441 | 0.976 | 0.732 | 0.293 | 0.54 | 0.255 | 0.11 | 0.43 | 0.501 | 4.75 |
| 129 | 0.589 | 0.993 | 0.839 | 0.463 | 0.647 | 0.67 | 0.327 | 0.513 | 0.831 | 26.75 |
| 184 | 0.667 | 0.936 | 0.984 | 0.717 | 0.723 | 0.758 | 0.497 | 0.619 | 0.766 | 6.0 |
| 193 | 0.678 | 0.966 | 0.994 | 0.576 | 0.939 | 0.67 | 0.254 | 0.638 | 0.702 | 17.5 |
| 118 | 0.687 | 0.984 | 0.889 | 0.421 | 0.891 | 0.695 | 0.083 | 0.684 | 0.691 | 3.5 |
| 195 | 0.723 | 0.968 | 0.88 | 0.391 | 0.931 | 0.508 | 0.09 | 0.711 | 0.741 | 16.75 |
| 133 | 0.73 | 0.92 | 0.986 | 0.747 | 0.85 | 0.941 | 0.524 | 0.605 | 0.807 | 8.75 |

## 2. Pureza: ¿cada route_id apunta a un solo sentido? (sin 61 y 62)

| unidad | route_id (día-línea) | n | pureza ponderada | % de n en route_id con pureza < 0,9 |
|---|---|---|---|---|
| pings | 4589 | 12784217 | 0.9507 | 13.4 |
| viajes | 3756 | 203888 | 0.9413 | 18.4 |

Por línea (pings; 124 líneas): P10 0.884, P50 0.982, P90 0.997. Bajo 0,9: 197 (0.73), 28 (0.74), 129 (0.77), 136 (0.77), 57 (0.78), 151 (0.78), 182 (0.80), 96 (0.82), 87 (0.84), 7 (0.86), 194 (0.87), 164 (0.88), 118 (0.88), 86 (0.89), 8 (0.90). 39: 0.997. 132: 0.961. 42: 0.930. 168: 0.965.

## 3. Vuelta en la cabecera: route_id contra la geometría de v0 (sin 61 y 62)

Vueltas: 163093.

| tipo | vueltas | % |
|---|---|---|
| cambia | 146800 | 90.0 |
| sin route_id en algun viaje | 13908 | 8.5 |
| mismo route_id en los dos sentidos | 2385 | 1.5 |

### Primer ping con el route_id nuevo (vueltas que cambian)

| momento | vueltas | % |
|---|---|---|
| antes de terminar el viaje anterior | 4057 | 2.8 |
| en la cabecera (entre viajes) | 40084 | 27.3 |
| al salir (<= 2 min) | 22105 | 15.1 |
| 2-10 min despues de salir | 59642 | 40.6 |
| > 10 min despues de salir | 19698 | 13.4 |
| no aparece | 1214 | 0.8 |

| medida (min) | n | P10 | P50 | P90 | IC95 P50 |
|---|---|---|---|---|---|
| primer ping con el route_id nuevo − salida (vueltas que cambian) | 145586 | -5.4 | 2.5 | 12.5 | [2.5, 2.6] |
| último ping con el route_id viejo − salida (vueltas que cambian) | 145571 | -40.9 | -13.0 | 1.0 | [-13.0, -12.6] |
| fin del viaje anterior → salida (todas) | 163093 | 0.0 | 11.5 | 35.0 | [11.4, 11.9] |

Pings sin route_id entre el fin del viaje anterior y la salida: 64 % (media por vuelta, n = 103291).

### Geometría de v0 contra route_id, desde la salida del viaje nuevo

t_geo = primer ping (desde la salida) en que v0 tiene sentido confirmado con todos los candidatos del grupo nuevo (se busca hasta el fin del viaje o 40 min). t_rid = primer ping desde el fin del viaje anterior cuyo route_id mapea (mayoría del día) al grupo nuevo. Ambos en min respecto de la salida. Todas las vueltas, con o sin route_id.

Estado de v0 en el primer ping del viaje nuevo: sin 48.3 %; viejo 27.9 %; correcto 23.8 %.

| medida (min) | n con dato | % sin dato | P10 | P50 | P90 | IC95 P50 |
|---|---|---|---|---|---|---|
| t_geo (geometría confirma y acierta) | 151735 | 7.0 | 0.0 | 1.9 | 8.0 | [1.6, 1.9] |
| t_rid (aparece el route_id nuevo) | 150989 | 7.4 | -5.0 | 2.4 | 10.5 | [2.1, 2.5] |
| t_rid − t_geo (los dos con dato) | 142605 |  | -10.0 | 0.0 | 6.0 | [0.0, 0.0] |

- Geometría confirma en el primer ping del viaje (t_geo = 0): 23.8 %; a <= 2 min: 53.9 %; a <= 5 min: 76.1 %; no confirma en el viaje / 40 min: 7.0 %.
- route_id llega antes que la geometría en 32.5 % de todas las vueltas (37.2 % de las que tienen los dos); por P10 / P50 / P90 = 1.0 / 4.4 / 22.0 min. Llegan en el mismo ping: 14.2 %; geometría antes: 40.8 %; route_id sin geometría en el viaje: 5.1 %.
- Tiempo con v0 en el sentido viejo (confirmado) entre la salida y t_geo: media 0.87 min; vueltas con algo de tiempo en el viejo: 31.0 %.

### Pasos de la capa 1 (2–15) entre la salida y la confirmación geométrica

Filas del techo y pasos anunciados del coche con t en [salida, salida + t_geo) (sin confirmación: hasta el fin del viaje o 40 min). Variante día.

| clase | masa en el intervalo | % de la clase | R1 correcto % | R1 incorrecto % | R1 sin_dato % | R0 incorrecto % |
|---|---|---|---|---|---|---|
| fantasma sentido | 10965.0 | 19.9 | 35.4 | 47.1 | 17.5 | 60.3 |
| fuera a | 22743.0 | 78.5 | 17.9 | 24.8 | 57.3 | 66.0 |
| fuera b | 412.0 | 0.3 | 24.8 | 55.1 | 20.1 | 63.6 |
| pasos anunciados | 61711.0 | 2.4 | 66.0 | 20.6 | 13.4 | 27.4 |

## 4. Techo cubierto en la capa 1 (2–15 min, sin 61 y 62)

Techo = fantasma por otro sentido + fuera de V a) + b): 237391. Pasos hoy anunciados (masa P): 2533383. Neto = (correcto − daño) / techo; daño = masa P de pasos anunciados cuyo route_id apunta a otro sentido. Criterio: neto >= 25 %. IC95 bootstrap por coche-día (25260 coche-día, B = 1000).

| regla | variante | correcto % | incorrecto % | sin dato % | daño (% techo) | daño (% anunciado) | neto % | pasa |
|---|---|---|---|---|---|---|---|---|
| R0 | dia | 28.2 [27.7, 28.7] | 55.0 | 16.8 | 49.8 | 4.7 | -21.6 [-22.8, -20.4] | no |
| R0 | causal | 27.9 [27.4, 28.4] | 55.1 | 17.1 | 50.7 | 4.8 | -22.9 [-24.1, -21.7] | no |
| R1 | dia | 27.1 [26.6, 27.6] | 33.3 | 39.5 | 27.5 | 2.6 | -0.4 [-1.4, 0.6] | no |
| R1 | causal | 26.8 [26.3, 27.3] | 33.5 | 39.8 | 28.5 | 2.7 | -1.7 [-2.7, -0.7] | no |
| R2 | dia | 25.1 [24.7, 25.6] | 30.2 | 44.7 | 26.3 | 2.5 | -1.2 [-2.2, -0.2] | no |
| R2 | causal | 24.8 [24.4, 25.3] | 30.3 | 44.9 | 27.3 | 2.6 | -2.5 [-3.5, -1.6] | no |
| R3 | dia | 21.8 [21.4, 22.2] | 20.1 | 58.1 | 18.3 | 1.7 | 3.5 [2.7, 4.2] | no |
| R3 | causal | 21.6 [21.1, 22.0] | 20.2 | 58.2 | 19.0 | 1.8 | 2.6 [1.8, 3.3] | no |

### Por clase, variante dia (% de la masa de la clase: correcto / incorrecto / sin dato)

| clase | masa | R0 | R1 | R2 | R3 |
|---|---|---|---|---|---|
| fantasma v0, causa otro sentido (masa pA·(1−y)) | 55033.0 | 66.9 / 27.5 / 5.6 | 63.1 / 23.7 / 13.2 | 59.5 / 21.5 / 18.9 | 46.3 / 16.3 / 37.4 |
| fuera de V a) sentido equivocado (pasos) | 28973.0 | 28.2 / 54.4 / 17.3 | 27.5 / 21.6 / 50.9 | 27.0 / 20.3 / 52.7 | 22.1 / 7.5 / 70.4 |
| fuera de V b) cabecera / entre viajes (pasos) | 153385.0 | 14.3 / 65.0 / 20.7 | 14.1 / 39.0 / 46.8 | 12.4 / 35.1 / 52.4 | 12.9 / 23.9 / 63.2 |
| — b, entre viajes | 85457.0 | 23.1 / 48.2 / 28.7 | 22.8 / 12.5 / 64.6 | 20.1 / 10.1 / 69.7 | 21.1 / 4.4 / 74.5 |
| — b, fin del viaje anterior | 67928.0 | 3.2 / 86.0 / 10.7 | 3.2 / 72.4 / 24.5 | 2.8 / 66.5 / 30.7 | 2.7 / 48.4 / 48.9 |
| pasos hoy anunciados (masa P) | 2533383.0 | 88.0 / 4.7 / 7.3 | 87.7 / 2.6 / 9.8 | 86.2 / 2.5 / 11.3 | 77.5 / 1.7 / 20.8 |

### Por clase, variante causal (% de la masa de la clase: correcto / incorrecto / sin dato)

| clase | masa | R0 | R1 | R2 | R3 |
|---|---|---|---|---|---|
| fantasma v0, causa otro sentido (masa pA·(1−y)) | 55033.0 | 66.0 / 28.0 / 6.0 | 62.2 / 24.2 / 13.6 | 58.7 / 22.0 / 19.3 | 45.8 / 16.6 / 37.6 |
| fuera de V a) sentido equivocado (pasos) | 28973.0 | 27.9 / 54.4 / 17.6 | 27.2 / 21.6 / 51.2 | 26.7 / 20.3 / 53.0 | 21.9 / 7.5 / 70.6 |
| fuera de V b) cabecera / entre viajes (pasos) | 153385.0 | 14.2 / 64.9 / 20.9 | 14.0 / 39.0 / 47.0 | 12.3 / 35.1 / 52.6 | 12.8 / 23.9 / 63.3 |
| — b, entre viajes | 85457.0 | 22.9 / 48.2 / 28.9 | 22.6 / 12.5 / 64.9 | 19.9 / 10.2 / 69.9 | 20.9 / 4.4 / 74.7 |
| — b, fin del viaje anterior | 67928.0 | 3.2 / 85.9 / 10.9 | 3.1 / 72.3 / 24.6 | 2.8 / 66.4 / 30.8 | 2.7 / 48.3 / 49.0 |
| pasos hoy anunciados (masa P) | 2533383.0 | 87.8 / 4.8 / 7.5 | 87.4 / 2.7 / 9.9 | 85.9 / 2.6 / 11.5 | 77.3 / 1.8 / 20.9 |

### Las 10 líneas con más neto (regla R3, variante día; masa)

| line | tt | ok | dm | neto | neto_% | f_pings_rid |
|---|---|---|---|---|---|---|
| 34 | 6467.0 | 2174.6 | 39.0 | 2135.6 | 33.0 | 0.8 |
| 159 | 5294.0 | 2101.0 | 9.0 | 2092.0 | 39.5 | 0.9 |
| 12 | 5427.2 | 1916.5 | 115.5 | 1801.0 | 33.2 | 0.9 |
| 98 | 2291.4 | 1891.0 | 179.7 | 1711.3 | 74.7 | 0.9 |
| 68 | 12215.8 | 1867.5 | 367.0 | 1500.5 | 12.3 | 0.9 |
| 78 | 2618.0 | 1658.0 | 455.5 | 1202.5 | 45.9 | 0.8 |
| 51 | 1466.5 | 1150.0 | 14.5 | 1135.5 | 77.4 | 0.9 |
| 166 | 2194.3 | 1471.8 | 478.2 | 993.6 | 45.3 | 0.9 |
| 33 | 3420.2 | 1409.0 | 461.9 | 947.1 | 27.7 | 0.9 |
| 8 | 5317.7 | 2084.4 | 1165.2 | 919.3 | 17.3 | 0.9 |

Líneas con neto > 0: 86; < 0: 38; con neto >= 25 % de su techo: 31.

61 y 62 (aparte, R3, día): techo 1620, correcto 26.4 %, daño 10.
