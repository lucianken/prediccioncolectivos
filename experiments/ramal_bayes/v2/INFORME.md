# Fuente F, versión 2: historial por coche en el servidor, medida con la capa 1 (2026-12-07)

## Pregunta
Con un historial de pings por coche en el servidor (duración H a elegir), ¿una `p` por candidato hecha solo con lo que ese historial permite calcular en vivo (salida de cabecera, prior causal, memoria del ramal del viaje anterior deducida en vivo, evidencia blanda) y calibrada en días fit pasa el criterio de la capa 1 que la versión 1 (`../capa1/`, f291f12) no pasó?

## Criterio (fijado antes de mirar los resultados; el mismo de la versión 1)
F2 sigue si, en 2–15 min, 129 líneas × 4 días (2026-09-15, 09-16, 09-19, 10-04):
1. Brier macro F2 − A < 0 con IC95 < 0;
2. bondi fantasma y bondi no anunciado, macro y micro, no empeoran: el IC95 de F2 − A no queda entero por encima de 0;
3. ninguna línea empeora el Brier (macro por parada dentro de la línea) en más de 0,01.

«El» F2 se elige entre los candidatos por logloss en fit-valid, antes de medir; los otros se informan como sensibilidad. Nada se ajusta ni se elige mirando los 4 días de medición.

## Método
- **Geometría, filas, verdad, bootstrap:** G1 (`path_v4_l1_s1`, recorridos de proyectoconsola 89bdc9c). Filas, conjuntos, verdad y bootstrap (línea → día → parada, B = 1000, pareado) de `../../vara_capa1/`, sin re-correr el replay. **A** = v0, **D** = oráculo: idénticos a `vara_capa1/salidas/titular.csv` (las 117 celdas, puntos e IC95).
- **Features en vivo** (`vivo.py`, `extraer.py`): por (coche, t), solo con los pings del coche con ts ≤ t.
  - Salida de cabecera: detector de la etapa 1 aplicado a todas las cabeceras (también las de un ramal); visible si el ping «cerca» que la habilita está dentro del historial H.
  - Prior: ramal revelado por la regla dura desde la salida (etapa 1) > prior causal `token` de esa salida a la mayor D ≤ t − salida (sin tope de 40 min: vale mientras la salida esté en el historial) > freq del recorrido en fit.
  - Viaje anterior en vivo: pings entre la salida anterior y la actual, o, si el coche ya llegó a otra cabecera, desde la última salida hasta la llegada (coche esperando). Etiqueta = la regla del ex post (`geometry_for_trip`, geo3) aplicada solo a esos pings. Visible si su salida está dentro de H. Memoria = P(ramal | ramal anterior o «fuera», mismo / otro sentido, franja ≤ 30 / 30–120 / > 120 min, o «sin anterior») por cabecera, forma de `../historial/`, ajustada con las salidas de fit (cross-fitting por grupos de días: la tabla de una consulta de fit no tiene su propio día).
  - Evidencia: Σ log L por candidato (ruido y τ = 0,2 de `../ajuste.json`) desde la salida si está dentro de la ventana Hev, si no sobre [t − Hev, t]; coche esperando en cabecera: sin evidencia. Además n de pings, regla dura en la ventana (ramal revelado), edad del ping.
  - Test (`test_v2.py`): las features a la hora t son idénticas calculadas con el día completo, con los pings truncados en t y con los pings posteriores a t movidos al azar.
- **Candidatos:** los de v0 de `red.grabacion` (medición: los mismos de la capa 1, lote ≤ t a ≤ 90 s; fit: `grab_fit.ps1`, 87 líneas multi-ramal, lotes cada 20 min). Si son de un solo ramal, F2 = pA; si no coinciden con la fila (0,09 % de 2–15), pA.
- **Etiqueta** (solo fit): recorrido ex post del viaje en curso (`Veh.true_shape`, el del oráculo D): índice entre los candidatos; −1 = ninguno (3,6 % de las consultas: opción externa, Σ p < 1); sin viaje ex post, fuera.
- **Días fit:** fit-train 07-20, 07-23, 07-28, 07-31, 08-03, 08-06, 08-09, 08-12, 08-30 (1 156 211 consultas); fit-valid 09-01, 09-02, 09-12, 09-13, 09-14 (541 822; 09-03 y 09-12 casi sin grabación). Se planearon también 08-15 → 08-27 y se omitieron por tiempo de cómputo. 355 206 salidas de cabeceras multi-ramal para la memoria.
- **Candidatos de F2** (`modelo.py`, `correr.py`):
  - **F2-cal**: z = log prior + memoria + 0,2 · S; p = (1 − π) · softmax(z / T_g), T por grupo (revelado / causal / freq × con / sin memoria) y π, ajustados por logloss en fit-train.
  - **F2-ml**: logit condicional con opción externa («ningún candidato»), objetivo logloss, 16 features por candidato (revelado, log prior token y × tiempo desde la salida, log freq, memoria × 7 grupos, evidencia relativa y / √n, regla dura, ramal anterior igual y × mismo sentido) y 11 de la opción externa. (a) solo eso; (b) + interacciones con descriptores de línea calculados en fit (n ramales, solapamiento del tronco, divergencia máxima, entropía de freq, fuerza de la memoria observada en la cabecera); (c) + coeficientes por línea (6 + sesgo de la opción externa) con L2, λ en fit-valid. Sin reglas por línea, paradas ni expresos.
  - Ventanas (H, Hev) ∈ {30 min, 1, 2, 4 h}², Hev ≤ H, elegidas por logloss en fit-valid: F2-cal (4 h, 1 h); F2-ml (4 h, 2 h). (b) y (c) usan la ventana de (a). λ de (c): 0,3 (el más chico de la grilla; la curva es plana hasta 10: 0,5689–0,5695).
  - Final: cada modelo se reajusta en los 14 días fit y se aplica a los 4 días de medición (memoria con tablas de todos los días fit).

## Logloss en fit-valid (completo con la opción externa / condicional a que la etiqueta esté entre los candidatos; `salidas/seleccion.csv`)
| Modelo | H / Hev | logloss | logloss cond. | acc | Brier por candidato |
|---|---|---|---|---|---|
| v0 (1/n) | – | – | 1,008 | – | – |
| filtro sin calibrar (T = 1, π ≈ 0) | 4 h / 1 h | 1,339 | 0,632 | 0,765 | 0,104 |
| F2-cal | 4 h / 1 h | 0,703 | 0,567 | 0,765 | 0,108 |
| F2-ml (a) | 4 h / 2 h | 0,604 | 0,506 | 0,786 | 0,099 |
| F2-ml (b) | 4 h / 2 h | 0,592 | 0,496 | 0,792 | 0,097 |
| **F2-ml (c)** | 4 h / 2 h | **0,569** | **0,478** | 0,797 | 0,093 |

**Elegido: F2-ml (c)** (menor logloss en fit-valid). Por ventana, con F2-ml (a): 30 min / 30 min 0,791; 1 h / 1 h 0,719; 2 h / 2 h 0,632; 4 h / 2 h 0,604; 4 h / 4 h 0,606. Calibración de F2-cal: el grupo freq sin memoria necesita T = 3,4 (la sobreconfianza de v1) y el revelado con memoria T = 5,2; con memoria, causal y freq quedan en T ≈ 1,1; π = 0,036.

## Memoria en vivo contra ex post (salidas de fit-valid, tablas de fit-train; `salidas/memoria_vivo_vs_expost.csv`)
| Viaje anterior | con anterior | logloss P_mem | ganancia sobre freq (0,803) | fracción de la ganancia ex post |
|---|---|---|---|---|
| en vivo, H = 30 min | 11 % | 0,800 | 0,004 | 2 % |
| en vivo, H = 1 h | 18 % | 0,791 | 0,012 | 6 % |
| en vivo, H = 2 h | 60 % | 0,686 | 0,117 | 61 % |
| en vivo, H = 4 h | 81 % | 0,665 | 0,138 | 72 % |
| ex post (≤ 36 h) | 91 % | 0,611 | 0,192 | 100 % |

Con 30 min o 1 h la memoria en vivo no existe (el viaje anterior no entra en el historial). Con 4 h recupera el 72 % de la ganancia de la memoria ex post de `../historial/`; el ramal del anterior en vivo coincide con el ex post en 85,5 % de los casos con ambos.

## Titular 2–15 min (129 líneas, n = 3 422 166; % y Brier; IC95)
| | Fantasma macro | Fantasma micro | No anunciado macro | No anunciado micro | Brier macro | Brier micro |
|---|---|---|---|---|---|---|
| A (v0) | 14,8 [12,6, 16,9] | 11,1 [9,4, 12,9] | 11,6 [10,0, 13,4] | 8,3 [6,8, 9,8] | 0,097 [0,087, 0,107] | 0,098 [0,087, 0,109] |
| F2-cal | 12,3 [10,4, 14,2] | 9,0 [7,5, 10,7] | 9,9 [8,5, 11,4] | 6,9 [6,0, 8,0] | 0,082 [0,073, 0,090] | 0,079 [0,069, 0,089] |
| F2-ml (a) | 12,1 [10,2, 14,1] | 8,7 [7,3, 10,3] | 9,6 [8,2, 11,2] | 6,4 [5,4, 7,4] | 0,082 [0,073, 0,091] | 0,079 [0,070, 0,090] |
| F2-ml (b) | 12,0 [10,2, 14,0] | 8,7 [7,3, 10,2] | 9,5 [8,1, 11,0] | 6,2 [5,3, 7,2] | 0,081 [0,073, 0,090] | 0,078 [0,069, 0,088] |
| **F2-ml (c)** | 11,8 [10,0, 13,8] | 8,6 [7,2, 10,2] | 9,1 [7,7, 10,6] | 5,9 [5,1, 6,9] | 0,081 [0,073, 0,090] | 0,078 [0,068, 0,088] |
| D (oráculo) | 6,1 [4,9, 7,3] | 5,1 [4,1, 6,2] | 1,0 [0,7, 1,3] | 0,7 [0,5, 0,8] | 0,049 [0,041, 0,056] | 0,046 [0,038, 0,055] |
| F2-ml (c) − A | −2,9 [−3,8, −2,3] | −2,5 [−3,2, −1,8] | −2,5 [−3,4, −1,8] | −2,4 [−3,6, −1,4] | −0,016 [−0,021, −0,011] | −0,020 [−0,027, −0,013] |
| F2-cal − A | −2,5 [−3,3, −1,9] | −2,0 [−2,7, −1,5] | −1,7 [−2,6, −1,0] | −1,4 [−2,5, −0,4] | −0,016 [−0,020, −0,012] | −0,018 [−0,025, −0,012] |
| Brecha A → D cerrada, F2-ml (c) | 34 % [28, 39] | 41 % [34, 48] | 23 % [17, 30] | 31 % [22, 41] | 33 % [26, 40] | 38 % [28, 47] |
| Brecha cerrada, F2-cal | 29 % [24, 35] | 34 % [28, 41] | 16 % [10, 22] | 18 % [7, 30] | 32 % [26, 38] | 36 % [28, 44] |

Versión 1, mismo conjunto: Brier macro 0,095 (F − A −0,002 [−0,007, +0,002]), brecha de Brier cerrada 4 %.

- **Estratos.** Multi-ramal (87 líneas), F2-ml (c): fantasma macro 19,8 → 15,5 % (D 7,2), no anunciado macro 15,8 → 12,2 % (D 1,1), Brier macro 0,121 → 0,097 [F2 − A −0,024 (−0,031, −0,017)] (D 0,053). Un recorrido (42 líneas): F2 = A por construcción. Coche ambiguo (0 < pA < 1, micro): Brier 0,232 → 0,165 (F2-cal 0,170; D 0,060), fantasma 46,6 → 30,2 %, no anunciado 48,9 → 29,6 %. Coche con pA = 1 (n = 2,45 M): Brier 0,044 → 0,044, no anunciado micro 0,0 → 1,1 % (la opción externa: Σ p < 1 también cuando todos los candidatos pasan), fantasma 4,4 → 4,3 %.
- **15–40 min (aparte, n = 5 365 277), F2-ml (c):** fantasma macro 27,2 → 23,4 % (D 15,3), no anunciado macro 18,0 → 14,0 % (D 1,0), Brier macro 0,169 → 0,151 [−0,018 (−0,025, −0,013)], micro 0,179 → 0,156 (versión 1: +0,003 macro).
- **Calibración (2–15, deciles de P, F2-ml (c)):** [0, 0,1) predice 0,026 y pasa 0,060 (n = 175 706; v1: P < 0,1 pasaba en 22 %); [0,4, 0,6) predice 0,45–0,53 y pasa 0,53–0,60 (algo baja); [0,8, 0,9) 0,854 / 0,762 y ≥ 0,9 0,994 / 0,955 (algo alta, la misma sobreconfianza del ≥ 0,9 de A: 1,000 / 0,956). `salidas/calibracion.csv`.

## Por línea (2–15, Brier macro por parada; 87 multi-ramal)
F2-ml (c): 71 mejoran, 16 empeoran; 50 con IC95 de F2 − A < 0 y 4 con IC95 > 0; mediana de la brecha cerrada 35 %. F2-cal: 74 / 13, 56 con IC < 0, ninguna con IC > 0.

| Más ganan (F2-ml (c)) | Brier A → F2 (D) | F2 − A [IC95] | Brecha cerrada |
|---|---|---|---|
| 68 | 0,177 → 0,073 (0,025) | −0,104 [−0,142, −0,065] | 69 % |
| 188 | 0,191 → 0,103 (0,045) | −0,088 [−0,115, −0,054] | 60 % |
| 45 | 0,160 → 0,084 (0,065) | −0,076 [−0,104, −0,051] | 80 % |
| 174 | 0,125 → 0,050 (0,028) | −0,075 [−0,094, −0,056] | 77 % |
| 51 | 0,142 → 0,072 (0,065) | −0,070 [−0,094, −0,045] | 91 % |

| Más pierden (F2-ml (c)) | Brier A → F2 (D) | F2 − A [IC95] | F2-cal − A |
|---|---|---|---|
| 34 | 0,147 → 0,194 (0,149) | +0,047 [+0,002, +0,101] | +0,027 |
| 93 | 0,160 → 0,187 (0,043) | +0,027 [+0,013, +0,042] | +0,005 |
| 62 | 0,146 → 0,164 (0,137) | +0,018 [−0,028, +0,040] | +0,011 |
| 61 | 0,082 → 0,099 (0,088) | +0,018 [+0,002, +0,041] | +0,014 |
| 24 | 0,026 → 0,038 (0,024) | +0,012 [+0,002, +0,023] | −0,001 |

Empeoran > 0,01: F2-ml (c) 24, 34, 61, 62, 93; F2-ml (b) 34, 61, 62, 151; F2-ml (a) 34, 61, 62, 151, 194; F2-cal 34, 61, 62. En 34 y 61 el oráculo tampoco mejora a v0 (D 0,149 y 0,088 contra A 0,147 y 0,082; 34: servicio corto sin recorrido, `caballitos/`), en 62 D baja solo 0,009: ahí la verdad ex post no tiene ramal que acertar y cualquier P distinta de pA pierde Brier. 93 y 24 empeoran por el coeficiente por línea de (c) (en F2-cal: +0,005 y −0,001); en 24 la opción externa sube el no anunciado 0,1 → 3,7 %.

## Criterio
| | 1. Brier macro con IC < 0 | 2. fantasma y no anunciado no empeoran | 3. ninguna línea > +0,01 | Sigue |
|---|---|---|---|---|
| **F2-ml (c)** (elegido) | sí (−0,016 [−0,021, −0,011]) | sí (los 4 mejoran con IC < 0) | **no** (24, 34, 61, 62, 93; peor 34 +0,047) | **no** |
| F2-ml (b) | sí | sí | no (34, 61, 62, 151) | no |
| F2-ml (a) | sí | sí | no (34, 61, 62, 151, 194) | no |
| F2-cal | sí (−0,016 [−0,020, −0,012]) | sí | no (34, 61, 62; peor 34 +0,027) | no |

**F2 no sigue por el criterio 3**, con todos los candidatos. Pasa los criterios 1 y 2 con margen (la versión 1 no pasaba el 1): cierra un tercio de la brecha A → D en Brier macro y micro, 34–41 % en fantasma, 23–31 % en no anunciado, y gana también en 15–40 min. El criterio 3 lo rompen sobre todo líneas donde el propio oráculo no mejora a v0 (34, 61, 62); el candidato elegido por logloss en fit (c, coeficientes por línea) agrega 93 y 24, que F2-cal no empeora.

## Salvedades
- **Circularidad:** la etiqueta de entrenamiento y la verdad de la vara salen del recorrido ex post (menor error perpendicular), la misma geometría que la evidencia. En la 39 (`../verdad39/`) la ganancia del posterior se sostiene contra `verdad_39` salvo en el 2,3 % donde el ex post se equivoca; acá F2 aprende directamente a predecir esa etiqueta, así que hereda esos errores y en ramales casi iguales (21, 98, 180, 47) parte de la ganancia puede ser el desempate de la etiqueta.
- El prior `token` en días fit es dentro de muestra (sus tablas se ajustaron en fit): la calibración aprendida en fit puede quedar algo confiada con el token; en medición la masa ≥ 0,9 queda algo alta (0,994 / 0,955).
- Días fit: 9 de train y 5 de valid (de 48 con grabación); 08-15 → 08-27 omitidos por tiempo de cómputo. La memoria se ajusta con 355 206 salidas (`historial/` usó todos los días fit).
- λ de (c) quedó en el borde inferior de la grilla, con logloss plano hasta λ = 10: los coeficientes por línea casi no se encogen.
- H = 4 h es el máximo probado y el mejor en todos los modelos: con más historial la memoria podría sumar algo más (ex post llega a 0,611 contra 0,665).

## Archivos
`vivo.py` (features causales), `extraer.py` / `extraer.ps1` (por día), `grab_fit.ps1` (candidatos v0 en fit), `modelo.py` (memoria, matrices, F2-cal, F2-ml), `correr.py` (selección, final, aplicación), `vara.py`, `lanzar.ps1`, `test_v2.py`. Salidas en `salidas/`: `seleccion.csv`, `memoria_vivo_vs_expost.csv`, `ajuste.json` (ventanas, parámetros, logloss), `titular.csv`, `diferencias.csv`, `estratos.csv`, `por_linea.csv`, `tipos.csv`, `calibracion.csv`, `criterio.json`, `tablas.md`. Datos (fuera de git): `data/ml/ramal_bayes/v2/` (`grab_fit/`, `feat/`, `pF/`, sumas).
