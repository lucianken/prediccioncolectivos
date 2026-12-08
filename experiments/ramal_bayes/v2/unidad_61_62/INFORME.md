# Unidad por vehículo (patente) en 61 y 62, capa 1 (2026-12-08)

## Pregunta
61 y 62 son circulares invertidas y el mismo coche (patente) alterna entre las dos con otro vehicle id. La medición por línea (`../patente_61_62/`) pierde al coche cuando cambia de línea. ¿Con la unidad = vehículo se recupera lo que perdía la 61/62?

## Método
- **Unidad:** patente. Los pings y los viajes ex post de todos los vehicle id de la patente se unen (`comun.py`). Los viajes se arman por tramos de pings del mismo viaje de su id (un viaje de un id que cruza un hueco donde pingueaba el otro id no cubre esos pings). Candidatos: los 4 recorridos G1 (61A `9263959`, 61B `19526096`, 62A `9263981`, 62B `19526097`), compatibilidad calculada dentro de cada línea y unida.
- **Replay** (`replay_par.py`): pseudo-línea «61+62» con los 4 recorridos y el modelo `path_v4_l1_s1` (índice de línea del propio recorrido), coches = patentes, paradas = unión del muestreo de E1 de 61 y de 62 (68), un instante cada 10 min. Parada servida por nombre de relación (paradas OSM por relación).
- **Filas:** coches en V (ping vigente con la parada adelante en algún candidato), conjunto 2–15 min con ETA del modelo − antigüedad. **Verdad por vehículo:** y = 1 si la patente cruza firme la parada en (t, t+40 min] con cualquier etiqueta; el cruce cuenta si el recorrido ex post del tramo sirve la parada. Igual que `vara_capa1` en lo demás (`past` = 0, no verificables fuera).
- **Fuentes, mismas filas:**
  - A0: v0 por línea: 1/n entre los candidatos compatibles de la línea del label del último ping que pasan; 0 si la línea del label no tiene candidato (la app de esa línea no lo muestra).
  - A1: v0 con los 4: 1/n entre los compatibles de los 4.
  - P: prior por vehículo con historia unida. Tabla ajustada en 14 días fit (2026-07-20 → 09-14, cada 10 min, unos 30 mil estados) de P(recorrido del viaje en curso o próximo ≤ 20 min, o «ninguno» | zona (Constitución / Retiro / otro, 600 m), moviéndose (≥ 150 m en 5 min), línea del label, recorrido del viaje anterior unido por patente, franja horaria), con respaldo jerárquico (suavizado 5). P(pasa) = Σ de los recorridos a ≤ 150 m del ping que sirven la parada adelante / (Σ de los recorridos a ≤ 150 m + «ninguno»). Sin evidencia de pings (no se reusó la de `../`). **Psa** = igual sin el viaje anterior.
  - D: oráculo por vehículo (el recorrido ex post del viaje en curso/próximo del vehículo sirve la parada y la tiene adelante; sin viaje, A1).
- **Bootstrap** día → parada por línea del label (pareado); macro = promedio de las dos líneas. Micro entre filas, mismo remuestreo. Días: 09-15, 09-16, 09-19, 10-04 (4d) y además 09-18, 09-24, 10-05, 10-07, 10-10, 10-12 (10d).
- **Filas «principal»:** paradas del muestreo de la línea del label del vehículo (22 727 en 4d, 65 152 en 10d). Las que quedan fuera (13 %: el vehículo es de una línea y la parada solo del muestreo de la otra, que su línea no sirve por relación) están en el conjunto `todo` de los CSV.

## Transiciones observadas (días fit; pares de viajes consecutivos de la misma patente con hueco ≤ 60 min; 3 041 pares; `salidas/transiciones.csv`)
| anterior \ siguiente | 61A | 61B | 62A | 62B | n |
|---|---|---|---|---|---|
| 61A | 0,957 | 0,001 | 0,028 | 0,015 | 1 223 |
| 61B | 0,110 | 0,086 | 0,104 | 0,699 | 163 |
| 62A | 0,020 | 0,017 | 0,944 | 0,020 | 1 329 |
| 62B | 0,107 | 0,610 | 0,025 | 0,258 | 326 |

- El cambio de línea es casi todo del circuito B: 62B (Constitución → Retiro) pasa a 61B (Retiro → Constitución) el 61 % de las veces, 61B a 62B el 70 %. Son las dos mitades de un mismo circuito. 61B arranca en Retiro, no en Constitución: desde Constitución los futuros son 61A, 62A y 62B.
- A y A se quedan en su línea (96 y 94 %). Los cambios A ↔ otra línea o A ↔ B son 3–11 %.
- Con la tabla de P, el recorrido del viaje en curso/próximo se acierta (top-1) en 94 % en Constitución, 97 % en Retiro y 96 % en otro lugar (días de medición; repetir el viaje anterior: 78, 75, 83 %).

## Resultado, filas «principal», 10 días (micro; Brier y % con IC95; `salidas/medicion_10d.csv`)
| | Brier | Fantasma % | No anunciado % |
|---|---|---|---|
| A0 (por línea) | 0,0838 [0,0498; 0,1207] | 8,12 [4,70; 11,98] | 3,46 [1,76; 5,98] |
| A1 (4 candidatos, 1/n) | 0,0834 | 6,85 | 5,92 |
| P (vehículo + historia) | 0,0758 [0,0454; 0,1061] | 7,06 | 7,51 |
| D (oráculo por vehículo) | 0,0676 [0,0335; 0,1042] | 6,87 | 1,18 |
| A1 − A0 | −0,0004 [−0,0066; +0,0065] | −1,26 [−2,08; −0,64] | +2,46 [+0,78; +4,61] |
| P − A0 | −0,0080 [−0,0189; +0,0029] | −1,05 [−1,75; −0,34] | +4,05 [+2,71; +5,40] |
| D − A0 | −0,0162 [−0,0318; −0,0026] | −1,24 [−2,35; −0,29] | −2,28 [−5,27; −0,35] |

Macro (promedio de las dos líneas), Brier: A0 0,1082, A1 0,1111, P 0,1043, D 0,0944; P − A0 −0,0039 [−0,0337; +0,0244]. Cuatro días (22 727 filas): A0 0,0747, A1 0,0733, P 0,0661, D 0,0607 (micro); P − A0 −0,0086 [−0,0251; +0,0068]. Por día (`salidas/por_dia_10d.csv`) P < A0 en 8 de 10 días en Brier.

Por zona (4 días, micro, Brier A0 / A1 / P / D): Constitución (14 % de las filas) 0,232 / 0,237 / 0,197 / 0,125, no anunciado 19,9 / 40,2 / 35,2 / 8,3 %; Retiro (7 %) 0,117 / 0,105 / 0,101 / 0,145; otro lugar (79 %) 0,0426 / 0,0410 / 0,0393 / 0,0411. Casi toda la pérdida y la ganancia posible está en Constitución. Las filas cuyo viaje próximo es de la otra línea del par son 43 de 22 727 (A0 Brier 0,78, P 0,24, D 0,23).

## Lectura
- **Sí se recupera el piso, no el techo.** Con unidad por vehículo y candidatos de las dos líneas, A1 baja el fantasma de A0 (−1,3 pts) pero sube el no anunciado (+2,5): 1/n entre 4 reparte sin saber. P (historia unida por patente) mejora el Brier de A0 en 8 de 10 días (−0,008 micro, IC95 [−0,019; +0,003], no excluye 0) y baja el fantasma (−1,05 pts, IC excluye 0), pero sube el no anunciado (+4,1): la opción «ninguno» (coche que espera o se retira) quita masa a coches que sí salen. El oráculo por vehículo sí es mejor que A0 (Brier −0,016, IC excluye 0; no anunciado 1,2 %), así que el techo existe (vs −0,0015 por línea en `../patente_61_62/`: ×10) y P recupera menos de la mitad de ese Brier.
- **Dónde:** en Constitución (14 % de las filas), donde P no cierra el no anunciado (35 % contra 8 % del oráculo): la tabla acierta el recorrido en 94 % pero lo que falla es cuándo sale el coche (P reparte a «ninguno» lo que el oráculo sabe que sale dentro de 20 min). La identidad del recorrido ya no es el cuello; es la salida.
- El resultado pierde la medición por línea de la 61 y 62: A0 por vehículo (Brier 0,084) no es comparable con 0,1138 de `../patente_61_62/` (otra verdad, otras filas, otro conjunto de paradas).

## Propuesta para `bondi/red` (no es código)
Los candidatos de un vehículo de un par declarado (61/62) son los recorridos de las dos líneas, y el historial (recorrido del viaje anterior, salida) corre por patente. La tabla de transiciones por (zona, movimiento, línea del label, viaje anterior, franja) es un dato declarado versionado junto al par, ajustado con días fit. Lo que hay que hacer con la salida del coche es separado: P necesita una `p` de «sale antes de N min» para no perder no anunciado; hasta tenerla, unir candidatos con la tabla (sin «ninguno» como opción dura) y usar la cola para el fantasma. El servicio de estado debe poder dar, para un vehículo, un reparto sobre recorridos de otra línea; la app de la 61 muestra entonces coches con label 62 que van a ser 61.

## Límites
- 4 + 6 días de 2 meses, ~1 700–12 000 filas por día; IC anchos (el de P − A0 incluye 0 en Brier).
- El viaje anterior es el ex post (en vivo se recupera ~72 % de su efecto, `../INFORME.md`): P es cota alta en eso.
- Los viajes ex post de cada id vienen de la segmentación por línea del label; un cambio de label a mitad de viaje parte el viaje en dos.
- La ETA y V salen del modelo con 4 candidatos (y no de E1 por línea); no se verificó fila a fila A0 contra el `pA` de E1 (pendiente).
- Sin evidencia de pings en P. Las transiciones usan hueco ≤ 60 min.

## Archivos
`comun.py` (carga unida por patente, estados), `replay_par.py` (pseudo-línea), `estados_fit.py`, `transiciones.py`, `medir.py`; `salidas/`: `transiciones.csv`, `medicion_4d.csv`, `medicion_10d.csv`, `por_dia_4d.csv`, `por_dia_10d.csv` (conjuntos: principal, todo, por zona, por línea del viaje próximo). Datos grandes fuera de git en `data/ml/ramal_bayes/v2/unidad_61_62/`.
