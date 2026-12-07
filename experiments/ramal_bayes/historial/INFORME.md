# Memoria del ramal del coche sobre el prior causal (2026-12-06)

## Pregunta
¿El ramal del viaje anterior del mismo coche suma como prior **sobre** el prior causal de la etapa 1 (`token`), y en qué líneas? Antecedentes: 39 y 168 sin memoria (`ramal_persistencia_39/`, `explore_168/`); 132 en la vuelta 95,5 % y 42 79,5 % (`caballitos/`); `ramal_bayes` («prev coche», solo misma cabecera y día): mejora a freq, menos que el causal.

## Método
- **Salidas, etiqueta, días, geometría:** los de `../INFORME.md` (etapa 1: 162 cabeceras de 78 líneas, fit 2026-07-20 → 09-14, test 09-15 → 10-14, etiqueta ex post, G1 = `path_v4_l1_s1`). Test: 576 778 salidas con etiqueta.
- **Líneas:** `vara_capa1/salidas/por_linea.csv`, `multi` = True, ordenadas por fantasma_A + no_anunciado_A; las 20 primeras de las 78: 180, 86, 164, 28, 57, 197, 96, 188, 21, 93, 194, 55, 182, 34, 63, 8, 7, 127, 71, 37. Queda fuera la **136** (primera del orden): no está en las 78 porque no tiene cabecera multi-ramal (etapa 0: 4 cabeceras de un ramal cada una; el ramal se sabe desde la salida). De referencia: 39, 132, 42.
- **Viaje anterior** (`memoria.py`): el último viaje ex post del coche y la línea (`data/ml/v4/daily/*.trips.parquet`, G1) que empieza antes del viaje de la salida, hasta 36 h atrás (incluye el día anterior). Ramal = `short_name` de su shape; sentido = «mismo» si sale de la misma cabecera, si no «otro». Hueco = det_ts − fin del anterior; fin = último `ts_p` del viaje en el dataset diario (50 % en test), si no inicio de la espera en terminal siguiente (25 %), si no inicio + mediana de duración del shape (23 %); 1,4 % sin anterior. Franjas ≤ 30, 30–120, > 120 min. En test, 66 % de las salidas tienen el anterior en el otro sentido y ≤ 30 min, 23 % otro sentido 30–120, 8 % otro > 120, 2 % mismo sentido.
- **Priors:** freq y causal (`P_token_0`, `P_token_300`) de la etapa 1. **Memoria**: P(ramal | ramal anterior o «fuera de la cabecera», sentido, franja), o «sin anterior», por cabecera, suavizada hacia freq con α por leave-one-out en fit. **Causal × memoria**: log P = log P_causal + w_g · (log P_mem − log freq), normalizado; 7 pesos w_g (sentido × franja y «sin anterior»), únicos para todas las líneas, ajustados por logloss en fit sobre las 78 líneas con la memoria LOO; uno por D. Nada por línea.
- **Posterior blando:** `../bayes.py` con el ruido y τ = 0,2 de `../ajuste.json`, pings con t ≤ 300 s, sobre cada prior a D = 300 s.
- **IC95** de Δlogloss por línea: bootstrap (1 000) por coche y por día; se informa el más ancho de los dos.
- Salidas en `salidas/`: `agregado.csv` (acc, logloss, ECE de deciles por par salida-ramal), `por_linea.csv`, `persistencia.csv` (P(ramal = anterior) por línea, cabecera, sentido y franja contra el acierto de freq), `ajuste.json` (pesos, fuentes del fin), `verdad39.csv`. Lanzador: `lanzar.ps1` (keep_awake).

## Pesos ajustados (D = 0; D = 300 igual ± 0,02)
mismo ≤ 30: 0,96 · mismo 30–120: 0,96 · mismo > 120: 0,86 · otro ≤ 30: 1,00 · otro 30–120: 1,00 · otro > 120: 0,87 · sin anterior: 0,51. La memoria entra casi como evidencia independiente del causal; pierde algo de peso con > 2 h. Logloss de fit: causal 0,711 (test 0,723: las tablas del causal no están sobreajustadas a fit), memoria LOO 0,594, combinación 0,529.

## Agregado (test; acc / logloss / ECE)
| Conjunto | D | freq | causal | memoria | causal × memoria | post causal | post memoria | post causal × memoria |
|---|---|---|---|---|---|---|---|---|
| 20 líneas | 0 | 0,530 / 0,965 / 0,003 | 0,575 / 0,870 / 0,003 | 0,693 / 0,717 / 0,006 | 0,725 / 0,647 / 0,005 | | | |
| 20 líneas | 300 | | 0,579 / 0,865 / 0,002 | | 0,728 / 0,643 / 0,004 | 0,646 / 0,724 / 0,003 | 0,733 / 0,604 / 0,004 | 0,763 / 0,543 / 0,004 |
| 78 líneas | 0 | 0,596 / 0,794 / 0,003 | 0,635 / 0,723 / 0,003 | 0,720 / 0,611 / 0,005 | 0,749 / 0,555 / 0,006 | | | |
| 78 líneas | 300 | | 0,645 / 0,713 / 0,003 | | 0,756 / 0,546 / 0,006 | 0,698 / 0,597 / 0,003 | 0,772 / 0,506 / 0,004 | 0,794 / 0,458 / 0,002 |

En las 78 líneas, causal × memoria (0,555) queda por debajo del techo de la etapa 1 (0,630, despachos previos de la cabecera con el ramal ex post): la memoria del coche es información que el techo no tenía. Calibración: ECE ≤ 0,006 en todos.

## Por línea (test; logloss; Δ = causal × memoria − causal, IC95)
| Línea | n | freq | causal | memoria | causal × memoria | Δ D = 0 [IC95] | post causal 300 | post c × m 300 | Δ post [IC95] | acc causal / c × m |
|---|---|---|---|---|---|---|---|---|---|---|
| 180 | 11482 | 1.447 | 1.285 | 1.157 | 1.043 | -0.243 [-0.280; -0.210] | 0.821 | 0.635 | -0.186 [-0.211; -0.162] | 0.386 / 0.572 |
| 86 | 3944 | 1.295 | 1.078 | 1.212 | 1.043 | -0.034 [-0.054; -0.015] | 1.060 | 1.028 | -0.032 [-0.051; -0.015] | 0.513 / 0.545 |
| 164 | 1122 | 0.693 | 0.697 | 0.057 | 0.057 | -0.640 [-0.678; -0.598] | 0.696 | 0.057 | -0.639 [-0.681; -0.595] | 0.515 / 0.985 |
| 28 | 15710 | 1.203 | 1.063 | 0.787 | 0.710 | -0.353 [-0.387; -0.318] | 0.779 | 0.515 | -0.264 [-0.292; -0.235] | 0.474 / 0.739 |
| 57 | 2833 | 1.075 | 0.976 | 0.849 | 0.786 | -0.189 [-0.229; -0.145] | 0.974 | 0.786 | -0.188 [-0.225; -0.149] | 0.543 / 0.705 |
| 197 | 5183 | 1.008 | 0.894 | 0.399 | 0.361 | -0.532 [-0.581; -0.483] | 0.734 | 0.318 | -0.416 [-0.472; -0.356] | 0.555 / 0.885 |
| 96 | 7569 | 0.933 | 0.809 | 0.537 | 0.462 | -0.347 [-0.385; -0.312] | 0.696 | 0.409 | -0.286 [-0.316; -0.255] | 0.636 / 0.824 |
| 188 | 8421 | 1.226 | 1.090 | 0.871 | 0.789 | -0.300 [-0.318; -0.275] | 0.717 | 0.538 | -0.179 [-0.193; -0.163] | 0.506 / 0.664 |
| 21 | 18434 | 1.199 | 1.114 | 0.958 | 0.901 | -0.212 [-0.227; -0.197] | 0.880 | 0.751 | -0.130 [-0.142; -0.116] | 0.420 / 0.565 |
| 93 | 2801 | 0.638 | 0.515 | 0.617 | 0.491 | -0.024 [-0.037; -0.011] | 0.361 | 0.336 | -0.024 [-0.037; -0.011] | 0.744 / 0.751 |
| 194 | 3552 | 0.811 | 0.781 | 0.459 | 0.440 | -0.341 [-0.396; -0.288] | 0.781 | 0.440 | -0.341 [-0.393; -0.282] | 0.626 / 0.870 |
| 55 | 5375 | 0.676 | 0.617 | 0.524 | 0.475 | -0.142 [-0.168; -0.115] | 0.594 | 0.453 | -0.141 [-0.167; -0.114] | 0.646 / 0.772 |
| 182 | 2977 | 0.364 | 0.329 | 0.120 | 0.122 | -0.206 [-0.254; -0.155] | 0.328 | 0.122 | -0.206 [-0.255; -0.156] | 0.876 / 0.963 |
| 34 | 9113 | 0.490 | 0.476 | 0.423 | 0.412 | -0.064 [-0.117; -0.020] | 0.475 | 0.411 | -0.064 [-0.119; -0.018] | 0.811 / 0.831 |
| 63 | 7541 | 0.692 | 0.530 | 0.536 | 0.342 | -0.187 [-0.219; -0.148] | 0.500 | 0.313 | -0.187 [-0.217; -0.150] | 0.695 / 0.889 |
| 8 | 4150 | 0.635 | 0.584 | 0.489 | 0.454 | -0.130 [-0.163; -0.090] | 0.582 | 0.451 | -0.131 [-0.165; -0.094] | 0.677 / 0.804 |
| 7 | 2276 | 0.645 | 0.611 | 0.602 | 0.567 | -0.044 [-0.064; -0.027] | 0.612 | 0.568 | -0.044 [-0.063; -0.026] | 0.661 / 0.679 |
| 127 | 5070 | 0.652 | 0.601 | 0.557 | 0.497 | -0.104 [-0.130; -0.077] | 0.600 | 0.496 | -0.104 [-0.131; -0.079] | 0.688 / 0.769 |
| 71 | 10590 | 1.031 | 0.986 | 0.788 | 0.726 | -0.259 [-0.281; -0.238] | 0.965 | 0.707 | -0.258 [-0.277; -0.233] | 0.514 / 0.655 |
| 37 | 9077 | 0.640 | 0.606 | 0.593 | 0.561 | -0.045 [-0.068; -0.015] | 0.605 | 0.560 | -0.045 [-0.067; -0.015] | 0.767 / 0.776 |
| 39 (ref.) | 14425 | 1.093 | 0.983 | 1.093 | 0.985 | +0.001 [-0.000; +0.002] | 0.807 | 0.808 | +0.001 [-0.000; +0.002] | 0.477 / 0.474 |
| 132 (ref.) | 16789 | 0.775 | 0.719 | 0.563 | 0.513 | -0.206 [-0.223; -0.190] | 0.412 | 0.207 | -0.205 [-0.221; -0.190] | 0.592 / 0.756 |
| 42 (ref.) | 5337 | 0.940 | 0.837 | 0.876 | 0.788 | -0.049 [-0.060; -0.037] | 0.596 | 0.546 | -0.050 [-0.061; -0.040] | 0.561 / 0.606 |

A D = 300 s el Δ del prior solo es el de D = 0 ± 0,02 (`por_linea.csv`).

- Las 20 mejoran con IC95 por debajo de 0. Δ ≤ −0,10 en 15 de 20; entre −0,02 y −0,07 en 86, 93, 34, 7, 37. La 39 no se mueve (+0,001): la forma única no la empeora.
- **Dónde** (`persistencia.csv`): la memoria vive en el viaje de vuelta inmediato (otro sentido, ≤ 120 min) en la cabecera a la que vuelven los ramales que terminan en lugares distintos o que el coche sostiene: 164 Pompeya 96–98 % (freq 16–77 %), 132 Retiro 94 % (58 %), 197 Once 92–95 % (45–48 %), 180 Caballito 75–82 % (28 %), 28 Retiro 91 % y Ciudad Universitaria 69 % (33 %). En la otra punta de esas mismas líneas suele no haber memoria (132 Cementerio 42 % vs 53 %; 180 Km 29 23 % vs 27 %), igual que en la 39 (36 % vs 38 %, todas las franjas). Con > 120 min cae (180 Caballito 5 %, 197 Retiro 15 %), lo que recoge el peso menor de esa franja.

## Contraste en la 39 con `verdad_39` (usable, mapa de foto; pares de viajes consecutivos del coche, hueco real t_ini − t_fin)
| Muestra | Sentido / franja | Pares | Repite (CuandoSubo) | Repite (ex post, mismos pares) | Más frecuente (CuandoSubo) |
|---|---|---|---|---|---|
| todos los días | todos | 70 690 | 0,361 | 0,349 | 0,367 |
| todos los días | otro ≤ 30 | 55 086 | 0,340 | 0,335 | 0,368 |
| todos los días | otro 30–120 | 5 581 | 0,358 | 0,350 | 0,379 |
| todos los días | mismo ≤ 30 | 2 242 | 0,912 | 0,646 | 0,428 |
| días de test | todos | 11 890 | 0,376 | 0,362 | 0,369 |

En la 39 la etiqueta ex post no inventa persistencia: repite lo mismo que CuandoSubo (0,35 vs 0,36) y ambas quedan en la base. «Mismo sentido ≤ 30 min» (3 % de los pares) son viajes partidos en dos; ahí CuandoSubo repite 91 % y el ex post 65 %. No hay verdad independiente para las líneas con memoria fuerte: en ramales casi iguales (180, 28, 21) parte de la persistencia puede venir del desempate geométrico de las dos etiquetas.

## Salvedades
- El ramal del viaje anterior es su etiqueta ex post: se calcula con pings ya pasados al salir de nuevo, pero en el filtro hace falta cortar el viaje anterior en línea y etiquetarlo al terminar (mismo cálculo); sin eso la memoria disponible es la revelación dura, más pobre (39A nunca se revela).
- 23 % de los fines del viaje anterior están imputados (inicio + mediana del shape): afecta la franja, no el ramal.
- Parte de la memoria es «de qué terminal viene el coche» (ramales con punta propia, 164): es información del coche, causal, y la misma forma la captura.

## Veredicto
**Sí suma sobre el causal y conviene meterla en el filtro.** Con una sola forma (log-lineal, 7 pesos globales ≈ 1, nada por línea) mejora el logloss en las 20 líneas con IC95 < 0 (Δ ≤ −0,10 en 15: 164, 197, 28, 96, 194, 188, 71, 180, 21, 182, 57, 63, 55, 8, 127), en el agregado de 78 de 0,723 a 0,555 (bajo el techo de la etapa 1, 0,630) y como prior del posterior blando de 0,597 a 0,458 a 5 min, con ECE ≤ 0,006; donde no hay memoria (39) no empeora. Falta medir su efecto en fantasma / no anunciado con la vara de la capa 1 (`ramal_bayes/capa1/`).
