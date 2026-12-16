# Relevamiento de ramales faltantes en las 129 líneas (2026-12-11, reclasificado 2026-12-14)

> **MUERTO desde 2026-12-15 (decisión del usuario).** El planteo está mal: la búsqueda abierta de patrones en los GPS da sobre todo falsos (vueltas a garaje, desvíos, cortes ficticios por huecos de reporte). No usar sus candidatos ni sus cifras. Lo reemplaza `../oficiales/` (ramales legalmente existentes; ¿se hace?). Ver `experiments/INDICE.md`.

Versión vigente: 2026-12-14. Separa la «corrección de trazado» de la versión del 2026-12-11 en trazados (corrección, ramales faltantes en línea subcargada, cambio de recorrido) y cruza los candidatos con CuandoSubo y con las fuentes oficiales. El defecto que corrige y las cifras que cambian están en §7.

Período 2026-09-15 → 10-14, 25 días con grabación (hueco 09-27 → 10-01): 17 hábiles, 4 sábados, 4 domingos y el feriado del 10-12. Recorridos vigentes en el período: G1 + 34A (`data/ml/recorridos/g1_mas_propios/`). Viajes de `prediccion.replay.run.load_day` (segmentador geo2 + geo3, el de la vara) sobre la grabación completa de cada línea: 1 438 502 viajes ex post. La capa 1 antes / después se midió en 4 líneas y los 10 días de `experiments/ramal_bayes/v2_10d/`.

## Resultado

- **Un 24,3 % de los viajes (macro 24,0 %) no encaja entero en un recorrido cargado, y los ramales faltantes son algo menos de la mitad**: fraccionado 6,4 %, ramal efectivo 3,4 %, ramal faltante en línea subcargada 1,9 % (faltantes: 11,7 %) y variante local 1,7 % de los viajes. El resto: corrección de trazado 3,4 % (un solo trazado que hace casi toda la flota, sin el recorrido cargado), desvío / feria 1,2 %, cambio de recorrido 0,2 % y ruido / esporádico / maniobras 6,0 %. La versión del 2026-12-11 daba corrección 7,3 % y faltantes 8,8 % (§7).
- **La corrección de trazado de la versión anterior (7,3 %) se reparte así**: 1,9 puntos son ramales faltantes en línea subcargada (dos o más trazados alternativos que conviven: 159, 177, 86, 91, 145, 57, 51, 150…), 1,6 son candidatos que estaban escondidos en un grupo encadenado (ramal efectivo o variante local: 177, 79, 53, 178…), 3,4 siguen como corrección (102, 163, 119, 7, 193, 107, 161, 25…), 0,1 son cambio de recorrido (168 desde 09-18) y el resto desvío, feria o ruido. Por línea: 16 líneas con ramales faltantes en línea subcargada, 21 con solo corrección y 12 donde la corrección eran candidatos sueltos (§2.1).
- **Candidatos con repetición sostenida**: 203 fraccionados en 90 líneas (65 con ≥ 10 salidas por día hábil); 147 ramales efectivos (80 del 2026-12-11 + 67 separados de la corrección; 61 con ≥ 10 salidas por día hábil); 66 ramales y 2 fraccionados en línea subcargada (34 con ≥ 10 salidas por día hábil); 109 variantes locales. Con fuente oficial (geometría epok de GCBA, firme o media): 133 de 527; respaldados por CuandoSubo: 163 (56 por extremos, 107 solo por porcentaje, la señal más débil); sin dato de CuandoSubo: 23.
- **Peso en la capa 1 (cota superior)**: si cargar todos los faltantes (fraccionados + ramales efectivos + ramales en línea subcargada) llevara a cero la masa de error de los coches que los hacen, el bondi fantasma macro de v0 bajaría de 14,9 a 13,0 % (antes del 2026-12-14: 13,5 %) y el no anunciado macro (dentro de V) de 11,7 a 10,6 % (antes: 10,9 %); sobre todos los pasos, de 20,3 a 17,8 % (antes: 18,7 %). Son el 11,9 % de la masa de fantasma (antes: 9,8 %) y el 7,3 % de la de no anunciado. La corrección de trazado que queda pesa 2,9 % de la masa de fantasma (antes 6,0 %). Todo lo que no encaja sigue siendo el 25 % de la masa de fantasma. Sigue valiendo lo que esperaba el usuario: los faltantes existen y son muchos, pero no son la mayor fuente de error.
- **Lo oficial respalda, no crea**: de 181 ramales oficiales sin relación OSM (CNRT 2026-11-24 / GCBA), 63 tienen un candidato observado con geometría epok firme o media; 118 quedan «oficial, no observado» (84 sin ninguna otra señal, 26 que CuandoSubo marca, 10 con una coincidencia débil de texto). Eso no prueba que no circulen ni que circulen (§3.5).
- **Efecto medido al cargar 4 fraccionados** (152B, 194F, 164 Monte Grande, 117 Liniers): el Brier de v0 baja en 152 (−0,013) y 164 (−0,024), con IC95 < 0; sube en 194 (+0,021) y casi no cambia en 117 (+0,001). El bondi fantasma macro no se mueve con significación en ninguna. **El oráculo solo mejora en la 164** (Brier −0,011): en 152, 117 y 194 la etiqueta ex post (geo3) sigue eligiendo la madre larga para los viajes cortos, como en la 34 (`../../ramal_bayes/v2_10d/fix34/INFORME.md`). Mientras geo3 no separe recorridos que son prefijo uno de otro, cargar un fraccionado no arregla la verdad ni el oráculo.
- **De las 11 multi-ramal donde el oráculo no mejora a v0**, los faltantes pesan en 117 (21 % de viajes en el fraccionado de Liniers), 164 (19 %, Monte Grande), 194 (14 %, Plaza Italia), 92 (8 % fraccionado + 8 % ramal efectivo) y 42 (6 % + 8 %, con el cambio del Trambus de noviembre fuera del período). En 34 (con el 34A ya cargado), 61, 62, 114, 143 y 166 los viajes que no encajan son 5–10 % y casi todo ruido: su problema no son los ramales faltantes.
- **La 39 (Plaza Constitución) aparece como candidato y quedó cargada mientras corría esto**: 39D/E/F entraron a producción el 2026-12-11 (`proyectoconsola` 632dee3, otro trabajo); el relevamiento la marca `en_capa_propia_actual`. El 152B sale como candidato con 16,6 salidas por día hábil, igual que el estudio de la 152.

## 1. Método

### Unidades
- **Viaje**: viaje ex post del segmentador (geo2 + geo3) con ≥ 3 pings. Total: 1 438 502.
- **Giro**: fin de un viaje seguido por el siguiente viaje del mismo coche que arranca a ≤ 800 m, dentro de 45 min, sin hueco de pings > 10 min en el medio, con el rumbo invertido (> 120° entre los últimos ~300 m y los primeros ~300 m). **Giro anticipado**: a > 1 km de los extremos de todos los recorridos de la línea (G1 + 34A). Un viaje que termina por pérdida de señal no es giro.
- **Tramo fuera**: ≥ 2 pings consecutivos a > 45 m (T de `geo_assign`) de todos los recorridos de la línea, sin hueco > 5 min, ≥ 200 m recorridos entre el primero y el último. Se agrupan solo los **fuertes** (≥ 500 m y ≥ 150 m del recorrido más cercano), y se excluyen garaje (antes del primer viaje o después del último del coche en el día) y maniobras de cabecera (los dos extremos a ≤ 1 km de un extremo de recorrido). Escala del grupo: **trazado** (mediana ≥ 2 km o ≥ 500 m del recorrido; ramal efectivo) o **variante local** (calle paralela, rodeo corto).
- Los tramos fuera se buscan en todos los pings del coche, no solo dentro de los viajes: el segmentador corta el viaje cuando el coche sale del recorrido (FIT_M = 150 m), así que el tramo de un ramal efectivo suele quedar entre dos viajes.

### Grupos y patrón
- Grupo: celdas de ~400 m (giros) o ~250 m (tramos, rasterizados cada 100 m) con ≥ 3 eventos en ≥ 3 días distintos, unidas por vecindad; cada evento va al grupo con más de sus celdas.
- Por grupo y día: eventos, coches con el evento / coches de la línea con viajes ese día, **parte del servicio** = eventos / (eventos + viajes del recorrido madre que ese día pasan por el punto sin el evento). Mediana entre los días en que aparece.
- **Clase** (la primera que vale; umbrales en `analizar.py`):
  1. **cambio_set**: tramo cubierto en promedio ≥ 60 % por G2 o por el set actual de `line_shapes` (giro: a ≤ 400 m de un extremo de un recorrido OSM de G2 / actual que no está en G1 + 34A). Los `propio_*` del set actual no cuentan como set posterior: van en la columna `en_capa_propia_actual`.
  2. **ruido**: < 10 eventos o < 3 días.
  3. **desvío / obra**: ≥ 70 % de los eventos en 3 días corridos, o ≥ 70 % de los coches de la línea afectados (mediana) en ≤ 5 días.
  4. **feria / desvío recurrente**: ≥ 60 % de los eventos en un mismo día de la semana.
  5. **cambio temporal**: aparece desde un día (con ≥ 3 días con datos antes sin eventos) y está en ≥ 80 % de los días siguientes, o desaparece con el mismo criterio.
  6. **cabecera** (solo tramos): todas sus celdas a ≤ 1 km de un extremo de recorrido.
  7. **corrección de trazado**: parte del servicio ≥ 70 % en ≥ la mitad de los días de la línea: todos o casi todos los coches lo hacen siempre; el recorrido cargado no coincide con la calle en todo el período.
  8. **candidato**: en ≥ 50 % de los días hábiles con datos, ningún día de la semana con > 40 % de los eventos hábiles, mediana de coches afectados < 70 %, convive con viajes por el recorrido cargado (parte del servicio < 100 %) en ≥ 80 % de sus días, y ≥ 2 eventos por día hábil.
  9. **esporádico**: el resto (se repite pero no cumple 8).
- Cambio respecto del método base del brief: el criterio de candidato no exige «no todos los coches» por día sino por mediana, y suma la parte del servicio, que es lo que separa un ramal (subconjunto) de un recorrido mal cargado (todos, siempre: clase 7). La clase 7 no estaba en el brief; sin ella esos grupos caían como candidatos.

### Reparto de los viajes que no encajan
Un viaje no encaja si termina en un giro anticipado o arranca después de uno, si contiene un tramo fuera fuerte (o lo tiene a ≤ 10 min antes o después), o si geo3 no lo asignó o tiene < 80 % de sus pings en movimiento a ≤ 45 m del recorrido asignado («mal ajuste», va a ruido). Toma la clase de su grupo (prioridad: candidato > corrección > cambio > desvío > feria > cabecera > esporádico > ruido). Columnas: fraccionado y ramal efectivo = solo candidatos; los grupos repetidos que no cumplen el criterio van a ruido / otros.

### Evidencia oficial
`oficial.py`: cada trazado del GeoJSON epok de GCBA (las 129 líneas tienen uno, 999 trazados ramal × sentido) contra G1 + 34A, muestreado cada 50 m (`salidas/oficial_vs_cargados.csv`): 309 `cargado`, 200 `fraccionado_oficial` (≤ 5 % fuera, pero empieza o termina a > 1 km del extremo del recorrido más parecido), 486 `trazado_propio` (algún tramo ≥ 500 m a > 45 m de todos los recorridos), 4 `parcial`. El epok tiene pocos vértices en rutas y autopistas: parte de los `trazado_propio` es geometría gruesa o trazado viejo. Por eso la evidencia oficial de un candidato se toma del lado de la medición: extremo de un trazado oficial a ≤ 300 m del giro, o ≥ 60 % de los puntos del corredor a ≤ 60 m de un trazado oficial.

### Sets posteriores
Cada tramo fuera lleva la fracción de sus pings a ≤ 45 m de G2 (proyectoconsola 087d276) y del set actual (`proyectoconsola/data/line_shapes`, leído el 2026-12-11 antes de las 18:45, sin 39D/E/F). Solo un grupo queda cubierto (7, ver §6). La 42 del Trambus (2026-11-25) queda fuera del período. La reclasificación (abajo) vuelve a mirar G2 y el set actual por trazado: ningún trazado separado de una corrección queda cubierto ≥ 60 % por ellos.

### Reclasificación de la corrección de trazado (2026-12-14, `reclasificar.py`)
Por cada línea con grupos `correccion_trazado` (49 líneas, 61 grupos, 105 654 viajes):
1. **Trazados**: los tramos fuera fuertes de esos grupos se describen por sus celdas de 250 m (las mismas de los grupos). Sobre una muestra de hasta 2 500 tramos por línea: Jaccard entre tramos, enlace promedio, corte en Jaccard ≥ 0,5; núcleo de un trazado = celdas en ≥ la mitad de sus tramos; un núcleo contenido ≥ 80 % en otro mayor se une a ese (tramo cortado por un hueco o tramo de otro). Cada tramo va al trazado con mayor Jaccard entre los que solapa ≥ 0,6. Después se unen los trazados con la misma madre y el mismo camino a escala de calle (celdas de ~50 m por las que pasa ≥ 25 % de 40 tramos; < 25 % de cada uno a más de ~100 m del otro). Los 6 grupos de giro anticipado en corrección entran como un nodo cada uno. Resultado: 516 trazados.
2. **Patrón** de cada trazado con las mismas funciones y umbrales de §1 (desvío / obra, feria, cambio temporal, corrección, candidato, esporádico, ruido; cubierto ≥ 60 % por G2 o el set actual = cambio de set). Filtro de repetición: el de §1.
3. **Alternativas**: dos trazados con repetición sostenida (≥ 10 tramos, ≥ 3 días, ≥ 3 coches, en ≥ la mitad de los hábiles, ≥ 2 por día hábil, escala trazado) son alternativas si reemplazan la misma parte del mismo recorrido madre, en el mismo sentido (intervalos [km de salida, km de vuelta] solapados ≥ 30 % del más corto), son calles distintas (≥ 30 % del camino del menor a > ~100 m del otro) y conviven (≥ 3 días con los dos y ≥ la mitad de los días del menos frecuente). Dos trazados en partes distintas de la madre no son alternativas: pueden ser dos correcciones que hace toda la flota.
4. **Decisión**: (b) **ramal faltante en línea subcargada** (`subcargada_ramal` / `subcargada_fraccionado`): el trazado está en una componente de ≥ 2 alternativas; cada uno es candidato a ramal efectivo (o fraccionado, si es un giro). (a) **corrección de trazado**: corrección sin alternativa que hace ≥ 50 % de los coches que ese día recorren su madre. (c) **cambio de recorrido**: aparece o desaparece desde una fecha. Además pasan a candidato (ramal efectivo o variante local, columna origen `reclasificacion_2026-12-14`): un trazado con clase candidato que estaba escondido en un grupo encadenado; una corrección hecha por < 50 % de los coches que recorren su madre (no la hace casi toda la flota: la parte del servicio da 100 % porque el recorrido cargado no lleva viajes por ahí); un esporádico que lo es solo por coches ≥ 70 %, con parte del servicio < 70 % y convivencia ≥ 80 % (la flota rota entre ramales, caso 177). Desvío, feria, esporádico y ruido quedan como tales y no implican ramal faltante.
5. **Viajes**: los que estaban en `correccion_trazado` toman la clase de los trazados que los marcan (misma ventana de §1; prioridad candidato = subcargada > corrección > cambio > desvío > feria > esporádico > ruido).
Umbrales en las constantes de `reclasificar.py`. Salidas: `salidas/trazados.csv` (un trazado por fila, con alternativas y decisión), `salidas/reclasificacion_lineas.csv`, `salidas/por_linea.csv` (con la columna nueva) y `data/ml/relevamiento/viajes_clase_reclas.parquet` (lo lee `peso.py`).

### Cruce con CuandoSubo y con lo oficial (2026-12-14, `cruce.py`)
Un candidato sale solo de los GPS; CuandoSubo y lo oficial lo respaldan o no, nunca lo crean. Columnas nuevas de `candidatos.csv`:
- `cuandosubo` (`experiments/cs_confusion/salidas/<línea>.csv`, 7 días de octubre, unidad viaje; ramal = shortName de la terna, mapa route_id → terna verificado solo en 12 líneas; cuentan los ramales ≥ 3 %): «respalda (extremos)» si una palabra propia del texto de un ramal de CuandoSubo (no compartida por todos los de la línea) aparece en las paradas cercanas a los extremos del candidato, y señala ≤ 2 ramales; «respalda (porcentaje)» si CuandoSubo ve más ramales que refs cargados y la parte del servicio del candidato está a ≤ max(10 puntos, la mitad) del % de un ramal que no es el mayor (la más débil: puede coincidir por azar); «no respalda»; «sin dato» (sin salida o < 30 viajes con terna). CuandoSubo puede pegar viajes a ramales conocidos (caso 42) y sus letras pueden ser variantes de horario.
- `oficial_ramal`, `oficial_firmeza`, `oficial_fuente`, `oficial_sin_osm`: geométrica con el GeoJSON epok de GCBA (bajado 2026-11-26; tiene los ramales de las 129 líneas, también los que OSM no tiene): fraccionado con un extremo del trazado a ≤ 300 m = firme, ≤ 1 000 m = media; trazado cubierto ≥ 60 % = firme, ≥ 30 % = media. Si no da, texto: una palabra propia de origen / destino / calificador de un ramal de `arreglar OSM/fuentes_oficiales/<línea>/ramales.json` (CNRT, PDF bajados 2026-11-24, o página de GCBA del 2026-11-24) en el lugar del candidato, señalando ≤ 2 ramales = débil. `oficial_sin_osm`: el ramal está en `arreglar OSM/ramales_oficiales_sin_osm.csv` (oficial sin relación OSM). Los documentos oficiales pueden estar viejos: un ramal oficial puede estar dado de baja o no prestarse.
- Por línea (`salidas/oficiales_por_linea.csv`): recorridos y refs cargados (G1 + 34A), `official_ref` que `arreglar OSM/official_refs.csv` le asigna a cada relación cargada (con su confianza), ramales oficiales (CNRT / GCBA; `*` = expreso o semirrápido según epok), oficiales sin OSM, ramales de CuandoSubo ≥ 3 %, candidatos y, para los oficiales sin OSM: observados en los GPS (candidato con geometría firme o media), solo texto, solo CuandoSubo, o «oficial, no observado» (`salidas/oficiales_no_observados.csv`).

## 2. Por línea

Porcentaje de los viajes ex post de la línea, versión 2026-12-14. Las 11 multi-ramal donde el oráculo no mejora a v0 en negrita. «Ramal en línea subcargada» = (b) de §1; la «corrección de trazado» es la que queda después de la reclasificación. Fraccionado y ramal efectivo incluyen los candidatos separados de la corrección.

| Línea | Viajes | No encaja % | Fraccionado | Ramal efectivo | Variante local | Ramal en línea subcargada | Corrección de trazado | Cambio de recorrido | Desvío / feria | Ruido / otros |
|---|---|---|---|---|---|---|---|---|---|---|
| 177 | 6219 | 92,1 | 0,0 | 48,6 | 0,0 | 40,3 | 0,0 | 1,0 | 0,0 | 2,2 |
| 102 | 12668 | 90,8 | 5,7 | 1,0 | 0,5 | 0,0 | 80,4 | 0,0 | 2,0 | 1,2 |
| 159 | 20233 | 87,0 | 0,8 | 11,8 | 0,1 | 71,5 | 0,0 | 0,0 | 0,2 | 2,6 |
| 176 | 30926 | 76,0 | 49,0 | 12,3 | 3,3 | 0,4 | 8,6 | 0,0 | 0,0 | 2,5 |
| 163 | 1600 | 72,7 | 0,0 | 2,4 | 0,0 | 0,0 | 59,9 | 0,0 | 0,0 | 10,4 |
| 79 | 4821 | 66,6 | 10,9 | 53,5 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 2,3 |
| 136 | 6216 | 66,3 | 22,1 | 9,1 | 3,9 | 0,0 | 0,0 | 0,0 | 0,0 | 31,3 |
| 7 | 5817 | 65,5 | 0,0 | 0,0 | 0,0 | 0,0 | 39,2 | 15,1 | 4,9 | 6,3 |
| 97 | 4960 | 63,6 | 31,4 | 1,3 | 0,6 | 0,0 | 0,0 | 0,0 | 3,7 | 26,6 |
| 161 | 12996 | 61,1 | 8,5 | 1,8 | 9,5 | 0,0 | 24,9 | 0,0 | 0,1 | 16,2 |
| 51 | 6064 | 61,1 | 18,1 | 32,3 | 0,4 | 5,5 | 0,0 | 0,0 | 0,0 | 4,8 |
| 91 | 9388 | 54,5 | 5,6 | 7,4 | 0,9 | 22,1 | 0,5 | 0,0 | 0,0 | 18,0 |
| 150 | 8671 | 52,0 | 0,0 | 0,7 | 0,0 | 6,5 | 38,1 | 0,0 | 4,6 | 2,1 |
| 15 | 10101 | 50,8 | 28,8 | 3,0 | 0,7 | 0,0 | 0,0 | 5,2 | 0,0 | 13,0 |
| 25 | 6137 | 50,1 | 5,8 | 4,7 | 10,5 | 0,0 | 23,6 | 0,0 | 1,3 | 4,2 |
| 107 | 9046 | 50,0 | 2,7 | 1,5 | 0,0 | 0,0 | 28,9 | 0,5 | 5,9 | 10,4 |
| 53 | 10712 | 48,5 | 4,0 | 18,0 | 18,7 | 0,0 | 0,0 | 0,1 | 0,4 | 7,4 |
| 86 | 8920 | 48,5 | 4,8 | 5,5 | 2,1 | 25,0 | 0,2 | 0,0 | 2,1 | 8,8 |
| 119 | 4737 | 47,6 | 0,0 | 0,0 | 0,0 | 0,0 | 46,0 | 0,0 | 0,0 | 1,6 |
| 193 | 3309 | 42,7 | 0,0 | 0,8 | 0,0 | 0,0 | 35,5 | 0,0 | 0,9 | 5,6 |
| **117** | 9376 | 42,7 | 21,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,3 | 21,2 |
| 178 | 9679 | 42,2 | 1,6 | 0,0 | 39,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,8 |
| 160 | 9788 | 40,1 | 21,2 | 0,0 | 0,4 | 0,0 | 4,0 | 0,0 | 0,7 | 13,8 |
| 98 | 23294 | 38,2 | 1,9 | 9,4 | 0,9 | 0,0 | 15,3 | 0,0 | 3,9 | 6,8 |
| 8 | 24316 | 38,1 | 6,1 | 4,8 | 1,2 | 0,0 | 15,3 | 0,0 | 3,4 | 7,2 |
| 2 | 10117 | 36,0 | 11,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,2 | 23,5 |
| 195 | 12314 | 35,9 | 15,7 | 12,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 | 7,3 |
| **164** | 10003 | 35,7 | 19,2 | 0,0 | 0,5 | 2,6 | 1,5 | 0,0 | 1,1 | 10,9 |
| 85 | 11793 | 35,5 | 24,2 | 4,6 | 2,1 | 0,0 | 0,0 | 0,0 | 0,0 | 4,6 |
| 182 | 21225 | 33,0 | 24,3 | 3,5 | 0,0 | 0,0 | 0,0 | 0,0 | 2,6 | 2,6 |
| **194** | 13154 | 32,3 | 14,4 | 2,7 | 0,0 | 0,0 | 10,6 | 0,0 | 0,0 | 4,6 |
| 74 | 4569 | 31,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,2 | 30,4 |
| 105 | 10331 | 31,1 | 0,0 | 0,0 | 8,8 | 0,0 | 0,0 | 0,0 | 1,2 | 21,1 |
| 185 | 4114 | 29,6 | 0,0 | 2,5 | 0,0 | 0,0 | 22,7 | 0,0 | 0,0 | 4,4 |
| 59 | 16111 | 28,9 | 0,3 | 0,3 | 0,3 | 0,0 | 16,8 | 0,0 | 10,2 | 0,9 |
| 55 | 9085 | 28,9 | 13,6 | 1,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 13,4 |
| 57 | 25669 | 28,2 | 3,5 | 4,1 | 0,5 | 9,4 | 5,9 | 0,0 | 0,0 | 4,8 |
| **42** | 9946 | 27,6 | 6,0 | 7,7 | 4,4 | 0,0 | 0,0 | 0,0 | 0,1 | 9,4 |
| 151 | 14437 | 27,2 | 17,1 | 0,8 | 2,1 | 1,0 | 0,0 | 0,0 | 4,5 | 1,8 |
| 174 | 12727 | 27,2 | 2,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 25,0 |
| 129 | 7845 | 26,7 | 6,7 | 14,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 5,8 |
| 64 | 11399 | 26,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 14,9 | 11,7 |
| 70 | 8328 | 26,3 | 0,0 | 0,9 | 0,0 | 0,0 | 0,6 | 0,0 | 1,0 | 23,8 |
| 29 | 11071 | 26,3 | 6,1 | 2,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 18,0 |
| 96 | 18438 | 26,0 | 6,2 | 7,2 | 0,7 | 1,3 | 5,8 | 0,0 | 0,3 | 4,5 |
| 93 | 4550 | 25,9 | 15,2 | 0,0 | 7,2 | 0,0 | 0,0 | 0,0 | 0,2 | 3,2 |
| **92** | 14697 | 25,6 | 7,8 | 7,9 | 0,5 | 0,0 | 0,0 | 0,0 | 0,5 | 8,8 |
| 31 | 16995 | 24,9 | 10,9 | 5,2 | 5,1 | 0,0 | 0,0 | 0,0 | 0,0 | 3,7 |
| 108 | 8227 | 24,7 | 12,5 | 4,0 | 6,7 | 0,0 | 0,0 | 0,0 | 0,3 | 1,2 |
| 197 | 10846 | 24,2 | 2,2 | 2,5 | 0,0 | 0,0 | 11,2 | 0,0 | 0,4 | 8,0 |
| 76 | 10097 | 23,9 | 12,9 | 0,0 | 8,5 | 0,0 | 0,0 | 0,0 | 0,0 | 2,4 |
| 180 | 17433 | 23,7 | 6,2 | 15,9 | 0,0 | 0,0 | 0,0 | 0,0 | 0,2 | 1,5 |
| 101 | 13624 | 23,2 | 8,8 | 7,3 | 0,0 | 1,6 | 0,2 | 0,0 | 0,1 | 5,2 |
| 168 | 10225 | 22,7 | 0,0 | 2,0 | 3,4 | 0,0 | 0,0 | 9,6 | 3,9 | 3,8 |
| 145 | 8509 | 22,6 | 8,9 | 1,0 | 1,1 | 9,9 | 0,0 | 0,0 | 0,2 | 1,6 |
| 88 | 6497 | 22,0 | 15,8 | 0,0 | 0,2 | 0,0 | 0,0 | 0,7 | 0,6 | 4,6 |
| 21 | 29285 | 21,5 | 8,7 | 1,2 | 0,0 | 0,0 | 1,4 | 2,3 | 0,0 | 7,8 |
| 46 | 6220 | 21,3 | 14,1 | 0,0 | 1,5 | 0,0 | 0,0 | 0,0 | 1,9 | 3,9 |
| 115 | 13154 | 21,0 | 0,6 | 5,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,5 | 14,8 |
| 179 | 8488 | 20,8 | 0,0 | 5,7 | 7,6 | 0,0 | 0,3 | 0,3 | 0,5 | 6,5 |
| 28 | 37416 | 20,7 | 4,0 | 3,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,6 | 12,8 |
| 100 | 11926 | 20,5 | 4,7 | 4,8 | 0,0 | 4,7 | 0,2 | 0,0 | 0,3 | 5,7 |
| 60 | 53428 | 20,3 | 0,7 | 0,0 | 0,2 | 0,0 | 0,0 | 0,0 | 3,4 | 16,0 |
| 84 | 7690 | 19,2 | 0,0 | 0,0 | 0,0 | 0,0 | 17,4 | 0,0 | 0,0 | 1,8 |
| 56 | 4844 | 18,8 | 1,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,3 | 15,7 |
| 118 | 18459 | 18,3 | 0,0 | 0,0 | 2,4 | 0,0 | 0,0 | 0,0 | 7,3 | 8,5 |
| 39 | 19578 | 18,1 | 13,0 | 3,5 | 1,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,4 |
| 133 | 6907 | 17,7 | 8,8 | 0,0 | 2,7 | 0,9 | 0,0 | 0,0 | 1,7 | 3,7 |
| 50 | 10566 | 17,3 | 1,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,8 | 15,5 |
| 65 | 11463 | 16,6 | 9,6 | 4,8 | 0,4 | 0,0 | 0,0 | 0,0 | 0,0 | 1,8 |
| 126 | 13515 | 16,6 | 2,3 | 0,0 | 10,6 | 0,0 | 0,0 | 0,0 | 0,3 | 3,4 |
| 20 | 6256 | 16,4 | 4,5 | 2,5 | 1,4 | 0,0 | 0,0 | 0,0 | 0,0 | 7,9 |
| 24 | 11173 | 16,1 | 2,0 | 12,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 | 1,6 |
| 184 | 5904 | 15,9 | 10,7 | 0,0 | 1,4 | 0,0 | 0,0 | 0,0 | 2,2 | 1,7 |
| 1 | 5226 | 15,8 | 11,3 | 3,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,4 | 0,9 |
| 45 | 12986 | 15,7 | 7,6 | 2,5 | 3,1 | 0,0 | 0,0 | 0,0 | 1,5 | 1,0 |
| 4 | 8534 | 15,2 | 10,0 | 0,0 | 1,7 | 0,0 | 0,0 | 0,0 | 0,0 | 3,5 |
| 103 | 6498 | 14,7 | 5,1 | 8,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,5 |
| 12 | 19067 | 14,2 | 10,8 | 0,0 | 1,2 | 0,0 | 0,0 | 0,0 | 1,0 | 1,1 |
| 109 | 8470 | 14,1 | 0,6 | 10,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,2 | 2,5 |
| 130 | 12336 | 13,6 | 9,2 | 0,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 4,2 |
| 33 | 13315 | 13,2 | 7,0 | 0,3 | 0,0 | 0,0 | 0,0 | 0,0 | 1,3 | 4,5 |
| 140 | 7126 | 13,1 | 7,6 | 0,0 | 2,0 | 0,0 | 0,0 | 0,0 | 0,5 | 3,0 |
| 111 | 6307 | 12,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 12,8 |
| 172 | 7577 | 12,8 | 5,3 | 3,4 | 2,0 | 0,0 | 0,0 | 0,0 | 0,8 | 1,3 |
| 37 | 14835 | 11,6 | 0,6 | 0,0 | 0,4 | 0,0 | 0,0 | 0,0 | 5,5 | 5,0 |
| 80 | 9049 | 11,3 | 0,0 | 0,0 | 9,3 | 0,0 | 0,0 | 0,0 | 0,0 | 2,0 |
| 127 | 7181 | 11,1 | 1,4 | 0,0 | 7,7 | 0,0 | 0,0 | 0,0 | 0,0 | 2,0 |
| 146 | 9648 | 11,1 | 0,0 | 5,8 | 1,4 | 0,0 | 0,0 | 0,0 | 0,0 | 3,9 |
| 188 | 12049 | 11,0 | 0,6 | 0,0 | 5,6 | 0,0 | 0,0 | 0,0 | 0,0 | 4,8 |
| 32 | 4680 | 10,9 | 0,0 | 0,5 | 0,0 | 5,5 | 0,0 | 2,3 | 0,0 | 2,5 |
| 87 | 9212 | 9,9 | 6,3 | 0,0 | 0,3 | 0,0 | 0,0 | 0,0 | 0,0 | 3,3 |
| 113 | 7993 | 9,7 | 1,4 | 2,0 | 3,0 | 0,0 | 0,0 | 0,0 | 0,4 | 2,8 |
| **166** | 11579 | 9,6 | 4,2 | 0,0 | 1,8 | 0,0 | 0,0 | 0,0 | 0,6 | 3,0 |
| 153 | 3078 | 9,4 | 0,0 | 0,0 | 8,1 | 0,0 | 0,0 | 0,0 | 0,0 | 1,3 |
| 95 | 8818 | 9,1 | 2,4 | 3,3 | 1,1 | 0,0 | 0,0 | 0,0 | 0,0 | 2,4 |
| 19 | 6625 | 8,6 | 5,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 3,7 |
| 124 | 8521 | 8,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 5,2 | 3,5 |
| 132 | 20559 | 8,5 | 3,3 | 0,0 | 4,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,8 |
| 47 | 6407 | 8,3 | 2,9 | 4,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,1 |
| **62** | 3848 | 8,3 | 0,0 | 0,0 | 1,5 | 0,0 | 0,0 | 0,0 | 0,0 | 6,7 |
| 44 | 11519 | 8,1 | 6,3 | 0,7 | 0,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,9 |
| 181 | 7532 | 7,8 | 0,8 | 5,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,3 | 1,3 |
| 78 | 10512 | 7,5 | 0,0 | 5,6 | 0,2 | 0,0 | 0,0 | 0,0 | 0,2 | 1,5 |
| 41 | 9914 | 7,4 | 0,0 | 0,0 | 0,8 | 0,0 | 0,0 | 0,0 | 0,0 | 6,6 |
| **61** | 3552 | 6,9 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 6,9 |
| **34** | 20548 | 6,3 | 1,8 | 1,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,4 | 2,4 |
| 67 | 10825 | 6,1 | 2,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 2,0 | 1,9 |
| 71 | 12380 | 5,5 | 3,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,7 |
| 22 | 5813 | 5,5 | 0,0 | 4,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,5 |
| **114** | 6690 | 5,4 | 1,0 | 1,0 | 0,0 | 0,0 | 0,0 | 1,0 | 0,2 | 2,3 |
| 9 | 9752 | 5,3 | 1,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,9 | 1,6 |
| **143** | 5519 | 5,2 | 0,0 | 0,0 | 2,4 | 0,0 | 0,0 | 0,0 | 0,5 | 2,3 |
| 49 | 3533 | 5,1 | 0,0 | 3,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,7 |
| 158 | 8460 | 5,1 | 0,0 | 2,1 | 0,0 | 0,0 | 0,0 | 0,0 | 1,0 | 1,9 |
| 26 | 12284 | 5,0 | 0,0 | 0,0 | 4,2 | 0,0 | 0,0 | 0,0 | 0,5 | 0,4 |
| 134 | 7463 | 4,9 | 0,0 | 1,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,8 | 3,1 |
| 152 | 20060 | 4,8 | 2,8 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,9 |
| 128 | 9356 | 4,7 | 2,5 | 0,0 | 0,2 | 0,0 | 0,0 | 0,0 | 0,0 | 1,9 |
| 106 | 23430 | 3,5 | 0,0 | 1,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 2,2 |
| 135 | 10295 | 3,5 | 1,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,9 | 1,2 |
| 63 | 7476 | 3,4 | 0,0 | 2,5 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,9 |
| 169 | 7151 | 2,8 | 1,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,8 |
| 154 | 2623 | 2,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 2,7 |
| 10 | 8697 | 2,5 | 0,0 | 1,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,3 |
| 68 | 21123 | 1,9 | 0,0 | 0,2 | 1,2 | 0,0 | 0,1 | 0,0 | 0,0 | 0,4 |
| 110 | 10492 | 1,6 | 0,0 | 1,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,5 |
| 123 | 5750 | 1,5 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 1,5 |
| 17 | 13587 | 1,2 | 0,0 | 0,0 | 0,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,6 |
| **Total (micro)** | 1438502 | 24,3 | 6,4 | 3,4 | 1,7 | 1,9 | 3,4 | 0,2 | 1,2 | 6,0 |
| **Macro (promedio de líneas)** | | 24,0 | 5,7 | 3,6 | 1,9 | 1,6 | 4,0 | 0,3 | 1,0 | 6,0 |

### 2.1 Reclasificación de la corrección de trazado, por línea

Puntos porcentuales de los viajes de la línea que la versión del 2026-12-11 ponía en corrección de trazado, y adónde van. «Candidato (cadena)» = ramal efectivo o variante local separado del grupo encadenado. Categoría: `b_subcargada` = tiene al menos una componente de alternativas; `a_correccion` = le queda corrección y ninguna alternativa; `otra` = la corrección eran candidatos sueltos o un cambio. `salidas/reclasificacion_lineas.csv`, trazados en `salidas/trazados.csv`.

| Línea | Corrección antes % | Ramal subcargada | Candidato (cadena) | Corrección | Cambio | Desvío / feria | Ruido | Trazados | Categoría |
|---|---|---|---|---|---|---|---|---|---|
| 177 | 88,9 | 40,3 | 48,6 | 0,0 | 0,0 | 0,0 | 0,0 | 5 | b_subcargada |
| 159 | 83,8 | 71,5 | 12,0 | 0,0 | 0,0 | 0,2 | 0,1 | 32 | b_subcargada |
| 102 | 80,4 | 0,0 | 0,0 | 80,4 | 0,0 | 0,0 | 0,0 | 1 | a_correccion |
| 163 | 62,5 | 0,0 | 2,4 | 59,9 | 0,0 | 0,0 | 0,2 | 5 | a_correccion |
| 7 | 49,0 | 0,0 | 0,0 | 39,2 | 0,0 | 4,8 | 5,0 | 9 | a_correccion |
| 119 | 46,9 | 0,0 | 0,0 | 46,0 | 0,0 | 0,0 | 0,9 | 4 | a_correccion |
| 150 | 45,8 | 6,5 | 0,7 | 38,1 | 0,0 | 0,0 | 0,4 | 15 | b_subcargada |
| 178 | 39,5 | 0,0 | 39,5 | 0,0 | 0,0 | 0,0 | 0,0 | 5 | otra |
| 107 | 37,5 | 0,0 | 1,5 | 28,9 | 0,5 | 5,3 | 1,3 | 20 | a_correccion |
| 86 | 36,8 | 25,0 | 5,3 | 0,2 | 0,0 | 2,1 | 4,2 | 46 | b_subcargada |
| 193 | 36,3 | 0,0 | 0,8 | 35,5 | 0,0 | 0,0 | 0,0 | 2 | a_correccion |
| 53 | 33,0 | 0,0 | 29,5 | 0,0 | 0,1 | 0,3 | 3,1 | 27 | otra |
| 161 | 26,8 | 0,0 | 1,8 | 24,9 | 0,0 | 0,1 | 0,0 | 3 | a_correccion |
| 25 | 26,3 | 0,0 | 0,8 | 23,6 | 0,0 | 1,3 | 0,6 | 8 | a_correccion |
| 91 | 24,7 | 22,1 | 1,5 | 0,5 | 0,0 | 0,0 | 0,6 | 12 | b_subcargada |
| 185 | 24,5 | 0,0 | 0,0 | 22,7 | 0,0 | 0,0 | 1,8 | 11 | a_correccion |
| 79 | 24,4 | 0,0 | 24,4 | 0,0 | 0,0 | 0,0 | 0,1 | 3 | otra |
| 8 | 22,9 | 0,0 | 3,2 | 15,3 | 0,0 | 3,4 | 1,0 | 36 | a_correccion |
| 84 | 18,3 | 0,0 | 0,0 | 17,4 | 0,0 | 0,0 | 0,8 | 8 | a_correccion |
| 57 | 18,1 | 9,4 | 2,4 | 5,9 | 0,0 | 0,0 | 0,3 | 24 | b_subcargada |
| 59 | 17,7 | 0,0 | 0,3 | 16,8 | 0,0 | 0,2 | 0,3 | 7 | a_correccion |
| 176 | 16,8 | 0,4 | 7,7 | 8,6 | 0,0 | 0,0 | 0,1 | 16 | b_subcargada |
| 98 | 16,5 | 0,0 | 0,9 | 15,3 | 0,0 | 0,2 | 0,1 | 7 | a_correccion |
| 197 | 14,8 | 0,0 | 2,5 | 11,2 | 0,0 | 0,0 | 1,1 | 10 | a_correccion |
| 168 | 12,7 | 0,0 | 2,0 | 0,0 | 9,6 | 0,4 | 0,7 | 8 | otra |
| 51 | 11,9 | 5,5 | 5,1 | 0,0 | 0,0 | 0,0 | 1,2 | 16 | b_subcargada |
| 145 | 11,3 | 9,9 | 1,0 | 0,0 | 0,0 | 0,0 | 0,4 | 7 | b_subcargada |
| 194 | 10,7 | 0,0 | 0,0 | 10,6 | 0,0 | 0,0 | 0,0 | 2 | a_correccion |
| 100 | 10,4 | 4,7 | 4,8 | 0,2 | 0,0 | 0,0 | 0,6 | 16 | b_subcargada |
| 101 | 10,4 | 1,6 | 7,3 | 0,2 | 0,0 | 0,0 | 1,3 | 22 | b_subcargada |
| 179 | 10,1 | 0,0 | 6,1 | 0,3 | 0,0 | 0,5 | 3,2 | 34 | a_correccion |
| 32 | 9,4 | 5,5 | 0,5 | 0,0 | 2,3 | 0,0 | 1,1 | 10 | b_subcargada |
| 96 | 7,4 | 1,3 | 0,0 | 5,8 | 0,0 | 0,0 | 0,3 | 9 | b_subcargada |
| 160 | 5,9 | 0,0 | 0,4 | 4,0 | 0,0 | 0,0 | 1,5 | 9 | a_correccion |
| 164 | 4,2 | 2,6 | 0,0 | 1,5 | 0,0 | 0,0 | 0,1 | 5 | b_subcargada |
| 151 | 3,7 | 1,0 | 2,2 | 0,0 | 0,0 | 0,0 | 0,5 | 15 | b_subcargada |
| 129 | 3,5 | 0,0 | 3,1 | 0,0 | 0,0 | 0,0 | 0,3 | 5 | otra |
| 113 | 2,7 | 0,0 | 2,0 | 0,0 | 0,0 | 0,0 | 0,6 | 10 | otra |
| 158 | 2,2 | 0,0 | 2,1 | 0,0 | 0,0 | 0,0 | 0,1 | 2 | otra |
| 70 | 1,6 | 0,0 | 0,9 | 0,6 | 0,0 | 0,0 | 0,1 | 3 | a_correccion |
| 21 | 1,6 | 0,0 | 0,0 | 1,4 | 0,0 | 0,0 | 0,1 | 2 | a_correccion |
| 133 | 1,5 | 0,9 | 0,0 | 0,0 | 0,0 | 0,0 | 0,6 | 5 | b_subcargada |
| 97 | 1,4 | 0,0 | 1,3 | 0,0 | 0,0 | 0,0 | 0,1 | 2 | otra |
| 10 | 1,2 | 0,0 | 1,2 | 0,0 | 0,0 | 0,0 | 0,1 | 2 | otra |
| 49 | 0,8 | 0,0 | 0,8 | 0,0 | 0,0 | 0,0 | 0,0 | 1 | otra |
| 44 | 0,7 | 0,0 | 0,7 | 0,0 | 0,0 | 0,0 | 0,0 | 2 | otra |
| 68 | 0,3 | 0,0 | 0,2 | 0,1 | 0,0 | 0,0 | 0,1 | 5 | a_correccion |
| 152 | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 | 6 | a_correccion |
| 180 | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 | 2 | otra |

Lectura de las líneas del encargo:
- **177**: la corrección (lazo en Burzaco, 89 %) son dos trazados que la flota alterna: uno cubierto 99 % por 177B de epok y otro 100 % por 177A, cada uno con parte del servicio ~60 % y > 90 % de los coches (rotan). Coincide con CuandoSubo (177A 49 %, 177B 51 %). Quedan 40,3 puntos como ramal en línea subcargada y 48,6 como ramal efectivo (el 177A, sin alternativa detectada porque su camino está casi contenido en el del 177B). El cambio desde 2026-09-18 (−34,7625, −58,3575, 85 % de los coches) ya estaba separado como cambio temporal (1,0 %) y no forma parte de la corrección; ningún trazado de Burzaco tiene fecha.
- **159**: 32 trazados; 24 forman componentes de alternativas (71,5 puntos) cubiertas por 12 ramales epok distintos (159A a 159H, J, K, L, M). Es una línea subcargada (1 ref cargado, «Expreso 2», `official_ref` ambiguo), no un trazado corrido.
- **193**: un solo trazado alternativo (~2,9 km, 54 % de los coches por día, parte del servicio 100 %) que hace ≥ 50 % de los coches que recorren la madre: queda corrección (35,5). CuandoSubo ve 3 ramales (193C 77 %, 193A 12 %, 193B 11 %); los GPS no ven tres alternativas. Discrepancia (§3.5).
- **79**: el corredor de 24,6 km (44 % de los coches, cubierto 95 % por 79A de epok) lo hace < 50 % de los coches de la madre: pasa a ramal efectivo. Junto con el 79B que ya era candidato (84 % por 79B de epok), la 79 tiene sus dos ramales oficiales observados y el recorrido cargado no coincide con ninguno en ese tramo.
- **86** (25,0 de subcargada), **91** (22,1; incluye el giro de Plaza Constitución como fraccionado en línea subcargada), **51** (5,5 + 5,1 de candidatos de la cadena), **176** (0,4 + 7,7; le quedan 8,6 de corrección).

## 3. Candidatos

Lista completa en `salidas/candidatos.csv` (527 filas desde 2026-12-14; antes 357: 203 fraccionados, 147 ramales efectivos, 109 variantes locales, 66 ramales y 2 fraccionados en línea subcargada; tipo, origen, punto, madre, km, salidas por día hábil / sábado / domingo-feriado, días y hábiles en que aparece, parte del servicio, coches, horas, evidencia oficial, otras líneas en el mismo punto, alternativas, propuesta de corte de paradas y las columnas del cruce: `cuandosubo`, `oficial_ramal`, `oficial_firmeza`, `oficial_fuente`, `oficial_sin_osm`). Orden: tipo y salidas por día hábil (media sobre los hábiles con datos de la línea, incluidos los días sin eventos). Las tablas 3.1 y 3.2 son las de la versión del 2026-12-11 (no cambian: la reclasificación agrega candidatos, no toca los anteriores). Todos los de abajo aparecen en los 17 hábiles.

### 3.1 Fraccionados (giro anticipado), los 30 primeros

«Otras líneas a 500 m» ≥ 3 = punto compartido: terminal común (Plaza Constitución, Liniers, San Miguel) o causa externa; el método no lo distingue. En Plaza Constitución convergen 12 líneas y al menos 39F, 12B y 102B tienen ahí un extremo oficial: es una cabecera de fraccionados oficiales, no un corte. Corte de paradas propuesto: prefijo de la madre que termina hasta la última parada con km ≤ giro + 50 m, y sufijo de la madre que arranca desde la primera con km ≥ giro − 50 m (tramo contiguo de la relación OSM, por id de nodo).

| # | Línea (grupo) | Punto de giro | Parada más cercana | Madre que termina (km) | Madre que arranca (km) | Salidas hábil / sáb / dom | Parte del servicio % | Coches % | Horas | Oficial (extremo a ≤ 300 m) | Otras líneas a 500 m | Corte de paradas propuesto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 176 (0) | -34.54323,-58.71144 | Plaza San Miguel (n12808906008, 69 m) | 18715736 (33.99 de 66.03) | 18715735 (32.93 de 65.79) | 160,6 / 96,5 / 64,2 | 52,4 | 66,4 | 6–21 | — | 1 | 18715736: prefijo hasta San Miguel (n12808752895, parada 26 de 104, km 33.84); 18715735: sufijo desde Plaza San Miguel (n12808906008, parada 73 de 98, km 32.99) |
| 2 | 39 (0) | -34.62728,-58.38016 | Plaza Constitución (n5930603147, 108 m) | 382203 (12.74 de 16.46) | 382210 (3.81 de 17.62) | 73,5 / 1,8 / 0,0 | 47,7 | 67,2 | 7–18 | 039FIDA (COMUN) a 13 m | 12 | 382203: prefijo hasta Plaza Constitución (n5930603147, parada 32 de 41, km 12.63); 382210: sufijo desde Plaza Constitución (n1493476757, parada 8 de 39, km 3.92) |
| 3 | 176 (1) | -34.54991,-58.67856 | Puerta 4 (n12808752892, 58 m) | 18715736 (39.95 de 66.03) | 18715735 (27.06 de 65.79) | 65,4 / 39,2 / 23,5 | 46,9 | 26,4 | 6–19 | — | 1 | 18715736: prefijo hasta Puerta 4 (n12808752892, parada 45 de 104, km 39.92); 18715735: sufijo desde Illia y San Martín (n4876911122, parada 61 de 98, km 27.41) |
| 4 | 12 (0) | -34.62739,-58.37896 | Plaza Constitución (n4873332002, 169 m) | 370813 (9.16 de 13.11) | 370664 (3.63 de 12.61) | 60,8 / 0,0 / 0,0 | 17,3 | 61,8 | 7–17 | 012BIDA (COMUN) a 67 m | 12 | 370813: prefijo hasta Plaza Constitución (n4873332002, parada 28 de 31, km 9.05); 370664: sufijo desde Plaza Constitución (n5930603133, parada 9 de 31, km 4.01) |
| 5 | 182 (0) | -34.54321,-58.71148 | Plaza San Miguel (n7830276604, 101 m) | 11524601 (10.7 de 40.06) | 11524478 (29.75 de 40.31) | 59,4 / 34,0 / 11,2 | 35,7 | 36,0 | 8–19 | — | 1 | 11524601: prefijo hasta San Miguel (n7830276605, parada 45 de 132, km 10.53); 11524478: sufijo desde Plaza San Miguel (n7830276604, parada 80 de 114, km 29.84) |
| 6 | 85 (0) | -34.65134,-58.41636 | Avenida Sáenz (n3424208879, 32 m) | 3666626 (18.54 de 46.49) | 3009122 (28.49 de 46.63) | 59,0 / 37,2 / 26,2 | 46,9 | 51,0 | 7–20 | 085DVUELTA (COMUN) a 74 m | 4 | 3666626: prefijo hasta Avenida Sáenz (n3424208882, parada 40 de 51, km 18.15); 3009122: sufijo desde Avenida Sáenz (n3424208879, parada 10 de 52, km 28.93) |
| 7 | 182 (1) | -34.55083,-58.67756 | Puerta 4 (n11682160180, 135 m) | 392528 (13.97 de 36.92) | 11524478 (25.38 de 40.31) | 55,1 / 42,2 / 2,0 | 40,7 | 25,3 | 6–19 | — | 1 | 392528: prefijo hasta Illia y Sourdeaux (n11696303379, parada 52 de 120, km 13.79); 11524478: sufijo desde Puerta 4 (n11682160180, parada 63 de 114, km 25.51) |
| 8 | 195 (0) | -34.84112,-58.18867 | Rotonda de Alpargatas (n2337643974, 89 m) | 386397 (40.33 de 65.85) | 386398 (25.43 de 65.52) | 52,5 / 10,0 / 9,0 | 43,8 | 44,6 | 6–18 | — | 1 | 386397: prefijo hasta Rotonda de Alpargatas (n2337643974, parada 7 de 15, km 40.22); 386398: sufijo desde Rotonda de Alpargatas (n248188461, parada 12 de 16, km 25.43) |
| 9 | 15 (0) | -34.55884,-58.44984 | Barrancas de Belgrano (n2490538493, 122 m) | 1162980 (16.21 de 54.1) | 1162996 (40.65 de 56.22) | 52,3 / 34,2 / 22,8 | 30,8 | 42,9 | 7–20 | 015FIDA (COMUN) a 281 m | 0 | 1162980: prefijo hasta Luis María Campos y Loreto (n3666565442, parada 40 de 78, km 15.43); 1162996: sufijo desde Barrancas de Belgrano (n2490538493, parada 41 de 71, km 40.76) |
| 10 | 151 (0) | -34.58233,-58.44622 | Mercado de Pulgas (n3406549534, 30 m) | 4020850 (11.51 de 18.33) | 19481774 (6.81 de 24.36) | 50,9 / 34,8 / 10,8 | 21,9 | 48,0 | 9–21 | 151CIDA (COMUN) a 47 m | 0 | 4020850: prefijo hasta Concepción Arenal y Álvarez Thomas (n13420350413, parada 35 de 60, km 11.48); 19481774: sufijo desde Mercado de Pulgas (n3406549534, parada 29 de 67, km 6.81) |
| 11 | 117 (0) | -34.63947,-58.52639 | Liniers (n6094365763, 108 m) | 4090132 (24.37 de 39.57) | 4090347 (15.74 de 38.41) | 50,3 / 33,8 / 0,8 | 34,9 | 57,6 | 6–20 | 117BIDA (COMUN) a 76 m | 5 | 4090132: prefijo hasta Liniers (n6094365764, parada 25 de 55, km 24.22); 4090347: sufijo desde Liniers (n6094365763, parada 32 de 57, km 15.77) |
| 12 | 176 (2) | -34.56552,-58.51391 | Illia y Boulogne (n6215252394, 79 m) | 18715736 (57.62 de 66.03) | 18715735 (9.58 de 65.79) | 41,0 / 26,2 / 15,8 | 45,1 | 23,4 | 7–19 | — | 0 | 18715736: prefijo hasta Illia y Alvear (n12808752900, parada 78 de 104, km 57.23); 18715735: sufijo desde Illia y Boulogne (n6215252394, parada 29 de 98, km 9.64) |
| 13 | 31 (0) | -34.64815,-58.41493 | Almafuerte y Sáenz (n13148729894, 95 m) | 17299068 (16.73 de 21.96) | 17299069 (4.67 de 20.62) | 39,6 / 1,2 / 1,0 | 25,0 | 31,8 | 7–19 | — | 3 | 17299068: prefijo hasta Parque Uriburu (n8522901817, parada 6 de 18, km 16.68); 17299069: sufijo desde Parque Uriburu (n13148729881, parada 11 de 16, km 4.66) |
| 14 | 194 (0) | -34.58102,-58.42025 | Jardín Botánico (n3451485309, 155 m) | 3735041 (48.34 de 53.2) | 3728050 (4.57 de 55.36) | 36,1 / 34,2 / 1,5 | 67,9 | 25,0 | 6–19 | 194FVUELTA (EXPRESO RECONVERTIDO) a 103 m | 3 | 3735041: prefijo hasta Humboldt (n4525434922, parada 21 de 26, km 47.55); 3728050: sufijo desde Uriarte (n4525434918, parada 10 de 31, km 4.80) |
| 15 | 130 (0) | -34.55123,-58.49037 | Holmberg y Ramallo (n3095044431, 35 m) | 3741886 (18.73 de 31.03) | 3741885 (12.56 de 32.04) | 33,4 / 0,0 / 0,0 | 42,5 | 41,8 | 8–18 | — | 0 | 3741886: prefijo hasta Holmberg y Ramallo (n3095044431, parada 38 de 56, km 18.75); 3741885: sufijo desde Avenida Ruiz Huidobro (n3132107929, parada 19 de 61, km 12.69) |
| 16 | 161 (0) | -34.53941,-58.47544 | General Paz (n3606354765, 4 m) | 3884761 (25.98 de 33.26) | 3886543 (7.97 de 28.25) | 31,5 / 1,0 / 3,0 | 28,4 | 29,1 | 6–20 | — | 2 | 3884761: prefijo hasta Puente Saavedra (n3606354756, parada 103 de 116, km 25.84); 3886543: sufijo desde General Paz (n3606354765, parada 16 de 80, km 7.96) |
| 17 | 65 (0) | -34.58458,-58.45319 | Lacroze y Fraga (n4680970978, 36 m) | 4176761 (14.15 de 18.79) | 4176729 (4.11 de 16.55) | 31,0 / 4,5 / 1,2 | 11,7 | 40,3 | 8–20 | — | 4 | 4176761: prefijo hasta Lacroze y Fraga (n4680970978, parada 52 de 66, km 14.12); 4176729: sufijo desde Lacroze (n4814660187, parada 14 de 47, km 4.33) |
| 18 | 2 (0) | -34.61230,-58.36817 | Aduana (n3343147497, 7 m) | 374995 (18.53 de 22.21) | 374994 (4.71 de 24.41) | 29,3 / 10,0 / 8,8 | 35,1 | 32,7 | 8–18 | 002AIDA (COMUN) a 21 m | 0 | 374995: prefijo hasta Aduana (n3343147497, parada 53 de 57, km 18.53); 374994: sufijo desde Facultad de Ingeniería (n13061211316, parada 11 de 72, km 4.75) |
| 19 | 76 (0) | -34.62519,-58.45448 | Avenida Rivadavia (n3254582432, 24 m) | 2929105 (11.53 de 26.4) | 2929106 (13.81 de 25.26) | 27,6 / 27,8 / 4,8 | 13,1 | 35,7 | 5–18 | — | 1 | 2929105: prefijo hasta Rivadavia y Curapaligüe (n3254683048, parada 15 de 59, km 11.06); 2929106: sufijo desde Avenida Rivadavia (n3254582432, parada 46 de 65, km 13.76) |
| 20 | 51 (0) | -34.84338,-58.50614 | Ruta 58 y Saavedra (n12730321146, 308 m) | 18726788 (25.64 de 59.71) | 18724673 (34.63 de 60.58) | 27,4 / 0,8 / 0,2 | 44,1 | 20,2 | 7–18 | — | 0 | 18726788: prefijo hasta Ruta 58 y Saavedra (n12730321146, parada 21 de 22, km 25.31); 18724673: sufijo desde Ruta 58 y Saavedra (n12730321145, parada 4 de 21, km 35.03) |
| 21 | 108 (0) | -34.58563,-58.45949 | Triunvirato y Zabala (n9719588059, 99 m) | 4240252 (12.13 de 32.55) | 4237146 (13.76 de 25.79) | 27,1 / 0,5 / 0,8 | 15,4 | 39,5 | 8–17 | — | 0 | 4240252: prefijo hasta Triunvirato y Zabala (n9719588059, parada 33 de 79, km 12.00); 4237146: sufijo desde Triunvirato y Teodoro García (n11106536362, parada 48 de 81, km 14.16) |
| 22 | 21 (0) | -34.47557,-58.66454 | 197 (n6433533081, 35 m) | 4078793 (41.11 de 46.96) | 14335809 (5.95 de 46.66) | 26,5 / 10,8 / 5,0 | 25,7 | 15,0 | 6–19 | 021DVUELTA (COMUN) a 123 m | 2 | 4078793: prefijo hasta Terminal 197 (n6433553038, parada 63 de 66, km 40.62); 14335809: sufijo desde 197 (n6433533081, parada 1 de 16, km 5.94) |
| 23 | 21 (1) | -34.49590,-58.55298 | Márquez (n7140626381, 112 m) | 4078795 (19.72 de 36.37) | 4078792 (17.49 de 37.3) | 26,4 / 9,8 / 15,5 | 25,8 | 16,4 | 2–20 | 021KIDA (EXPRESO) a 11 m | 0 | 4078795: prefijo hasta Márquez (n7140626381, parada 41 de 54, km 19.66); 4078792: sufijo desde Márquez (n7069651011, parada 12 de 51, km 17.54) |
| 24 | 176 (5) | -34.51840,-58.75102 | Estación José C. Paz (n12808906001, 40 m) | 19091263 (7.37 de 44.75) | 19091262 (38.18 de 45.32) | 25,9 / 15,0 / 7,8 | 24,2 | 14,1 | 7–21 | — | 0 | 19091263: prefijo hasta Potosí y Castañeda (n14172544074, parada 3 de 90, km 5.83); 19091262: sufijo desde Potosí y Falcón (n14172544069, parada 79 de 81, km 39.02) |
| 25 | 164 (0) | -34.77240,-58.47207 | Álvaro Barros y Neptuno (n9025715692, 261 m) | 10156530 (37.51 de 49.5) | 19936236 (12.04 de 43.76) | 25,6 / 15,0 / 9,5 | 52,2 | 33,3 | 7–21 | 164CIDA (COMUN) a 278 m | 0 | 10156530: prefijo hasta Nuestras Malvinas y Las Talitas (n9025712374, parada 14 de 16, km 29.52); 19936236: sufijo desde Nuestras Malvinas y De Toro (n9025712379, parada 4 de 14, km 17.79) |
| 26 | 180 (0) | -34.65069,-58.50102 | Avenida Larrazábal (n13646838044, 88 m) | 9146344 (21.24 de 30.13) | 9236028 (8.17 de 29.47) | 24,2 / 12,2 / 4,0 | 26,9 | 18,0 | 6–19 | 180FVUELTA (COMUN) a 127 m | 0 | 9146344: prefijo hasta Avenida Larrazabal (n6177768941, parada 71 de 98, km 21.08); 9236028: sufijo desde Avenida Larrazábal (n13646838044, parada 14 de 84, km 8.24) |
| 27 | 97 (0) | -34.71130,-58.52638 | Bufano y Alico (n4360794729, 48 m) | 6520309 (14.75 de 38.59) | 6520878 (22.31 de 36.79) | 23,8 / 0,2 / 0,0 | 31,5 | 63,1 | 6–17 | — | 0 | 6520309: prefijo hasta Ciudad Evita (n2885896001, parada 54 de 105, km 14.34); 6520878: sufijo desde Bufano y Alico (n4360794729, parada 50 de 98, km 22.26) |
| 28 | 92 (0) | -34.61603,-58.44335 | Avellaneda y Neuquén (n9733862422, 43 m) | 6750274 (10.96 de 34.36) | 6760581 (21.31 de 33.89) | 22,7 / 0,0 / 0,0 | 12,8 | 25,6 | 7–18 | — | 0 | 6750274: prefijo hasta Aranguren y Rojas (n4536753810, parada 31 de 82, km 10.92); 6760581: sufijo desde Avellaneda y Neuquén (n9733862422, parada 40 de 77, km 21.32) |
| 29 | 33 (0) | -34.66310,-58.37677 | Pavón y Rosetti (n11144590526, 103 m) | 13816258 (13.15 de 21.74) | 13812686 (9.27 de 23.01) | 22,3 / 0,0 / 0,0 | 22,3 | 21,2 | 9–19 | — | 0 | 13816258: prefijo hasta Estación Avellaneda (n11144652548, parada 18 de 18, km 12.98); 13812686: sufijo desde Belgrano y España (n9284776434, parada 3 de 15, km 10.53) |
| 30 | 176 (3) | -34.50822,-58.73116 | Ruta 24 y Ventura Coll (n10713478811, 332 m) | 18715735 (40.39 de 65.79) | 18715736 (25.94 de 66.03) | 21,9 / 14,2 / 10,0 | 21,8 | 13,3 | 9–21 | 176DVUELTA (COMUN) a 258 m | 0 | 18715735: prefijo hasta Ruta 24 y Lafinur (n10713478807, parada 83 de 98, km 39.12); 18715736: sufijo desde Ruta 24 y Ventura Coll (n10713478811, parada 12 de 104, km 26.75) |

### 3.2 Ramales efectivos (trazado propio), los 20 primeros

Extremos = celdas más alejadas del corredor; madre = recorrido del viaje anterior al tramo, km donde sale y donde vuelve. En el tramo nuevo no hay paradas de OSM: un propio necesitaría paradas propias con fuente (`paradas.propias`, ADR 0010). Los corredores largos encadenan desvíos cercanos (176, 79, 92, 109, 108): la lista los da como un grupo, pero un propio pide separar cada trazado.

| # | Línea (grupo) | Corredor (extremos) | Paradas de la línea más cercanas a los extremos | Madre (sale / vuelve) | Largo mediano / desvío máx. (m) | Salidas hábil / sáb / dom | Parte del servicio % | Coches % | Oficial que lo cubre (≥ 60 %) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 176 (2) | -34.5100,-58.7325 → -34.4675,-58.7550 | Ruta 24 y Ventura Coll (n10713478811, 100 m) → Directorio y Misiones (n4653116180, 217 m) | 18715735 (sale km 41.02, vuelve km 45.44) | 4429 / 1854 | 125,9 / 116,2 / 95,8 | 69,6 | 16,1 | 176EIDA (COMUN) cubre 100 % |
| 2 | 182 (0) | -34.5150,-58.7550 → -34.4925,-58.8075 | Rivadavia y Alvear (n11696303360, 132 m) → Arregui y Liniers (n11696303346, 2711 m) | 11524478 (sale km 35.7, vuelve km 37.57) | 5649 / 2902 | 116,6 / 73,0 / 0,0 | 48,6 | 15,1 | — |
| 3 | 180 (0) | -34.6425,-58.4625 → -34.7075,-58.5850 | Avenida San Pedrito (n11292419513, 906 m) → Cristianía (n4934862612, 173 m) | 9146344 (sale km 7.33, vuelve km 20.46) | 3412 / 1410 | 103,6 / 83,5 / 10,8 | 64,8 | 47,4 | — |
| 4 | 98 (1) | -34.7150,-58.3025 → -34.7475,-58.2850 | Montevideo y Calchaquí (n11197100758, 238 m) → Calchaquí e Irala (n11553117583, 201 m) | 17232353 (sale km 13.89, vuelve km 17.79) | 3584 / 752 | 103,1 / 58,2 / 42,5 | 55,4 | 36,6 | 098DIDA (COMUN) cubre 66 % |
| 5 | 79 (1) | -34.8325,-58.3850 → -34.7800,-58.2600 | Brown y Cerrito (n5794529544, 7342 m) → Brown y Cerrito (n5794529544, 12595 m) | 6595874 (sale km 25.79, vuelve km 25.25) | 20006 / 11567 | 87,5 / 20,8 / 18,0 | 54,4 | 40,7 | 079BVUELTA (COMUN) cubre 84 % |
| 6 | 92 (0) | -34.7425,-58.4950 → -34.5850,-58.3675 | Plaza Malvinas Argentinas (n12769527512, 858 m) → Edificio Cóndor (n13647829478, 230 m) | 6760581 (sale km 21.67, vuelve km 21.19) | 2403 / 1000 | 57,6 / 24,2 / 18,0 | 23,7 | 40,2 | — |
| 7 | 195 (0) | -34.8750,-57.9700 → -34.9050,-57.9550 | Rotonda Kirchner (n4743253523, 1986 m) → La Plata (Terminal de Omnibus) (n5000874741, 82 m) | 386419 (sale km 0.14, vuelve km 1.86) | 1307 / 643 | 54,6 / 24,8 / 18,5 | 37,2 | 56,7 | — |
| 8 | 51 (1) | -34.9425,-58.6125 → -34.9375,-58.6200 | Estación Tristán Suárez (n13608757135, 7096 m) → Estación Tristán Suárez (n13608757135, 7095 m) | 18724672 (sale km 49.23, vuelve km 49.56) | 1113 / 782 | 50,6 / 31,5 / 30,2 | 65,9 | 32,1 | 051AIDA (COMUN) cubre 100 % |
| 9 | 109 (0) | -34.6375,-58.5325 → -34.6000,-58.3675 | Gana y Bynon (n3230341961, 538 m) → Terminal Puerto Madero (n5118803760, 345 m) | 4279300 (sale km 17.26, vuelve km 10.11) | 5093 / 1852 | 48,7 / 16,5 / 5,0 | 18,8 | 60,5 | — |
| 10 | 129 (1) | -34.5900,-58.3700 → -34.6200,-58.4075 | Retiro (n4070777841, 233 m) → Avenida Independencia (n4586393682, 404 m) | 18934090 (sale km 55.56, vuelve km 57.82) | 1840 / 514 | 46,5 / 16,0 / 12,5 | 45,2 | 51,3 | — |
| 11 | 180 (1) | -34.7250,-58.5150 → -34.7325,-58.5525 | Hospital Materno Balestrini (n3339083521, 2467 m) → Ruta 21 y Cristianía (n6133307670, 143 m) | 9137442 (sale km 16.79, vuelve km 26.01) | 2762 / 1484 | 42,3 / 8,0 / 0,2 | 42,1 | 31,2 | — |
| 12 | 96 (1) | -34.7425,-58.5875 → -34.7500,-58.6650 | Echeverría y Valentín Gómez (n6392363823, 355 m) → Ruta 21 y Leuman (n6179757978, 1192 m) | 2904244 (sale km 37.59, vuelve km 39.54) | 1554 / 680 | 41,1 / 22,5 / 30,0 | 27,6 | 24,3 | — |
| 13 | 31 (0) | -34.7300,-58.4750 → -34.7375,-58.5000 | Alas y Recondo (n14040447766, 1534 m) → Olimpo y Ruta 4 (n13697014904, 727 m) | 17863018 (sale km 3.69, vuelve km 0.49) | 1483 / 711 | 38,5 / 20,0 / 17,2 | 35,2 | 54,7 | — |
| 14 | 65 (0) | -34.6525,-58.3750 → -34.5825,-58.4500 | Plaza España (n7108044412, 2371 m) → Centro Cultural Carlos Gardel (n5404707284, 80 m) | 4176729 (sale km 15.99, vuelve km 11.64) | 2967 / 1803 | 38,5 / 10,5 / 4,0 | 38,5 | 37,3 | — |
| 15 | 24 (0) | -34.6075,-58.3675 → -34.6275,-58.4725 | Catedral (n4867386555, 623 m) → Lascano y Helguera (n11467995617, 2539 m) | 373845 (sale km 16.55, vuelve km 19.45) | 1298 / 535 | 38,2 / 29,8 / 101,8 | 19,9 | 35,5 | — |
| 16 | 28 (1) | -34.5900,-58.3700 → -34.6550,-58.4125 | Retiro (San Martín) (n4584667193, 249 m) → Sáenz (n5452742370, 416 m) | 4039494 (sale km 24.82, vuelve km 26.58) | 1564 / 969 | 34,3 / 18,0 / 71,2 | 14,1 | 12,3 | — |
| 17 | 91 (0) | -34.7175,-58.5750 → -34.6900,-58.4825 | Villa San Alberto (n6177094950, 127 m) → General Paz y Chilavert (n3054723099, 120 m) | 4547638 (sale km 6.25, vuelve km 9.34) | 2276 / 1021 | 31,5 / 12,2 / 23,8 | 20,9 | 38,1 | — |
| 18 | 78 (0) | -34.5250,-58.5525 → -34.5550,-58.5850 | Parana y Ader (n11965006852, 325 m) → Rosas y San Martín (n12401389839, 50 m) | 14118184 (sale km 16.97, vuelve km 0.42) | 1820 / 1182 | 28,2 / 13,8 / 8,2 | 18,4 | 47,3 | — |
| 19 | 39 (1) | -34.5900,-58.4125 → -34.6500,-58.3675 | Coronel Díaz y Charcas (n4536476572, 169 m) → Terminal Barracas (n13341767358, 67 m) | 382203 (sale km 12.48, vuelve km 7.0) | 2405 / 479 | 25,6 / 7,8 / 32,0 | 20,3 | 19,6 | — |
| 20 | 108 (1) | -34.5350,-58.4700 → -34.7075,-58.4575 | Echeverría y Triunvirato (n4080758998, 4909 m) → Liniers (n3077687389, 9937 m) | 4240252 (sale km 26.8, vuelve km 23.6) | 7464 / 4290 | 24,4 / 10,8 / 3,8 | 51,1 | 27,3 | — |

### 3.3 Candidatos para la capa propia

Con repetición sostenida y fuente oficial (el orden de prioridad del brief): 39D/E/F (ya cargados, 2026-12-11), 152B, 194F Plaza Italia, 164 Monte Grande (164A/C oficiales terminan ahí; los recorridos G1 siguen ~12 km), 117 Liniers (117B / 117C), 12B, 85 (extremo de 85D a 74 m), 151 (151C a 47 m), 2 (2A a 21 m), 21 (21D y 21K), 55 (55C, expreso), 180 (180F) y 15 (15F a 281 m). Sin fuente oficial y con repetición sostenida: 176 San Miguel (160 salidas por día hábil, 52 % del servicio que pasa), 182 San Miguel, 195 Rotonda de Alpargatas, 130, 161, 31 y los ramales efectivos 176 (cubierto 99,6 % por 176E oficial), 182, 180, 98 (65 % por 98D) y 79 (84 % por 79B). Los propios de medición de §4 son el modelo de archivo (`propios/`, ADR 0010).

Desde 2026-12-14 se suman los ramales en línea subcargada de §3.4: 159 (los de 159B, C, D, E, F, G, H, J, K, L, M de epok), 177 (177A y 177B en Burzaco), 51 (51A, 51E), 57 (57H) y 86, 91, 145, 100 sin fuente oficial geométrica. La fuente oficial respalda; el candidato sale de los GPS.

### 3.4 Ramales en línea subcargada (2026-12-14), los 25 primeros

Trazados de `reclasificar.py` en una componente de alternativas. Corredor, madre y largo como en 3.2; «alternativas» = los otros trazados de la misma línea (ids de `trazados.csv`) que reemplazan la misma parte de la misma madre y conviven con él. Una parte del servicio de 100 % significa que ningún viaje pasa por el recorrido cargado en ese punto (lo esperable en una línea subcargada). En el tramo nuevo no hay paradas de OSM: un propio necesita la relación OSM del ramal (geometría de OSM; epok es solo evidencia) y paradas por id de nodo de esa relación.

| # | Línea (grupo/trazado) | Tipo | Corredor (extremos) | Madre (sale / vuelve) | Largo mediano (m) | Salidas hábil / sáb / dom | Parte del servicio % | Coches % | Alternativas | Oficial (firmeza) | CuandoSubo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 159 (0/f0) | ramal_subcargada | -34.6275,-58.3675 → -34.6575,-58.3475 | 19545508 (sale km 2.24, vuelve km 7.37) | 1768 | 314,2 / 249,0 / 185,0 | 58,0 | 64,1 | f27 | 159E (firme, cubre 95 %) | no respalda |
| 2 | 159 (0/f2) | ramal_subcargada | -34.6775,-58.3275 → -34.7650,-58.2075 | 19545508 (sale km 9.87, vuelve km 27.55) | 17059 | 124,1 / 71,2 / 75,5 | 89,6 | 20,0 | f4–f11, f13, f15, f16, f18, f30 | 159K (firme, cubre 80 %) | no respalda |
| 3 | 177 (0/f0) | ramal_subcargada | -34.8075,-58.3375 → -34.8250,-58.3500 | 19785776 (sale km 4.44, vuelve km 6.79) | 3238 | 119,2 / 59,0 / 47,0 | 63,5 | 95,1 | f4 | 177B (firme, cubre 99 %) | respalda (porcentaje) |
| 4 | 57 (0/f0) | ramal_subcargada | -34.4550,-58.9150 → -34.4550,-58.9350 | 3762734 (sale km 54.47, vuelve km 55.59) | 1811 | 110,7 / 90,2 / 81,8 | 100,0 | 25,2 | f13 | 57H (firme, cubre 78 %) | no respalda |
| 5 | 159 (0/f3) | ramal_subcargada | -34.7675,-58.2000 → -34.7825,-58.2500 | 19545508 (sale km 27.55) | 5397 | 102,0 / 63,5 / 58,8 | 100,0 | 25,2 | f12, f14, f19, f22 | 159E (firme, cubre 83 %) | no respalda |
| 6 | 159 (0/f4) | ramal_subcargada | -34.7125,-58.3050 → -34.8175,-58.1925 | 19545508 (sale km 15.01, vuelve km 27.57) | 17540 | 91,6 / 67,0 / 39,5 | 89,6 | 23,4 | f2, f6, f10, f11, f13, f15, f23, f30 | 159M (firme, cubre 94 %) | no respalda |
| 7 | 159 (0/f5) | ramal_subcargada | -34.6925,-58.3050 → -34.7100,-58.2775 | 19545508 (sale km 12.85) | 4194 | 86,6 / 60,0 / 0,0 | 25,4 | 9,8 | f2, f6, f7, f9, f18, f28 | 159F (firme, cubre 88 %) | respalda (porcentaje) |
| 8 | 159 (0/f6) | ramal_subcargada | -34.7950,-58.1425 → -34.6800,-58.3200 | 19545508 (sale km 10.08, vuelve km 27.56) | 23003 | 77,6 / 42,5 / 0,2 | 85,5 | 13,1 | f2, f4, f5, f7–f11, f13, f15, f16, f18, f30 | 159L (firme, cubre 73 %) | no respalda |
| 9 | 159 (0/f7) | ramal_subcargada | -34.7075,-58.3125 → -34.6800,-58.3425 | 19545508 (sale km 9.69, vuelve km 14.95) | 5180 | 64,5 / 46,5 / 46,8 | 26,5 | 15,5 | f2, f5, f6, f28 | 159H (firme, cubre 97 %) | no respalda |
| 10 | 91 (1/g1) | fraccionado_subcargada | -34.62513,-58.38065 (Plaza Constitución) | 4547638 (giro km 34.59 de 37.76) | | 59,5 / 0,2 / 0,0 | 82,7 | 78,5 | f0 | 91C (media, extremo a 831 m) | no respalda |
| 11 | 159 (0/f10) | ramal_subcargada | -34.7250,-58.2575 → -34.7125,-58.3075 | 19545508 (sale km 14.98, vuelve km 15.78) | 6011 | 58,6 / 0,2 / 0,5 | 26,4 | 10,1 | f2, f4, f6, f8, f15, f28 | 159J (firme, cubre 95 %) | no respalda |
| 12 | 159 (0/f8) | ramal_subcargada | -34.7775,-58.2375 → -34.6725,-58.3450 | 19545508 (sale km 14.99, vuelve km 27.51) | 11479 | 55,5 / 36,8 / 32,2 | 61,5 | 25,8 | f2, f6, f10, f11, f13, f15, f23, f30 | 159B (firme, cubre 87 %) | no respalda |
| 13 | 86 (0/f0) | ramal_subcargada | -34.6375,-58.3700 → -34.6325,-58.3800 | 9161859 (sale km 44.55) | 1597 | 55,1 / 27,2 / 11,2 | 100,0 | 57,0 | f4, f5 | — | no respalda |
| 14 | 159 (0/f9) | ramal_subcargada | -34.7075,-58.3125 → -34.6625,-58.3500 | 19545508 (sale km 7.42, vuelve km 14.88) | 6643 | 46,1 / 45,8 / 30,2 | 20,1 | 24,5 | f2, f5, f6, f28 | 159G (firme, cubre 96 %) | respalda (porcentaje) |
| 15 | 176 (1/f3) | ramal_subcargada | -34.5600,-58.6850 → -34.5500,-58.6800 | 18715735 (sale km 27.1, vuelve km 28.99) | 1451 | 45,9 / 28,8 / 19,8 | 34,5 | 20,7 | f9 | — | no respalda |
| 16 | 86 (0/f1) | ramal_subcargada | -34.6350,-58.3800 → -34.6375,-58.3700 | 9161859 (sale km 44.6) | 1323 | 45,5 / 28,2 / 12,0 | 100,0 | 52,4 | f4, f5 | — | no respalda |
| 17 | 51 (0/f1) | ramal_subcargada | -34.6325,-58.3775 → -34.8375,-58.5025 | 18726789 (sale km 36.56, vuelve km 67.09) | 28614 | 45,4 / 19,8 / 22,0 | 68,1 | 32,8 | f5 | 51A (firme, cubre 97 %) | no respalda |
| 18 | 159 (0/f11) | ramal_subcargada | -34.7125,-58.3050 → -34.7625,-58.2100 | 19545508 (sale km 16.8, vuelve km 27.5) | 18131 | 33,4 / 25,5 / 33,8 | 47,1 | 18,2 | f2, f4, f6, f8, f16, f23, f30 | 159D (firme, cubre 83 %) | no respalda |
| 19 | 159 (0/f12) | ramal_subcargada | -34.7950,-58.1425 → -34.7850,-58.2525 | 19545508 (sale km 27.57) | 14369 | 33,1 / 13,0 / 17,2 | 100,0 | 13,0 | f3, f14, f19, f25 | 159C (firme, cubre 80 %) | no respalda |
| 20 | 159 (0/f13) | ramal_subcargada | -34.7250,-58.2575 → -34.7225,-58.3000 | 19545508 (sale km 16.79) | 6969 | 29,4 / 17,5 / 14,2 | 17,9 | 9,6 | f2, f4, f6, f8, f23, f30 | 159D (firme, cubre 90 %) | respalda (porcentaje) |
| 21 | 51 (0/f2) | ramal_subcargada | -35.0250,-58.4250 → -34.8900,-58.3850 | 18724673 (sale km 51.39, vuelve km 48.16) | 17751 | 25,1 / 1,0 / 0,8 | 30,2 | 11,0 | f6, f9 | 51E (firme, cubre 67 %) | respalda (extremos: 51H 11 %) |
| 22 | 159 (0/f14) | ramal_subcargada | -34.8400,-58.1875 → -34.7875,-58.2525 | 19545508 (sale km 27.57) | 8938 | 22,6 / 9,8 / 10,8 | 100,0 | 9,2 | f3, f12, f19, f22 | 159A (firme, cubre 96 %) | no respalda |
| 23 | 100 (0/f1) | ramal_subcargada | -34.7075,-58.3850 → -34.7350,-58.3775 | 6041220 (sale km 19.14, vuelve km 18.85) | 3908 | 20,3 / 13,2 / 12,5 | 100,0 | 29,2 | f2 | — | respalda (extremos: 100 1 x Güemes 25 %, 100 1 x Pavón 19 %) |
| 24 | 51 (0/f3) | ramal_subcargada | -35.0075,-58.4450 → -35.0275,-58.4300 | 18724673 (sale km 55.52, vuelve km 58.29) | 3130 | 20,3 / 0,2 / 1,0 | 35,0 | 13,2 | f6, f7 | — | respalda (porcentaje) |
| 25 | 145 (0/g0) | fraccionado_subcargada | -34.70793,-58.45771 | 4249811 (giro km 23.58 de 29.04) | | 16,0 / 9,5 / 2,0 | 100,0 | 19,1 | f0 | — | no respalda |

En la 159 CuandoSubo casi nunca respalda por extremos: sus ramales son «159 1», «159 2», «L roja», «L azul», «BG» y semirrápidos, nombres que no son lugares; la evidencia fuerte ahí es la geometría epok. La 176 (1/f3) tenía una coincidencia de texto con 11 ramales de CuandoSubo y 15 oficiales a la vez: no discrimina y no cuenta.

### 3.5 Cruce con CuandoSubo y con lo oficial (2026-12-14)

**CuandoSubo** (`cuandosubo` en `candidatos.csv`): de 527 candidatos, 163 respaldados (56 por extremos, 107 solo por porcentaje), 341 no respaldados, 23 sin dato. Por tipo: fraccionado 63 de 203; ramal efectivo 51 de 147; ramal en línea subcargada 23 de 66; variante local 26 de 109; fraccionado en línea subcargada 0 de 2. Que CuandoSubo no respalde no descarta: el respaldo por extremos exige que el nombre del ramal sea un lugar cercano a una parada del extremo.

**Oficial** (`oficial_firmeza`): firme 102, media 31, débil (solo texto) 39, ninguna 355. 106 candidatos señalan un ramal oficial sin relación OSM (`oficial_sin_osm`): 43 fraccionados, 26 ramales efectivos, 28 ramales en línea subcargada y 9 variantes locales.

**Por línea, con prioridad para las de poca carga** (`salidas/oficiales_por_linea.csv`). Un ramal oficial sin OSM cuenta como faltante solo si se observa en los GPS (candidato con geometría epok firme o media: «Sin OSM observados»); con menos peso, si solo CuandoSubo lo marca. Los demás son «oficial, no observado». `*` = expreso o semirrápido según epok. Documentos: CNRT (PDF bajados 2026-11-24) o página de GCBA (2026-11-24); geometría epok bajada 2026-11-26. Pueden estar viejos.

| Línea | Cargados (refs) | official_ref de lo cargado | Ramales oficiales (doc.) | Oficiales sin OSM | CuandoSubo ≥ 3 % | Candidatos fracc. / ramal / subcargada | Sin OSM observados (GPS) | Sin OSM solo texto | Sin OSM solo CuandoSubo | Oficial, no observado |
|---|---|---|---|---|---|---|---|---|---|---|
| 177 | 2 (177-1) | 177B (likely) | 2: 177A, 177B (CNRT 2026-11-24) | 177B | 177B 51 % · 177A 49 % | 0 / 3 / 2 | 177B | — | — | — |
| 159 | 2 (159E2) | — (ambiguous) | 13: 159A–159H, 159I*–159M* (CNRT 2026-11-24) | 159A, B, C, E, F, G, H, I, J, K, L, M | 159 2 22 % · S-Rápido Begui 16 % · S-Rápido Hudson 14 % · S-Rápido Marítimo 10 % · L roja 10 % · 159 1 8 % · BG 7 % · S-Rápido Urquiza 6 % · L azul 5 % | 1 / 4 / 24 | 159A, B, C, E, F, G, H, J, K, L, M | — | — | 159I* |
| 193 | 2 (193) | — (ambiguous) | 3: 193A, 193B, 193C (CNRT 2026-11-24) | 193A, 193C | 193C 77 % · 193A 12 % · 193B 11 % | 0 / 1 / 0 | — | — | 193A, 193C | — |
| 79 | 2 (79) | 79A (likely / manual) | 2: 79A, 79B (CNRT 2026-11-24) | 79B | 79A 72 % · 79B 28 % | 2 / 3 / 0 | 79B | — | — | — |
| 86 | 12 (6 refs) | 86A, 86B, 86E, 86F (manual); resto ambiguous | 8: 86A–86D, 86E*–86H* (CNRT 2026-11-24) | 86B, 86D | 86C 27 % · 86A 19 % · 86H 17 % · 86B 14 % · 86D 9 % · 86G 8 % · 86E 3 % | 3 / 6 / 4 | — | — | 86B, 86D | — |
| 91 | 4 (91, 91S) | — (ambiguous) | 3: 91A, 91B, 91C* (CNRT 2026-11-24) | 91A, 91B | Barrio Sarmiento 87 % · Expreso 7 % · Villegas 6 % | 1 / 2 / 2 | — | — | — | 91A, 91B |
| 51 | 4 (51EC, 51ESV) | 51A (likely); resto ambiguous | 8: 51A–51F, 51G*, 51H* (CNRT 2026-11-24) | 51A–51F | 51A 28 % · 51G 26 % · 51B 24 % · 51H 11 % · 51C 5 % | 2 / 9 / 7 | 51A, C, D, E, F | — | 51B | — |
| 176 | 12 (6 refs) | 176B, C, E, F, N | 15: 176A–176N, 176Ñ (CNRT 2026-11-24) | 176D, H, I, J, K, L, M | 12 ramales de 3 a 14 % | 13 / 5 / 2 | 176D, H, I | — | 176K, L, M | 176J |
| 70 | 2 (70) | 70B (likely / manual) | 2: 70A, 70B (CNRT 2026-11-24) | 70A | V. Alsina 89 % · Pompeya 11 % | 0 / 1 / 0 | — | — | — | 70A |
| 133 | 2 (133) | — (ambiguous) | 2: 133A, 133B (CNRT 2026-11-24) | 133A | 133 57 % · Pte. Saavedra 43 % | 1 / 0 / 2 | — | — | — | 133A |
| 65 | 2 (65) | 65A (likely) | 2: 65A, 65B (GCBA 2026-11-24) | 65B | 65A 84 % · 65B 16 % | 1 / 1 / 0 | 65B | — | — | — |
| 76 | 2 (76) | — (ambiguous) | 2: 76A, 76B (GCBA 2026-11-24) | 76B | 76A 94 % · 76B 6 % | 2 / 0 / 0 | — | — | 76B | — |
| 2 | 2 (2) | — (sin datos OBA) | 2: 2A, 2B (CNRT 2026-11-24) | 2A | Aduana 81 % · Cdad. deportiva 19 % | 1 / 0 / 0 | 2A | — | — | — |
| 109 | 2 (109) | — (ambiguous) | 2: 109A, 109B* (GCBA 2026-11-24) | 109B* | 109A 55 % · 109C (C-Expreso) 45 % | 1 / 1 / 0 | — | — | — | 109B* |

Las otras 52 líneas con algún oficial sin OSM están en `oficiales_por_linea.csv`. Inconsistencias de la fuente: en la 177 `official_refs.csv` le asigna 177B (likely) a la relación cargada y `ramales_oficiales_sin_osm.csv` lista 177B como sin OSM; los GPS ven los dos trazados (177A y 177B de epok), así que uno de los dos falta igual. En la 168 la lista de sin OSM trae 168E, que no está entre los ramales oficiales de su `ramales.json`.

**Discrepancias entre CuandoSubo y el relevamiento**:
- **70 Pompeya**: CuandoSubo 11 % de los viajes; el relevamiento tiene un solo candidato (ramal efectivo de la reclasificación, 3,9 salidas por día hábil, 8 % de los coches, hacia el sur de Perón y Armenia, no hacia Pompeya) y CuandoSubo no lo respalda. El oficial 70A (Luna y Zepita – Retiro) queda no observado. No se ve en los GPS un trazado a Pompeya que se repita.
- **133 Puente Saavedra**: CuandoSubo 43 % contra el fraccionado de Plaza Constitución (parte del servicio 13 %, 8,8 % de los viajes) y dos trazados chicos en línea subcargada en Barracas (0,9 %). El recorrido cargado ya es Barracas → Puente Saavedra: el «133» sin nombre de CuandoSubo (57 %) puede ser el 133A oficial (Barracas – Gaona y Nazca), que no se observa. Sin candidato que lo explique.
- **109C**: CuandoSubo lo llama C-Expreso (45 %); el relevamiento le ve un trazado propio Liniers → Puerto Madero (ramal efectivo, 48,7 salidas por día hábil, parte del servicio 19 %, 10,8 % de los viajes) que el 109B expreso de epok cubre < 30 %. Por tener trazado propio entra en el alcance; la diferencia de porcentaje (45 contra 11–19) queda sin explicar (CuandoSubo puede etiquetar como C viajes que siguen el tronco).
- **193**: CuandoSubo ve 3 ramales (193C 77 %, 193A 12 %, 193B 11 %); los GPS ven un solo trazado alternativo, que hace ≥ 50 % de los coches de la madre (corrección, 35,5 %). Los oficiales 193A y 193C sin OSM quedan «solo CuandoSubo».
- **166**: CuandoSubo 3 ramales (x Gaona 42 %, x Est. Haedo 34 %, x Aeroparque 23 %) contra 2 refs; el relevamiento tiene 1 fraccionado y ningún ramal. 166A y 166B oficiales no observados.
- **129**, **195**, **88**: CuandoSubo ve más ramales que refs (5 contra 4, 7 contra 2, 6 contra 3); el relevamiento tiene 4, 4 y 5 candidatos, y CuandoSubo respalda 2, 2 y 6. Oficiales no observados: 129E, 129F; ninguno en la 195 por geometría (195B, D, E solo texto); 88E, I, J, K, L, N.
- **79**: CuandoSubo ve 79A 72 % y 79B 28 %; los dos se observan (79A como el corredor que reemplaza al recorrido cargado, 79B como ramal efectivo), pero el porcentaje no coincide (parte del servicio del 79B 54 %) y CuandoSubo no los respalda.

**Ramales oficiales sin OSM no observados** (`salidas/oficiales_no_observados.csv`, 118 de 181; † = coincidencia débil de texto con un candidato, ‡ = CuandoSubo lo marca, * = expreso o semirrápido): 15: 15C‡, 15D‡, 15I*, 15J*; 21: 21C, 21H, 21I*; 22: 22A‡; 28: 28F; 32: 32B, 32C; 33: 33E, 33F†, 33G, 33H; 34: 34A‡; 39: 39D‡, 39E; 46: 46C†*, 46D†; 50: 50B; 51: 51B‡; 57: 57E, 57G; 61: 61B, 61C; 62: 62A‡; 70: 70A; 76: 76B‡; 80: 80C, 80D; 86: 86B‡, 86D‡; 88: 88D‡, 88E, 88G‡, 88I, 88J, 88K, 88L, 88N*; 91: 91A, 91B; 92: 92D*; 96: 96B‡, 96C‡, 96D, 96E‡, 96F, 96G‡, 96I, 96J, 96K, 96L, 96M, 96N, 96O, 96P, 96Q, 96R, 96S, 96T, 96V, 96X, 96Y, 96AB*, 96AF*, 96AH*; 100: 100D; 102: 102C; 103: 103B, 103C†; 109: 109B*; 111: 111B; 117: 117C; 118: 118B; 128: 128B; 129: 129E, 129F; 130: 130B; 133: 133A; 136: 136E*; 143: 143B, 143C, 143E, 143F‡, 143G; 153: 153A; 159: 159I*; 160: 160A, 160F, 160G, 160I†, 160J†, 160K, 160L*; 163: 163A†‡; 166: 166A, 166B; 168: 168B†, 168E; 169: 169B; 176: 176J, 176K‡, 176L‡, 176M‡; 180: 180E; 188: 188A, 188C, 188D*; 193: 193A‡, 193C‡; 194: 194B, 194G‡*; 195: 195B†‡, 195D‡, 195E†; 197: 197G. Son 84 sin ninguna otra señal, 26 que CuandoSubo marca y 10 con texto débil (2 con las dos). 34A y 39D/E/F están en la capa propia de producción desde 2026-12-07 y 2026-12-11 (la lista de sin OSM es anterior). Que no se observen no prueba que no circulen: pueden no prestarse, estar dados de baja o no separarse de su madre con este método (expresos con el mismo trazado, fraccionados que terminan cerca de un extremo cargado).

## 4. Efecto en la capa 1 de los candidatos principales

Cuatro fraccionados con fuente oficial, en líneas multi-ramal (tres de las 11 donde el oráculo no mejora a v0, más la 152): por cada madre con ≥ 20 % de los giros del grupo, un propio = tramo de la madre hasta el giro (sentido que termina) o desde el giro (sentido que arranca), paradas por id de nodo (`propios.py`; 13 propios: 152 ×2, 194 ×4, 164 ×4, 117 ×3; `salidas/propios_medidos.csv`). Armado con la función `armar` de `proyectoconsola` sobre G1 + 34A (`armar_relevamiento.js`, 0 conflictos, 0 candidatos a `en_osm`; en la 117 el sentido que arranca se extiende 400 m antes del giro porque la madre pasa dos veces por el punto). Export `data/ml/export/path_v4_l1_s1_g1p_relevamiento` (`--reshape`, mismos pesos; `path_eta.onnx` idéntico, 667 shapes). Replay de E1 con las mismas paradas que la corrida de referencia (`replay_fijo.py`) en los 10 días de `v2_10d` (6 hábiles, 2 sábados, 2 domingos / feriado, sin ponderar por tipo de día). Conjunto 2–15 min, macro por parada; IC95 de después − antes por bootstrap pareado de paradas (B = 1000). `salidas/capa1_lineas.csv`.

| Línea | Paradas | Brier v0 antes → después [IC95 de la dif.] | Brier oráculo antes → después [IC95] | Fantasma v0 % | No anunciado v0 % (en V) | No anunciado v0 % (todos los pasos) | Fantasma oráculo % |
|---|---|---|---|---|---|---|---|
| 117 | 40 | 0,064 → 0,064 [+0,0001, +0,0017] | 0,057 → 0,057 [−0,0007, +0,0001] | 6,5 → 6,4 | 2,9 → 5,9 | 13,2 → 16,2 | 5,0 → 5,0 |
| 152 | 40 | 0,076 → 0,063 [−0,0257, −0,0018] | 0,016 → 0,016 [−0,0001, −0,0000] | 2,1 → 2,1 | 12,4 → 12,4 | 23,2 → 23,2 | 1,5 → 1,5 |
| 164 | 40 | 0,188 → 0,164 [−0,0414, −0,0088] | 0,169 → 0,158 [−0,0169, −0,0055] | 52,6 → 52,1 | 19,8 → 20,9 | 37,5 → 37,7 | 45,9 → 45,7 |
| 194 | 35 | 0,201 → 0,221 [+0,0052, +0,0394] | 0,165 → 0,164 [−0,0060, +0,0017] | 33,7 → 34,2 | 21,4 → 17,5 | 27,8 → 24,3 | 24,1 → 24,3 |

Macro por parada (2–15 min). Las paradas son las 40 muestreadas de la vara con filas en los 10 días (194: 35). Filas 2–15 antes / después: 117 63 258 / 63 635; 152 158 348 / 158 517; 164 32 099 / 33 446; 194 84 749 / 85 604.

- **152B**: el Brier de v0 baja 0,013 (micro 0,066 → 0,051) porque los coches del tronco ya no dan P = 1/2 a las paradas que el B no hace; fantasma y no anunciado no se mueven. El oráculo no cambia: geo3 etiqueta los viajes B con 2499214 / 2499200 (los dos recorridos son compatibles y gana el de menor error mediano).
- **164 Monte Grande**: la única donde mejoran v0 (Brier −0,024; micro −0,049) y el oráculo (−0,011); el fantasma de v0 baja 0,5 puntos macro (IC95 incluye 0) y 6,2 puntos micro (38,0 → 31,8 %). La 164 sigue con 52 % de fantasma: su problema principal no es este fraccionado.
- **194F Plaza Italia**: el no anunciado de v0 baja 3,9 puntos (IC95 < 0) y el fantasma sube 0,5 (IC95 > 0); el Brier de v0 empeora 0,021. Más candidatos en el tronco largo diluyen la P de los coches que sí siguen a Miserere. Además el 194F es un servicio «expreso reconvertido»: si no para en las mismas paradas que la madre, el corte de paradas por prefijo no alcanza (fuera de alcance, §6).
- **117 Liniers**: sin cambio en Brier ni fantasma; el no anunciado de v0 sube 3 puntos (IC95 > 0): los coches que siguen más allá de Liniers reparten P con el corto.
- Lectura: un fraccionado cargado solo cambia v0 (más candidatos) y casi nunca la verdad. Para que la verdad y el oráculo lo vean, el ex post tiene que preferir el recorrido más corto compatible cuando el viaje termina en su final (regla de `red.geo_assign`, en `bondi/red`; no se cambió acá). Con F2-cal (prior de cabecera + revelado) el efecto puede ser distinto: no se midió.

## 5. Peso del total

`peso.py`: cada fila de la vara (`e1_g1p_10d`, 129 líneas × 10 días, 2–15 min) se une al viaje del coche en t (o al siguiente si arranca en ≤ 20 min) y toma su clase (desde 2026-12-14, la de `viajes_clase_reclas.parquet`). «Techo» = la tasa si la masa de error de esa clase fuera 0 (cota superior: cargar el recorrido no lleva P a 0 ni a 1). `salidas/peso_total.csv`. Entre paréntesis, la versión del 2026-12-11.

| Si se cargara | Fantasma v0 macro (base 14,91 %) | Fantasma micro (10,95 %) | % de la masa de fantasma | No anunciado macro en V (11,65 %) | No anunciado macro, todos los pasos (20,26 %) |
|---|---|---|---|---|---|
| Fraccionados (candidatos) | 13,93 (13,93) | 10,14 | 7,4 | 11,13 | 19,27 |
| Ramales efectivos (candidatos) | 14,37 (14,49) | 10,63 | 3,0 (2,4) | 11,30 (11,40) | 19,34 (19,70) |
| Fraccionados + ramales efectivos | 13,38 (13,51) | 9,82 (9,88) | 10,4 (9,8) | 10,78 (10,88) | 18,35 (18,71) |
| Ramales en línea subcargada | 14,54 | 10,79 | 1,5 | 11,42 | 19,66 |
| **Faltantes: fraccionados + ramales efectivos + en línea subcargada** | **13,01** (13,51) | **9,65** (9,88) | **11,9** (9,8) | **10,55** (10,88) | **17,76** (18,71) |
| Faltantes + variantes locales | 12,69 (13,28) | 9,41 (9,69) | 14,1 (11,5) | 10,35 (10,75) | 17,36 (18,43) |
| Correcciones de trazado (lo que queda) | 14,42 (13,70) | 10,64 (10,29) | 2,9 (6,0) | 11,34 (10,84) | 19,34 (18,13) |
| Todo lo que no encaja | 11,00 (11,00) | 8,20 | 25,2 | 9,28 | 14,86 |

El techo de los faltantes sube de 1,4 a 1,9 puntos de fantasma macro y de 0,8 a 1,1 de no anunciado macro en V (de 1,6 a 2,5 sobre todos los pasos). En las 4 líneas medidas (§4) el efecto real fue mucho menor que el techo (fantasma macro sin cambio significativo en ninguna). La estimación honesta del total es **menos de 1,9 puntos de fantasma macro**, probablemente bastante menos con v0; la corrección de trazado que queda pesa la cuarta parte de los faltantes.

## 6. Salvedades

- **Desvíos y obras detectados** (`salidas/salvedades.csv`, 62 grupos): Palermo (−34,5725, −58,43): 59, 64, 118 y 60 del 2026-10-08 al 10-13 (y días sueltos desde 09-21), 87–97 % de los coches: obra o corte. (−34,5537, −58,4211): giros de 45 y 33 en días sueltos. Ninguno se propone.
- **Feria / desvío recurrente** (42 grupos): **miércoles** en Congreso / Av. de Mayo (−34,61, −58,39): 98, 151, 102, 150, 60, 37, 168 y 12, 66–92 % de los eventos en miércoles (coincide con la marcha semanal frente al Congreso). Domingos en la 28 (−34,7075, −58,4375). Ninguno se propone.
- **Cambio temporal** (6): 177 (−34,7625, −58,3575) desde 09-18 en todos los días siguientes, 85 % de los coches; 21 (−34,5175, −58,48) desde 09-21; 15 (−34,41, −58,725) hasta 09-25; 114 (−34,54, −58,4575) desde 09-19; 179 desde 10-02. Desvío largo o cambio de recorrido: con un mes de datos el método no los distingue.
- **Cambio de recorrido / set posterior** (1): 7 (−34,6675, −58,46), todos los días, 60 % de los coches, cubierto por el set actual (la 7 cambió en G2, `../../AUDITORIA_2026-12-05.md`).
- **Corrección de trazado** (desde 2026-12-14, lo que queda después de §1 «Reclasificación»: 35 trazados, 3,4 % de los viajes): un solo trazado que hace casi toda la flota que recorre la madre, sin alternativa. Los mayores: 102 (todos los viajes giran en el km 13,5 de 10749619, 4 km antes de su final), 163, 119, 7 (microcentro), 150, 193, 107, 161, 25, 185, 84, 59, 98 y 8. El método no distingue un cambio anterior al período de un error de OSM. Son trabajo de datos aparte de esta lista.
- **Límites de la reclasificación**: la agrupación en trazados parte a veces un mismo trazado o une dos parecidos (177: el 177A queda «candidato» y no alternativa del 177B porque su camino está casi contenido en el del otro); alternativas en partes distintas de la madre no se juntan (un ramal que se aparta en dos lugares sale como dos trazados); una línea que hace un solo ramal distinto del cargado queda como corrección aunque falte el ramal (193). Una corrección en un solo sentido la hace casi todo coche que recorre la madre; un ramal, una parte: el umbral de 50 % de los coches de la madre separa los dos, pero en una línea que rota toda la flota por todos los ramales (177) ese número no separa, y ahí decide la parte del servicio.
- **Puntos compartidos**: 39 grupos de giro tienen otras ≥ 3 líneas a ≤ 500 m. En Plaza Constitución y Liniers hay extremos oficiales; en otros puede ser una causa externa con todas las líneas a la vez. Revisar antes de cargar.
- **Hábil solamente**: varios fraccionados no existen en fin de semana (39, 12, 152, 130, 92, 33, 97, 108). Eso es repetición sostenida en hábiles (criterio del brief), no un día de la semana; un desvío que dure todos los hábiles del mes no se distingue.
- **Esporádicos fuertes**: la 117 tiene un corredor de 5,8 km al sur de Liniers (88 salidas por día hábil, 56 % del servicio) clasificado esporádico porque lo hace el 76 % de los coches (> 70 %); puede ser un ramal efectivo que hace casi toda la flota. Hay otros así en `grupos.csv` (clase `esporadico`, escala `trazado`).
- **Corredores encadenados**: la agrupación por vecindad une desvíos cercanos en un solo grupo (176, 79, 92, 109, 108, 159). Desde 2026-12-14 la reclasificación separa por trazado solo los grupos en corrección; los candidatos encadenados de la versión anterior (176, 92, 109, 108) siguen como un grupo. La geometría de un propio pide separar cada trazado y tomarlo de la relación OSM.
- **Expresos y semirrápidos con el mismo trazado y distintas paradas**: fuera de alcance; no se detectan (no se separan de su común) y no se proponen. Los de trazado propio sí entran: 55C, 21K y 194F aparecen como fraccionados con extremo oficial expreso; en el 194F el corte por prefijo supone que para en las paradas de la madre.
- **Oficial sin observar**: hay trazados oficiales de trazado propio (p. ej. 194 C a Matheu, 194 D/I/J por otros caminos a Zárate) sin un grupo observado equivalente. No se afirma que falten ni que no circulen.
- Días de la capa 1: 10, no los 25; las cifras de §4 y §5 son de esos 10 días.
- CuandoSubo: 7 días de octubre (no los 25), mapa route_id → terna verificado solo en 12 líneas; puede pegar viajes a ramales conocidos (42) y sus letras pueden ser variantes de horario. El respaldo por porcentaje es débil.

## 7. Registro de errores

- **2026-12-14 — la versión del 2026-12-11 ponía ramales faltantes en «corrección de trazado».** En una línea con menos recorridos cargados que ramales reales (un solo recorrido cargado o pocos), si la flota hace dos o más ramales distintos del cargado, ningún viaje pasa por el recorrido cargado en esa zona: la parte del servicio da ~100 % y la regla 7 de §1 («todos o casi todos los coches lo hacen siempre») clasificaba todo como corrección, aunque faltaran ramales. La agrupación por vecindad, además, encadenaba trazados distintos en un grupo (159, 79, 51, 86). Afectaba la clase de 61 grupos y 105 654 viajes (7,3 %); casos marcados: 177 (89 %), 159 (84 %), 193 (36 %), 79 (24 %), 86 (37 %), 91 (25 %), 51 (12 %), 176 (17 %). Arreglo: paso `reclasificar.py` (§1). Cifras que cambian: corrección de trazado 7,3 → 3,4 % de los viajes; ramal efectivo 2,4 → 3,4 %; variante local 1,2 → 1,7 %; ramal en línea subcargada 0 → 1,9 % (columna nueva); faltantes (fraccionado + ramal efectivo + subcargada) 8,8 → 11,7 %; candidatos 357 → 527; techo de fantasma macro de v0 al cargar los faltantes 13,5 → 13,0 % (masa 9,8 → 11,9 %); no anunciado macro en V 10,9 → 10,6 %; sobre todos los pasos 18,7 → 17,8 %. No cambian: fraccionados (6,4 %), los 357 candidatos anteriores, desvíos, la capa 1 de §4 ni el total que no encaja (24,3 %). La lectura del resultado se mantiene: los faltantes no son la mayor fuente de error, pero pesan más que lo que decía la versión anterior y la corrección de trazado pesa la cuarta parte de ellos.

## Archivos y cómo correr

- Relevamiento completo (salta lo hecho; keep_awake incluido): `powershell -File experiments\fraccionados\relevamiento\relevamiento.ps1` → `cache_dias` (G1 + 34A) → `extraer.py` → `oficial.py` → `analizar.py` → `reclasificar.py` → `candidatos.py` → `cruce.py` → `peso.py`. Tiempos: caché ~5 min por día (3 en paralelo), extracción ~2 min por día, análisis ~5 min, reclasificación ~5 min, cruce < 1 min, peso ~5 min. Los pasos nuevos también corren sueltos desde la raíz del proyecto: `python "prediccion colectivos/experiments/fraccionados/relevamiento/<paso>.py"`.
- Capa 1 antes / después: `powershell -File experiments\fraccionados\relevamiento\capa1.ps1 [-Lineas 117,152,164,194]` → `propios.py` → `armar_relevamiento.js` → export `--reshape` → `cache_dias` (recorridos nuevos) → `replay_fijo.py` (un proceso por línea y mitad de días; ~4–8 min por línea y día) → `capa1_linea.py`. Si dos procesos de `replay_e1` arrancan a la vez pueden chocar al escribir `meta.json` (pasó con la 152; relanzar ese proceso).
- Mapas de control: `python -m experiments.fraccionados.relevamiento.mapa <línea> [--zoom=lat,lon,km]` (`salidas/mapas/`, fuera de git).
- Salidas versionadas: `salidas/por_linea.csv` (desde 2026-12-14, la reclasificada), `grupos.csv`, `trazados.csv`, `reclasificacion_lineas.csv`, `candidatos.csv`, `salvedades.csv`, `oficial_vs_cargados.csv`, `oficiales_por_linea.csv`, `oficiales_no_observados.csv`, `capa1_lineas.csv`, `peso.csv`, `peso_total.csv`, `propios_medidos.csv`; propios de medición en `propios/` (no son producción). Fuera de git: `data/ml/relevamiento/` (días, giros, tramos, viajes con clase `viajes_clase.parquet` y reclasificada `viajes_clase_reclas.parquet`, caché y E1 de la capa 1), `data/ml/recorridos/g1p_relevamiento/`, `data/ml/export/path_v4_l1_s1_g1p_relevamiento/`.
