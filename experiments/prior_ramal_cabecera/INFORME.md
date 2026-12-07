# Prior de ramal por cabecera (2026-11-27)

> Vigente: etapas 0, 1, 2, 2b y prior causal (miden ramal por coche); Métricas v2 E1 (G1, P por coche), **medida sobre ETA 0–40 min, no sobre el conjunto vigente 2–15 de la capa 1: re-medición en 2–15 en curso (2026-12-06)**; en E1, M2 / M3 y los puntos de «Lo que explica el resultado» salvo cabeceras conservan cifras de G2. E2 vale solo por el signo: sigue con G2 (base 9,1 %), no re-corrida. Superadas: E0 (vara del titular: solo verificó que las métricas nuevas cierran con las viejas), 5a y 5a-bis. Vara vigente: ARQUITECTURA §5, «Vara por capas». Planes anteriores archivados en `docs_old/vara_titular_2026-12/prior_ramal/`.

Pregunta: el ramal del próximo coche que sale de una cabecera, ¿es predecible con información de tiempo real a nivel línea/cabecera (no por coche)? Medición; no se entrenó ningún modelo del pipeline ni se tocó la app.

## Método
- Líneas con más de un ramal (shapes en `proyectoconsola/data/line_shapes/{N}.json`): 39 (6 shapes, 3 ramales), 42 (6; A, B, C), 50 (4; A, C), 106 (4; A, B), 107 (3; A ida y vuelta, B solo vuelta), 132 (4; A, B), 151 (4; A, B), 168 (4; 168 y 168C).
- Viajes ex post: `data/ml/v4/daily/*.trips.parquet` (shape elegido por geo3 sobre segmentador geo2), ramal = `shortName` del shape. Solo `start_unknown = 0`. `load.py` arma `trips8.parquet` (329 900 viajes de las 8 líneas, 2026-07-20 a 10-14).
- Cabecera = origen del shape (`direction_id` del parquet no es confiable para esto). Se usan las cabeceras donde salen ≥ 2 ramales: 39 Barracas y Chacarita (A, B, C); 42 Ciudad Universitaria (A, B) y Nueva Pompeya (A, B, C); 50 Plaza del Correo y Eva Perón (A, C); 106 Liniers (A, B); 107 Ciudad Universitaria (A, B); 132 Cementerio de Flores y Retiro (A, B); 151 Puente Saavedra (A, B); 168 La Boca (168, 168C). Las cabeceras de un solo ramal (p. ej. 168 San Isidro) son triviales y quedan fuera.
- Salidas ordenadas por `start_ts` dentro de la cabecera, cualquier coche. Un contexto previo solo vale si el despacho está a ≤ 90 min (si no, "sin dato").
- Train 2026-07-20 a 09-14; test 2026-09-15 a 10-14 (fuera de muestra, un modelo por cabecera). Tipo de día: hábil / sábado / domingo (feriados 08-17 y 10-12 como domingo).
- Modelos (suavizado de Dirichlet; hiperparámetros por validación cruzada por bloques de días dentro del train):
  - base freq: ramal más frecuente de la cabecera en train (acc = ese ramal; logloss = con la distribución de train). base unif: 1/K.
  - (a) P(ramal | hora, tipo de día), con retroceso a tipo de día y a la cabecera.
  - (b) P(ramal | ramales de los 3 despachos anteriores de la cabecera), con retroceso 3 → 2 → 1 → marginal.
  - (c) producto de expertos de (a) y (b) con pesos ajustados en predicciones fuera de bolsa del train. cq = (c) + experto de los últimos 6 despachos ("cuotas"; en todas las cabeceras salvo 151 su peso salió negativo, es decir, un ramal recién despachado más veces es menos probable).
- Scripts: `load.py`, `prior.py` (modelos y métricas; salida `result.pkl`, `por_grupo.csv`), `analisis.py` (calibración, producto, CuandoSubo; salida cruda `analisis_out.txt`). Correr desde `prediccion colectivos` con Python313. Tarda segundos.

## Resultados en test (accuracy / logloss, todas las cabeceras multi-ramal de la línea juntas; menor logloss es mejor)

| Línea | n | unif | freq | (a) hora × día | (b) secuencia | (c) a+b | cq |
|---|---|---|---|---|---|---|---|
| 39 | 16317 | 0.289 / 1.099 | 0.372 / 1.093 | 0.389 / 1.055 | 0.668 / 0.776 | 0.685 / 0.723 | **0.699 / 0.712** |
| 42 | 5540 | 0.503 / 0.997 | 0.503 / 0.935 | 0.540 / 0.833 | 0.569 / 0.888 | **0.593 / 0.822** | 0.587 / 0.831 |
| 50 | 9433 | 0.717 / 0.693 | 0.717 / 0.596 | 0.716 / 0.582 | 0.717 / 0.540 | 0.721 / 0.531 | **0.743 / 0.517** |
| 106 | 10370 | 0.603 / 0.693 | 0.603 / 0.672 | 0.603 / 0.666 | 0.651 / 0.635 | 0.642 / 0.630 | **0.659 / 0.616** |
| 107 | 3157 | 0.688 / 0.693 | 0.688 / 0.621 | 0.687 / 0.625 | 0.688 / 0.583 | 0.688 / 0.584 | 0.692 / 0.581 |
| 132 | 17403 | 0.569 / 0.693 | 0.569 / 0.683 | 0.571 / 0.677 | 0.666 / 0.614 | 0.682 / 0.608 | **0.689 / 0.598** |
| 151 | 5360 | 0.127 / 0.693 | 0.873 / 0.398 | 0.873 / 0.401 | 0.873 / 0.396 | 0.873 / 0.398 | 0.873 / 0.396 |
| 168 | 4680 | 0.461 / 0.693 | 0.539 / 0.690 | 0.608 / 0.644 | 0.675 / 0.604 | **0.733 / 0.570** | 0.723 / 0.564 |

Lectura:
- (a) hora × tipo de día casi no le gana a la base: 39 +1.7 pp de accuracy y −0.04 de logloss; 106, 107, 132, 151 y 50, nada. Única excepción real: 42 (acc 0.540 contra 0.503, logloss 0.833 contra 0.935), por servicios que solo corren en ciertas horas: en Nueva Pompeya de noche 42C no sale nunca (P 0.00, real 0.00), 42B casi no (0.07 contra real 0.08) y 42A sale el 92 %.
- (b) secuencia es lo que mueve la aguja en 39 (acc 0.372 → 0.668, logloss 1.093 → 0.776), 132 (0.569 → 0.666), 168 (0.539 → 0.675), 106 (0.603 → 0.651) y 50 (logloss 0.596 → 0.540 con acc igual). En 107, 151 y 42 el aporte es chico.
- El patrón de la 39 es una rotación casi fija. P(siguiente | anterior) para Barracas: tras A sale B (58 %) o C (32 %); tras B sale C (78 %); tras C sale A (52 %) o B (42 %). Repetir el mismo ramal es raro (5–10 %). Chacarita idéntico (A→B 57 %, B→C 70 %, C→A 52 %). Despacho mediano cada 3–4 min.
- (c) suma a (b) en 39, 168, 132, 42; cq suma un poco más con las cuotas (39 0.712, 50 0.517, 106 0.616, 132 0.598). Con 151 (87 % B) nada le gana a la base: no hay incertidumbre que reducir.
- Donde la mezcla de ramales es casi pareja (39, 168) la base freq no mejora a uniforme (logloss 1.093 contra 1.099; 0.690 contra 0.693) y es donde la secuencia más aporta.

## Calibración (modelo cq, test, deciles de P predicha por par viaje-ramal)
| P media | real (todas las líneas) | P media | real (39) | P media | real (168) |
|---|---|---|---|---|---|
| 0.04 | 0.05 | 0.02 | 0.03 | 0.09 | 0.16 |
| 0.12 | 0.13 | 0.04 | 0.05 | 0.20 | 0.22 |
| 0.20 | 0.19 | 0.07 | 0.07 | 0.30 | 0.22 |
| 0.29 | 0.29 | 0.11 | 0.12 | 0.38 | 0.31 |
| 0.38 | 0.37 | 0.16 | 0.15 | 0.46 | 0.48 |
| 0.47 | 0.47 | 0.25 | 0.31 | 0.54 | 0.52 |
| 0.57 | 0.58 | 0.42 | 0.43 | 0.62 | 0.69 |
| 0.67 | 0.66 | 0.62 | 0.57 | 0.71 | 0.78 |
| 0.76 | 0.78 | 0.76 | 0.75 | 0.80 | 0.78 |
| 0.88 | 0.87 | 0.88 | 0.86 | 0.92 | 0.85 |

ECE: todas 0.009, 39 0.019, 168 0.050 (n por línea más chico, 4680 viajes). La calibración global es muy buena. Dentro de la 39 y la 168 es razonable. La base freq también tiene ECE 0.010, porque calibrada no es informativa: lo valioso es la resolución (cuántas P alejadas de la mezcla).

Resolución: viajes en los que el prior da P(ramal más probable) ≥ 0.8 (y acierto real): 39 35 % de los viajes (0.853), 50 41 % (0.891), 168 31 % (0.829), 107 29 % (0.893), 151 58 % (0.889), 42 18 % (0.893), 132 15 % (0.827), 106 4 % (0.927). Con ≥ 0.6: 39 79 % (0.753), 50 78 % (0.789), 168 75 % (0.782), 132 70 % (0.745), 107 77 % (0.723), 106 65 % (0.716), 42 45 % (0.700).

## Traducción a producto
P(pasa por la parada del tramo exclusivo de R) para un coche de ramal desconocido que acaba de salir = P(ramal = R). Fuente: tabla "Traducción a producto" de `analisis_out.txt` (días hábiles de test). Ejemplos:
- 39, Chacarita, pico 7–9: el prior de hora da 0.33 / 0.33 / 0.34 (A/B/C), real 0.35 / 0.32 / 0.33. Sin secuencia, la 39 es 1/3 para cada una y no se gana nada.
- 39, con secuencia (cq): 35 % de las salidas tienen un ramal con P ≥ 0.8 y acierta el 85 %; el 79 % tiene P ≥ 0.6 y acierta el 75 %.
- 42 Nueva Pompeya, noche 21–23 hábil: P(42A) 0.93 (real 0.92), P(42B) 0.07 (0.08), P(42C) 0.00 (0.00). Esto sí sirve solo con hora × día.
- 151, Puente Saavedra: P(151A) 0.20 (pico) contra real 0.12 (n 1013) y 0.21 contra 0.13 (valle): el prior sobreestima 151A en test (cambio de mezcla entre train y test; 151A pesa 12–13 % en test y 20 % en train).
- 168 La Boca, noche: P(168) 0.75 contra real 0.61 (n 155): muestras chicas, diferencias de hasta 14 pp.

## Validación con la verdad de CuandoSubo (2026-09-23 a 10-03, `route_id_diag` → `ROUTE_AGENCY_MAP` del 2026-11-13 → `ramal_cuandosubo.json` → shape → ramal)
Las predicciones de test (con contexto de la etiqueta ex post) puntuadas contra el ramal de CuandoSubo, solo en viajes con `route_id` y ramal único resuelto:

| Línea | n con CS | Acuerdo ex post–CS | cq acc contra CS (contra ex post) | freq acc contra CS |
|---|---|---|---|---|
| 39 (Barracas + Chacarita) | 2444 | 0.94 | 0.665 (0.687) logloss 0.791 | 0.399 |
| 168 La Boca | 976 | 0.92 | 0.731 (0.752) logloss 0.559 | 0.551 |
| 132 Flores / Retiro | 1322 / 1028 | 0.94 / 0.91 | 0.684 / 0.623 | 0.542 / 0.557 |
| 107 CU | 343 | 0.97 | 0.691 | 0.685 |

Detalle 39 (acc / logloss contra CS): unif 0.226 / 1.099, freq 0.399 / 1.083, (a) 0.347 / 1.079, (b) 0.655 / 0.812, (c) 0.658 / 0.786, cq 0.665 / 0.791. 168: freq 0.551 / 0.688, (a) 0.629 / 0.650, (b) 0.681 / 0.621, (c) 0.741 / 0.578, cq 0.731 / 0.559.
La ganancia de la secuencia se mantiene con una etiqueta independiente del pipeline (caída de 2 pp en acc respecto de ex post). No es un artefacto del segmentador ni de geo3.
50, 106 y 42 no son interpretables con CuandoSubo: la tabla de `ramal_cuandosubo.json` solo resuelve un ramal de cada una (la freq "acierta" 0.99–1.0 por selección de muestra). 151 no tiene viajes con ramal único resuelto en esos días.

## Salvedades
- El contexto del prior (ramales de los despachos anteriores) son etiquetas ex post. En tiempo real, el ramal de un coche que salió hace 3–4 min también es desconocido hasta que pasa por un tramo exclusivo o llega el dato de CuandoSubo. Habría que encadenarlo: un coche adelante que se resuelve informa al de atrás. Esto no se midió. Por eso el resultado es el techo con contexto conocido, no un desempeño en producción.
- Los despachos con `start_unknown = 1` quedan fuera de la secuencia: en 42 (39 % desconocido) y 151 (23 %) la cadena tiene huecos (tratados como "sin dato" cuando el hueco > 90 min; huecos cortos no se detectan, el despacho anterior pasa a ser el siguiente conocido).
- 39: la etiqueta ex post del ramal A es la menos confiable (A no tiene tramo exclusivo); acá el acuerdo global ex post–CS es 0.94 en estos días. Cifra vigente de la 39 (`verdad_39/README.md`, mapeo verificado 2026-12-06): acuerdo 0,959 en 112 287 viajes; de los A según CS el ex post acierta 0,973, y de lo que el ex post llama A CS confirma 0,895. El 74 % de A de `ramal_persistencia_39` (3 días) es dato viejo, superado.
- En 107 el ramal B solo existe en un sentido; en 168 la cabecera de Puente Saavedra y la de San Isidro tienen un solo ramal (trivial). La "cabecera" es el origen del shape; coches con ramal conocido por cabecera distinta no están en la medición.
- Test de 30 días con feriado del 10-12 tratado como domingo; no hay ajuste fino de feriados ni de cambios de servicio. 151 muestra deriva train → test.
- Las medias por franja con n < 300 (noches) son ruidosas.

## Conclusión
Con el contexto de los despachos anteriores conocido, sí hay información útil: la 39 pasa de 0.37 a 0.70 de acierto (el patrón es una rotación A→B→C), la 168 de 0.54 a 0.72, la 132 de 0.57 a 0.69; los priors de hora × día solo importan en la 42. Está bien calibrado (ECE 0.009) y es utilizable como entrada de P(el coche pasa por la parada), con la condición de resolver el contexto en tiempo real (no medido).



---

## Segunda ronda (v3), 2026-11-27

Misma medición sobre las 48 líneas de la segunda ronda: las 36 líneas nuevas de train de `data/ml/v3/lines.json` (`new_lines`) y las 12 de control (`heldout`, marcadas con `*`). Las 12 originales de train de v3 (de las que 8 ya se midieron arriba) quedan fuera. Medición; no se tocó pipeline, app ni ARQUITECTURA.

### Método
- Idéntico al de la primera ronda: cabecera = origen del shape (`line_shapes/{N}.json`), ramal = `shortName` sin espacios, `start_unknown = 0`, cabeceras con ≥ 2 ramales observados, train 2026-07-20 a 09-14, test 09-15 a 10-14, mismos modelos e hiperparámetros por validación cruzada (`prior.py` importado tal cual). Viajes de `data/ml/v4/daily/` (v4 tiene las 48 líneas): 1 509 884 viajes, 1 160 188 con `start_unknown = 0`, 399 356 en test.
- Script nuevo: `ronda2.py` (arma `trips48.parquet`, corre todo, deja `result48.pkl`, `ronda2_out.txt`, `ronda2_lineas.csv`, `ronda2_cs.csv`). Correr desde `prediccion colectivos` con Python313.
- Se evaluaron las 62 cabeceras multi-ramal (todas pasan el mínimo de 150 viajes de train y 100 de test; no se omitió ninguna).
- Peso del problema = % de los despachos de test de la línea que salen de una cabecera multi-ramal. En el resto (cabeceras con un solo ramal) el ramal sale directo de la cabecera.

### Estructura y peso del problema
- 29 de las 48 líneas tienen al menos una cabecera multi-ramal (23 de las 36 nuevas, 6 de las 12 de control). Las otras 19 no tienen problema de ramal en cabecera: 1, 25, 41, 44, 65, 74, 76, 84, 102, 109, 123, 128, 184 tienen un solo ramal; 61, 87, 115, 118, 143 tienen 2 ramales pero cada uno sale de una cabecera distinta; 68 tiene 2 en el shape pero el ex post solo ve 1.
- Esas 29 líneas concentran 226 731 de los 399 356 despachos de test de las 48 (56,8 %). Pesos por línea en la tabla siguiente.
- Shapes / ramales y cabeceras multi-ramal (entre paréntesis, ramales que salen de ella): 4 (4/2; Lomas del Mirador 2), 7 (4/2; Retiro 2), 9 (6/3; Retiro 3, Villa Caraza 3), 20 (4/2; Cruce de Lomas, Retiro), 28 (18/9; Barrio Hernández 2, Ciudad Universitaria 4, La Noria 5, Retiro 4), 29 (6/4; La Boca, Olivos, Parque Sarmiento, 2 c/u), 33 (10/5; Ciudad Universitaria 4, San José 4), 34 (4/2; Liniers), 46 (4/2; La Boca, San Justo), 47 (4/2; Autódromo, Chacarita), 62 (2/2; Constitución), 85 (6/3; Balneario Quilmes 3, Ciudadela Norte 3), 88 (6/3; Once 2), 98 (14/7; Once 7, Quilmes 2, Villa España 2, Wilde 3), 110 (4/2; Facultad de Derecho, Villa Martelli), 113 (4/2; Barrancas de Belgrano, San Justo), 114 (6/3; Barrancas de Belgrano, Puente La Noria), 127 (4/2; San Cristóbal, Villa Hidalgo), 169 (6/3; Congreso y Cabildo, Remedios de Escalada), 180 (14/7; Caballito 4, Kilómetro 29 6, Puerto Madero 2), 188 (8/4; Cruce de Lomas 4, Plaza Italia 3), 194 (6/3; Once 3), 197 (16/8; Once 3, Retiro 4, Rotonda de Alpargatas 3, "Rotonda de Apargatas" 2), 12* (4/2; Palermo, Puente Pueyrredón), 15* (8/4; Benavidez 2, Pacheco 2, Puente Alsina 4), 21* (16/8; Fábrica Ford 3, La Noria 4, Liniers 4, Tigre 3), 64* (3/2; Barrancas de Belgrano), 100* (6/3; Lanús, Retiro), 181* (4/2; Boedo, Ramos Mejía).
- En la 197 el origen del shape tiene una errata en el dato ("Apargatas") que parte la cabecera de Rotonda de Alpargatas en dos; se dejó tal cual (misma definición de cabecera).

### Resultados en test (cq contra freq; accuracy / logloss), ordenado por Δlogloss × peso
Δll = logloss(freq) − logloss(cq) (positivo = cq mejor). Peso = % de despachos de test de la línea en cabecera multi-ramal. n = despachos de test en cabeceras multi-ramal. ECE de cq (entre paréntesis el de freq); P≥0,8 = % de despachos con P(ramal más probable) ≥ 0,8 y su acierto.

| Línea | n test | peso | freq acc / ll | (a) | (b) | (c) | cq | Δll cq vs freq | Δll × peso | ECE cq (freq) | P≥0,8: % / acierto |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 33 | 6879 | 63 % | 0.362 / 1.298 | 0.394 / 1.245 | 0.678 / 0.855 | 0.699 / 0.823 | 0.709 / 0.799 | +0.499 | +0.316 | 0.016 (0.003) | 45 % / 0.865 |
| 110 | 9704 | 100 % | 0.506 / 0.693 | 0.521 / 0.681 | 0.818 / 0.431 | 0.822 / 0.421 | 0.822 / 0.423 | +0.270 | +0.270 | 0.015 (0.004) | 83 % / 0.874 |
| 181* | 6483 | 100 % | 0.506 / 0.693 | 0.518 / 0.687 | 0.837 / 0.430 | 0.837 / 0.424 | 0.837 / 0.424 | +0.269 | +0.269 | 0.034 (0.004) | 83 % / 0.881 |
| 85 | 8449 | 100 % | 0.468 / 1.058 | 0.474 / 1.040 | 0.588 / 0.827 | 0.615 / 0.811 | 0.625 / 0.793 | +0.264 | +0.264 | 0.012 (0.005) | 20 % / 0.873 |
| 180 | 11231 | 84 % | 0.325 / 1.452 | 0.383 / 1.295 | 0.437 / 1.277 | 0.462 / 1.200 | 0.487 / 1.172 | +0.280 | +0.235 | 0.007 (0.007) | 10 % / 0.932 |
| 98 | 19746 | 100 % | 0.447 / 1.224 | 0.460 / 1.193 | 0.572 / 1.046 | 0.583 / 1.023 | 0.600 / 0.993 | +0.232 | +0.232 | 0.005 (0.002) | 29 % / 0.923 |
| 188 | 8538 | 92 % | 0.423 / 1.226 | 0.481 / 1.132 | 0.493 / 1.077 | 0.519 / 1.021 | 0.557 / 0.985 | +0.241 | +0.220 | 0.008 (0.003) | 6 % / 0.851 |
| 9 | 8875 | 100 % | 0.528 / 0.812 | 0.542 / 0.752 | 0.739 / 0.640 | 0.740 / 0.619 | 0.739 / 0.593 | +0.219 | +0.219 | 0.018 (0.010) | 41 % / 0.858 |
| 20 | 4926 | 100 % | 0.590 / 0.674 | 0.599 / 0.622 | 0.758 / 0.520 | 0.792 / 0.485 | 0.798 / 0.476 | +0.198 | +0.198 | 0.032 (0.011) | 56 % / 0.867 |
| 113 | 7007 | 100 % | 0.630 / 0.659 | 0.639 / 0.636 | 0.738 / 0.526 | 0.744 / 0.510 | 0.810 / 0.483 | +0.176 | +0.176 | 0.053 (0.009) | 51 % / 0.886 |
| 169 | 6343 | 100 % | 0.511 / 0.695 | 0.512 / 0.691 | 0.758 / 0.539 | 0.758 / 0.541 | 0.757 / 0.534 | +0.161 | +0.161 | 0.034 (0.022) | 56 % / 0.822 |
| 46 | 4485 | 100 % | 0.532 / 0.691 | 0.582 / 0.671 | 0.701 / 0.581 | 0.721 / 0.560 | 0.723 / 0.558 | +0.132 | +0.132 | 0.020 (0.019) | 27 % / 0.851 |
| 4 | 3303 | 54 % | 0.573 / 0.683 | 0.560 / 0.664 | 0.810 / 0.443 | 0.819 / 0.422 | 0.815 / 0.437 | +0.246 | +0.132 | 0.052 (0.018) | 80 % / 0.885 |
| 28 | 17096 | 77 % | 0.495 / 1.088 | 0.544 / 0.949 | 0.543 / 0.991 | 0.560 / 0.931 | 0.575 / 0.921 | +0.168 | +0.128 | 0.010 (0.005) | 24 % / 0.962 |
| 21* | 21029 | 93 % | 0.372 / 1.218 | 0.407 / 1.135 | 0.453 / 1.166 | 0.476 / 1.105 | 0.482 / 1.083 | +0.135 | +0.125 | 0.007 (0.004) | 3 % / 0.897 |
| 100* | 7009 | 70 % | 0.671 / 0.633 | 0.677 / 0.621 | 0.783 / 0.478 | 0.783 / 0.478 | 0.790 / 0.464 | +0.168 | +0.117 | 0.018 (0.008) | 45 % / 0.908 |
| 127 | 5604 | 100 % | 0.644 / 0.653 | 0.679 / 0.611 | 0.694 / 0.579 | 0.682 / 0.557 | 0.739 / 0.537 | +0.116 | +0.116 | 0.032 (0.029) | 44 % / 0.859 |
| 29 | 9709 | 100 % | 0.793 / 0.493 | 0.792 / 0.456 | 0.783 / 0.414 | 0.795 / 0.389 | 0.815 / 0.383 | +0.110 | +0.110 | 0.011 (0.018) | 61 % / 0.936 |
| 197 | 5478 | 64 % | 0.545 / 0.997 | 0.558 / 0.909 | 0.571 / 0.928 | 0.602 / 0.849 | 0.617 / 0.837 | +0.161 | +0.103 | 0.019 (0.011) | 19 % / 0.859 |
| 15* | 4967 | 100 % | 0.838 / 0.563 | 0.842 / 0.506 | 0.840 / 0.546 | 0.842 / 0.497 | 0.843 / 0.487 | +0.076 | +0.076 | 0.013 (0.012) | 56 % / 0.922 |
| 12* | 16553 | 100 % | 0.893 / 0.341 | 0.893 / 0.292 | 0.893 / 0.336 | 0.893 / 0.287 | 0.893 / 0.276 | +0.065 | +0.065 | 0.011 (0.007) | 78 % / 0.935 |
| 194 | 3655 | 74 % | 0.627 / 0.806 | 0.631 / 0.781 | 0.637 / 0.752 | 0.632 / 0.737 | 0.666 / 0.727 | +0.079 | +0.059 | 0.015 (0.005) | 22 % / 0.837 |
| 62 | 2728 | 100 % | 0.805 / 0.495 | 0.805 / 0.459 | 0.805 / 0.489 | 0.805 / 0.454 | 0.797 / 0.446 | +0.049 | +0.049 | 0.025 (0.022) | 54 % / 0.894 |
| 47 | 3423 | 100 % | 0.902 / 0.322 | 0.901 / 0.308 | 0.902 / 0.306 | 0.903 / 0.291 | 0.903 / 0.292 | +0.029 | +0.029 | 0.025 (0.017) | 92 % / 0.911 |
| 7 | 2549 | 51 % | 0.659 / 0.642 | 0.665 / 0.602 | 0.662 / 0.615 | 0.693 / 0.587 | 0.676 / 0.585 | +0.057 | +0.029 | 0.051 (0.011) | 28 % / 0.833 |
| 114 | 4193 | 80 % | 0.938 / 0.230 | 0.938 / 0.205 | 0.938 / 0.228 | 0.938 / 0.204 | 0.938 / 0.204 | +0.026 | +0.021 | 0.009 (0.004) | 96 % / 0.946 |
| 34 | 9773 | 72 % | 0.814 / 0.480 | 0.817 / 0.466 | 0.814 / 0.475 | 0.814 / 0.461 | 0.821 / 0.456 | +0.024 | +0.018 | 0.017 (0.008) | 67 % / 0.870 |
| 64* | 5382 | 51 % | 0.850 / 0.423 | 0.850 / 0.417 | 0.850 / 0.402 | 0.850 / 0.395 | 0.850 / 0.396 | +0.027 | +0.014 | 0.024 (0.012) | 73 % / 0.900 |
| 88 | 1614 | 100 % | 0.709 / 0.640 | 0.693 / 0.630 | 0.543 / 0.687 | 0.654 / 0.610 | 0.581 / 0.729 | -0.089 | -0.088 | 0.186 (0.132) | 50 % / 0.695 |


Agregado de las 29 líneas (226 731 despachos): accuracy unif 0.503, freq 0.579, (a) 0.598, (b) 0.679, (c) 0.691, cq 0.703; logloss unif 1.006, freq 0.847, (a) 0.794, (b) 0.725, (c) 0.691, cq 0.678.

Lectura:
- cq le gana a freq en 28 de 29 líneas. Δll ≥ 0.05 en 23, Δll ≥ 0.10 en 19 (mediana 0.16); Δacc ≥ 5 pp en 18, ≥ 10 pp en 15. La única línea donde pierde es la 88 (1 618 despachos; cabecera Once con 2 ramales, cq 0.581 / 0.729 contra 0.709 / 0.640 de freq: (b) sobreajusta).
- Las mayores mejoras: 33 (freq 0.362 → cq 0.709; logloss 1.298 → 0.799), 110 y 181* (0.506 → 0.822 y 0.837: rotación casi alternada de dos ramales con mezcla 50/50), 85 (0.468 → 0.625), 9 (0.528 → 0.739), 20 (0.590 → 0.798), 113 (0.630 → 0.810), 169 (0.511 → 0.757), 46 (0.532 → 0.723), 4 (0.573 → 0.815). En líneas con muchos ramales (180, 98, 188, 28, 197, 21*) la ganancia de logloss es grande (0.13–0.28) pero el acierto absoluto queda en 0.48–0.62: son 5–9 ramales y hay pocos P ≥ 0.8 (3–29 % de los despachos).
- Casi no hay ganancia (Δll < 0.05) donde la cabecera ya está dominada por un ramal (freq acc ≥ 0.80): 12*, 34, 47, 62, 64*, 114. No hay incertidumbre que reducir: son multi-ramal pero con problema chico. 15* (freq 0.838) y 7 (0.659) también quedan bajas (Δll 0.076 y 0.057).
- (a) hora × día aporta poco en todas; (b) secuencia explica casi todo el salto (igual que en la primera ronda). cq suma sobre (c) 0.01–0.03 de logloss en la mitad de las líneas.

Top 10 por Δll ponderado (acierto freq → cq): 33 (0.362 → 0.709), 110 (0.506 → 0.822), 181* (0.506 → 0.837), 85 (0.468 → 0.625), 180 (0.325 → 0.487), 98 (0.447 → 0.600), 188 (0.423 → 0.557), 9 (0.528 → 0.739), 20 (0.590 → 0.798), 113 (0.630 → 0.810).

### Calibración (cq, test, deciles de P por par viaje-ramal, 29 líneas)
| P media | real |
|---|---|
| 0.002 | 0.006 |
| 0.03 | 0.04 |
| 0.08 | 0.09 |
| 0.14 | 0.14 |
| 0.20 | 0.21 |
| 0.27 | 0.27 |
| 0.37 | 0.37 |
| 0.55 | 0.55 |
| 0.78 | 0.77 |
| 0.95 | 0.93 |

ECE global 0.006 (nuevas 0.006, control 0.007; freq 0.002). Por línea ECE ≤ 0.035 en 25 de 29; las peores: 88 (0.186, la línea donde cq pierde), 4 (0.052), 113 (0.053), 7 (0.051). Calibración muy buena; ligera sobreconfianza en el decil superior (0.95 prometido, 0.93 real).

Resolución: 43 % de los despachos tienen P(ramal más probable) ≥ 0,8 y aciertan 0.896; 67 % tienen P ≥ 0,6 y aciertan 0.827. Por línea, el acierto con P ≥ 0,8 está entre 0.82 y 0.96 en todas salvo la 88 (0.695).

### Validación contra CuandoSubo
No se puede en esta ronda. `proyectoconsola/public/config/ramal_cuandosubo.json` (tabla `route_id` de CuandoSubo → shape → ramal) solo tiene entradas de las líneas originales (26, 39, 42, 50, 92, 99, 106, 107, 108, 124, 132, 151, 168); ninguna de las 48 líneas de esta ronda está. `ronda2.py` incluye el cruce y sale vacío. Esta ronda se mide solo contra la etiqueta ex post (en la primera ronda el acuerdo ex post–CS era 0.91–0.97 y la ganancia de la secuencia bajaba ~2 pp contra CS).

### Salvedades
- Valen las de la primera ronda: el contexto (ramales de los despachos anteriores) son etiquetas ex post; en producción hay que encadenarlo y eso no se midió. Es el techo con contexto conocido.
- Sin verdad independiente en estas 48 líneas, la calidad de la etiqueta ex post en ramales sin tramo exclusivo es desconocida; en las de muchos ramales (21, 28, 98, 180, 197) shapes casi iguales pueden volver ruidosa la etiqueta, y la accuracy mezcla error de etiqueta con error de predicción.
- Cabeceras con hasta 7 ramales (98 Once): pocas observaciones por combinación de contexto; (b) retrocede a contexto corto.
- Pesos de test calculados sobre despachos con `start_unknown = 0`; líneas con mucho `start_unknown` pueden estar subrepresentadas.

### Conclusión de la segunda ronda
El patrón de la 39, la 168 y la 132 es general: en 28 de las 29 líneas con cabecera multi-ramal la secuencia de despachos mejora el logloss de freq (en 19, más de 0.10) y el acierto sube 5 pp o más en 18; falta ganancia solo donde un ramal ya domina la cabecera. El problema pesa: 57 % de los despachos de estas 48 líneas salen de una cabecera multi-ramal. Calibración muy buena (ECE 0.006). Siguen pendientes la validación independiente y el encadenado en tiempo real.



---

## Prior causal (2026-11-27)

Pregunta: el prior de arriba usa el ramal ex post de los despachos previos. ¿Cuánto queda si el contexto es solo lo que se sabe con pings ≤ t? Medición; no se entrenó nada del pipeline ni se tocó la app. Código en `causal/` (`eventos.py`, `modelo.py`, `evalua.py`), salidas crudas `causal/evalua_out.txt` y `causal/evalua_lineas.csv`. Se usan los shapes del export `path_v4_l1_s1` (= `backup_line_shapes_2026-11-26`), no los `line_shapes` actuales (la 132 y la 47 cambiaron el 2026-11-26).

### Definiciones causales
- **Líneas:** las 14 del replay de v4 con cabecera multi-ramal: 39, 168, 132, 106, 42, 33, 110, 181, 9, 20, 85, 180, 98, 188. Cabecera = origen del shape del export con ≥ 2 ramales (`short_name`) distintos; centro = media de los primeros puntos de sus shapes. Se omiten las cabeceras con < 150 salidas de train o < 100 de test (180 Puerto Madero, 20 Retiro, 42 Ciudad Universitaria, 85 Balneario Quilmes, 98 Quilmes). Quedan 28 cabeceras.
- **Salida de la cabecera (detectada con pings ≤ t):** un coche «sale» en el ping i cuando su distancia al centro de la cabecera pasa de ≤ 250 m (ping anterior) a > 250 m, con ≤ 10 min entre ambos pings y ≤ 2,5 km del centro, habiendo tenido un ping a ≤ 150 m en los 30 min previos y desde su salida anterior. La salida se conoce desde `det_ts` = hora de ese ping i. No usa el viaje ex post. De los despachos ex post con etiqueta y `start_unknown = 0` de las 28 cabeceras el detector encuentra el 92 % (85: 60 %, el resto 80–102 %; en la 180 sobran porque el origen del shape no siempre es la cabecera física).
- **Etiqueta ex post** de cada salida (solo para medir y entrenar): ramal del viaje ex post del mismo coche cuyo inicio cae entre 15 min antes y 1 min después de `det_ts` y cuyo shape sale de esa cabecera.
- **Ramal revelado:** primer ping desde la salida (hasta 100 min o la siguiente salida del coche) cuyos shapes compatibles (`geo_assign.compatible_shapes`: perp ≤ 45 m y ≤ mínimo de la línea + 20 m) y que salen de esa cabecera pertenecen a un solo ramal. Un previo con `reveal_ts` ≤ t entra al contexto con ese ramal; si no, es «desconocido». Compatibilidad calculada con el shape densificado a 2 m (error ≤ 1 m). El ramal revelado coincide con la etiqueta ex post en 92–99 % de las salidas reveladas (180: 80 %; sus ramales casi idénticos).
- **Contexto:** los 3 despachos previos de la cabecera a ≤ 90 min (secuencia, experto b) y los 6 previos (cuotas, experto q); hora × tipo de día (experto a). Tablas, hiperparámetros por validación cruzada por bloques de días y pesos del producto de expertos como en `prior.py` (modelo cq), train 2026-07-20 → 09-14, test 09-15 → 10-14 (128 433 salidas con etiqueta).
- **Consulta:** en t = `det_ts` del despacho + D, con D = 0, 120, 300, 600, 1200 y 2400 s; el contexto es lo que los previos revelaron hasta ese instante.
- **Modos para el previo no revelado** (se probaron los dos): `token` (ficha «desconocido»; tablas entrenadas con el mismo contexto causal para cada D) y `cadena` (tablas del techo; el previo no revelado entra con su propia P predicha, marginalizada, y las cuotas con conteos esperados).
- **Techo** = mismo detector de salidas con el ramal ex post de los previos (equivalente al informe: 39 acc 0,702 / logloss 0,716 contra 0,699 / 0,712).

### Resultados en test (acc / logloss; todas las cabeceras multi-ramal de la línea juntas; D = 300 s)

| Línea | n | freq | techo (ex post) | causal token | causal cadena |
|---|---|---|---|---|---|
| 39 | 14 425 | 0.370 / 1.093 | 0.702 / 0.716 | 0.540 / 0.905 | 0.536 / 0.914 |
| 168 | 3 760 | 0.545 / 0.689 | 0.668 / 0.608 | 0.608 / 0.639 | 0.607 / 0.642 |
| 132 | 16 789 | 0.550 / 0.775 | 0.701 / 0.629 | 0.635 / 0.680 | 0.609 / 0.713 |
| 106 | 10 040 | 0.609 / 0.669 | 0.700 / 0.578 | 0.711 / 0.573 | 0.699 / 0.583 |
| 42 | 5 337 | 0.493 / 0.940 | 0.589 / 0.831 | 0.561 / 0.837 | 0.566 / 0.827 |
| 33 | 6 828 | 0.360 / 1.301 | 0.662 / 0.885 | 0.388 / 1.249 | 0.409 / 1.232 |
| 110 | 8 576 | 0.508 / 0.693 | 0.841 / 0.404 | 0.650 / 0.602 | 0.654 / 0.605 |
| 181 | 6 299 | 0.507 / 0.693 | 0.856 / 0.402 | 0.628 / 0.635 | 0.593 / 0.652 |
| 9 | 8 550 | 0.529 / 0.813 | 0.769 / 0.540 | 0.647 / 0.673 | 0.627 / 0.692 |
| 20 | 4 751 | 0.594 / 0.673 | 0.781 / 0.488 | 0.712 / 0.542 | 0.690 / 0.562 |
| 85 | 5 031 | 0.542 / 0.998 | 0.682 / 0.725 | 0.555 / 0.959 | 0.553 / 0.960 |
| 180 | 11 482 | 0.325 / 1.447 | 0.475 / 1.169 | 0.387 / 1.285 | 0.377 / 1.290 |
| 98 | 18 144 | 0.431 / 1.263 | 0.578 / 1.042 | 0.487 / 1.183 | 0.468 / 1.204 |
| 188 | 8 421 | 0.423 / 1.226 | 0.554 / 0.992 | 0.518 / 1.068 | 0.497 / 1.088 |
| **Todas** | 128 433 | 0.472 / 0.991 | 0.670 / 0.753 | **0.564 / 0.881** | 0.552 / 0.894 |

Agregado por D (acc / logloss; freq 0.472 / 0.991, techo 0.670 / 0.753):

| D (s) | token | cadena |
|---|---|---|
| 0 | 0.538 / 0.907 | 0.524 / 0.919 |
| 300 | 0.564 / 0.881 | 0.552 / 0.894 |
| 1200 | 0.581 / 0.858 | 0.568 / 0.873 |

- **Cuánto del techo queda:** a D = 300 s el prior causal recupera el 46 % de la ganancia de acierto y de logloss del techo sobre la base de frecuencias (D = 1200 s: 55–56 %). En la 39: 0.370 → 0.540 (techo 0.702); 132: 0.550 → 0.635 (0.701); 168: 0.545 → 0.608 (0.668); 106 y 20 casi llegan al techo (0.711 contra 0.700; 0.712 contra 0.781).
- **Token contra cadena:** `token` gana en logloss en el agregado (0.881 contra 0.894 a D = 300) y en 10 de 14 líneas; en el subconjunto en que el propio coche aún no reveló su ramal (el que importa en el replay) quedan iguales (0.952 / 0.948). Se usa `token` como principal y se prueba `cadena` en el replay.
- **No sirve donde el ramal no se revela:** 33 (los cuatro ramales comparten shape en el mismo trazado: nunca se reduce a uno) queda en 0.388 contra 0.662 del techo, y 85 y 180 casi no mejoran (0.555, 0.387). En la 168, 98 y 181 el ramal se revela recién tras 20–60 min (la troncal compartida es larga): con D = 300 s casi ningún previo está revelado y el prior se parece a hora × día.
- **Revelación del propio coche** (% de salidas con ramal revelado a det + D): 106 85 % a 2 min, 99 % a 5 min; 110 46 % (el resto nunca: ramales con trazado igual); 39 11 % a 5 min, 41 % a 10 min, 55 % a 40 min; 132 27 % a 5 min; 98 9 % a 10 min, 51 % a 40 min; 33, 168 y 180 casi nunca en 40 min. Detalle por línea en `causal/evalua_out.txt`.
- **Calibración** (deciles de P por par salida-ramal, D = 300 s): ECE techo 0,009, token 0,004, cadena 0,005. Resolución: P ≥ 0,8 en el 33 % de las salidas con acierto 0,870 (techo); 12,7 % con acierto 0,865 (token); P ≥ 0,6: 65 % con 0,779 (techo) y 42 % con 0,746 (token). El prior causal queda bien calibrado pero con menos resolución (menos P altas).

### Salvedades
- Es la misma muestra de eventos con etiqueta ex post: el acierto absoluto incluye error de etiqueta (180, 168: acuerdo revelado/ex post 80 y 93 %).
- El detector de salidas pierde ~8 % de los despachos ex post (85: 40 %) y no hay verdad independiente (CuandoSubo) para estas líneas.
- La revelación usa shapes de la cabecera: asume que el coche acaba de salir de ella. Los umbrales del detector (150/250 m, 30 min) no se ajustaron por línea.
- El contexto de los previos usa la hora de revelación con los pings de la grabación (30 s de intervalo); en producción sería la misma señal con el historial de 20 min de la app.

## Etapa 2 (2026-12-01; re-corrida con recorridos G1 el 2026-12-06)

Ramales y cabeceras con los recorridos vigentes en los días medidos (G1, proyectoconsola 89bdc9c, `SH` de `load.py`); la versión del 2026-12-01 los tomaba de los `line_shapes` del 2026-11-26 (G2, sin 47C/47NO ni 132ME: sus viajes quedaban sin ramal). Cambia sobre todo la 47 (5 691 despachos de test contra 3 423; freq 0,32 → 1,08 de logloss). Las conclusiones no cambian.

Pregunta: ¿cuánto sube el techo (contexto con ramal ex post conocido) al darle más contexto al prior de cabecera? Script `etapa2.py` (usa `prior.py` sin cambios; salidas `etapa2_grupos.csv`, `etapa2_lineas.csv`, `etapa2_curvas.csv`, `etapa2_out.txt`; agregación en `etapa2_analisis.py`). Alcance: las 29 líneas con cabecera multi-ramal de las 48 (62 cabeceras, 228 999 despachos de test). Las 129 no se corrieron (no hace falta para el veredicto; queda pendiente). Train 2026-07-20→09-14, test 09-15→10-14; hiperparámetros por validación cruzada por bloques de días (6 bloques) como antes.

Método: producto de expertos (hora×día, secuencia, cuotas) con pesos ajustados fuera de bolsa, igual que `cq`. El experto de secuencia nuevo es una regresión softmax con one-hot de los L lags previos + interacción lag1×lag2 (L2 por CV), para poder llegar a 12 lags. Un despacho previo solo cuenta si salió a ≤ W del actual. Cuotas = conteos de ramales en la ventana W (todos los despachos de W; la base son los últimos 6 en 90 min). La referencia con n-gramas del `cq` original sale 0,698 / 0,686.

Agregado (acc / logloss; freq = 0,574 / 0,860):

| L (W = 90 min) | 1 | 2 | 3 | 4 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|
| modelo completo | 0,671 / 0,721 | 0,690 / 0,698 | 0,695 / 0,690 | 0,697 / 0,688 | 0,701 / 0,684 | 0,701 / 0,683 | 0,702 / 0,682 |
| solo secuencia | 0,645 / 0,778 | 0,665 / 0,752 | 0,673 / 0,740 | 0,678 / 0,733 | 0,685 / 0,723 | 0,687 / 0,718 | 0,688 / 0,714 |

| Ventana W | 30 min | 90 min | 3 h | 6 h | 24 h |
|---|---|---|---|---|---|
| secuencia L=3 (cuotas base) | 0,695 / 0,690 | 0,695 / 0,690 | 0,694 / 0,690 | 0,694 / 0,691 | 0,694 / 0,692 |
| secuencia L=12 (cuotas base) | 0,699 / 0,684 | 0,702 / 0,682 | 0,702 / 0,682 | 0,700 / 0,683 | 0,700 / 0,683 |
| cuotas en W (secuencia L=3, 90 min) | 0,695 / 0,690 | 0,694 / 0,693 | 0,693 / 0,695 | 0,693 / 0,696 | 0,692 / 0,695 |
| ambos en W, L=3 | 0,695 / 0,690 | 0,694 / 0,693 | 0,692 / 0,695 | 0,691 / 0,697 | 0,691 / 0,697 |
| ambos en W, L=12 | 0,699 / 0,684 | 0,702 / 0,683 | 0,701 / 0,683 | 0,699 / 0,686 | 0,698 / 0,687 |

Hora × día (L=3, 90 min): estática 0,695 / 0,690; por día de la semana 0,695 / 0,694; con los 1 / 2 / 4 días previos del mismo tipo sobre la estática 0,696 / 0,689, 0,697 / 0,688 y 0,697 / 0,688. Con contexto largo (L=12, 24 h): estática 0,698 / 0,687; r4 0,699 / 0,684.

Contexto mínimo para el 95 % de la ganancia máxima de logloss sobre freq (máx. 0,178 en el eje L): L = 3 en el agregado del modelo completo (L = 8 si se mide solo el experto de secuencia). Por línea (28 con ganancia): L = 2 en 9, L = 3 en 4, L = 4 en 6, L = 6 en 7, L = 12 en 1, L = 1 en 1. En ventana el mínimo es 30 min en el agregado y en 18 a 28 de 29 líneas según el eje (las diferencias entre 30 min y 3 h son < 0,001). Detalle por línea y eje en `etapa2_lineas.csv`.

Por línea, 24 h (L=12, cuotas 24 h) contra la base de 90 min (L=3, últimos 6): el logloss mejora ≥ 0,005 en 10 de 29 líneas (hasta 0,043 en la 47, 0,031 en la 4, 0,016 en la 98) y empeora ≥ 0,005 en 2 (21 y 34); agregado 0,687 contra 0,690. Casi toda esa mejora viene de pasar de L = 3 a L = 12, no de la ventana: con L=12, 90 min da 0,6823 y 24 h 0,6831.

Veredicto: ventana larga no; alcanza 90 min (incluso 30 min). Las cuotas en 6 h o 24 h empeoran el logloss (0,690 → 0,696) porque diluyen la señal reciente. El techo extra por más contexto es chico: de L = 3 a L = 12 el modelo completo suma +0,007 de acc y −0,008 de logloss (sobre una ganancia total de 0,13 y 0,18 contra freq); casi todo el valor está en los primeros 2–4 despachos. Para el prior causal (etapa 3) conviene L = 3–4 y 90 min; más lags solo ayudan en pocas líneas y, en causal, exigen que cada previo ya esté revelado, que es lo escaso. Salvedad: el experto de secuencia por regresión no es idéntico a los n-gramas del original.

## Etapa 2b (2026-12-01; re-corrida con recorridos G1 el 2026-12-06): granularidad temporal del prior (etiquetas ex post)

Misma corrección de recorridos que la etapa 2. La tabla agregada es la de G1; los puntos 1–4 conservan las cifras por línea y por celda de la versión con G2 (las salidas `etapa2b_*.csv` y `etapa2b_out.txt` ya son de G1); las conclusiones no cambian.

Script `etapa2b.py` (+ `etapa2b_analisis.py`); salidas `etapa2b_grupos.csv`, `etapa2b_lineas.csv`, `etapa2b_celdas.csv`, `etapa2b_deriva.csv`, `etapa2b_out.txt`. Mismas 62 cabeceras de 29 líneas y mismo corte. Expertos nuevos: mezcla de ramales de los últimos 7 / 14 / 28 / 56 días o con decaimiento exponencial (vida media 7 / 14 / 28 días) sin hora; hora × día de la semana (tabla de train); hora × mismo día de las k = 1 / 2 / 4 semanas previas sobre la hora × tipo (retroceso). Todos causales (solo días < d). Se sumaron al `cq` por producto de expertos. Origen móvil: freq, hora × día y cq reajustados cada día de test con todo lo sabido hasta d − 1 (hiperparámetros y pesos del corte fijo).

Agregado (n = 228 999):

| Modelo | acc | logloss | mejora sobre freq | sobre cq |
|---|---|---|---|---|
| freq (tabla fija de train) | 0,574 | 0,8601 | 0 | |
| freq con origen móvil | 0,574 | 0,8599 | +0,0002 | |
| mejor mezcla temporal (W56) | 0,574 | 0,8597 | +0,0004 | |
| hora × tipo (a) | 0,592 | 0,8066 | +0,054 | |
| a con origen móvil | 0,594 | 0,8048 | +0,055 | |
| hora × día de la semana | 0,592 | 0,8073 | +0,053 | |
| hora × mismo día, 2 semanas previas | 0,593 | 0,8062 | +0,054 | |
| cq | 0,700 | 0,6855 | +0,175 | 0 |
| cq con origen móvil | 0,702 | 0,6806 | +0,180 | +0,0050 |
| cq + mezcla (W56, E14 o E28) | 0,700 | 0,6839 | +0,176 | +0,0017 |
| cq + día de la semana | 0,700 | 0,6856 | +0,175 | −0,0001 |
| cq + mismo día de semanas previas | 0,700 | 0,6851 | +0,175 | +0,0004 |

1. Día específico: el día de la semana no le gana al tipo de día (hábil / sábado / domingo): −0,0007 contra hora × tipo y −0,0001 sobre cq. «Mismo día de las semanas previas» da +0,0002 a +0,0004 sobre `a` y +0,0004 sobre cq. Observaciones por celda en train (mediana entre cabeceras, 46 días ≈ 6,5 semanas): 36 despachos por celda (día de la semana, hora) contra 28 por (tipo, hora), cuartiles 27–51 y 22–41; el 11 % de las celdas por día de la semana tiene < 10 despachos (10 % las de tipo). Por línea el día de la semana rinde algo solo en la 7 (+0,0115 contra `a`), 46 (+0,003) y 197 (+0,003).
2. Frecuencia de la mezcla por ventana: ninguna ventana (7–56 días, exponencial) le gana a la tabla fija en el agregado (±0,0007 de logloss); 1 línea de 29 con ≥ 0,01 (la 88, +0,03) y ninguna con ≥ 0,03 fuera de ella. La mezcla por cabecera es estable; la excepción es 88 Once (TV train–test 0,132; 88LxA 58 % en train y 71 % en test; salto el 21-09). Sumada a cq da +0,0017 agregado; la mejor adición por línea sube ≥ 0,01 en 3 de 29 (4: +0,016, 169: +0,012, 7: +0,014).
3. Origen móvil: lo único que rinde en 2b: +0,0048 de logloss y +0,0025 de acc sobre cq, mejora ≥ 0,005 en 10 de 29 líneas y no empeora ninguna en ≥ 0,005. Es la actualización continua de las tablas (hora × día y n-gramas) lo que ayuda, no una mezcla reciente. En la 88 la mejora es 0,111 (0,7285 → 0,6176): el corte fijo derivó. La 151 (el caso citado de deriva, A 20 % en train y 12–13 % en test) no está en estas 48 líneas y no se midió aquí.
4. Feriados: el único feriado de test es el 12-10 (4 225 despachos, 1,9 %). Un tipo de día propio, con la tabla de un solo feriado de train (17-08) y retroceso al domingo, mejora hora × día ese día de 0,6594 a 0,6540 (acc 0,643 → 0,648) y no mueve el agregado (+0,0000). Con 2 feriados en 3 meses no hay datos para un tipo propio; tratarlo como domingo alcanza. Saltos de mezcla (cambio de medias diarias con ≥ 7 días a cada lado): ≥ 0,10 en 6 de 62 cabeceras, ≥ 0,20 en 1; TV train→test ≥ 0,05 solo en 88 Once. Detalle en `etapa2b_deriva.csv`.

Tabla por línea de qué granularidad rinde más: `etapa2b_lineas.csv` (mejor mezcla: W56 en 9 líneas, W14 en 6, W7 en 6; mejor día previo: 4 semanas en 11, 2 en 10; casi todas con ganancia < 0,01). Veredicto: la granularidad temporal fina no rinde; mezcla por ventana, día de la semana y feriado propio se descartan. Lo único consistente es el origen móvil (+0,005 de logloss sobre cq, igual con G1), que en producción equivale a recalcular las tablas cada día o semana. Pendiente: las 129 líneas y las 8 originales (151, 168).

---

## Etapa 1 (2026-12-01)

Prior causal extendido a las 78 líneas con cabecera multi-ramal de la etapa 0 (`etapa0_lineas.csv`; 129 líneas del export `path_v4_l1_s1`: 51 `unico`, 4 `separable`, 74 `compartido`). `unico` = ninguna cabecera de la que salga más de un ramal (incluye líneas con 2 ramales en cabeceras distintas); no es el conjunto «un recorrido» de la capa 1 (`vara_capa1/INFORME.md`: 42 líneas con `n_ramales` = 1). Medición; no se entrenó nada del pipeline ni se tocó la app.

### Qué se corrió
- Código: `causal/eventos.py`, `modelo.py`, `evalua.py` ahora reciben `--lines` (lista o `etapa0`) y `--out`; sin argumentos hacen lo de antes (14 líneas, mismas carpetas). `modelo.py` suma `--workers` (por cabecera) y `--no-cadena`. Nuevo `causal/resumen_etapa1.py`. Reglas de red: `geo_assign`/`label_map` importadas de `red` 0.2.0, sin copias.
- Mismos días y parámetros que la sección anterior: train 2026-07-20 → 09-14, test 09-15 → 10-14, D = 0, 120, 300, 600, 1200, 2400 s, modo `token` (`cadena` no se corrió: lenta y no ganaba). Salidas: `data/ml/replay/prior/etapa1/` (eventos, `P_eventos.parquet`, `res_*.pkl`), `causal/evalua_out_etapa1.txt`, `causal/evalua_lineas_etapa1.csv`, `causal/etapa1_resumen.csv` / `.txt`.
- Datos: solo hay grabación para 71 de los días del período (los mismos de la corrida de 14 líneas; faltan 07-25 a 07-27 y otros). Las 78 líneas tienen datos. 162 cabeceras evaluadas (se omiten dos cabeceras de la 164, Once y Rotonda El Vapor, por < 150 salidas de train o < 100 de test); 576778 salidas de test con etiqueta ex post. Las 14 líneas de la sección anterior dan las mismas cifras.
- Nivel de la etapa 0: divergencia = distancia a lo largo del shape hasta el primer tramo de ≥ 100 m a > 45 m del otro ramal; `separable` = el peor par diverge a ≤ 5 km, `compartido` = más. Solo 106, 62, 64 y 107 son `separable`; el resto diverge a 6–108 km (mediana 18 km).

### Resultado agregado (78 líneas, ponderado por salidas de test; acc / logloss)

| D (s) | freq | techo | causal token | % del techo recuperado (logloss / acc) | revelación del propio coche a det + D | líneas con causal ≥ 0,05 mejor que freq (logloss) | ≥ 0,10 |
|---|---|---|---|---|---|---|---|
| 0 | 0.596 / 0.794 | 0.717 / 0.630 | 0.635 / 0.723 | 43 % / 33 % | 5 % | **44 de 78** | 20 |
| 120 | 0.596 / 0.794 | 0.717 / 0.630 | 0.639 / 0.719 | 46 % / 36 % | 8 % | **44 de 78** | 22 |
| 300 | 0.596 / 0.794 | 0.717 / 0.630 | 0.645 / 0.713 | 49 % / 40 % | 13 % (vale 12,2 %, ver abajo) | **48 de 78** | 23 |
| 600 | 0.596 / 0.794 | 0.717 / 0.630 | 0.651 / 0.705 | 54 % / 45 % | 17 % | **48 de 78** | 27 |
| 1200 | 0.596 / 0.794 | 0.717 / 0.630 | 0.659 / 0.695 | 60 % / 52 % | 26 % | **52 de 78** | 33 |
| 2400 | 0.596 / 0.794 | 0.717 / 0.630 | 0.676 / 0.678 | 71 % / 66 % | 41 % | **59 de 78** | 40 |

El techo (ex post) le gana a freq por ≥ 0,05 de logloss en 65 de las 78 líneas: en las otras 13 no hay problema que resolver (un ramal domina la cabecera; 68, 88, 151 y 163 son degeneradas: el ex post ve un solo ramal o el techo pierde contra freq). De esas 65, el causal le gana por ≥ 0,05 en 48 a D = 300 s (mediana de recuperación del techo 0,58).
Por nivel (D = 300): `separable` 2 de 4 (106 y 107; 62 y 64 casi no tienen problema: freq ya 0,80 y 0,86); `compartido` 46 de 74. Por cantidad de ramales de la cabecera mayor: 2 ramales 20 de 45, 3 ramales 8 de 13, 4 o más 20 de 20 (donde hay más para ganar).
Con D = 2400 s el causal le gana a freq en 59 líneas: las 11 que se suman respecto de D = 300 (50, 51, 78, 85, 100, 101, 113, 150, 164, 179, 185) son de ramal que se revela tarde (troncal compartida larga); para ellas el prior causal solo sirve para coches ya avanzados, no recién salidos.
La revelación del propio coche es lenta: solo 12,2 % de las salidas tiene el ramal revelado a 5 min (cifra de `../ramal_bayes/INFORME.md`, regla dura; este texto decía 12 % y la tabla 13 %, corregido 2026-12-06) y 41 % a 40 min (D = 2400 s); 70 % se revela alguna vez en la ventana de 100 min. Con revelación ≥ 50 % a 5 min: 24, 105, 95, 106, 62, 161, 64 y la 88 (degenerada). 8 líneas no revelan casi nunca (< 30 %: 31, 33, 47, 15, 59, 160, 114, 68).

### Tabla por línea (D = 300 s; acc / logloss; n = salidas de test; rec = fracción de la ganancia de logloss del techo recuperada; rev = % de coches con ramal propio revelado a 5 min / alguna vez)

| Línea | nivel | ramales | n | freq | techo | causal | rec logloss | Δll causal vs freq | rev 5 min / alguna vez |
|---|---|---|---|---|---|---|---|---|---|
| 4 | compartido | 2 | 3152 | 0.572 / 0.683 | 0.812 / 0.452 | 0.554 / 0.666 | 0.07 | +0.017 | 0 % / 95 % |
| 7 | compartido | 2 | 2276 | 0.654 / 0.645 | 0.688 / 0.591 | 0.656 / 0.612 | 0.60 | +0.033 | 0 % / 97 % |
| 8 | compartido | 2 | 4150 | 0.664 / 0.635 | 0.711 / 0.552 | 0.678 / 0.582 | 0.63 | +0.052 | 0 % / 92 % |
| 9 | compartido | 3 | 8550 | 0.529 / 0.813 | 0.769 / 0.540 | 0.647 / 0.673 | 0.51 | +0.139 | 10 % / 57 % |
| 12 | compartido | 2 | 16193 | 0.894 / 0.338 | 0.894 / 0.270 | 0.894 / 0.278 | 0.87 | +0.060 | 37 % / 57 % |
| 15 | compartido | 4 | 4834 | 0.835 / 0.570 | 0.838 / 0.488 | 0.838 / 0.509 | 0.75 | +0.061 | 0 % / 10 % |
| 20 | compartido | 2 | 4751 | 0.594 / 0.673 | 0.781 / 0.488 | 0.712 / 0.542 | 0.71 | +0.130 | 47 % / 93 % |
| 21 | compartido | 4 | 18434 | 0.394 / 1.199 | 0.502 / 1.059 | 0.420 / 1.113 | 0.61 | +0.085 | 4 % / 81 % |
| 24 | compartido | 2 | 9541 | 0.527 / 0.692 | 0.813 / 0.444 | 0.696 / 0.537 | 0.62 | +0.155 | 50 % / 81 % |
| 28 | compartido | 5 | 15710 | 0.432 / 1.203 | 0.504 / 1.037 | 0.477 / 1.063 | 0.84 | +0.140 | 24 % / 80 % |
| 29 | compartido | 2 | 9135 | 0.798 / 0.486 | 0.813 / 0.385 | 0.799 / 0.448 | 0.37 | +0.038 | 0 % / 93 % |
| 31 | compartido | 4 | 12895 | 0.471 / 1.286 | 0.537 / 1.077 | 0.479 / 1.135 | 0.72 | +0.151 | 0 % / 0 % |
| 33 | compartido | 4 | 6828 | 0.360 / 1.301 | 0.662 / 0.885 | 0.388 / 1.249 | 0.12 | +0.051 | 0 % / 0 % |
| 34 | compartido | 2 | 9113 | 0.807 / 0.490 | 0.818 / 0.460 | 0.811 / 0.475 | 0.50 | +0.015 | 0 % / 37 % |
| 37 | compartido | 3 | 9077 | 0.755 / 0.640 | 0.778 / 0.485 | 0.768 / 0.606 | 0.22 | +0.034 | 20 % / 76 % |
| 39 | compartido | 3 | 14425 | 0.370 / 1.093 | 0.702 / 0.716 | 0.540 / 0.905 | 0.50 | +0.188 | 11 % / 83 % |
| 42 | compartido | 3 | 5337 | 0.493 / 0.940 | 0.589 / 0.831 | 0.561 / 0.837 | 0.94 | +0.103 | 19 % / 54 % |
| 45 | compartido | 2 | 5113 | 0.624 / 0.663 | 0.730 / 0.492 | 0.647 / 0.531 | 0.77 | +0.132 | 0 % / 99 % |
| 46 | compartido | 2 | 4132 | 0.532 / 0.691 | 0.713 / 0.562 | 0.584 / 0.665 | 0.20 | +0.026 | 0 % / 97 % |
| 47 | compartido | 4 | 5503 | 0.548 / 1.073 | 0.689 / 0.771 | 0.570 / 1.013 | 0.20 | +0.060 | 0 % / 0 % |
| 50 | compartido | 2 | 8843 | 0.714 / 0.599 | 0.744 / 0.506 | 0.711 / 0.572 | 0.29 | +0.027 | 0 % / 98 % |
| 51 | compartido | 2 | 1059 | 0.512 / 0.693 | 0.810 / 0.417 | 0.573 / 0.657 | 0.13 | +0.037 | 0 % / 95 % |
| 55 | compartido | 2 | 5375 | 0.575 / 0.676 | 0.654 / 0.601 | 0.655 / 0.603 | 0.97 | +0.073 | 2 % / 80 % |
| 57 | compartido | 6 | 2833 | 0.472 / 1.075 | 0.581 / 0.960 | 0.552 / 0.974 | 0.88 | +0.101 | 0 % / 92 % |
| 59 | compartido | 5 | 13420 | 0.471 / 1.003 | 0.741 / 0.671 | 0.471 / 0.903 | 0.30 | +0.100 | 0 % / 10 % |
| 60 | compartido | 5 | 28151 | 0.479 / 1.217 | 0.512 / 1.101 | 0.488 / 1.160 | 0.49 | +0.056 | 4 % / 43 % |
| 62 | separable | 2 | 2703 | 0.798 / 0.505 | 0.793 / 0.452 | 0.790 / 0.435 | 1.30 | +0.070 | 91 % / 99 % |
| 63 | compartido | 2 | 7541 | 0.525 / 0.692 | 0.787 / 0.458 | 0.701 / 0.502 | 0.81 | +0.190 | 1 % / 82 % |
| 64 | separable | 2 | 5180 | 0.855 / 0.414 | 0.854 / 0.387 | 0.853 / 0.378 | 1.33 | +0.037 | 54 % / 98 % |
| 68 | compartido | 2 | 20019 | 1.000 / 0.000 | 1.000 / 0.000 | 1.000 / 0.000 | — | +0.000 | 0 % / 0 % |
| 71 | compartido | 3 | 10590 | 0.489 / 1.031 | 0.695 / 0.730 | 0.534 / 0.972 | 0.20 | +0.060 | 1 % / 65 % |
| 78 | compartido | 2 | 4618 | 0.528 / 0.692 | 0.783 / 0.514 | 0.535 / 0.681 | 0.06 | +0.010 | 0 % / 94 % |
| 80 | compartido | 2 | 8783 | 0.510 / 0.693 | 0.737 / 0.531 | 0.621 / 0.619 | 0.45 | +0.074 | 0 % / 84 % |
| 85 | compartido | 3 | 5031 | 0.542 / 0.998 | 0.682 / 0.725 | 0.555 / 0.959 | 0.14 | +0.039 | 0 % / 60 % |
| 86 | compartido | 6 | 3944 | 0.414 / 1.295 | 0.542 / 1.037 | 0.513 / 1.075 | 0.85 | +0.220 | 0 % / 69 % |
| 88 | compartido | 2 | 1585 | 0.709 / 0.641 | 0.597 / 0.707 | 0.591 / 0.702 | — | -0.061 | 100 % / 100 % |
| 91 | compartido | 2 | 3771 | 0.883 / 0.332 | 0.925 / 0.144 | 0.922 / 0.154 | 0.95 | +0.178 | 0 % / 80 % |
| 93 | compartido | 2 | 2801 | 0.630 / 0.638 | 0.741 / 0.513 | 0.744 / 0.515 | 0.98 | +0.123 | 44 % / 59 % |
| 95 | compartido | 2 | 8411 | 0.574 / 0.680 | 0.814 / 0.450 | 0.692 / 0.571 | 0.47 | +0.108 | 56 % / 98 % |
| 96 | compartido | 8 | 7569 | 0.605 / 0.933 | 0.708 / 0.731 | 0.637 / 0.809 | 0.61 | +0.124 | 7 % / 82 % |
| 98 | compartido | 7 | 18144 | 0.431 / 1.263 | 0.578 / 1.042 | 0.487 / 1.183 | 0.36 | +0.080 | 0 % / 96 % |
| 100 | compartido | 2 | 7260 | 0.671 / 0.633 | 0.747 / 0.509 | 0.700 / 0.597 | 0.29 | +0.036 | 0 % / 73 % |
| 101 | compartido | 2 | 5021 | 0.642 / 0.652 | 0.726 / 0.522 | 0.663 / 0.629 | 0.18 | +0.023 | 0 % / 98 % |
| 105 | compartido | 2 | 8870 | 0.510 / 0.693 | 0.836 / 0.448 | 0.698 / 0.552 | 0.58 | +0.141 | 51 % / 97 % |
| 106 | separable | 2 | 10040 | 0.609 / 0.669 | 0.700 / 0.578 | 0.711 / 0.573 | 1.06 | +0.096 | 99 % / 100 % |
| 107 | separable | 2 | 3168 | 0.693 / 0.618 | 0.692 / 0.595 | 0.684 / 0.577 | 1.74 | +0.041 | 48 % / 85 % |
| 110 | compartido | 2 | 8576 | 0.508 / 0.693 | 0.841 / 0.404 | 0.650 / 0.602 | 0.32 | +0.091 | 46 % / 99 % |
| 113 | compartido | 2 | 7050 | 0.630 / 0.659 | 0.813 / 0.466 | 0.666 / 0.621 | 0.19 | +0.037 | 0 % / 94 % |
| 114 | compartido | 2 | 4296 | 0.939 / 0.226 | 0.939 / 0.197 | 0.939 / 0.198 | 0.96 | +0.028 | 0 % / 6 % |
| 117 | compartido | 2 | 5759 | 0.740 / 0.563 | 0.750 / 0.520 | 0.745 / 0.525 | 0.89 | +0.038 | 0 % / 70 % |
| 126 | compartido | 4 | 9620 | 0.753 / 0.539 | 0.804 / 0.438 | 0.758 / 0.465 | 0.73 | +0.074 | 0 % / 57 % |
| 127 | compartido | 2 | 5070 | 0.645 / 0.652 | 0.741 / 0.529 | 0.687 / 0.600 | 0.42 | +0.053 | 0 % / 90 % |
| 129 | compartido | 4 | 5742 | 0.596 / 0.865 | 0.689 / 0.665 | 0.639 / 0.735 | 0.65 | +0.130 | 0 % / 49 % |
| 130 | compartido | 3 | 7702 | 0.623 / 0.804 | 0.667 / 0.635 | 0.642 / 0.696 | 0.64 | +0.108 | 16 % / 97 % |
| 132 | compartido | 3 | 16789 | 0.550 / 0.775 | 0.701 / 0.629 | 0.635 / 0.680 | 0.65 | +0.096 | 27 % / 73 % |
| 145 | compartido | 3 | 3242 | 0.535 / 0.930 | 0.621 / 0.786 | 0.595 / 0.817 | 0.79 | +0.114 | 0 % / 88 % |
| 150 | compartido | 2 | 5844 | 0.676 / 0.631 | 0.692 / 0.586 | 0.687 / 0.617 | 0.30 | +0.014 | 0 % / 90 % |
| 151 | compartido | 2 | 5313 | 0.873 / 0.398 | 0.873 / 0.395 | 0.873 / 0.400 | -0.72 | -0.002 | 0 % / 84 % |
| 152 | compartido | 2 | 17856 | 0.976 / 0.109 | 0.976 / 0.066 | 0.976 / 0.068 | 0.96 | +0.042 | 0 % / 99 % |
| 160 | compartido | 4 | 4025 | 0.701 / 0.818 | 0.702 / 0.748 | 0.709 / 0.765 | 0.76 | +0.053 | 0 % / 5 % |
| 161 | compartido | 2 | 3713 | 0.675 / 0.573 | 0.767 / 0.467 | 0.710 / 0.507 | 0.63 | +0.067 | 50 % / 99 % |
| 163 | compartido | 2 | 701 | 0.989 / 0.068 | 0.989 / 0.236 | 0.989 / 0.236 | — | -0.169 | 0 % / 96 % |
| 164 | compartido | 3 | 1122 | 0.488 / 0.693 | 0.681 / 0.590 | 0.529 / 0.696 | -0.03 | -0.003 | 0 % / 76 % |
| 168 | compartido | 2 | 3760 | 0.545 / 0.689 | 0.668 / 0.608 | 0.608 / 0.639 | 0.62 | +0.050 | 0 % / 96 % |
| 169 | compartido | 2 | 6973 | 0.510 / 0.694 | 0.709 / 0.568 | 0.622 / 0.637 | 0.45 | +0.057 | 0 % / 85 % |
| 172 | compartido | 2 | 7218 | 0.507 / 0.693 | 0.770 / 0.513 | 0.640 / 0.600 | 0.52 | +0.093 | 0 % / 88 % |
| 174 | compartido | 3 | 7357 | 0.531 / 0.869 | 0.670 / 0.695 | 0.613 / 0.785 | 0.48 | +0.084 | 8 % / 92 % |
| 176 | compartido | 6 | 6051 | 0.512 / 0.960 | 0.583 / 0.877 | 0.552 / 0.906 | 0.65 | +0.054 | 0 % / 66 % |
| 178 | compartido | 4 | 8438 | 0.364 / 1.320 | 0.686 / 0.768 | 0.455 / 1.139 | 0.33 | +0.181 | 1 % / 67 % |
| 179 | compartido | 3 | 3681 | 0.434 / 1.040 | 0.628 / 0.806 | 0.462 / 1.013 | 0.12 | +0.027 | 0 % / 99 % |
| 180 | compartido | 6 | 11482 | 0.325 / 1.447 | 0.475 / 1.169 | 0.387 / 1.285 | 0.58 | +0.161 | 0 % / 37 % |
| 181 | compartido | 2 | 6299 | 0.507 / 0.693 | 0.856 / 0.402 | 0.628 / 0.635 | 0.20 | +0.058 | 0 % / 97 % |
| 182 | compartido | 2 | 2977 | 0.874 / 0.364 | 0.877 / 0.329 | 0.876 / 0.328 | 1.01 | +0.036 | 17 % / 72 % |
| 185 | compartido | 2 | 1723 | 0.636 / 0.656 | 0.757 / 0.477 | 0.667 / 0.626 | 0.17 | +0.030 | 0 % / 98 % |
| 188 | compartido | 4 | 8421 | 0.423 / 1.226 | 0.554 / 0.992 | 0.518 / 1.068 | 0.68 | +0.158 | 29 % / 87 % |
| 194 | compartido | 3 | 3552 | 0.621 / 0.811 | 0.667 / 0.726 | 0.624 / 0.781 | 0.36 | +0.030 | 0 % / 94 % |
| 195 | compartido | 2 | 7364 | 0.607 / 0.672 | 0.624 / 0.640 | 0.613 / 0.636 | 1.12 | +0.036 | 45 % / 99 % |
| 197 | compartido | 5 | 5183 | 0.538 / 1.008 | 0.626 / 0.847 | 0.554 / 0.893 | 0.71 | +0.114 | 6 % / 78 % |

Tablas completas por D, ambiguo (propio coche aún sin revelar), calibración y revelación: `causal/evalua_out_etapa1.txt`; por línea y D: `causal/etapa1_resumen.csv`.

### Salvedades
- Las líneas 68, 88, 151, 163 y 12/152/114/34/182 (un ramal domina la cabecera) no aportan señal: freq ya es casi el techo.
- 8 líneas casi no revelan ramal (31, 33, 47, 15, 59, 160, 114, 68): su prior causal es hora × día y secuencia de fichas desconocidas. Ahí el techo es inalcanzable con pings.
- Sin verdad independiente (CuandoSubo) para estas líneas; la etiqueta ex post tiene error en cabeceras con shapes casi iguales. El detector de salidas y los umbrales (150/250 m, 30 min) no se ajustaron por línea; en la etapa 0 el nivel se calcula con la geometría del export, no con lo que se ve en pings.
- Solo modo `token`; falta `cadena` en las líneas nuevas (en las 14 anteriores era peor o igual).

### Veredicto
**Sigue:** a D = 300 s el prior causal le gana a freq por ≥ 0,05 de logloss en 48 de las 78 líneas con cabecera multi-ramal (59 a D = 2400 s), recuperando ~49 % de la ganancia de logloss del techo (acc 0.596 → 0.645, techo 0.717); el cuello es la revelación tardía del propio coche (12,2 % a 5 min), no el prior.

---

## Etapa 5a (2026-12-01)

> **Superada (2026-12-03).** Se midió con la vara de producto del titular (ARQUITECTURA §5, «Vara de producto del titular»): reglas i / ii / iii, `ctrl_min`, criterios C1–C5 y umbrales convierten P en grupos y orden de la lista; sus cifras describen la lista, no la identificación. No se usa para decidir.

Pregunta: ¿el prior causal de cabecera baja el error real del replay (vara de producto) contra la regla v0 (`p` = 1/n) cuando entra por el enchufe de `red`? Medición; no se entrenó nada, no se tocó `prior.py` ni los scripts de esta carpeta ni `requirements`.

### Qué se hizo
- `experiments/servicio_recorrido/prior.py`: `PriorCabecera` (enchufe `IdentificadorRamal`; reusa `PriorCtx` de `prediccion/replay/prior_ramal.py`, P causal por salida de `data/ml/replay/prior/etapa1/` (78 líneas), modo `token`, D por la grilla del modelo, contexto L = 3 y cuotas de 6 en 90 min ya incorporados en las tablas). Tests de comportamiento (`test_prior.py`, 5 pasan): pesos solo de los candidatos del coche, suman > 0, coche sin salida vigente (o con salida vieja/futura, o sin candidatos de esa cabecera) queda fuera y `repartir` le deja 1/n.
- `python -m red.grabacion` (red 0.2.0, paquete `path_v4_l1_s1_r20261126`, `LABEL_LINE_MAP.json`, `--cada 600` = los instantes del replay, `--procesos 2`) con `PriorCabecera` y con `ReglaV0`, 2026-09-15 en las 78 líneas con cabecera multi-ramal de la etapa 0 y 09-16, 09-19 (sábado), 10-04 (domingo) en las 14 líneas del replay de v4. Salidas: `data/ml/replay/recorrido/{día}_{prior,v0}[_b].parquet`.
- Replay: `experiments/servicio_recorrido/replay_recorrido.py` corre `core.evaluate_line` (la `base` de la app de hoy) y, sobre las mismas predicciones, las reglas i/ii/iii de `prior_ramal.list_for` (la variante `prior` que ya existía; no se cambió). Solo cambia de dónde sale P(pasa por la parada): suma de las `p` de los candidatos de `red` del coche (lote en t) que sirven la parada, para los coches de «puede venir». Variantes: `prior_token_{i,ii,iii}`, control `v0_token_{i,ii,iii}` (mismas reglas con 1/n) y `ctrl_min` (regla iii sin P). Vara corregida, 40 paradas por línea, instantes cada 10 min de 6 a 23 h, shapes y paradas de `proyectoconsola/data/line_shapes` actuales. Crudos: `data/ml/replay/recorrido/run/` (120 línea-días). Tablas: `analisis_5a.py` → `docs_old/vara_titular_2026-12/servicio_recorrido/5a_out_78_dia1.md`, `5a_out_14x4.md`, `5a_por_linea_*.csv` (por línea: n, tasas, diferencia pareada con IC95).
- Intervalos: bootstrap por cluster (línea, día, parada), 1000 remuestreos. «Bondi fantasma» = coche listado con ETA ≤ 40 min que no pasa; «no anunciado» = coche con ping vigente que pasa en ≤ 10 min y no está entre los 5 mostrados; MAE del próximo coche en la banda 3–7 min (hora común).
- Control de línea sin cambio: en 26, 92 y 108 (ramal único) la `p` del prior es idéntica a v0 (diferencia máxima 0,000 en 09-15). Las otras 48 líneas de ramal único no se corrieron. 78/129 líneas medidas con 1 día; 14 con 4 días. Los 6 shapes de la 132/47 que ya no existen en el paquete se omiten. Los compatibles de `base` que no están entre los candidatos de `red`: 0,04 %.

### Resultado agregado (diferencia prior − v0 con la misma regla; [IC95])

| Alcance | Regla | dMAE 3–7 (s) | d fantasma (pp) | d no anunciado (pp) |
|---|---|---|---|---|
| 78 líneas × 1 día (09-15) | i (baja al final si P < 0,2) | +3,2 [+1,4, +5,4] | −0,77 [−0,90, −0,63] | +0,05 [−0,00, +0,09] |
| | ii (i y P ≥ 0,8 pasa a «viene») | **−9,9 [−17,0, −3,6]** | **−1,15 [−1,32, −0,97]** | **−0,64 [−0,95, −0,32]** |
| | iii (primer arribo con P ≥ 0,5) | +13,0 [+8,6, +17,6] | 0 | 0 |
| 14 líneas × 4 días | i | −0,2 [−1,0, +0,8] | −0,35 [−0,45, −0,25] | +0,04 [+0,01, +0,08] |
| | ii | **−11,4 [−17,3, −5,5]** | **−0,50 [−0,63, −0,38]** | **−0,49 [−0,80, −0,21]** |
| | iii | +1,0 [−5,1, +6,8] | 0 | 0 |

Tasas absolutas, 78 líneas × 09-15 (n = 79 962 instantes en la banda; 1 203 383 coches listados evaluados; 465 527 coches que pasan en ≤ 10 min con ping vigente): `base` MAE 145,7 s, fantasma 26,41 %, no anunciado 12,16 %, sin aviso firme 15,2 %; `v0_ii` 143,3 / 26,15 / 12,12; **`prior_ii` 133,2 / 25,00 / 11,48 / sin aviso firme 12,1 %**; `v0_iii` 96,4; `prior_iii` 109,7; `ctrl_min` (iii sin P) 83,7. En 14 × 4: `base` 143,5 / 27,23 / 10,18; `prior_ii` 129,4 / 26,64 / 9,63; `v0_iii` 103,7; `prior_iii` 104,6; `ctrl_min` 82,7.
En casos (regla ii, 78 líneas, 09-15): fantasmas 313 865 → 297 413 (−16 452, −5,2 %); no anunciados 56 423 → 53 463 (−2 960, −5,2 %).

- La regla iii (la que más baja el MAE contra `base`, −35 s) no es mérito del prior: el control `ctrl_min` (anunciar el menor ETA entre «viene» y «puede venir», sin P) baja más (83,7 s) y el prior con la regla iii es igual o peor que 1/n. Contra v0 solo la regla ii mejora las tres métricas.
- Efecto absoluto chico: −1,2 pp de fantasma (−4,5 % relativo), −0,6 pp de no anunciado (−5 %), −10 s de MAE (−7 %), más «sin aviso firme» 15,2 → 12,1 %. Estable por día en 14 × 4 (fantasma baja en los 4 días; MAE de −6 a −18 s; domingo el mayor).

### Distribución por línea (regla ii, prior − v0; «significativo» = IC95 no incluye 0)

| | mejora | sin cambio | empeora |
|---|---|---|---|
| 78 líneas × 1 día: bondi fantasma | 46 | 30 | 2 |
| no anunciado | 11 | 51 | 16 |
| MAE del próximo coche | 11 | 53 | 14 |
| 14 líneas × 4 días: bondi fantasma | 8 | 5 | 1 |
| no anunciado | 5 | 4 | 5 |
| MAE | 5 | 5 | 4 |

En las 78 (1 día): 32 líneas mejoran algo sin empeorar nada significativo, 22 son neutras, 24 empeoran alguna métrica. Mayores mejoras: 80 (no anunciado 27,6 → 7,6 %, MAE −273 s), 29 (27,8 → 7,7 %, −213 s), 60 (−5,5 pp), 98 (−4,5 pp, −62 s), 174, 9, 91. Mayores empeoramientos: 57 (no anunciado 9,4 → 13,7 %, +4,3 pp; MAE +69 s), 96 (+2,8 pp), 188 (+2,4 pp; baja el MAE −80 s), 126 (+2,1), 4 (+1,7 pp; MAE +82 s), 95, 15, 37 (MAE +58 s aunque fantasma −7,4 pp). Entre las 14 de 4 días: mejoran 98 (no anunciado −3,9 pp, MAE −91 s), 9 (−2,6 pp, −27 s), 180 (−1,3 pp, pero MAE +61 s), 106; empeoran 188 (+1,5 pp), 42 (+0,5), 39 (+0,3), 181 (+0,5), 110, 20 ≈ 0; 132 y 33 sin efecto. Tabla completa por línea y regla con n, casos, tasas e IC: `5a_por_linea_78_dia1.csv`, `5a_por_linea_14x4.csv` y las salidas `.md`.
- El orden por ganancia de logloss de la etapa 1 casi no predice la ganancia en el replay (correlación con el cambio de no anunciado 0,03; con el de fantasma −0,24; con el MAE 0,04): el prior sirve donde la identificación del ramal importa para la parada muestreada, no por su logloss global.

### Salvedades
- La mayor parte de las 78 líneas con un solo día (09-15, martes); 14 con 4 días. 51 líneas de ramal único sin medir (control en 3: idénticas). La verdad usa viajes ex post; el prior viene de `P_eventos` precalculados con el día entero (detector de salidas y revelación con pings ≤ t, pero sin las restricciones de la app en línea: no hay historial de 2 h ni memoria propia).
- Las P de eventos se calcularon con los shapes de `path_v4_l1_s1` y el replay usa `path_v4_l1_s1_r20261126` (difiere solo en la 47 y la 132; 106 y 42 cambiaron geometría).
- Los umbrales 0,2 / 0,8 / 0,5 de las reglas no se ajustaron en esta etapa.
- Costo: `red.grabacion` ~1,3 s por lote para 14 líneas (7 s para 78); la identificación con el prior agrega una consulta por coche.

### Veredicto
**Promover a 5b: sí, acotado a la regla ii (reordenar y subir a «viene») y por líneas**: con 1/n como control baja a la vez los bondis fantasma (−1,2 pp, 46 de 78 líneas sin empeorar), los no anunciados (−0,6 pp) y el MAE (−10 s) en el agregado, pero empeora los no anunciados en 16 de 78 líneas y la regla iii no gana nada contra el control sin P; en 5b conviene medir el prior en línea (sin `P_eventos` del día entero), más días en las 78 y una lista de líneas donde se activa.


## Etapa 5a-bis (2026-12-01)

> **Superada (2026-12-03).** Se midió con la vara de producto del titular (ARQUITECTURA §5, «Vara de producto del titular»): reglas i / ii / iii, `ctrl_min`, criterios C1–C5 y umbrales convierten P en grupos y orden de la lista; sus cifras describen la lista, no la identificación. No se usa para decidir.

Pregunta: ¿el prior le gana a lo mejor que ya existe (`ctrl_min`, regla iii sin P), en qué líneas y con qué criterio de activación? Medición; no se tocó `prior.py`, `replay_recorrido.py`, `analisis_5a.py` ni nada de esta carpeta salvo esta sección. Código nuevo en `experiments/servicio_recorrido/`: `replay_recorrido_bis.py` (mismo replay y misma `p` de `red.grabacion`, más variantes: `ctrl_min_tok01/02/05`, `ctrl_min_v02/v05`, `pthr_{L}_{H}` con L en 10/20/30 y H en 60/80/90), `clusters_bis.py` (tabla por variante-línea-día-parada), `analisis_5a_bis.py` (tablas), `extras_5a_bis.py`. Salidas: `5a_bis_out.md`, `5a_bis_extras.md`, `5a_bis_por_linea.csv`; crudos en `data/ml/replay/recorrido/run_bis/` y `cl/bis.parquet`. Se reprodujo 5a exacto en 09-15 (base 145,7 s, fantasma 26,41 %, prior_ii 133,2 s).

Datos: las 78 líneas × 4 días del test: 09-15 (martes), 09-16 (miércoles), 09-19 (sábado), 10-04 (domingo) = 312 línea-días, 40 paradas por línea, instantes cada 10 min de 6 a 23 h, `red` 0.2.0, paquete `path_v4_l1_s1_r20261126`. Las P de eventos de esos días ya estaban en `data/ml/replay/prior/etapa1`. Intervalos: bootstrap por cluster (línea, día, parada), 1000 remuestreos.

### 1. Por qué ctrl_min tiene otro MAE
No es otro denominador: las variantes se evalúan sobre el mismo conjunto, 285 005 instantes con anuncio de 291 881 en la banda 3–7 min (4 días; 78 463 de 79 962 en 09-15), y todas anuncian en los mismos instantes. Es error real menor. `ctrl_min` solo cambia qué coche se anuncia como primer arribo (el de menor ETA entre «viene» y «puede venir», en vez del primer «viene»): difiere de base en 6,3 % de los instantes y ahí el MAE baja de 1028 s a 115 s (en el 93,7 % restante es idéntico, 80,3 s). La lista (fantasma, no anunciado) no cambia.

Mismo conjunto, 78 líneas × 4 días (n = 285 005 instantes de banda; 4 180 375 coches listados evaluados; 1 417 485 coches que pasan en ≤ 10 min con ping vigente):

| variante | MAE 3–7 (s) | fantasma % | no anunciado % |
|---|---|---|---|
| base (app de hoy) | 139,8 | 27,70 | 11,21 |
| v0_token_ii | 137,1 | 27,44 | 11,17 |
| prior_ii | 122,9 | 26,44 | 10,63 |
| ctrl_min | **82,5** | 27,70 | 11,21 |
| prior_iii | 104,5 | 27,70 | 11,21 |

Por día (09-15 / 09-16 / 09-19 / 10-04): MAE ctrl_min 83,7 / 90,0 / 78,0 / 76,3 contra base 145,7 / 148,0 / 133,5 / 128,5; fantasma prior_ii − base −1,40 / −1,35 / −1,23 / −0,96 pp; no anunciado −0,68 / −0,58 / −0,55 / −0,41 pp (todos con IC95 < 0, también sábado y domingo). Tablas por día con n por variante en `5a_bis_out.md`.

Diferencias (4 días): prior_ii − v0_ii: MAE −14,2 s [−18,0, −10,4], fantasma −1,00 pp [−1,08, −0,92], no anunciado −0,54 pp [−0,70, −0,38]. prior_ii − base: −16,9 s [−21,0, −12,5], −1,26 pp [−1,35, −1,18], −0,58 pp [−0,76, −0,42]. ctrl_min − base: −57,3 s [−62,7, −52,1], 0, 0. prior_iii − ctrl_min: **+22,0 s** [+20,2, +23,8].

- El prior NO mejora el primer arribo: ctrl_min gana por 40 s a prior_ii y por 22 s a prior_iii. Usar P para sacar coches del mínimo empeora de forma monótona: umbral 0,1 +1,7 s, 0,2 +4,3 s, 0,5 +22,1 s contra ctrl_min; con 1/n: 0,2 +1,7 s, 0,5 +12,0 s. Un coche de «puede venir» con P baja igual suele ser el primero que llega: conviene anunciarlo.
- El MAE de prior_ii (122,9) mejora sobre base sobre todo porque promueve coches a «viene», que luego fijan el anuncio; con la regla de ctrl_min el candidato mínimo ya incluye a todos esos coches, así que combinar lista de la regla ii con anuncio de ctrl_min da el MAE de ctrl_min (el prior no suma ahí; esta combinación no se corrió como variante, es por construcción). Lo que el prior sí aporta es la lista: fantasma −1,26 pp (−4,5 % relativo) y no anunciado −0,58 pp (−5 %) contra base/ctrl_min, que no se obtienen sin P (v0_ii da −0,26 y −0,05 pp).

### 3. Criterio de activación por línea (fijado en unos días, validado en otros)
Se compara cada línea en prior_ii vs base en los días de selección; se activa según el criterio; en los días de validación las líneas activadas usan prior_ii y las otras base. Tres particiones: primeros 2 días → últimos 2; al revés; alternados.

Referencia: prior_ii activado en las 78 líneas, validación [09-19, 10-04]: MAE −22,1 s, fantasma −1,11 pp, no anunciado −0,49 pp; en [09-15, 09-16]: −12,6 s, −1,38 pp, −0,63 pp. Pero en validación empeoran significativamente (IC95 > 0) el no anunciado en 16 a 25 de 78 líneas (fantasma en 2–3) y el MAE en 19–22 (`5a_bis_extras.md`).

Mix − base en validación [09-19, 10-04] (selección [09-15, 09-16]):

| criterio (selección) | líneas activas | dMAE s / dFA pp / dNoAnun pp | activas que empeoran sig. / por punto |
|---|---|---|---|
| C1 dFA<0 y dNoAnun≤0 | 25 | −21,2 / −0,47 / −0,55 | 5 / 5 |
| C2 dFA<0 y dNoAnun≤+0,3 pp | 39 | −20,2 / −0,59 / −0,55 | 14 / 12 |
| C3 dFA<0, dNoAnun≤0, dMAE≤0 | 19 | −21,7 / −0,40 / −0,55 | **2 / 4** |
| C4 dFA IC95<0 y dNoAnun≤0 | 21 | −21,2 / −0,46 / −0,55 | 5 / 4 |
| C5 C1 y dMAE≤+10 s | 24 | −21,4 / −0,47 / −0,55 | 4 / 5 |

Con las otras particiones, C3: al revés 17 líneas activas, −13,3 s / −0,45 pp / −0,85 pp, 2 empeoran sig. (5 por punto); alternados 19 líneas, −18,2 s / −0,40 pp / −0,73 pp, 0 empeoran sig. (3 por punto). C2 (más permisivo) empeora en 21–22 líneas.
- C3 mejora las tres métricas (IC95 < 0) en las tres particiones con casi ninguna línea activa que empeore; el costo es el fantasma: −0,40 a −0,45 pp contra −1,11 a −1,38 pp de activar todas (el no anunciado mejora igual o más: −0,55 a −0,85 contra −0,49 a −0,63). Las líneas que C3 elige son estables: 12 de 17–19 coinciden entre mitades (9, 21, 29, 60, 80, 98, 117, 161, 169, 172, 174, 197); con los 4 días C3 activa 20 líneas (agregado dentro de la muestra, optimista: −17,3 s, −0,4 pp, −0,8 pp).
- Con 2 días de selección por línea el criterio es ruidoso (C3 deja 0–2 activas que empeoran de forma significativa en 2 días de validación); nada garantiza que no aparezcan en otros días.

### 4. Umbrales de la regla ii
Grilla L (baja al final si P < L) 0,1/0,2/0,3 × H (sube a «viene» si P ≥ H) 0,6/0,8/0,9. Objetivo = dFA + dNoAnun (pp contra base); el MAE no entra porque un H más bajo promueve más coches a «viene» y baja el MAE por mecánica de anuncio, no por mérito del prior. Elegida en selección → validación, contra el umbral de hoy (0,2/0,8):
- [09-15, 09-16] → [09-19, 10-04]: elige 0,3/0,6; validación fantasma −1,20 pp, no anunciado −0,63 pp (hoy −1,11 y −0,49): −0,09 pp [−0,16, −0,03] y −0,14 pp [−0,25, −0,03] adicionales.
- al revés: elige 0,2/0,6; −1,42 y −1,08 pp (hoy −1,38 y −0,63): fantasma −0,04 pp [−0,10, +0,01], no anunciado −0,45 pp [−0,60, −0,32].
- alternados: elige 0,3/0,6; −1,44 y −0,82 pp (hoy −1,19 y −0,53): −0,25 y −0,30 pp adicionales (IC95 < 0).
En la grilla H = 0,6 gana siempre y L = 0,2–0,3: mejora marginal pero consistente sobre 0,2/0,8 (0,1–0,4 pp). Salvedades: 0,3 y 0,6 están en el borde de la grilla (el óptimo podría estar más allá; no se exploró); con H = 0,6 suben las líneas con no anunciado peor (22–33 de 78 en validación de a 2 días contra 16–25 con 0,8), así que no se combina bien con activar en todas y exigiría reelegir la activación.

### Salvedades
- Cuatro días por línea (dos de selección, dos de validación): el criterio por línea es ruidoso y en la partición «primeros → últimos» sábado y domingo caen ambos en validación. Un solo mes de test; la verdad usa viajes ex post y las P de eventos son del día completo (no es el servicio en línea). 51 líneas de ramal único sin medir.
- Las variantes nuevas se evaluaron sobre las mismas predicciones y la misma `p`; solo cambia la presentación de la lista.

### Veredicto
**El prior no mejora el primer arribo (ctrl_min, sin P, gana por 22–40 s), pero sí la lista contra lo mejor disponible: fantasma −1,26 pp y no anunciado −0,58 pp (IC95 < 0 en los 4 días, sábado y domingo incluidos) con la regla ii, combinada con el anuncio de ctrl_min; activarlo en todas las líneas empeora el no anunciado en 16–25 de 78, y el criterio C3 (en los días de selección baja fantasma sin subir no anunciado ni MAE vs base) activa ~19 líneas y mejora las tres métricas en validación con 0–2 activas que empeoran, aunque con menos ganancia de fantasma (−0,4 pp); los umbrales 0,3/0,6 mejoran apenas sobre 0,2/0,8.**

## Métricas v2: E0–E2 (2026-12-02)

Plan: `PLAN_METRICAS.md` (secciones B, D, E). Código nuevo en `experiments/servicio_recorrido/metricas_v2/` (`metricas.py`, `fuentes.py`, `e0.py`, `replay_e1.py`, `e1_analisis.py`, `verdad39.py`, `lanzar_e1.ps1`, `test_metricas.py`); tablas completas en `metricas_v2/salidas/`; crudos en `data/ml/replay/metricas_v2/`. No se entrenó nada ni se modificó código existente. `red` 0.2.0, paquete `path_v4_l1_s1_r20261126`, ningún día posterior a 2026-11-10.

Decisiones aplicadas: H = 40 min (20 de control); el que ya cruzó cuenta como y = 0; macro por línea con todas las paradas iguales (sin ponderar por uso); δ = 60 / 120 / 300 s / ∞; conjunto principal V = todos los coches visibles que tienen la parada por delante (y también los 5 de hoy). Intervalos: bootstrap por cluster línea → día → parada, 1000 remuestreos, pareado.

### E0: métricas nuevas sobre lo existente

Consistencia (δ = ∞, micro): **cierra exacto**, e igual a `prediccion.replay.metrics` sobre la misma muestra.

| muestra | fantasma % (esperado) | no anunciado % (esperado) |
|---|---|---|
| 5a, 78 líneas × 09-15, base | 26,41 (26,41) | 12,16 (12,16) |
| 5a, v0_token_ii / prior_token_ii | 26,15 / 25,00 (ídem; casos 313 865 / 297 413) | 12,12 / 11,48 (ídem; 56 423 / 53 463) |
| 5a-bis, 78 × 4, base / prior_ii / v0_ii | 27,70 / 26,44 / 27,44 (ídem) | 11,21 / 10,63 / 11,17 (ídem) |
| v4 prod, 12 líneas viejas pareadas con v3 | 17,08 (17,1) | 9,53 (9,5) |

- v4 prod `base`, macro, 127 líneas × 10 días (A = listados): Prec(∞) 79,1 % y Prec(120 s) 57,6 %; Cob(∞) 90,9 % y Cob(120 s) 82,1 %. Un solo ramal (50): Prec(∞) 90,1 %; multi-ramal (77): 72,0 %. Cabeceras (paradas a ≤ 2 km del inicio): Cob(∞) 61,8 % contra 93,3 % en el resto.
- Con macro y paradas iguales, la regla ii del prior (5a-bis, 78 × 4) mueve Prec(∞) +0,57 pp [+0,35; +0,83] y Cob(∞) +0,15 pp [−0,39; +0,79]: la mejora de no anunciado que se veía en micro no se sostiene.
- M2, M3, Chamfer, calibración por grupo y banda y tablas por línea: `salidas/e0_tablas.md`. En `run_bis` no se calculó Chamfer (solo guarda pasos ≤ 10 min de los no listados). En `v4prod` y 5a las métricas son sobre los listados (no hay V).

### E1: P(pasa por la parada) para todos los coches visibles (re-corrida con recorridos G1, 2026-12-06)

Filas `data/ml/replay/metricas_v2/e1_g1/` y pC de `data/ml/replay/recorrido_g1/`: modelo `path_v4_l1_s1` con los recorridos vigentes en los días medidos (G1, proyectoconsola 89bdc9c). La versión del 2026-12-02 usaba `path_v4_l1_s1_r20261126` y los recorridos del 2026-11-26 (G2); sus salidas quedan en `data/ml/auditoria_g2_salidas/metricas_v2_salidas/`. Las tablas y el veredicto son de G1; los puntos de «Lo que explica el resultado» salvo cabeceras, y M2 / M3, conservan las cifras de G2.

Replay `base` sin tocar `core.py` (envuelve `truth_at` y `build_list`): en 39 × 09-15 las 19 544 filas listadas son idénticas a las de 5a (ETA, paso, ya pasó, no verificable). Costo: 90 s la primera línea-día; 14 × 4 en ~35 min con 2 procesos; 129 líneas × 4 días (09-15, 09-16, 09-19, 10-04) en unas 3–4 h de cómputo con 3.

**Población: V con ETA ≤ 40 min (H = 2400 s, `e1_analisis.py`): incluye la franja < 2 min y 15–40, no es el conjunto vigente 2–15 de la capa 1. Las brechas de abajo (10,4 % del prior, 15,4 % de calibrar 1/n) valen para esa población; re-medición en 2–15 en curso (2026-12-06).** En 2–15 v0 ya está calibrada en sus valores intermedios (`vara_capa1/INFORME.md`).

Fuentes: A = 1/n; B = frecuencia por grupo × banda de ETA; C = prior causal crudo; D = oráculo de ramal ex post; E = λ·C + (1 − λ)·A con λ por línea encogido (global ≈ 0,51); Acal / Ccal / Dcal = calibración isotónica por grupo × banda. B, E y las calibradas se ajustan en los otros 3 días. Antes de ver resultados se fijó E como prior principal para (i) y (iii), y (ii) con Prec / Cob ponderadas por p (la lista «todos» es la misma para cualquier fuente).

Brier macro, 78 líneas multi-ramal (las 77 con ≥ 3 recorridos):

| fuente | Brier | logloss |
|---|---|---|
| A 1/n | 0,1715 [0,161; 0,181] | 0,745 |
| B frecuencia de grupo | 0,1676 | 0,503 |
| C prior crudo | 0,1739 | 0,867 |
| E prior mezclado | 0,1641 [0,154; 0,173] | 0,730 |
| D oráculo | 0,1002 | 0,673 |
| Acal (1/n calibrado, sin prior) | 0,1606 | 0,487 |
| Ccal (prior calibrado) | 0,1528 | 0,471 |
| Dcal | 0,0834 | 0,290 |

Criterio D.3:

| | 78 líneas (principal; 77 con ≥ 3) | 129 líneas (85 con ≥ 3) |
|---|---|---|
| (i) brecha A → D cerrada por E | **10,4 % [7,1; 14,8]** | 9,8 % [6,6; 14,1] (las 129 juntas: 9,3 %) |
| brecha cerrada por C crudo | −3,3 % [−10,8; 3,9] | −3,1 % |
| calibradas (Ccal contra Acal, techo Dcal) | 10,1 % [6,1; 14,6] | 9,7 % |
| Acal solo (sin prior) | 15,4 % [10,9; 19,8] | 16,1 % |
| (ii) ΔPrec(120) / ΔCob(120), E − A, ponderadas | +0,80 pp [0,56; 1,08] / +1,25 pp [0,80; 1,88]: cumple | +0,73 / +1,14: cumple |
| (iii) líneas que empeoran > 0,01 de Brier con E | 0 de 78 (22 mejoran > 0,01): cumple | 0 de 129 |

Las 51 líneas `unico` de la etapa 0 (sin cabecera multi-ramal; no son las 42 de «un recorrido» de la capa 1) dan E = A exacto (no hay prior); solo diluyen el macro.

**Veredicto según el criterio fijado: no cumple** (`e1_analisis.py`; sobre ETA 0–40 min, re-medición en 2–15 en curso). Con G1 la brecha principal queda en 10,4 % [7,1; 14,8] (con G2 era 9,1 %): el punto pasa apenas el 10 % y el IC cruza el 10 % y queda lejos del 25 %, así que «sigue» está descartado; la duda es solo entre descartar y la zona intermedia. En las 14 líneas × 4 días (G2) daba 5,7 % [0,9; 12,2].

#### E1 en el conjunto vigente (2–15 min), 2026-12-07

Las cifras de arriba son sobre ETA 0–40 min. La vara vigente (ARQUITECTURA §5) mide en el conjunto principal 2–15 min. `e1_analisis.py --conjunto 2-15` filtra las filas con `vara_capa1.capa1.asignar_conjunto` (en V por `eta0` = ETA del modelo − antigüedad del ping, 120 s < ETA ≤ 900 s; fuera de V por el paso real `tp`); verdad, ajuste en otros días y bootstrap sin cambios. Mismas filas G1. Salidas `metricas_v2/salidas/e1_resultados_{todas,78,14}_2-15.md` y `e1_resultados_todas_15-40.md` (más `e2_*` y `e1_por_linea_*`). Sin `--conjunto` la salida 0–40 se reproduce idéntica.

Líneas con ≥ 3 recorridos, macro, [IC95]:

| medida | 78 (77), 0–40 | 78 (77), 2–15 | 129 (85), 0–40 | 129 (85), 2–15 | 14, 0–40 | 14, 2–15 | 129 (85), 15–40 |
|---|---|---|---|---|---|---|---|
| Brier A | 0,1715 | 0,1220 | — | 0,1207 | — | — | 0,1947 |
| (i) brecha cerrada por E | 10,4 % [7,1; 14,8] | **11,1 % [7,5; 15,8]** | 9,8 % [6,6; 14,1] | 10,4 % [6,9; 14,9] | 6,3 % [1,0; 12,9] | 7,8 % [1,2; 16,1] | 9,3 % [5,7; 14,2] |
| E − A (Brier) | −0,0074 [−0,0108; −0,0049] | −0,0079 [−0,0113; −0,0052] | — | −0,0071 [−0,0103; −0,0047] | — | — | −0,0067 |
| calibradas (Ccal contra Acal, techo Dcal) | 10,1 % [6,1; 14,6] | 10,7 % [6,3; 15,2] | 9,7 % | 9,9 % [5,9; 14,3] | 6,9 % | 8,5 % [0,7; 16,9] | 9,4 % |
| E contra techo calibrado (Dcal) | 8,4 % | 10,4 % [7,1; 14,9] | 7,8 % | 9,7 % | 5,3 % | 7,4 % | 7,3 % |
| Acal solo (calibrar v0, sin prior) | 15,4 % [10,9; 19,8] | **3,2 % [1,7; 4,9]** | 16,1 % | 3,0 % [1,3; 5,0] | 11,0 % | 2,1 % [−1,2; 5,0] | 16,9 % [11,2; 23,7] |
| Acal − A (Brier) | −0,0110 | −0,0023 [−0,0036; −0,0012] | — | −0,0021 | — | — | −0,0122 |
| (ii) ΔPrec120 / ΔCob120 ponderadas, E − A | +0,80 / +1,25 pp | +0,90 / +1,47 pp: cumple | +0,73 / +1,14 | +0,81 / +1,33: cumple | +0,88 / +0,85 | +1,15 / +1,03: cumple | +0,66 / 0 (*) |
| (iii) líneas E peor > 0,01 | 0 de 78 | 0 de 78 (21 mejoran > 0,01) | 0 de 129 | 0 de 129 | 0 de 14 | 0 de 14 | 0 de 129 |
| salida de `e1_analisis.py` | zona intermedia | zona intermedia | se descarta | zona intermedia | se descarta | se descarta | se descarta |

(*) En 15–40 la Cob(120) no aplica: se cuenta sobre pasos ≤ 10 min. Celdas «—»: no se extrajeron de las salidas 0–40.

Robustez en 2–15 (78, `e2_resultados_78_2-15.md`): la brecha E queda en 11,1 % con no verificable = 1 o = 0 y sin los que ya pasaron, 12,7 % con H = 20 min y 17,2 % solo en tramo exclusivo; ninguna línea empeora > 0,01 salvo 1 de 72 en tramo exclusivo. Cabeceras (228 paradas): E empeora, brecha −33 % [−73; −13]; resto +14,6 %.

Lo que cambia con el conjunto: la brecha de E casi no se mueve (10,4 → 11,1 %), y la de Acal cae de 15 % a 3 %. La ganancia de calibrar el 1/n venía de afuera de 2–15: de la franja < 2 min (grupo «viene» con p = 1 que pasa el 87 %, coche que ya pasó) y de 15–40 (Acal 16,9 % ahí). Dentro de 2–15, el prior aporta lo mismo calibrado o no (Ccal contra Acal 10,7 %; E 11,1 %).

**Veredicto en el conjunto vigente (2–15):**
- **Calibración de v0 por grupo × banda (Acal): se descarta.** Cierra 3,2 % [1,7; 4,9] de la brecha (< 10 %); su ganancia en 0–40 era de las franjas que la vara deja aparte.
- **Prior de cabecera mezclado (E): zona gris, no se adopta.** 11,1 % [7,5; 15,8] en las 78: IC > 0 y sin líneas que empeoren, pero el punto apenas pasa el 10 %, el IC cruza el 10 % y queda lejos del 25 %; en las 14 líneas da 7,8 % (se descarta). La salida de zona intermedia que fija D.3 («solo por línea con shrinkage») ya es E (λ por línea encogido): no hay versión más fina que medir con este prior. Empeora en cabeceras (−33 %). Mejora real pero chica: −0,008 de Brier contra 0,071 de brecha al oráculo.

Lo que explica el resultado:
- El prior tiene información (Ccal le gana a Acal por 0,0078 de Brier; 0,0063 con G2) pero crudo está mal calibrado: pone p ≈ 0,01 a 335 mil casos que pasan el 20 % de las veces (G2); con C crudo 22 de 78 líneas empeoran > 0,01.
- Calibrar solo el 1/n, sin prior, cierra más brecha que el prior sin calibrar (Acal 15 % contra E 10 %). Sin calibrar, el grupo «viene» recibe p = 1 y pasa el 87 %.
- Cabeceras (229 paradas): E empeora, brecha −29 % [−56; −11] (G2: −22 %); resto +13 %. Brier A 0,199 contra 0,169 en el resto.
- Coches que ya revelaron su ramal: el prior lo ignora (C 0,212 contra A 0,181; E +0,007, el IC cruza 0).
- Tramo exclusivo: brecha 12 %; tronco compartido: −1 %. Divergencia a 2–5 km: 17 %.
- Coche que ya pasó: 1,2 % de V; todas las fuentes sin calibrar le dan p ≈ 0,96 y vuelve a pasar el 0,3 %.

M3 y M2 (cifras de G2, no re-corridas; 129 líneas, macro, sin ponderar): todos los visibles Prec(∞) 76,4 %, Prec(120) 53,1 %, Cob(∞) 93,2 %, Cob(120) 84,3 %, Chamfer anunciado → paso 143 s y paso → anunciado 68 s; los 5 de hoy 79,3 / 57,5 / 91,1 / 82,6 %, 140 / 73 s. El 6,8 % de los pasos ≤ 10 min de coches visibles (G2) no está en V (con G1: 8,4 % de los pasos con ETA ≤ 15 min en `vara_capa1/fuera_de_v/`, 8,7 % en 2–15 en `vara_capa1/INFORME.md`; mismo fenómeno, otro conjunto) (la asignación no les ve la parada por delante) y el 0,9 % de los pasos es de coches sin ping vigente. M2 por banda de ETA anunciada (78 líneas, todos los visibles, MAE macro): 0–3 min 52 s, 3–7 82 s, 7–15 120 s, 15–40 163 s. Estratos y cabeceras: `salidas/e1_resultados_78.md` y `e1_resultados_todas.md`; por línea `e1_por_linea_*.csv`.

### E2: robustez de la verdad (78 líneas, las 77 con ≥ 3 recorridos)

| escenario | brecha E | E − A (Brier) | líneas E peor > 0,01 |
|---|---|---|---|
| base | 9,1 % [6,1; 13,0] | −0,0066 | 0 de 78 |
| no verificable = 1 / = 0 | 9,1 / 9,2 % | −0,0066 / −0,0063 | 0 / 0 |
| H = 20 min | 11,1 % [7,8; 14,9] | −0,0063 | 0 |
| solo paradas de tramo exclusivo | 12,1 % [8,6; 16,8] | −0,0163 | 1 de 73 |
| sin los que ya pasaron | 9,0 % | −0,0066 | 0 |

Ningún signo cambia (E mejora a A en todas; C crudo no le gana en ninguna; ΔPrec y ΔCob ponderadas positivas). Pero la categoría sí es sensible: con H = 20 o solo tramo exclusivo el punto cae en 10–25 %.

Línea 39 con la verdad de numeración CuandoSubo (`verdad_39/`, viajes `usable`; D/E/F como A/B/C): cambia el recorrido de 94 de 2 436 viajes usables (09-15 solo 48 % usable; la mayoría de los mapas de estos días son inferidos). Resultado casi idéntico: Brier A 0,1836 → 0,1851, E 0,1829 → 0,1844, brecha E 0,6 % [−2,5; 3,2] con las dos verdades; en la 39 este prior no mejora P en la parada.

### Salvedades y sin medir
- Cuatro días de un mismo período (15-09 a 04-10). P de eventos de 5a (día entero, no el servicio en línea). Verdad ex post salvo la variante de la 39.
- El oráculo crudo es 0/1: arrastra errores que no son de ramal; por eso se informa también la versión calibrada.
- Prec / Cob ponderadas dependen de la escala de p: una fuente calibrada (Ccal, B) baja la Cob ponderada ~5 pp sin omitir ningún coche. Sirven para comparar E o C contra A, no las calibradas.
- No se investigó por qué el prior empeora en cabeceras. No se midieron B.4 (distribución de espera), intervalos de ETA (fuera por decisión), calibración logística por línea ni corrección por multiplicidad por línea.
- Hold-out (> 2026-11-10) sin usar. E3–E5 no se corrieron.
