# Índice de experimentos (2026-12-06)

Leer antes de proponer o lanzar un experimento. Una línea por medición, agrupadas por pregunta. Detalle en el informe citado; reglas y pendientes en `ARQUITECTURA.md` (§5 varas, §11 pendientes).

**Varas.** Vigente: «Vara por capas» (ARQUITECTURA §5, desde 2026-12-03). Capa 1 (identificación): bondi fantasma, bondi no anunciado y Brier sobre todos los coches visibles, conjunto principal ETA 2–15 min (ETA modelo − antigüedad del ping, sin `CABA_TS_OFFSET_S`). Capa 2 (ETA): banda de ETA real 3–7 min sobre el eval congelado. Capa 3 (presentación): sin medir. **Vara titular** (MAE del próximo coche, lista de 5, «sin aviso firme», reglas que convierten P en grupos): superada el 2026-12-03; sus números describen la app vieja y no deciden nada (`docs_old/vara_titular_2026-12/`).

**Geometría.** G1 = recorridos vigentes en la calle hasta 2026-11-24 (export `path_v4_l1_s1`, proyectoconsola 89bdc9c / `backup_line_shapes_2026-11-26`): la única base válida para días ≤ 2026-11-24. **Días pasados = base de la fecha + capa propia vigente (decisión del usuario, 2026-12-08):** para días ≤ 2026-11-24, G1 + 34A (`data/ml/recorridos/g1_mas_propios/`, export `path_v4_l1_s1_g1p`, armado en `ramal_bayes/v2_10d/`) es el default de las mediciones y ajustes nuevos; lo ya medido con G1 solo no se rehace. G2 = `line_shapes` del 2026-11-26 sin los 6 recorridos sin `official_ref` (inválida para esos días). G3 = `r20261205`. Detalle: `AUDITORIA_2026-12-05.md`.

**Criterio de adopción de una fuente de identificación (capa 1; regla general, decisión del usuario, 2026-12-08; ARQUITECTURA §5).** (1) Brier macro F − A < 0 con IC95 < 0; (2) fantasma y no anunciado, macro y micro, no empeoran; (3) ninguna línea empeora más de 0,01 de Brier, excluyendo por regla las líneas donde el oráculo no mejora a v0 (Brier D − A con IC95 que no queda < 0): ahí el problema es la verdad o el recorrido, no la fuente; se listan y se atacan como datos (capa propia de recorridos, unidad por vehículo).

**Estados.** VIGENTE · SUPERADO (por qué y por cuál) · DESCARTADO (negativo o cerrado: no repetir) · REPETIDO (mide lo mismo que otro; cuál vale) · EN CURSO.

## 1. Identificación de recorrido, ramal y sentido (capa 1)

### 1.1 Línea de base y diagnóstico de la capa 1
- **VIGENTE** · Línea de base v0 (`p` = 1/n) contra oráculo de ramal · `vara_capa1/INFORME.md` (4717ade; G1, 129 líneas × 4 días) · 2–15 min micro: fantasma 11,1 % vs 5,1 %, no anunciado 8,3 % vs 0,7 %, Brier 0,098 vs 0,046 (macro fantasma 14,8 / 6,1 %). Fantasma de v0: 59 % ramal o sentido, 28 % no-ramal («se corta» 2,2 pts), 12 % sin ex post. Coches ambiguos: 16 % de Σ P, 66 % del fantasma.
- **SUPERADO** · Misma línea de base con G2 y conjunto ≤ 15 min (44ff5b8, 1f3d402) · fantasma 13,4 / 7,7 % · por la versión G1 de arriba y el conjunto 2–15 (32bcb4b).
- **VIGENTE** · Pasos fuera de V con ping, parte 1 · `vara_capa1/fuera_de_v/` (4717ade; G1, conjunto ≤ 15 min) · 8,4 % de los pasos: 4,6 pts viaje siguiente (cabecera / entre viajes), 2,6 sin candidatos (1,9 fuera del recorrido), 0,9 sentido equivocado (coche que recién dio la vuelta). En 2–15 min: 8,7 % (`vara_capa1/INFORME.md`).
- **DESCARTADO** · Ventana de historial del sentido 15 → 20/40/60/120 min · fuera_de_v parte 2 (ebcb64b; G2, 15 líneas × 2026-09-15; vale el relativo) · entran 8 de 24 669 pasos; fantasma +0,4 / +2,1 / +3,6 / +4,4 pts. Queda en 15 min.
- **VIGENTE** · Distribución por línea · `vara_capa1/distribucion/` (4717ade; G1) · 50 % del fantasma en 29 líneas; top 34, 28, 21, 132, 39. Sospechosas de recorrido faltante entre las de un ramal: 159, 102, 108, 177.
- **EN CURSO** · Caballitos 34 / 132 / 42 y generalización · `caballitos/` (sin commit; G1 contra G2; otro agente) · 34: servicio corto Liniers–Palermo sin recorrido (56 % de las salidas). 132: la vuelta repite el ramal de la ida del mismo coche 95,5 % (base 51 %); memoria ≤ 3 h bajaría fantasma 11,6 → 5,2 % (q ajustada en los mismos días, optimista). 42: G2 inflaba el no anunciado sobre pasos 22,3 → 15,1 %; coches estacionados a ≤ 45 m del recorrido. `caballitos/INFORME.md` (generalización) todavía no existe.
- **NO PASA (criterio 1 por poco; pasa 2 y 3b)** · Parche de ramal de CuandoSubo de producción (CS-app: route_id del último ping → terna → shapes de `ramal_cuandosubo.json`, sentido forzado), regla de la app replicada · `cs_app_capa1/INFORME.md` (2026-12-12; filas de `ramal_bayes/v2_10d`, g1p, 12 líneas × 7 días de octubre con la foto 8b313f3 del ROUTE_AGENCY_MAP; septiembre sin mapa vigente) · 2–15 macro A → CS-app (F2-cal; D): Brier 0,080 → 0,063 (0,072; 0,038), CS-app − A −0,0168 [−0,0364, +0,0010], cierra 40 % de la brecha (59 % fantasma, 49 % no anunciado); empeora solo la 42 (+0,025, oráculo no mejora). 39/107/132/168 cierran 67–84 %; 26, 124, 151 sin dato (route_id de otra línea o ausente); 42 y 50 con 65 y 21 % de restricciones contra el ex post. 39 con verdad CS: Brier 0,128 → 0,053 (oráculo CS 0,018), 69 % de la brecha. El efecto está en el tramo exclusivo y los coches ambiguos; en la salida de cabecera casi no hay route_id útil.

### 1.2 Prior de ramal por cabecera (`prior_ramal_cabecera/INFORME.md`)
- **VIGENTE (techo)** · Ronda 1, 8 líneas · 422d0ed (viajes G1; contexto ex post) · con los despachos previos conocidos, 39 acc 0,37 → 0,70, 168 0,54 → 0,72, 132 0,57 → 0,69; la secuencia (rotación) explica casi todo; hora × día solo sirve en la 42. Contra CuandoSubo: −2 pp.
- **REPETIDO** · Ronda 2, 48 líneas (29 con cabecera multi-ramal) · 422d0ed · cq vs freq 0,579 → 0,703 de acc; gana en 28/29 · techo ex post; lo cubre la etapa 1 (78 líneas, mismo techo).
- **SUPERADO** · Prior causal, 14 líneas · 964fb35 (G1) · D = 300 s: 0,472 → 0,564 (techo 0,670) · por la etapa 1, que lo contiene con las mismas cifras.
- **VIGENTE** · Etapa 0: clasificación de las 129 líneas · G1 · 51 `unico`, 4 `separable`, 74 `compartido`.
- **VIGENTE** · Etapa 1: prior causal en 78 líneas · G1 · D = 300 s, acc / logloss: freq 0,596 / 0,794, causal 0,645 / 0,713, techo 0,717 / 0,630 (recupera 49 % del logloss). Revelación del propio coche: 12,2 % a 5 min (cifra de `ramal_bayes`; el informe decía 12 / 13 %), 41 % a 40 min. El cuello es la revelación, no el prior.
- **DESCARTADO** · Etapa 2: más contexto (L hasta 12, W hasta 24 h) · re-corrida G1 4717ade · L = 3 y 90 min alcanzan; L 3 → 12: +0,007 acc; cuotas en 6–24 h empeoran (0,690 → 0,696).
- **DESCARTADO / VIGENTE** · Etapa 2b: granularidad temporal · G1 · día de la semana, mezcla por ventana y feriado propio ≤ 0,002 de logloss (descartados); origen móvil (recalcular tablas cada día) +0,005 (único que rinde, chico).
- **SUPERADO** · Etapas 5a y 5a-bis · G2, `r20261126`, vara titular · reglas i/ii/iii, `ctrl_min`, C1–C5, umbrales L/H describen la lista, no la identificación.
- **SUPERADO** · Métricas v2 E0 · vara titular · solo verificó que las métricas nuevas cierran con las viejas.
- **VIGENTE (población 0–40)** · Métricas v2 E1: Brier de P para todos los visibles · 4717ade (G1; 78 líneas × 4 días; población V con ETA ≤ 40 min, no el conjunto 2–15; M2 / M3 con cifras G2; en 2–15 ver línea siguiente) · el prior mezclado E cierra 10,4 % [7,1; 14,8] de la brecha 1/n → oráculo (criterio D.3: no cumple; «sigue» pedía ≥ 25 %); calibrar 1/n sin prior (Acal) cierra 15,4 %; prior calibrado sobre eso ~10 %; en cabeceras empeora (−29 %); ignora el ramal ya revelado (Brier 0,212 vs 0,181).
- **CERRADO** · E1 en el conjunto vigente 2–15 · c93c8fb (G1) · 78 líneas: E cierra 11,1 % [7,5; 15,8] (zona gris, no se adopta; 14 líneas: 7,8 %, se descarta; en cabeceras −33 %); calibrar v0 (Acal) cierra 3,2 % [1,7; 4,9] → se descarta (el 15,4 % de 0–40 venía de < 2 y 15–40).
- **VIGENTE (signo)** · Métricas v2 E2: robustez de la verdad · G2, no re-corrido · ningún signo cambia; con H = 20 min o solo tramo exclusivo la brecha sube a 11–12 %. Línea 39 con `verdad_39`: brecha 0,6 %, el prior no mejora P en la 39.
- **VIGENTE** · `ramal_bayes/`: evidencia blanda ping a ping × prior · ac54d59 (G1, 78 líneas) · a 5 min, P ≥ 0,9 correcta: 12,2 % regla dura, 24,9 % posterior con prior causal, 9,0 % evidencia sola; logloss 0,713 → 0,597 (techo 0,630). No acorta la revelación; da `p` calibrada por salida. Efecto en la capa 1: línea siguiente.
- **NO PASA (versión 1; se rehace)** · Filtro de ramal como fuente F de la capa 1 · f291f12 · `ramal_bayes/capa1/INFORME.md` (G1, 129 líneas × 4 días, sin re-correr el replay) · 2–15 macro A → F (D): fantasma 14,8 → 12,6 % (6,1), no anunciado 11,6 → 9,4 % (1,0), Brier 0,097 → 0,095 [F − A IC95 −0,007, +0,002] (0,049); 24 líneas empeoran Brier > 0,01 (151 +0,097). No cumple el criterio: con prior freq y 40 min de pings queda confiado y equivocado (P < 0,1 pasa en 22 %). Siguiente versión: historial de 2 h por coche en el servidor (salida detectada casi siempre, memoria del viaje anterior deducida en vivo) y `p` calibrada en días fit; no es repetir esta.
- **NO PASA (criterio 3; pasa 1 y 2)** · Fuente F versión 2: historial por coche en el servidor, memoria del viaje anterior en vivo, calibración / logit condicional en fit · `ramal_bayes/v2/INFORME.md` (G1, 129 líneas × 4 días; elegido F2-ml (c) por logloss en fit-valid, H = 4 h, evidencia 2 h) · 2–15 macro A → F2 (D): fantasma 14,8 → 11,8 % (6,1), no anunciado 11,6 → 9,1 % (1,0), Brier 0,097 → 0,081 [F2 − A −0,016 (−0,021, −0,011)] (0,049), cierra 33 % de la brecha de Brier; 15–40 también gana. Empeoran > 0,01: 24, 34, 61, 62, 93 (F2-cal: 34, 61, 62; en 34 y 61 el oráculo tampoco mejora a v0). Memoria en vivo: con 30 min–1 h no existe; 4 h recupera 72 % de la ganancia de la ex post.
- **VIGENTE (sin efecto)** · Historial de 61 y 62 unido por patente (`license_plate`) en F2 · `ramal_bayes/v2/patente_61_62/INFORME.md` (G1, 61 y 62 × 4 días, 2–15 min; patente confiable en 6 días: 100 % de pings, 0 ids con 2 patentes, 0 pings simultáneos a > 1 km) · cambia el viaje anterior de 35 de 911 consultas; Brier macro 61/62 F2-ml (c) 0,1319 → 0,1320, sin diferencia con IC95 fuera de 0 en Brier, fantasma ni no anunciado; propuesta de dato declarado para `bondi/red`.
- **VIGENTE · CANDIDATO A SERVICIO V1 (F2-cal; decisión del usuario, 2026-12-08: vale la forma 3b, con exclusión por regla de las líneas donde el oráculo no mejora; en arreglo la 34 en `v2_10d/fix34/` y la 61/62 en `v2/par_61_62/`)** · F2 de `ramal_bayes/v2` sin re-ajustar, en 10 días con G1 + 34A · `ramal_bayes/v2_10d/INFORME.md` (g1p = G1 + `propio_34A`, export `path_v4_l1_s1_g1p`; hábiles 09-15, 09-16, 10-05, 10-07, 10-08, 10-09, sábados 09-19, 10-10, domingo 10-04, feriado 10-12; ponderado por tipo de día y simple) · 2–15 macro ponderado A → F2-cal / F2-mlb (D): Brier 0,097 → 0,083 / 0,082 (0,049), F2-cal − A −0,015 [−0,019, −0,011]; fantasma 14,9 → 12,4 / 12,1 % (6,1); no anunciado 11,7 → 10,0 / 9,6 % (1,0). F2-cal: criterio 3 lo rompen solo 34 (+0,058) y 62 (+0,010), donde el oráculo no mejora a v0 → pasa sin esas líneas, no con todas; F2-mlb no pasa ninguna (93, 151). 34 con 34A: A 0,106, F2-cal 0,164 (F2 no conoce el 34A). Residuo F2-cal − D: 50 % en 23 líneas, 80 % en 51, tan repartido como el de v0.
- **VIGENTE (parcial)** · Unidad por vehículo (patente) en 61 y 62, candidatos = los 4 recorridos · `ramal_bayes/v2/unidad_61_62/INFORME.md` (pseudo-línea 61+62, verdad por patente, 2–15 min, 10 días) · el cambio de línea es casi todo del circuito B (62B → 61B 61 %, 61B → 62B 70 %); P por vehículo vs A0: Brier micro −0,008 [−0,019; +0,003], fantasma −1,05 pts, no anunciado +4,1 pts (la salida del coche en Constitución es el cuello); oráculo por vehículo −0,016 (IC < 0).
- **VIGENTE** · F2 por vehículo para el par declarado 61/62 (patente, 4 candidatos, viaje anterior en vivo, forma y parámetros de F2-cal con tablas del par) + probabilidad de salida de cabecera (general) · `ramal_bayes/v2/par_61_62/INFORME.md` (10 días de v2_10d, verdad por patente, 2–15) · micro A0 → F2-par (D): Brier 0,0728 → 0,0689 (0,0574), F2-par − A0 −0,0039 [−0,0156; +0,0070]; fantasma −1,25 pts (IC < 0), no anunciado +1,0 (IC incluye 0). La p de salida baja Brier (−0,0047, IC < 0) y lleva el fantasma de Constitución al del oráculo (15,8 vs 14,4 %), pero el no anunciado ahí queda en 35 % (oráculo 7,6): está calibrada y no es filosa; falta una señal de orden de despacho.
- **NO ALCANZA (la 34 sigue > 0,01)** · Tablas de F2 de la 34 (freq, prior token, memoria, descriptores) recalculadas con g1p en los 14 días fit, sin re-ajustar parámetros, y por qué el oráculo no mejora a v0 · `ramal_bayes/v2_10d/fix34/INFORME.md` (10 días de `v2_10d`, ponderado) · Brier 34 F2-cal − A +0,058 → +0,044 [+0,015, +0,074] (F2-mlb +0,063 → +0,053). Causa común: geo3 etiqueta los cortos como 34-B (el 34A es prefijo geométrico del 34B; 68 % de los «34-B» al norte no pasan del km 13,5): el exceso del oráculo es fantasma en paradas ≥ km 13,8 con ex post 34-B (228 % del exceso neto) y las tablas le dan al 34A 4 %.

### 1.3 Memoria del ramal por coche
- **DESCARTADO (168)** · Persistencia del ramal, junio 2026 · `explore_168/`, `docs_old/skills/168_ramal_analysis.md` · ramal del viaje previo 62 % vs base 50 %; patente, hora, `trip_id`, odómetro 48–62 %.
- **DESCARTADO (39)** · `ramal_persistencia_39/` · c3c2e26 (G1 + CuandoSubo) · 35,7 % vs 36,3 % del más frecuente (ida → vuelta 35,2 %); con viajes confirmados 53,0 vs 54,8 %.
- **VIGENTE** · Memoria del ramal entre viajes sobre el prior causal · 6032a2b, `ramal_bayes/historial/` (G1; 20 líneas de mayor error + 39/132/42) · suma en las 20 (IC95 < 0; 15 con −0,10 o más); 78 líneas logloss 0,723 → 0,555, posterior a 5 min 0,597 → 0,458; 39 +0,001. Memoria en la vuelta inmediata (≤ 2 h), en una cabecera por línea. Usa la etiqueta ex post del viaje anterior: en vivo hay que deducirla del caché de 2 h. Distinta de la ventana de sentido (`HISTORY_S`, cerrada).
- **EN CURSO** · Memoria ida → vuelta por línea · `caballitos/` · 132: 95,5 %; 42 hacia Pompeya: 79,5 % (base 47,8 %), hacia CU 41,8 % (base 68 %); 34: 50 % vs 56 %. Depende de la línea: no generalizar el «sin utilidad» de 39 / 168.

### 1.4 Sentido y asignación
- **VIGENTE** · Asignación geo3 (T = 45 m, M = 20 m) · `data/ml/v2b/diag/asignacion/ASIGNACION_RECORRIDO.md` · 98,4 % de los pings válidos a ≤ 45 m.
- **VIGENTE** · Sentido por geometría (contrato 2.1) · e7479f7 · 60 % de los puntos con sentido por geometría; 39: 28–45 %.
- **VIGENTE (regla) / SUPERADO (números)** · Regla `trailing_run` contra ≥ 80 % de la ventana · `docs_old/vara_titular_2026-12/replay/BARRIDO_SENTIDO.md` · no anunciado 16,5 → 8,7 % con la vara titular. La regla sigue (contrato 2.3).
- **SUPERADO** · Primer minuto con un solo ping · vara titular · fantasma 35 % · falta medirlo con la capa 1 por cantidad de pings.
- **DESCARTADO** · Sentido de marcha por `route_id` del feed CABA (sentido, no ramal: distinto del ítem 15 de «No repetir») · `sentido_route_id/INFORME.md` (G1, 129 líneas × 09-16, 09-17, 09-19, 10-04; 2–15 min) · pureza route_id → sentido 0,95; en la vuelta el route_id nuevo aparece P50 2,4 min después de salir y v0 confirma el sentido P50 1,9 min (route_id primero en 32 % de las vueltas); en la cabecera el coche no tiene route_id. Neto sobre el techo de sentido + cabecera (criterio ≥ 25 %): R0 (último en 15 min) −21,6 %, R1 (solo el último ping) −0,4 %, R2 −1,2 %, R3 (corte en la cabecera) 3,5 % [2,7, 4,2]; correcto bruto ≤ 28 %.

### 1.5 Filtros medidos con la vara titular
- **SUPERADO** · Oráculo de ramal en el replay · b5b62ae (12 líneas) · fantasma de la lista 24,0 → 17,4 % · por la línea de base de la capa 1 (v0 contra oráculo).
- **SUPERADO** · Parche de ramal de CuandoSubo · fantasma 18,2 → 11,9 % · vara titular; re-medido con la capa 1 en `cs_app_capa1/` (1.1); además CuandoSubo no es entrada del producto.
- **DESCARTADO** · Descartar el coche detenido · fantasma −0,7 pp, no anunciado +0,5 pp (10 de 10 días).
- **SUPERADO** · Coche que ya pasó (bajarlo / sacarlo) · −3,3 s de MAE del próximo coche · en la capa 1 el 98 % del «ya pasó» quedó en la franja < 2 min.
- **VIGENTE (clasificación) / SUPERADO (números)** · Causas de fantasma y no anunciado (`FALSAS_ALARMAS.md`, `OMISIONES.md`) · la clasificación sirve de diagnóstico; las tasas las reemplaza la capa 1.

## 2. ETA del modelo (capa 2)
- **VIGENTE** · A0 / A1 / A3 / por tramos, E0–E2 y pasos 6.2.x · RESULTADOS · por tramos 101,9 s global vs A3 107,9 (control 220 vs 293), confirmado con 2 semillas.
- **DESCARTADO** · Velocidad observada por celda (techo de tránsito, 6.2.1) · ≤ 2,2 % con oráculo, 1,2 % realista.
- **VIGENTE** · Segmentador geo2 (v2b) · `start_unknown` 31,2 → 17,7 %.
- **DESCARTADO** · Pérdidas `pinball`, `pinball_inv`, `pinball_band` contra L1 · solo corren el anuncio (`pinball_band`: llega antes 7 % pero MAE 61,4 vs 55,3 s).
- **VIGENTE** · Paradas por tramo · seen sin efecto, heldout −5,6 s (adoptado desde v3).
- **SUPERADO** · v3, 48 líneas · heldout 90 → 67 s · por v4.
- **VIGENTE** · v4, 129 líneas (producción) · 55,5 s en las 46 de v3 (v3: 55,1).
- **DESCARTADO** · v3full (train desde 2026-03-28) · seen −1 s, control +1,7 / +4,7 s, 3,2× el costo.
- **DESCARTADO** · Tránsito actual por tramo · −1 s en seen; no se porta.
- **DESCARTADO** · Objetivos en paradas reales · seen −0,4 s, heldout +4,7 s.
- **DESCARTADO** · Factor de anuncio · decisión del usuario: solo corre el anuncio.
- **VIGENTE** · Piso del ETA por coche (gemelos) · `piso_gemelos/` (376f35a; G1) · tramo 1000 m, 3–7 min: gemelo 49,9 s vs modelo 49,6 s. El modelo está en el piso.
- **VIGENTE** · Ruido de la verdad, error por tramo, feriados · `data/ml/ruido_tramos_feriados/` · ruido ~7 s; primeros 600 m cuestan 0,3 s de MAE; feriado sesgo −28 s.
- **DESCARTADO** · Historial de otros coches 20 / 60 min / día («coche de adelante») · MAE por coche 55,12 vs 55,15 s.
- **VIGENTE** · Consistencia temporal del anuncio · sube > 60 s en 0,7 % de los pasos; no hace falta suavizar.
- **VIGENTE** · ETA de CuandoSubo contra el modelo (8 días de noviembre, 5 líneas) · MAE por coche 78 vs 50 s.
- **VIGENTE** · Error por coche · 54 s en 3–7 min, igual a la vara del modelo (la parte «próximo coche» es vara titular).
- **VIGENTE** · Eval ampliado de las 8 líneas habilitadas el 2026-11-22 · `data/ml/v4_eval_ext/`.

## 3. Recorridos y geometría
- **VIGENTE** · Fecha del cambio de la 42 (Trambus) · `caballitos/42` (`fecha_cambio.py`) · un solo cambio en lo grabado: 2026-11-25 entre 01:09 y 01:35.
- **SUPERADO** · Recorridos nuevos de la 42 y de las líneas que más cambiaron · `recorridos_nuevos_42/`, `recorridos_nuevos_lineas/`, RESULTADOS · vara titular; las cifras de 47 y 132 son efecto de sacar los 6 recorridos (inválidas).
- **VIGENTE** · Auditoría de geometría G1 / G2 · `AUDITORIA_2026-12-05.md` · días ≤ 2026-11-24 se miden con G1; titular de la capa 1 14,9 → 14,8 % macro; 9 líneas cambian > 1 pt; E1 9,1 → 10,4 %.
- **VIGENTE** · Ramales oficiales sin OSM: 152 · `fraccionados/152/` (G1, 25 días del período de validación, viajes por lectura de la grabación) · falta 152B La Boca – Est. Bartolomé Mitre (A cortado 2 km antes de Olivos): 3,8–4,0 % de las salidas hábiles (~18 por sentido y día), casi nulo en fin de semana; giro observado a 28–34 m de la cabecera oficial. El daily v4 no sirve para ver dónde empiezan o terminan los viajes.
- **VIGENTE** · Relevamiento de ramales faltantes, 129 líneas · `fraccionados/relevamiento/` (G1 + 34A, 25 días, 1,44 M viajes; capa 1 antes / después en 4 líneas × 10 días) · no encaja 24,3 % de los viajes: fraccionado 6,4 %, ramal efectivo 2,4 %, variante local 1,2 %, corrección de trazado 7,3 %, desvío / feria 1,0 %, cambio 0,2 %, ruido 5,8 %; 203 fraccionados y 80 ramales efectivos candidatos (`salidas/candidatos.csv`); techo de su peso: fantasma macro v0 14,9 → 13,5 %; cargar 152B / 194F / 164 Monte Grande / 117 Liniers: Brier v0 −0,013 / +0,021 / −0,024 / +0,001, oráculo solo mejora en 164 (geo3 elige la madre larga). Desvíos detectados: obra en Palermo 10-08 → 10-13 (59, 64, 118, 60), miércoles en Congreso (8 líneas).
- **VIGENTE** · Equivalencia de la mudanza a `red` · `mudanza_red/` · IGUAL byte a byte (17 parquets, fixture de 19 945 casos).

## 4. Datos y verdad de campo
- **VIGENTE** · Verdad de cruce firme · `docs_old/vara_titular_2026-12/replay/VARA_CORREGIDA.md`, ARQUITECTURA §5 · base de las tres capas.
- **VIGENTE** · `verdad_39` (`route_id` CABA con numeración de CuandoSubo) · `prior_ramal_cabecera/verdad_39/README.md` (dba63c3) · 112 296 viajes usables (77 %) tras verificar y corregir el mapeo por fecha (3ee77ee, `ramal_bayes/verdad39/`; antes 112 229, ningún usable cambió de ramal); acuerdo con el ex post 0,959 en 112 287 (A 0,973 según CS; lo que el pipeline llama A lo confirma CS en 0,895); 35 días defectuosos. Cifra vigente del acuerdo en la 39.
- **VIGENTE** · Acuerdo ex post – CuandoSubo de la 39 con los 12 recorridos (39D/E/F, rama `recorridos-39DEF`) · `prior_ramal_cabecera/verdad_39/README.md` (`acuerdo_12.py`, 2026-12-11) · ramal base 0,960 con 6 y con 12 (104 296 usables que empatan); geo3 casi nunca elige un fraccionado (39D 1,0 %); con 39D/E/F como ramales propios 0,859.
- **VIGENTE** · Vara de la capa 1 de la 39 con verdad de CuandoSubo · `vara_capa1/verdad_cs_39/INFORME.md` (2026-12-11; filas de `ramal_bayes/v2_10d`, g1p, 7 días foto) · 0,35 % de las filas 2–15 cambian de y; F2-cal − A Brier −0,0035 con las dos verdades (diferencia 0,00006); oráculo ex post 2,5 → 2,9 % de fantasma, oráculo CS 2,5 %; la vara ex post sirve en la 39. El error del oráculo está en el 39D (fantasma 16–18 % contra 7 %).
- **SUPERADO** · Acuerdo ex post – CuandoSubo de la 39 en 3 días (`ramal_persistencia_39`) · 90,7 %, A 74 % · dato viejo, por `verdad_39`.
- **ABIERTO** · Hora real del ping CABA (`ts` estampado por lote; `CABA_TS_OFFSET_S` = 60 s sin verdad de campo) · ARQUITECTURA §11.6.
- **SUPERADO** · `velocidades/` (agosto 2026, velocidad contra límite) · fuera del tema ETA; la feature de tránsito lo reemplaza. `headway_analysis/`, `a3_eval/`: A3, sin informe.

## 5. Producto y presentación (capa 3)
- **SUPERADO** · Todo lo medido con la vara titular: MAE del próximo coche, primer arribo dentro de ±2 min (81,5 %), descomposición (a)–(f), «sin aviso firme», avisos de calidad baja de §6.1 (provisorios), `ctrl_min` · describen la app vieja. La capa 3 está sin medir.

## 6. Historia (`docs_old/`)
- **SUPERADO / DESCARTADO** · A3, ramal por `route_id` (`research_direction_routeid.md`, `research_ramal_id_approaches.md`), plan ML y research de junio, `ARQUITECTURA_historia.md` · `route_id` está muerto; A3 reemplazado por el modelo por tramos. Solo para saber qué no volver a hacer.

## No repetir
1. **Memoria del ramal entre viajes en la 39 y la 168**: 35,7 % vs 36,3 % del más frecuente (39); 62 % vs 50 % (168). No vale para 132 / 42 en la vuelta (95,5 % / 79,5 %, `caballitos/`); reabierta como prueba chica en otras líneas (`ramal_bayes/historial/`, en curso).
2. **Ventana de sentido > 15 min**: entran 8 de 24 669 pasos fuera de V; fantasma +0,4 a +4,4 pts.
3. **Más historial de otros coches** («coche de adelante», 20 / 60 min / día): MAE por coche 55,12 vs 55,15 s.
4. **Más contexto en el prior de cabecera** (L > 3–4, W > 90 min, cuotas largas): L 3 → 12 suma +0,007 de acc; cuotas de 6–24 h empeoran 0,690 → 0,696.
5. **Granularidad temporal del prior** (día de la semana, mezcla por ventana, feriado propio): ≤ 0,002 de logloss.
6. **Prior de cabecera como ganancia grande**: cierra 10,4 % de la brecha sobre ETA 0–40 min (pedía ≥ 25 %; en 2–15: 11,1 %, c93c8fb); crudo, −3,3 %; en la 39, 0,6 %. Re-medirlo otra vez con otra geometría o en más líneas no cambia la conclusión (rondas 1–2, causal, etapas 1, 2, 2b, 5a, 5a-bis, E1, E2 ya lo hicieron).
7. **Evidencia blanda para acortar la revelación**: sola, 9,0 % de P ≥ 0,9 correcta a 5 min contra 12,2 % de la regla dura (`ramal_bayes`). Sí sirve como `p` calibrada.
8. **MAE del próximo coche, lista de 5 y «sin aviso firme» como vara**, y reglas que convierten P en grupos (i/ii/iii, `ctrl_min`, C1–C5, umbrales L/H): vara superada el 2026-12-03.
9. **Mejorar el ETA por coche como prioridad**: modelo 49,6 s vs gemelo 49,9 s; margen ≤ 2–7 s.
10. **Pérdidas asimétricas o factor de anuncio**: solo corren el anuncio (`pinball_band`: MAE 61,4 vs 55,3 s).
11. **Más días de train (v3full)**: −1 s en vistas, +1,7 / +4,7 s en control, 3,2× el costo.
12. **Objetivos de entrenamiento en paradas**: +4,7 s en no vistas.
13. **Tránsito por celda / grilla**: ≤ 2,2 % con oráculo; la feature de tránsito, −1 s.
14. **Descartar el coche detenido**: no anunciado +0,5 pp.
15. **Ramal por `route_id`, `trip_id`, patente u odómetro**: `route_id` muerto; patente y afines 48–62 % (168).
16. **Hora × tipo de día como prior único** (salvo la 42): +0,054 de logloss sobre freq; la secuencia hace el resto.
17. **Reglas por paradas para expresos y semirrápidos**: decisión del usuario; como mucho velocidad como evidencia blanda.
18. **Medir días ≤ 2026-11-24 con G2 o con los `line_shapes` actuales**: usar G1.

## Preguntas abiertas
- **Más días para la capa 1** (ARQUITECTURA §11, ítem 14): todo lo de identificación se mide en 4 días (09-15, 09-16, 09-19, 10-04); el ETA usa los 30 del período de validación. Sirve para elegir candidatos; antes de adoptar un servicio v1, medir en el período completo y luego en días posteriores con los recorridos de cada fecha.
- **Servicio v1** (ARQUITECTURA §11.2–§11.3): su fuente de `p` es el filtro calibrado F2-cal (`ramal_bayes/v2`), candidato desde 2026-12-08 (decisión del usuario): pasa el criterio en 10 días, Brier 0,097 → 0,083, fantasma 14,9 → 12,4 %, no anunciado 11,7 → 10,0 % (`v2_10d/INFORME.md`, 147859c). Historial por coche en el servidor: 4 h (decisión del usuario, 2026-12-08; con 2 h se recupera el 61 % de la ganancia de la memoria del viaje anterior, con 4 h el 72 %). Pendiente: 34 y 61/62.
- **Σ p < 1**: probabilidad de que el coche no haga ningún recorrido hacia adelante (viaje que se corta: 2,2 pts de fantasma; sin ex post 1,4; coches estacionados junto al recorrido, 42).
- **Viaje siguiente en la terminal** (4,6–5,0 % de los pasos fuera de V): qué recorrido arranca el coche; cortar el historial en la vuelta.
- **Memoria del ramal entre viajes por línea** (132 sí, 39 y 168 no): generalización a las 129 en `caballitos/` y prueba chica en 20 líneas en `ramal_bayes/historial/` (6032a2b: suma en las 20).
- **Coches de adelante** (encadenar la revelación): sin medir.
- **Por qué el prior empeora cerca de la cabecera** (brecha −29 %): sin investigar.
- **Servicios sin recorrido y ramales faltantes**: corto de la 34; la 8 tiene 6 recorridos y el usuario indica 10–12; sospechosas 159, 102, 108, 177.
- **Líneas débiles** (§11.0): diagnóstico con la capa 1 y criterio de salida, sin definir.
- **Recorridos con vigencia por fecha** (P2 de la auditoría, `bondi/red`) y reentreno con recorridos que cambiaron (§11.0b).
- **Drift después del 2026-11-10** (§11.7): bloqueado hasta ~mediados de diciembre.
- **Corrección de hora** con registros «Pasó» (§11.6, ~100 pasos).
- **Capa 3** con `bondi/packages/core`: sin medir.
- **Primer minuto** por cantidad de pings con la capa 1 (§11.10); colas y lluvia (§11.8); generalización a ramales o tramos nuevos (§11.9); atributos OSM por tramo (§11.11); ritmo propio (§11.5, baja); tránsito por zona (§11.13).
- **Expresos y semirrápidos** (194, 57, 60, 21, 28, 180): dentro del total, sin plan.
- **Retrocesos > 150 m** entre pings válidos en 26–34 % de los viajes de 15, 42, 124 y 92 (bucles; ARQUITECTURA §4.5).
- Etapas 2 / 2b en las 129 líneas y en 151 / 168 (declarado pendiente; bajo valor esperado).

## Ex post por extremos y confusión CuandoSubo (2026-12-13)
- **VIGENTE (sin commitear; regla en worktree `bondi-expost-extremos`, rama `expost-extremos`)** · Ex post que separa recorridos por dónde empieza y termina el viaje (`red.geo_assign.best_trip_shape`) · `expost_extremos/INFORME.md` (7 días de octubre, 186 días de la 39, recorridos de producción 2026-12-11) · 39 contra verdad_39: 39D/E/F de 1,0 / 0,1 / 0,1 % a 89,4 / 91,5 / 92,6 % (155 días fuera del barrido igual), precisión 84 / 62 / 68 %, ramal base sin cambio; octubre: cambia 3,68 % de 385 980 viajes (2,79 % fuera de 34/39/132), espurios 0,6–0,8 % por revisión a mano (intervalo 0,2–1,8 %, CuandoSubo contradice 0,62 %); 34: el corto Liniers–Palermo pasa a 34A en 99,9 %; 132ME: falsos de fin de semana 6,3 → 0,7 %, reales hábiles 16,5 → 10,1 %.
- **VIGENTE (cotas inferiores; ex post nuevo)** · Tabla de confusión CuandoSubo x recorrido real por línea · `cs_confusion/INFORME.md` (mismos 7 días; foto del ROUTE_AGENCY_MAP 8b313f3) · 122 líneas con terna útil; 52 ganan > 0,5 bits; de las 12 del parche solo la 39 está entre las 10 primeras; 42 no separa sus tres ramales, 132ME y 50C sin terna, 106 sí informa 106 y 99A por separado; ventana de salida: 57 % de las ternas que repiten el route_id anterior difieren del resto del viaje. Control en la 39: el ex post nuevo ve 82 % de la información de verdad_39.

## Contradicciones e inconsistencias (resueltas 2026-12-06, decisiones del usuario)
1. **Modelo en producción.** Resuelta: `CLAUDE.md` dice `path_v4_l1_s1_r20261205` desde 2026-12-05; en «Mapa», `replay/` ya no figura como vara de producto (superada; vigente ARQUITECTURA §5, por capas).
2. **Acuerdo ex post – CuandoSubo de la 39.** Resuelta: vale `verdad_39` (0,959; A 0,973 / 0,895; 112 287 viajes; mapeo por fecha verificado el 2026-12-06, 3ee77ee, sin cambio de ramal). El 74 % de `ramal_persistencia_39` (3 días) queda como dato viejo superado en ARQUITECTURA §5 «Verdad», §11.12 y el informe del prior.
3. **¿Calibrar 1/n?** Resuelta: es diferencia de población. «No recalibrar 1/n» (`vara_capa1/INFORME.md`) vale para 2–15; el 15,4 % de E1 es sobre ETA 0–40 min. Anotado en `vara_capa1/INFORME.md`, ARQUITECTURA §11.2 / §11.3 y el informe del prior.
4. **E1 y la vara vigente.** Marcada: E1 (10,4 %, «no cumple») está rotulada como medida sobre ETA 0–40 min en ARQUITECTURA §11.2, tabla de §11 y el informe del prior. Resuelta: re-medida en 2–15 (c93c8fb): E 11,1 %, Acal 3,2 %.
5. **Estado del informe del prior.** Resuelta: el encabezado dice E0 superada (vara del titular), E2 vale solo por el signo (G2, no re-corrida), E1 G1 sobre 0–40 min con M2 / M3 en cifras G2 (también rotulado en la sección E1).
6. **132ME y la 47.** Resuelta: 132ME y los recorridos sin `official_ref` se usan (están en producción porque los coches los hacen). En RESULTADOS «Recorridos nuevos», 47 (68 → 207 s) y 132 (714 → 96 s) quedan como inválidos con remisión al registro de error del 2026-12-05. Lo de `caballitos/132` (el ex post con G1 inventa 12 viajes ME en fin de semana) queda como salvedad abierta de la verdad ex post en ARQUITECTURA §5 «Verdad» y §6.1, no como motivo para sacar 132ME.
7. **Historial del coche.** Resuelta: ARQUITECTURA §11.12 separa (a) ventana de sentido (`HISTORY_S`, 15 min; más historial empeora; cerrado) y (b) memoria del ramal entre viajes (39 y 168 sin utilidad; 132 vuelta 95,5 %, 42 79,5 %; reabierta como prueba chica en 10–30 líneas, `ramal_bayes/historial/`, en curso). §5 remite a (a).
8. **«Un recorrido».** Resuelta: aclarado en `vara_capa1/INFORME.md` (42 líneas con `n_ramales` = 1), en el informe del prior (etapa 1 y E1: 51 `unico` de la etapa 0) y en ARQUITECTURA §11.2.
9. **Pasos fuera de V con ping.** Resuelta: ARQUITECTURA §5 y la sección E1 del informe del prior dicen qué conjunto da cada cifra (8,4 % ≤ 15 min G1; 8,7 % 2–15 G1; 6,8 % E1 M3, pasos ≤ 10 min, G2).
10. **Revelación a 5 min.** Resuelta: vale 12,2 % (`ramal_bayes`); corregido en el texto, la tabla y el veredicto de la etapa 1, en ARQUITECTURA §11.2 y en este índice.
11. **«Siguiente».** Resuelta: ARQUITECTURA §11 (tabla, ítems 2 y 3) dice que el filtro de ramal (`ramal_bayes`, prior × evidencia blanda) es la fuente de `p` del servicio v1; versión 1 medida con la capa 1 en `ramal_bayes/capa1/` (no pasa).
12. **«Vara vigente» en RESULTADOS.** Resuelta: las secciones que medían con la vara del titular dicen «vara del titular (superada 2026-12-03)»; la «vara vigente (§5)» que queda en «ETA de CuandoSubo» es la verdad de cruce firme, vigente para las tres capas.
