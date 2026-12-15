# Ex post que separa recorridos por sus extremos (2026-12-13)

## Pregunta
`best_shape_for_trip` + geo3 (ARQUITECTURA §4.5) elige entre recorridos compatibles el de menor error perpendicular mediano. Un fraccionado (39D/E/F), un corto (34A) o un final distinto de pocas cuadras (132ME contra 132B) ajusta igual que su madre y casi nunca gana: de los viajes que CuandoSubo llama 39D/E/F, el ex post decía 39D/E/F en 1,0 / 0,1 / 0,1 % (`prior_ramal_cabecera/verdad_39/README.md`, «Con los 12 recorridos»). ¿Hay una regla general (sin casos por línea, sin paradas, sin reglas de expresos) que use dónde empieza y dónde termina el viaje?

## Regla (en `bondi/red`, rama `expost-extremos`, sin commitear)
`red.geo_assign.best_trip_shape(lats, lons, shape_indices, use_extent=True)` (worktree `C:\Users\LK\Documents\Dondeestaelbondi\bondi-expost-extremos`, base `main` d119502, `red` 0.2.0; 13 tests en `red/python/tests/test_expost_extremos.py`, 119 + 13 pasan). Es ex post y solo del pipeline, como `best_shape_for_trip`; no toca la asignación causal.
1. **Elegibles**: recorridos con ≥ `MIN_COMPAT_FRAC` (0,5) de pings compatibles (`compat_masks`); si ninguno, el de más pings compatibles (igual que `geometry_for_trip`).
2. **Ajuste**: error perpendicular mediano, error medio acotado a `TOL_M` y `forward_fraction` (≥ 0,6; si ninguno cumple, todos), como antes.
3. **Equivalentes**: los de mediana a ≤ `EQUIV_MEDIAN_M` (10 m) y error medio a ≤ `EQUIV_MEAN_M` (10 m) del mejor ajuste.
4. **Extensión**, por extremo del viaje (inicio y fin): `extent_mismatch_m` = metros que anda el coche fuera del recorrido antes del primer ping compatible (o después del último) + metros del recorrido que quedan antes de ese ping (o después). Si algún equivalente tiene su origen (o fin) a ≤ `TERMINAL_M` (2 500 m) del extremo del viaje, el extremo **informa** y falla el equivalente que está a > `EXT_TIE_M` (100 m) del mejor en ese extremo. Si ninguno está cerca, el viaje arrancó o terminó a mitad de camino (hueco de datos) y el extremo no informa. Ganan los que fallan en menos extremos; empates, por ajuste.
- Con `use_extent=False` queda el criterio anterior sin el prefiltro de 16 puntos de `best_shape_for_trip`. Ese refactor sola mueve 0,01 % de los viajes de la 39 y 0,18 % de los de octubre (702 de 385 980; 598 son viajes cortos que antes quedaban sin recorrido).
- `TERMINAL_M` es la tolerancia a viajes cortados antes de la cabecera: con 300 m el 39D sube a 24 %, con 600 m a 40 %, con 1 000 m a 65 %, con 2 500 m a 88 % (barrido abajo). Se eligió mirando la 39 (verdad_39) y 3 días de octubre; los 155 días de la 39 que el barrido no usó dan lo mismo que los 31 que sí (abajo).
- No usa paradas, `route_id` ni nombres. `prediccion colectivos/prediccion/pipeline/projector.py` y `v2/day.py` NO se tocaron: el pipeline sigue con la regla anterior hasta que `red` saque tag y se suba la versión (§4.5).

## Entorno
- `red`: importado del worktree por `sys.path` (los scripts afirman que `red.__file__` cae dentro del worktree y lo imprimen); el `red` 0.2.0 instalado en Python313 no se modificó. Recorridos: `proyectoconsola/data/line_shapes/` (660 ramales, 130 líneas, proyectoconsola c1163e2, solo lectura; incluye 34A y 39D/E/F). Segmentación `geo2`, grabaciones `Z:\grabaciones`. Python313, corridas largas con `keep_awake.py` verificado.
- Pings y route_id por viaje en `data/ml/expost_extremos/pings/{v39,oct7}/` (fuera de git; `viajes.py`), etiquetas en `data/ml/expost_extremos/{v39,oct7}/` (`evaluar.py`, `corrida_final.py`). `old` = `geometry_for_trip(assign="geo3")` del pipeline actual con esos recorridos.

## a) La 39 contra verdad_39 (186 días, `medir_39.py`, `salidas/acuerdo_39_v39.txt`)
Usables que empatan (coche, `t_ini`, `t_fin`) con verdad_39 con los 12 recorridos: 104 296 (10 252 de 145 708 viajes de verdad_39 no empatan por la segmentación nueva, como en `acuerdo_12.py`). Cambia el recorrido 12,95 % de los viajes de la 39.

| CuandoSubo dice | n | ex post anterior acierta | ex post nuevo acierta |
|---|---|---|---|
| 39A | 21 751 | 98,0 % | 94,6 % |
| 39B | 34 832 | 93,9 % | 91,0 % |
| 39C | 36 681 | 96,7 % | 93,5 % |
| **39D** | 6 131 | 1,0 % | **89,4 %** |
| **39E** | 2 321 | 0,1 % | **91,5 %** |
| **39F** | 2 580 | 0,1 % | **92,6 %** |

- D/E/F juntos: 1,0 % → 90,6 % (11 032 viajes). Ramal A–F: acuerdo 0,859 → 0,926. Ramal base (D/E/F como A/B/C): 0,9599 → 0,9595 (sin cambio).
- Los 155 días que el barrido de parámetros no usó: D 89,7 / E 91,6 / F 92,7 %; los 31 del barrido: 87,6 / 90,9 / 92,0 %. Mapa de foto: 90,3 / 91,1 / 94,0 %; mapa inferido: 87,2 / 89,4 / 89,0 % (ver `acuerdo_39_v39.txt`).
- **Precisión del ex post**: de lo que llama 39D, CuandoSubo confirma 83,5 % (antes 92 % sobre 65 viajes); 39E 61,7 % (antes 67 % sobre 3); 39F 68,0 % (antes 75 % sobre 4). Cuesta: 748 viajes que CuandoSubo llama 39A pasan a 39D (3,4 %), 993 de 39B a 39E (2,9 %), 1 116 de 39C a 39F (3,0 %) (no se midió cuántos terminan cerca de Constitución).
- Matriz (filas CuandoSubo, columnas ex post nuevo; todos):

| | 39A | 39B | 39C | 39D | 39E | 39F |
|---|---|---|---|---|---|---|
| 39A | 20 568 | 337 | 34 | 749 | 59 | 4 |
| 39B | 1 943 | 31 706 | 29 | 158 | 993 | 3 |
| 39C | 1 124 | 47 | 34 306 | 88 | 0 | 1 116 |
| 39D | 367 | 14 | 3 | 5 480 | 265 | 2 |
| 39E | 14 | 118 | 0 | 64 | 2 123 | 2 |
| 39F | 10 | 0 | 155 | 24 | 2 | 2 389 |

  Matriz anterior: 39A 21 313 / 389 / 39 / 5 / 0 / 0; 39B 2 099 / 32 698 / 33 / 0 / 1 / 0; 39C 1 210 / 7 / 35 461 / 0 / 0 / 1; 39D 5 790 / 276 / 5 / 60 / 0 / 0; 39E 79 / 2 239 / 1 / 0 / 2 / 0; 39F 33 / 0 / 2 543 / 0 / 0 / 3.
- De los 39D de CuandoSubo, 367 (6,0 %) quedan en 39A y 265 (4,3 %) en 39E: son viajes que terminan a más de 2,5 km de Constitución o cuyos extremos no informan. El techo no es 100 % mientras haya viajes cortados.

### Barrido de `TERMINAL_M` (1 de cada 6 días de la 39, 31 días; 3 días de octubre; `barrido.py`, `salidas/barrido.txt`)
Versión con eliminación secuencial de extremos (anterior a la regla final) y equivalencia por diferencia de 10 m:

| `TERMINAL_M` | 39D | 39E | 39F | cambios en octubre fuera de 34/39/132 (3 días) |
|---|---|---|---|---|
| 1 000 | 64,6 % | 87,9 % | 87,8 % | 3 244 |
| 1 500 | 66,4 % | 88,2 % | 89,1 % | 3 577 |
| 2 500 | 87,6 % | 90,9 % | 92,0 % | 3 688 |

Con la equivalencia por bin de 10 m (primera versión, 31 días): 300 m 23,8 / 68,9 / 66,4 %; 600 m 40,4 / 81,8 / 81,8 %. El 39D necesita llegar hasta 2,5 km: los viajes de la vuelta Chacarita → Constitución terminan en promedio a 1,5–2,5 km antes de la cabecera. La equivalencia por bin partía a recorridos de mediana 3,2 y 5,6 m en bins distintos (excluía al 34A de 35 puntos).

## b) Todas las líneas, 7 días de octubre (`medir_oct7.py`, `validar_cs.py`, `muestra_cambios.py`; 385 980 viajes, 129 líneas)
- Cambia el recorrido ex post en **14 190 viajes (3,68 %)**: 34/39/132 (16 651 viajes): 3 872 (23,3 %); resto (369 329 viajes): **10 318 (2,79 %)**. 47 de 129 líneas no cambian ningún viaje; 36 cambian > 1 %, 8 > 10 %.
- Hacia dónde (todos los cambios): 11 739 a un recorrido más corto (< 98 % del largo anterior), 863 a uno más largo, 1 588 de largo parecido. Fuera de 34/39/132: 7 893 / 839 / 1 586.
- Líneas con más cambios (`salidas/cambios_por_linea.csv`, `transiciones.csv`): 34 48,2 % (1 436 + 1 125 hacia 34A_ida / 34A_vuelta; ver c), 151 45,7 % (19481774 → 4020922, 1 451; 19481773 → 4020850, 336: variante de 24,3 km a una de 17,1 km; los viajes miden 16,6 km), 194 20,6 %, 164 19,2 %, 57 18,2 %, 28 15,2 %, 39 15,1 % (D 337 + 92, E 145 + 36, F 174 + 31), 182 12,6 %, 160 8,5 %, 42 7,9 %.
- **Revisión a mano de 48 cambios** fuera de 34/39/132 (12 por estrato de evidencia de extremos, `salidas/muestra_cambios.csv`; el estrato lo da el recorrido elegido):

| Estrato | Cambios | % de viajes | Revisados | Juicio |
|---|---|---|---|---|
| fuerte: inicio y fin ≤ 300 m | 2 264 | 0,61 | 12 | 12 plausibles: el recorrido nuevo explica los dos extremos y mide lo que el viaje; el anterior seguía de largo (1,1 a 4,5 veces) o arrancaba a mitad (57, 28, 151, 182, 86) |
| media: un extremo ≤ 300 m | 4 613 | 1,25 | 12 | 9 plausibles; 3 dudosos: fragmentos de 9 a 14 pings (28, 60) con 3 a 9 equivalentes |
| débil: ambos extremos entre 300 m y 2,5 km | 502 | 0,14 | 12 | 9 plausibles; 3 dudosos (160, 93, 188: el recorrido nuevo es más largo o igual que el anterior y el viaje termina a 1–2 km) |
| sin extremos: algún extremo > 2,5 km | 2 341 | 0,63 | 12 | 6 plausibles; 6 arbitrarios (viajes de 10–27 km que arrancan y terminan a mitad de recorrido; 28, 60, 164, 166, 114) |
| viaje antes sin recorrido (`sh_old` vacío) | 598 | 0,16 | 12 | fragmentos de 5–60 pings en la cabecera de líneas largas (160, 28, 21, 176); antes sin etiqueta, ahora con el único recorrido que ajusta |

  **Cambios espurios estimados: 0,66 %** de los viajes fuera de 34/39/132 (0,25 · media + 0,25 · débil + 0,5 · sin extremos = 2 450 viajes), 0,82 % sumando los fragmentos relabelados. El intervalo es ancho (12 por estrato; 0,2–1,2 %): **no se puede afirmar < 1 %**, pero el punto está por debajo.
- **Contraste independiente con CuandoSubo** (`validar_cs.py`, ternas por route_id con la foto 8b313f3; no usa extremos ni geometría de CuandoSubo): por par (línea, recorrido anterior X, nuevo Y) de los viajes que cambian, la distribución de ternas de los viajes que cambian se compara con las de los que quedan en X y los que quedan en Y (≥ 20 con terna en cada uno):

| Fuera de 34/39/132 | Viajes | % de los 369 329 |
|---|---|---|
| genuino (se parece a Y) | 1 238 | 0,34 |
| **espurio (se parece a X)** | **2 293** | **0,62** |
| mixto | 1 711 | 0,46 |
| indistinguible (X e Y comparten ternas) | 1 476 | 0,40 |
| sin referencia (≥ 20 viajes con terna en X o Y no hay) | 1 760 | 0,48 |
| sin terna (línea 151: sus route_id son de la 65; otras) | 1 840 | 0,50 |

  En 34/39/132: 2 704 genuinos, 21 espurios, 323 indistinguibles, 7 mixtos, 817 sin referencia (3 872). Fuera, CuandoSubo contradice al ex post nuevo en 0,62 % de los viajes (cota inferior: solo donde decide) y lo apoya en 0,34 %; extrapolando esa proporción a los 3 400 que no decide daría hasta ~1,8 %. Es consistente con 0,7–0,8 % de la revisión a mano solo si CuandoSubo y el ex post no discrepan por los mismos viajes: **la contradicción de CuandoSubo cae también en el estrato «fuerte»** (505 espurios de 1 904 en una corrida anterior de la misma regla), donde a mano no encontré errores. Líneas con más contradicciones: 28 (535 de 1 503), 57 (138), 164 (198), 31, 195, 180, 197, 105 (`salidas/validar_cs_oct7.txt`). En 28, 164 y 180 las ternas no separan variantes (mismo nombre, otro largo), así que «espurio» ahí puede ser que CuandoSubo no distingue.

## c) 34 y 132 (`medir_34_132.py`, `salidas/linea_34_132_oct7.txt`)
- **34**: caballitos/34 midió un servicio corto Liniers–Palermo (km 12–14 de 34B ida; arranca a km 6,5–8 de 34B vuelta) en 56,1 % de las salidas desde Liniers (4 días de septiembre/octubre) y sin recorrido. En los 7 días de octubre, con la misma definición aproximada (ex post anterior 34B con fin a 12–14 km / inicio a 6,5–8 km): 2 507 viajes (1 409 ida, 1 098 vuelta); **2 505 pasan a 34A (99,9 %)**. El ex post nuevo dice 34A en 57,6 % de los viajes de la 34 (antes 9,7 %) y 59,5 % de las idas desde Liniers (por día 55,6–61,6 %); 77,8 % de los 3 220 viajes 34A cumplen el criterio de caballitos, el resto son 34C que terminan en Palermo (84 de 34C ida, 34 de 34C vuelta) y viajes de 34B cortados cerca. El 34A cubre 12,9 km por viaje (p10 12,5, p90 13,0; largo del recorrido 13,06 km).
- **132**: caballitos/132 midió la excursión a Ministerio de Educación solo en días hábiles (7–11 y 15–19 h; 16–18 % de las idas del B), ninguna en fin de semana. Ex post 132ME: fin de semana y feriado **6,29 % → 0,72 %** (96 → 11 viajes de 1 526); días hábiles 13,16 % → 7,04 % (544 → 291 de 4 134); hábiles 7–11 y 15–19 h 16,48 % → 10,12 %. El ex post nuevo borra los falsos del fin de semana y también la mitad del 132ME de la vuelta (323 viajes 132ME → 132B vuelta, 22 → 132A): la diferencia de 2 cuadras en el origen de la vuelta (Ministerio contra Retiro) es del orden del ruido de posición del primer ping (≤ 300 m). Mejora precisión (falsos), baja recall (reales).

## Conclusiones
- **39**: pasa el umbral (D/E/F ≥ 80 %: 89,4 / 91,5 / 92,6 %; 155 días no usados en el barrido igual). Costo: precisión de 39E/F 62–68 % y 3 % de los viajes 39A/B/C pasan a fraccionados (viajes cortados cerca de Constitución).
- **Resto**: 2,79 % de los viajes cambia; espurio 0,6–0,8 % por revisión a mano y contradicción de CuandoSubo (intervalo 0,2–1,8 %). Sobre el umbral de 1 % no hay evidencia firme, pero tampoco se puede asegurar que esté debajo; el cambio se concentra en líneas largas con variantes anidadas (151, 194, 164, 57, 28, 182) y en viajes cortados.
- **34**: el corto Liniers–Palermo pasa de 0 (ex post anterior solo etiquetaba 34A en 9,7 %) a 99,9 % de lo medido en caballitos. **132ME**: el ex post nuevo reduce falsos de fin de semana (6,3 → 0,7 %) pero pierde la mitad de los reales en hábiles: dos cuadras no se separan por viaje.
- Para adoptar: sacar tag `red` (hoy sin commitear), cambiar `prediccion/v2/day.py: geometry_for_trip` para usar `best_trip_shape`, reconstruir datasets (cambia la etiqueta de 3,7 % de los viajes de octubre; 13 % de los de la 39) y rehacer la vara. No se hizo nada de eso.

## Archivos
`viajes.py` (extracción), `evaluar.py` (tres criterios por viaje), `corrida_final.py`, `barrido.py`, `resumen_barrido.py`, `medir_39.py`, `medir_oct7.py`, `validar_cs.py`, `muestra_cambios.py`, `medir_34_132.py`; `salidas/`: `acuerdo_39_v39.txt`, `barrido.txt`, `medir_oct7.txt`, `validar_cs_oct7.txt`, `muestra_cambios.txt`, `muestra_cambios.csv`, `cambios_por_evidencia.csv`, `cambios_por_linea.csv`, `transiciones.csv`, `linea_34_132_oct7.txt`.
