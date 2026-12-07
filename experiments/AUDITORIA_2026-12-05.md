# Auditoría de experimentos, salidas y código (2026-12-05)

Plan. Cada bloque del final («Orden de ejecución») se aprueba por separado.

## Estado (2026-12-06)

- **Decisiones del usuario.** P1: G1 aprobado para días ≤ 2026-11-24. Regla única: cada medición usa los recorridos vigentes en la fecha del día medido (ARQUITECTURA §3). P2: los recorridos con vigencia por fecha van en `bondi/red` (pendiente; §3.3 queda como propuesta). Paradas agregadas el 2026-11-26 en 7, 102 y 106: no importa (sin tratamiento aparte). Archivo y borrado de §4 (~112 GB): autorizado después de estas mediciones y de que termine `caballitos/` (34, 132, 42).
- **§3.2 pasos 0–8 hechos.** Paso 0: commit 7b3a3f9 (+ arreglo de `global` en `vara_capa1/correr.py`). Pasos 1–2: 2026-12-05/06 (`recorrido_g1/`, `metricas_v2/e1_g1/`, `vara_capa1_g1/`). Pasos 3–7: 2026-12-06, código 0. Paso 8: informes, ARQUITECTURA §3/§5/§11, registro de error en RESULTADOS, 2026-12-06. Paso 9 (parte 2 de `fuera_de_v`) no se corre: queda marcada como G2. Salidas G2 previas en `data/ml/auditoria_g2_salidas/`.
- Resultado: titular de la capa 1 casi igual (fantasma macro 14,9 → 14,8 %); 9 líneas cambian > 1 punto (`vara_capa1/INFORME.md`); E1 9,1 → 10,4 % (sigue «no cumple»); etapas 2 y 2b con las mismas conclusiones.
- **Borrado (2026-12-06, orden explícita del usuario):** se borraron 108 GB de datasets y resultados intermedios regenerables; ningún modelo, checkpoint, export ni archivo versionado. Queda ~1 GB de E1 y capa 1 con G2 (`data/ml/replay/metricas_v2/e1/` y `data/ml/vara_capa1/`), que se borra cuando termine `caballitos/`.
- Pendiente de este plan: archivo de §4.1, borrado del ~1 GB de G2 al terminar `caballitos/`, §2 (código muerto), referencias de §5 que dependen del archivo.

## Problemas que motivan la auditoría

**(a) Seis recorridos descartados por error (2026-11-26 → 2026-12-05).** El 2026-11-26 se rehicieron desde OSM las 27 líneas de CABA y se descartaron los recorridos sin `official_ref`: 47 · 3075311, 4119935, 19912253, 19912254; 132 · 10768848, 10768850 (132ME). `official_ref` es una etiqueta, no un filtro (proyectoconsola d0fc327, worktree `proyectoconsola-revert-officialref`): esos coches siguen haciendo esos recorridos. Desde el 2026-11-27 producción usó `path_v4_l1_s1_r20261126` (646 shapes) y todas las mediciones posteriores usaron ese paquete y los `line_shapes` del 2026-11-26. Reemplazo: `path_v4_l1_s1_r20261205` (652 shapes, `reshaped_from.shapes_repo_commit` = d0fc327; hoy sin commitear en `data/ml/export/`).

**(b) Recorridos sin fecha.** Los recorridos son un solo archivo por línea, sin vigencia. Hoy conviven tres geometrías:

| Geometría | Contenido | Quién la usa |
|---|---|---|
| G1 «vieja» | `proyectoconsola/data/backup_line_shapes_2026-11-26/` = estado previo a c2bb8ec (OSM 2026-10-20; 26, 39, 42, 92, 124, 151 y 168 con datos de junio); 652 shapes | `data/ml/v4/daily` (construido 2026-11-21), entrenamiento y eval de v4, export `path_v4_l1_s1`, prior causal y etapas 0–1, piso de gemelos |
| G2 «2026-11-26» | `line_shapes` de proyectoconsola 087d276; 646 shapes, sin los 6 de (a) | `path_v4_l1_s1_r20261126`, replay de capa 1 y E1, `red.grabacion` de `data/ml/replay/recorrido/`, rondas 1–2 y etapas 2–2b del prior (solo para nombrar ramales y cabeceras), recorridos nuevos 42 y líneas |
| G3 «2026-12-05» | G2 + los 6 de (a) (d0fc327); 652 shapes | `path_v4_l1_s1_r20261205` |

Las mediciones de la capa 1 miden días 2026-09-15 → 10-14 con G2: trazado del Trambus en la 42 (en la calle desde 2026-11-25), trazado y paradas cambiados en 7, 39, 47A, 50C, 76, 102, 106, 115 y 151 (`../proyectoconsola/data/CHANGELOG_RECORRIDOS.md`), y sin los 6 de (a). Los viajes ex post de `data/ml/v4/daily` se segmentaron con G1. El `meta.json` de cada día no guarda qué recorridos usó: el build no reprocesa un día si cambian los recorridos.

**(c) Vara superada.** ARQUITECTURA §5: la vara de producto del titular (MAE del próximo coche, lista de 5, sin aviso firme) se superó el 2026-12-03; sus números valen como descripción de la app vieja, no para decidir.

**Lo que no está afectado.** El checkpoint de v4 no tiene parámetros por shape (los pesos no cambian con `--reshape`), y su dataset y su eval usan G1, que es la geometría vigente en los días de train y validación (salvo que alguna diferencia G1 → G2 sea corrección de OSM y no cambio en la calle; ver «Recorridos fechados»). La capa 2 (vara del modelo, eval congelado) y todo lo medido con G1 siguen valiendo. No hace falta reentrenar por (a) ni por (b).

## 1. Inventario y clasificación

Columnas: geometría y paquete usados; fecha; si sus números se citan como vigentes (A = ARQUITECTURA.md, R = RESULTADOS.md, C = CLAUDE.md); afectado por (a), (b), (c); clase; motivo. Tamaños: solo lo no versionado salvo que se diga.

### 1.1 Carpetas de `experiments/`

| # | Ítem | Fecha | Geometría / paquete | Citado | a | b | c | Clase | Motivo |
|---|---|---|---|---|---|---|---|---|---|
| E1 | `a3_eval/` | 2026-06 | A3 (`pipeline/shapes_io`) | no | – | – | – | ARCHIVAR | Scripts del A3, superado; sin informe. |
| E2 | `explore_168/` | 2026-06 | grabaciones de junio | A §11.12 | – | – | – | ARCHIVAR | Persistencia de ramal de la 168: conclusión cerrada, texto ya en §11.12 y `docs_old/skills/168_ramal_analysis.md`. |
| E3 | `headway_analysis/` | 2026-06 | A3 (`pipeline/projector`) | solo `docs_old` | – | – | – | ARCHIVAR | Un solo uso, era A3. |
| E4 | `mudanza_red/` | 2026-11-28 | `pre-red` contra `red` 0.1.0, 2026-09-15 | A §11, bondi `red-reglas.md` | – | – | – | VIGENTE | Prueba de equivalencia de F1.5; no mide la red. Archivar cuando cierre F1.6. |
| E5 | `piso_gemelos/` (informe, scripts, `raw/tablas.md`) | 2026-11-27 | G1 (export `path_v4_l1_s1`), 12 días de val | A §11.1, R «Piso…» | no | no | no | VIGENTE | Geometría del período medido; mide ETA por coche (capa 2). |
| E6 | `piso_gemelos/raw/*.parquet`, `analisis.out` | 2026-11-27 | – | – | | | | BORRAR | 1,26 GB de casos intermedios; las tablas quedan en `raw/tablas.md` y `resumen.json`. |
| E7 | `prior_ramal_cabecera/` ronda 1, prior causal (11-27), etapa 0, etapa 1 | 11-27 → 12-01 | viajes de `v4/daily` (G1); causal y etapa 1 con shapes del export de v4 (G1); `etapa0_lineas.csv` con G1 (47: 8 shapes, 132: 6) | A §11.2 | no | no | no | VIGENTE | Miden ramal por coche con la geometría de los días. Salvedad para la ronda 1: nombra ramales desde `line_shapes` (G2), ver E8. |
| E8 | `prior_ramal_cabecera/` ronda 2, etapas 2 y 2b (`load.py`, `ronda2.py`, `etapa2.py`, `etapa2b.py`) | 11-27, 12-01 | viajes G1, pero ramal y cabecera desde `line_shapes` actual (G2) | A §11.2 («alcanzan 3–4 despachos… recalcular cada día») | sí (132, 47: viajes de los 6 shapes sin ramal) | sí (cabecera = origen del shape G2 en 42, 7, 102, 106…) | no | REHACER | Barato (segundos a minutos); cambiar `SH` a G1 y comparar. La conclusión probablemente no cambia, pero el número citado debe salir de la geometría correcta. |
| E9 | `prior_ramal_cabecera/` secciones etapa 5a, 5a-bis, «Métricas v2» E0 y E2 | 12-01 / 12-02 | G2, `r20261126` | A §5 (como superadas) | sí | sí | sí | ARCHIVAR | Vara del titular y reglas de presentación (i/ii/iii, `ctrl_min`, C1–C5). |
| E10 | `prior_ramal_cabecera/` sección «Métricas v2» E1 (Brier, brecha 1/n → oráculo) | 12-02 | G2, `r20261126` | A §11.2 («cierra 9,1 %… calibrar la `p` de v0 cierra 15,4 %») | sí | sí | no | REHACER | Número vigente que decide el orden de trabajo (calibración antes que prior). Sale de las mismas filas que la capa 1. |
| E11 | `prior_ramal_cabecera/` `result.pkl`, `result48.pkl`, `trips48.parquet`, `trips8.parquet` | 11-27 | – | – | | | | BORRAR | 117 MB, regenerables en segundos (`load.py`, `prior.py`). No borrar `verdad_39/verdad_39.parquet` (insumo de `verdad39.py`). |
| E12 | `ramal_persistencia_39/` | 2026-11-23 | viajes `v4/daily` (G1) y CuandoSubo | A §11.12 | no | no | no | ARCHIVAR | Conclusión cerrada («sin utilidad»), texto ya en §11.12. Números válidos. |
| E13 | `recorridos_nuevos_42/` | 2026-11-27 | G1 contra G2 a propósito | informe ya en `docs_old/vara_titular_2026-12/replay/` | sí (el reexport probado ya sacaba los 6) | por diseño | sí | ARCHIVAR | El informe ya está archivado; el código incluye `core_head.py`, copia de 36 KB de `replay/core.py`. Queda la decisión de producto (reexportar con los recorridos nuevos), que no depende de la vara. |
| E14 | `recorridos_nuevos_lineas/` | 2026-11-27 | G1 contra G2, días 25–27/11 | R «Recorridos nuevos en las líneas que más cambiaron» | sí: el «47 empeora sin explicar» (68 → 207 s) y el «132 mejora» (714 → 96 s) son efecto de sacar los 6 recorridos | por diseño | sí | ARCHIVAR | Vara del titular; números de 47 y 132 inválidos; el resto describe la app vieja. |
| E15 | `servicio_recorrido/` 5a y 5a-bis (`analisis_5a*.py`, `clusters_bis.py`, `extras_5a_bis.py`, `replay_recorrido_bis.py`, `lanzar_replay.sh`, `lineas_resto64.txt`, `5a*_por_linea*.csv`) | 12-01 | G2, `r20261126` | A §5 (superadas) | sí | sí | sí | ARCHIVAR | Vara del titular. |
| E16 | `servicio_recorrido/` `prior.py`, `test_prior.py`, `replay_recorrido.py`, `grabar_dias.sh`, `lineas_78_por_ganancia.txt` | 12-01 | – | – | | | | VIGENTE | Insumos de E1: `PriorCabecera` (identificador de `red.grabacion`), constantes que importa `replay_e1.py` (`GRAB`, `MAX_LOTE_AGE_S`), cómo regenerar `recorrido/*_v0*`, `*_prior*`. Se mudan junto con la vara (§4.3). |
| E17 | `servicio_recorrido/metricas_v2/` (`replay_e1.py`, `metricas.py`, `fuentes.py`, `e1_analisis.py`, `verdad39.py`, `test_metricas.py`) | 12-02 | `MODEL` = `r20261126`, `SHAPES` = `line_shapes` (G2) fijos en el código | base de la capa 1 | sí | sí | no | REHACER | Código vigente (lo importan `vara_capa1/` y `caballitos/`); la corrida hay que repetirla con la geometría de los días. `e0.py` y salidas `e0_*` = ARCHIVAR (vara del titular). |
| E18 | `suffix_scan_cache/` | 2026-07 | – | – | | | | BORRAR | 2,4 MB versionados; caché del scan de sufijos con fechas fijas de julio; se regenera. |
| E19 | `scan_suffix_changes_report.json` | 2026-07 | – | – | | | | VIGENTE | Entrada de `prediccion/label_map/apply_scan_results.py`; se va con `label_map/` a `bondi/red/datos/` en F1.2. |
| E20 | `lines_no_amba_verdicts.json` | 2026-07 | – | – | | | | ARCHIVAR | Sin referencias en código ni docs. |
| E21 | `vara_capa1/` (`INFORME.md`, `salidas/`, código) | 2026-12-03 | `r20261126`, G2, días 09-15, 09-16, 09-19, 10-04 | A §5 (línea de base v0 y oráculo) y §11.3 | sí | sí | no | REHACER | Línea de base de la vara vigente; afecta en especial 47, 132 (candidatos y verdad sin los 6), 42 (trazado del Trambus en septiembre: 42 es la primera línea en «sin ex post», 7,0 % de esa masa) y las demás de CABA con trazado o paradas cambiados. Código vigente; solo cambian los insumos. |
| E22 | `vara_capa1/fuera_de_v/` parte 1 (qué son los pasos fuera de V) | 2026-12-03 | ídem | A §5 | sí | sí | no | REHACER | Misma base; «fuera del recorrido» y «recorrido real no candidato» dependen directo de la geometría. |
| E23 | `vara_capa1/fuera_de_v/` parte 2 (ventana de historial 15–120 min) | 2026-12-03 | ídem, 15 líneas × 2026-09-15 | A §5 («queda en 15 min») | sí (42, 34, 102 en la muestra) | sí | no | VIGENTE | Comparación pareada con la misma geometría en los dos brazos: la conclusión relativa vale; los absolutos no. No se re-corre (2 h) salvo que la capa 1 corregida cambie mucho la composición de fuera de V. |
| E24 | `vara_capa1/distribucion/` (sin commitear) | 2026-12-05 | ídem | no | sí | sí | no | REHACER | Distribución por línea de la misma base; minutos. |
| E25 | `velocidades/` (informes y código) | 2026-08 | `extract_tracks` (A3) | A §4.4 (solo `lineas_caba.py`) | – | – | – | ARCHIVAR | Estudio de agosto, superado por la feature de tránsito. Antes, mover `lineas_caba.py` (lo lee `prediccion/v2/lines_final.py` por ruta). |
| E26 | `velocidades/out/`, `out_caba_202607/` | 2026-08 | – | – | | | | BORRAR | 364 MB no versionados. |
| E27 | `caballitos/` | en curso | G2 y G1 («nuevo» y «viejo» en `comun.py`), `e1/` y `vara_capa1/enr` de E17/E21 | – | – | – | – | EN CURSO | Otro agente (34, 132, 42). No se toca. Aviso: lo que use de «nuevo», de `metricas_v2/e1/` o de `vara_capa1/enr` hereda (a) y (b). Bloquea borrar esas carpetas, no re-correr (ver §3). |
| E28 | `__pycache__/` de todas las carpetas | – | – | – | | | | BORRAR | Caché. |

### 1.2 `data/ml/replay/`

| # | Ítem | Tamaño | Geometría / paquete | Citado | a | b | c | Clase | Motivo |
|---|---|---|---|---|---|---|---|---|---|
| R1 | `v4prod/`, `vara/`, `v3prod/`, `falsas/`, `omisiones/`, `barrido/`, `detenido/`, `factor/`, `consistencia/`, `histca/`, `app_servicio/`, `porcoche/`, `cuandosubo/`, `run1/`, `run2/`, `V3_PRODUCCION.nuevas.csv` | 5,4 GB parquet; ~10 MB versionados | export de su momento y `line_shapes` de su momento (≈ G1; corridas anteriores a 2026-11-26, sin `meta.json`) | sus informes ya están en `docs_old/vara_titular_2026-12/`; tablas citadas en R | no | poco | sí | parquet: BORRAR; tablas versionadas: ARCHIVAR | Vara del titular. Lo que sigue sirviendo (verdad, clasificación de causas de `FALSAS_ALARMAS.md`, regla de sentido de `BARRIDO_SENTIDO.md`) ya está en los informes archivados. Los scripts dentro de estas carpetas (`barrido_sentido.py`, `detenido/extrae.py`, `v4prod/reporte.py`…) son código muerto. |
| R2 | `recorridos_nuevos_42/`, `recorridos_nuevos_lineas/` | 72 MB; 0,4 MB versionados | G1 contra G2 | ver E13, E14 | sí | – | sí | parquet: BORRAR; tablas: ARCHIVAR | |
| R3 | `prior/etapa1/` | 617 MB | G1 (export de v4) | A §11.2 vía etapa 1 | no | no | no | VIGENTE | `P_eventos` del prior causal de 78 líneas; insumo de `PriorCabecera` (pC de E1). |
| R4 | `prior/run/`, `run2/`, `test1/`, `res_A.pkl`, `res_P.pkl`, `P_eventos.parquet`, `eventos/` (14 líneas) y sus logs | ~0,9 GB | – | no | | | sí | BORRAR | Variante `prior` del replay del titular y versión de 14 líneas reemplazada por `etapa1/`. |
| R5 | `recorrido/{día}_v0*.parquet`, `{día}_prior*.parquet` (`red.grabacion`, 78 líneas × 4 días) | ~210 MB | `r20261126`, G2 | vía E1 | sí | sí | no | REHACER | `p` por candidato y lote; la pC de E1 sale de acá. |
| R6 | `recorrido/run/`, `run_bis/`, `cl/` | 1,1 GB | G2 | no | sí | sí | sí | BORRAR | Crudos de 5a y 5a-bis. |
| R7 | `metricas_v2/e1/` | 309 MB | `r20261126`, G2 | base de E21–E24 y E10 | sí | sí | no | REHACER | Filas de la capa 1. La vieja se borra cuando termine `caballitos/`. |
| R8 | `metricas_v2/e0_*`, `e1_sumas_*`, logs | 250 MB | | | | | | BORRAR | `e0_*` = vara del titular; `e1_sumas_*` se regeneran con E10. |

### 1.3 `data/ml/vara_capa1/`

| # | Ítem | Tamaño | Clase | Motivo |
|---|---|---|---|---|
| V1 | `enr/`, `fuera_de_v/`, `historial/`, `sumas_*.parquet`, `pasos.parquet`, `ya_paso.parquet`, `calibracion.parquet`, logs | 276 MB | REHACER (y BORRAR lo viejo al final) | Intermedios de E21–E24 con `r20261126` y G2. `historial/` (E23) se conserva si no se re-corre la parte 2. `caballitos/` lee `enr/`. |

### 1.4 `data/ml/export/`

| # | Ítem | Clase | Motivo |
|---|---|---|---|
| X1 | `path_v2b_s0/`, `path_v2b_pinv_s0/` | ARCHIVAR | Sobre `v2b` (tolerancia de 150 m, pinball): registro de error del 2026-11-13; nunca fueron vuelta atrás. Se sacan del árbol (quedan en git). |
| X2 | `path_v2c_l1_s1/` | ARCHIVAR | 12 líneas, contrato 2.1; volver a él no es una opción real con 126 líneas habilitadas. Queda en git y en `proyectoconsola/public/models/`. |
| X3 | `path_v3_l1_s1/` | VIGENTE | Vuelta atrás documentada en §6.1. |
| X4 | `path_v4_l1_s1/` | VIGENTE | Checkpoint de producción con G1: **es el bundle correcto para medir cualquier día ≤ 2026-11-24**. |
| X5 | `path_v4_l1_s1_r20261126/` | ARCHIVAR | Error (a). Se saca del árbol cuando `r20261205` esté en producción con su fixture; queda en git. |
| X6 | `path_v4_l1_s1_r20261205/` | VIGENTE | Lo publica el otro agente; hoy sin versionar. |
| X7 | `path_v4_l1_s1_shapes20261126/` | BORRAR | Intermedio ignorado por git, igual a `r20261126`. 17 MB. |

### 1.5 Datasets y otras salidas de `data/ml/`

| # | Ítem | Tamaño | Clase | Motivo |
|---|---|---|---|---|
| D1 | `v4/daily/`, `manifest.json`, `lines*.json` | 15 GB | VIGENTE | Base de v4 con G1 (geometría de los días). Falta la huella de recorridos en el meta (§3). |
| D2 | `v4/eval/` | 18 MB | VIGENTE | Eval congelado (capa 2). |
| D3 | `v4_sub/runs/` | 15 MB | VIGENTE | Checkpoint de producción. |
| D4 | `v4_sub/training/` | 11,2 GB | BORRAR (opcional) | Regenerable con `assemble` desde `v4/daily`; solo hace falta para reanudar o reentrenar v4 tal cual. |
| D5 | `v4_ctrl/training/` (y `runs/` archivados) | 9,9 GB | BORRAR | Run de control sin uso. |
| D6 | `v4_eval_ext/` (scripts, `resultados.csv`) | 36 MB intermedios | VIGENTE; intermedios BORRAR | Eval ampliado de las 8 líneas habilitadas el 2026-11-22 (capa 2, G1). |
| D7 | `ruido_tramos_feriados/` (informe, scripts, tablas) | 45 MB intermedios | VIGENTE; intermedios BORRAR | Capa 2 sobre el eval congelado (R «Ruido de la verdad…»). |
| D8 | `v3/eval/`, `v3/lines.json`, `v3_sub/runs/` | 38 MB | VIGENTE | Eval congelado de la no regresión de v4; checkpoint de `path_v3_l1_s1`. |
| D9 | `v3/daily/`, `v3_sub/training/` | 21,7 GB | BORRAR | v4 contiene las 60 líneas de v3. |
| D10 | `v3full_sub/` | 11,6 GB | BORRAR | Descartado (§6.2). |
| D11 | `v2/`, `v2b/`, `v2c/`, `v2c_stops/`, `v2_sub/`, `v2b_sub/`, `v2c_sub/`, `v2c_stops_sub/`, `v2_39_k32/`, `v2_39_k64/`, `v2_39_k32_geo/` (lo no versionado) | 55,6 GB | BORRAR | Superados; `v2`/`v2b` con el registro de error de la tolerancia. Se conserva lo versionado: `v2/lines.json` (lo usan `lines_final.py` y v3), `v2b/diag/asignacion/ASIGNACION_RECORRIDO.md` (elección de T y M, §4.5) y las tablas de comparación. Con `v2c_sub/` se va el checkpoint de `path_v2c_l1_s1` (X2). |
| D12 | `v2_smoke/`, `v2_smoke2/`, `v3_smoke/`, `v3full_smoke/`, `v4_smoke/`, `v2c_stops_smoke/` | 1,3 GB | BORRAR | Pruebas de humo. |
| D13 | `training/`, `trips/` (junio, A3) | 3,7 GB | BORRAR | Dataset del A3. |
| D14 | `models/` (A1/A3 de junio, 89 MB versionados), `experiments/` (umbral «llegando», junio) | – | ARCHIVAR | Sacar del árbol; quedan en git. El umbral «llegando» del A3 está en §8. |
| D15 | `keep_awake_noche.out`, `snapshots/` (vacía) | – | BORRAR | |
| D16 | `caballitos/` | 33 MB | EN CURSO | No se toca. |

### 1.6 Informes y secciones de documentos

| # | Ítem | Clase | Motivo |
|---|---|---|---|
| I1 | ARQUITECTURA §5, línea de base de la capa 1 y «Pasos fuera de V» | REHACER | Números de E21/E22. Mientras tanto, marcar «en revisión (2026-12-05, recorridos)». |
| I2 | ARQUITECTURA §11.2, E1 | REHACER | E10. |
| I3 | ARQUITECTURA §6.1, producción `r20261126` | actualizar | Lo hace el agente que publica `r20261205`; acá solo se agrega el registro de error (§4.2). |
| I4 | RESULTADOS: Oráculo de ramal; Descomposición del próximo coche; Primer arribo ±2 min; Historial «coche de adelante»; Coche que ya pasó; Causas de bondi no anunciado; Causas de bondis fantasma; Parche de CuandoSubo; Error por coche contra «próximo coche» (la parte del próximo coche); Consistencia temporal; Factor de anuncio; Coche detenido; Regla de sentido por racha final (las tablas; la regla queda); Recorridos nuevos | ARCHIVAR | Vara del titular. Pasan a `docs_old/vara_titular_2026-12/RESULTADOS_vara_titular.md`; en RESULTADOS queda una línea por sección con la decisión que sigue en pie y el puntero. |
| I5 | RESULTADOS: E0–E2, v2b, v2c, geo3, paradas por tramo, v3, v4 (vara del modelo), v3full, pérdidas, tránsito, objetivos en paradas, piso de gemelos, ruido / feriados, ETA de CuandoSubo contra el modelo | VIGENTE | Capa 2 o datos de entrenamiento con G1. |

### Resumen de la clasificación

Contando cada fila de §1.1–§1.6 (las filas con dos clases, por su clase principal):

| Clase | Filas | Tamaño |
|---|---|---|
| VIGENTE | 17 | – |
| REHACER | 11 (E8, E10, E17, E21, E22, E24, R5, R7, V1, I1, I2) | – |
| ARCHIVAR | 15 (más las tablas versionadas de R1 y R2) | ~100 MB versionados que salen del árbol |
| BORRAR | 19 (D4 opcional) | **~112 GB** ya; ~1 GB más al terminar las re-corridas; +11 GB opcional (D4) |
| EN CURSO | 2 (E27, D16) | – |

Detalle de lo que se borra: §4.4.

## 2. Código muerto (verificado con grep de imports, 2026-12-05)

Sin importadores fuera de sí mismos, de tests propios o de carpetas que se archivan:

| Código | Importado por | Acción |
|---|---|---|
| `prediccion/replay/`: `app_servicio.py`, `historial_ca.py`, `historial_ca_report.py`, `historial_ca_tablas.py`, `consistencia.py`, `consistencia_verdad.py`, `report_consistencia.py`, `cuandosubo_cmp.py`, `cuandosubo_report.py`, `report.py`, `report_v3.py`, `report_vara.py` | nadie, salvo scripts de `data/ml/replay/*` (R1, se archivan) y `historial_ca` ← `app_servicio` | Sacar. Todo vara del titular. |
| `prediccion/replay/pinned/` | – (solo queda `__pycache__`) | Sacar. |
| `prediccion/replay/core.py`: `build_list`, `first_any`, `next_bus` | `build_list` lo envuelve `replay_e1.py` | Se queda mientras `replay_e1.py` lo use. |
| `prediccion/replay/prior_ramal.py` | `replay_e1.py` (pC), `servicio_recorrido/` | Se queda (insumo de E1). `list_for` (reglas i/ii/iii) se puede sacar con E15. |
| `prediccion/v2/compare_old.py`, `compare_segmenters.py`, `validate_segmenter_v2.py`, `diag/` (d1–d3, e1c, heldout_*, `ceiling/`) | nadie | Sacar; diagnósticos de 2026-11-11/12 con resultados en RESULTADOS. |
| `prediccion/scripts/`: `run_confirmacion.py`, `resumen_confirmacion.py`, `run_v2b.py`, `run_v2b_band.py`, `run_v2b_l1.py`, `run_v2b_pinv.py`, `run_v2c.py`, `run_stops.py`, `run_stop_targets.py`, `run_traffic.py`, `run_v3full.py`, `diag_trip_id.py`, `diag_distancia_linea.py` | solo entre ellos | Sacar; ARQUITECTURA §10 «Corridas históricas» pasa a apuntar al tag. Se quedan `run_v3.py`, `run_v4.py`, `export_path_onnx.py`, `gen_path_parity_fixture.py`, `keep_awake.py`. |
| Servidor del A3: `prediccion/serve.py`, `api/`, `inference/predictor.py`, `fleet_cache.py`, `shape_loader.py`; tests `test_api.py`, `test_predictor.py` | solo entre ellos; `types.py` los nombra bajo `TYPE_CHECKING` | Sacar y limpiar `types.py`. Se queda `inference/path_onnx.py` (lo usa el export). |
| `train.py`, `models/trainer.py`, `scripts/validate_projection.py` | `train.py` ← nadie | Sacar. No sacar `models/a1_baseline.py`, `a3_eta.py`, `eta_dataset.py`, `pipeline/*`: los importan `eval.py`, `path_eta.py` y `v2/assemble.py` (desenredar es otra tarea, «Fase 2» de CLAUDE.md). |
| Raíz: `diagnose_nan.py`, `route_id_explorer.py`, `route_id_explorer_results.json` | nadie | A `legacy/` (route_id está muerto). |
| `experiments/recorridos_nuevos_42/core_head.py` | `replay42.py`, `replay_lineas.py` (se archivan) | Sacar con E13/E14. |

Antes de sacar código: tag `pre-auditoria-2026-12` y suite completa en verde (`pytest prediccion/tests experiments`).

## 3. Re-corridas

### 3.1 Decisiones previas

- **P1 — Geometría para los días de septiembre y octubre (bloqueante, decisión del usuario).** Propuesta: G1 (`path_v4_l1_s1` + `backup_line_shapes_2026-11-26`) para todos los días ≤ 2026-11-24. Es la geometría con la que se construyeron el dataset, el eval y los viajes ex post de esos días, y la que el modelo vio; incluye los 6 recorridos de (a). Lo que G2 tenga de corrección de OSM (paradas que ya existían, como las 14 de la 102) queda afuera de esta pasada; la segunda pasada por líneas (P2) lo incorpora cuando haya vigencias.
- **P2 — Recorridos fechados** (§3.3). No bloquea la pasada con G1; sí bloquea cualquier medición que cruce el 2026-11-25 (ítem 7 de §11, drift, desde mediados de diciembre) y cualquier reentreno con días posteriores (ítem 0b).
- **P3 — Convivencia con `caballitos/`.** Las re-corridas escriben en carpetas nuevas (`metricas_v2/e1_g1/`, `vara_capa1_g1/`, `recorrido_g1/`); lo viejo se borra cuando `caballitos/` termine. No hay que esperarlo para correr.
- **P4 — Versión de `red`.** Misma que la línea de base (0.2.0) para que la diferencia sea solo la geometría.

### 3.2 Orden, dependencias y costo

| Paso | Qué | Depende de | Costo (de los informes) |
|---|---|---|---|
| 0 | Parametrizar modelo, recorridos y salida en `replay_e1.py` (`MODEL`, `SHAPES`, `OUT`), `vara_capa1/enriquecer.py`, `correr.py` (`ENR`, `DATA`), `fuera_de_v/diagnostico.py` y los `SH` del prior (`load.py`, `ronda2.py`, `etapa2.py`); el `meta.json` de cada corrida registra el directorio y el commit de los recorridos. Test: misma salida que hoy con los valores de hoy en 39 × 2026-09-15. | P1 | 1–2 h de trabajo |
| 1 | `red.grabacion` v0 y prior, 78 líneas × 4 días, G1 → `recorrido_g1/` | 0 | ~2,5 h (2026-12-01: 10:32 → 13:09) |
| 2 | `replay_e1` 129 líneas × 4 días (09-15, 09-16, 09-19, 10-04), G1 → `metricas_v2/e1_g1/` | 0; 1 solo para la pC | 3–4 h con 3 procesos, `keep_awake.py` (2026-12-02: 13:38 → 16:43) |
| 3 | `enriquecer` → `correr` (capa 1: titular, estratos, causas, calibración, por línea) | 2 | ~5 min + tablas con bootstrap B = 1000 (minutos) |
| 4 | `fuera_de_v` parte 1 (`diagnostico`, `conjunto`, `tablas`) | 2, 3 | ~5 min |
| 5 | `distribucion` | 3, 4 | minutos |
| 6 | E1 (`e1_analisis.py`: Brier, brecha, calibradas) | 1, 2 | minutos |
| 7 | Prior: ronda 2, etapas 2 y 2b con `SH` = G1 | 0 | segundos a minutos |
| 8 | Informes: `vara_capa1/INFORME.md` (con «Diferencia contra la versión del 2026-12-03» por línea: 47, 132, 42 y las de CABA), `fuera_de_v/INFORME.md` parte 1, `distribucion/INFORME.md`, sección E1 y etapas 2/2b del prior; ARQUITECTURA §5 y §11.2 | 3–7 | 1–2 h |
| 9 | (Opcional) `fuera_de_v` parte 2, ventanas 900/1200/2400/3600/7200 s | 2 | ~2 h |

Cómputo total: ~6–7 h de pared (pasos 1 y 2 en serie por RAM y SMB; 3–7 en minutos). Lo que no se re-corre: capa 2 (eval congelado, gemelos, ruido / feriados, eval ampliado), etapa 0, etapa 1 y prior causal (todo con G1), y nada de la vara del titular.

Siguiente trabajo, que no es re-corrida: §11 ítem 0 (las 22 líneas débiles) con la capa 1 corregida; ítem 7 (días ≥ 2026-11-10 con `r20261205` donde corresponda) una vez resuelto P2.

### 3.3 Propuesta: recorridos con vigencia por fecha

**Regla.** Para un día D, el pipeline, la verdad, los candidatos, las paradas y el paquete usan los recorridos vigentes en la calle el día D. Un recorrido sale solo con evidencia de que dejó de correr (pings); `official_ref` es etiqueta, no filtro.

**Modelo de datos** (mismo patrón que las vigencias `from`/`to` del `LABEL_LINE_MAP`). Cada recorrido (`shapeId`) tiene una lista de revisiones `{desde, hasta, puntos, paradas, officialRef, fuente}`; `hasta` vacío = vigente. Dos clases de cambio, anotadas en el changelog:
- *Cambio en la calle* (Trambus de la 42, desvío, ramal nuevo o que deja de correr): revisión nueva con `desde` = fecha del cambio; la anterior se cierra en `desde − 1`.
- *Corrección del dato* (OSM estaba mal, paradas que ya existían): reemplaza el contenido de la revisión vigente hacia atrás (retroactiva) y no crea una fecha.

**Cómo se fija `desde` sin trabajo manual periódico.** Para cada recorrido cuyo trazado cambia, un script de `red/datos` mide por día la fracción de pings de la línea a ≤ T (45 m) de los tramos que difieren, con la geometría vieja y con la nueva. El primer día en que la nueva ajusta y la vieja no es `desde`; si la nueva ajusta en todo el historial grabado, es corrección retroactiva. Las altas y bajas de paradas sin cambio de trazado se toman como corrección (no se pueden ver en los pings; ARQUITECTURA §5: la pertenencia de la parada sale de la relación, nunca de la geometría) salvo que el changelog diga otra cosa. Corre en el mismo paso que regenera los recorridos; no hay que acordarse de correrlo.

**Interfaz única, en `red`** (es una regla de producción: se cambia en `bondi/red/python` con test y tag, p. ej. `red-v0.3.0`):
- `red.recorridos.cargar(lineas, on_date=D)` → el mismo formato de `line_shapes/{N}.json`; `red.recorridos.huella(lineas, D)` → sha256 de lo resuelto.
- Pipeline: `process_day(D)` carga con `on_date=D` y guarda la huella por línea en `meta.json` y en `manifest.json`; el build reprocesa un día cuando cambia su huella (opción 1 del ítem 0b) y cada día usa sus recorridos (opción 2). Para `data/ml/v4` se escribe la huella de G1 sin reconstruir nada.
- Entrenamiento: la tabla de shapes del checkpoint se indexa por (`shapeId`, `desde`) para que un mismo `shapeId` con dos trazados no choque. El ONNX no cambia (sin parámetros por shape); el export toma la revisión vigente en la fecha del paquete, así que el contrato de modelo 2.3 tampoco cambia.
- Replay y vara: para cada día D, bundle = `reshape(checkpoint, cargar(…, D))` (en caché por huella), y `load_day`, `prepare_stops` y la verdad leen `cargar(…, D)`. La muestra de 40 paradas por línea se elige entre las paradas presentes en todos los días medidos (estable entre días); las que solo existen en una revisión se informan aparte.
- Paquete (`bondi/red/paquete`, `docs/contratos/paquete.md`): sin cambios de forma. Un paquete sigue siendo un corte con un solo juego de recorridos (la «Regla de los recorridos» se mantiene) = `cargar(…, on_date=fecha de armado)`; `fuentes.recorridos` suma la huella. F1.8 se dispara cuando cambia la huella del día, también por un cambio con `desde` futuro que entra en vigencia: el paquete nuevo sale solo.

**Dónde viven los datos.** Fuente única (`ROADMAP.md`, «Transición»: dos fuentes vivas a la vez es el error de la 42):
- Hasta el corte: no se crea una copia. Las revisiones son el historial de git de `proyectoconsola/data/line_shapes/` más un índice `data/line_shapes_vigencias.json` en proyectoconsola (operación de recorridos, permitida en el congelamiento): por línea y `shapeId`, `[{desde, hasta, commit}]`. `cargar(…, D)` lee `git show <commit>:data/line_shapes/<N>.json` del commit que corresponde a D. Índice inicial: todo en el commit previo a c2bb8ec hasta 2026-11-24; la 42 en d0fc327 desde 2026-11-25; el resto de CABA desde 2026-11-26 o retroactivo según el script de evidencia; los 6 de (a) siempre vigentes.
- En el corte (F1.3): `red/datos/recorridos/` guarda las revisiones explícitas con su vigencia y el índice deja de depender de git. Hay que sumarlo a la spec de F1.3 y a `docs/contratos/paquete.md` (huella en `fuentes`).

**Pendiente de decidir por el usuario:** (1) si el índice interino va en proyectoconsola o se espera a F1.3 (mientras tanto, la pasada de §3.2 usa G1 directo); (2) si las paradas agregadas el 2026-11-26 en 7, 102 y 106 se tratan como corrección retroactiva (la verdad de septiembre las incluiría) o como cambio con fecha.

## 4. Archivo

### 4.1 Destinos

| Origen | Destino | README |
|---|---|---|
| E9, E15, E13, E14, sección E0/E2 de `servicio_recorrido/metricas_v2/` y R1, R2 (solo lo versionado: md, csv, json; sin scripts) | `docs_old/vara_titular_2026-12/` (subcarpetas `prior_ramal/`, `servicio_recorrido/`, `replay_datos/<carpeta>/`) | Ampliar el README existente: qué se agregó, que los parquets se borraron (regenerables con el tag), y un apartado «Números inválidos además de la vara»: 47 y 132 de «Recorridos nuevos en las líneas» (sin los 6 recorridos), todo lo medido con `r20261126` (5a, 5a-bis, E0). |
| Secciones de RESULTADOS de I4 | `docs_old/vara_titular_2026-12/RESULTADOS_vara_titular.md` | Ídem. |
| Capa 1 del 2026-12-03 (`vara_capa1/INFORME.md`, `fuera_de_v/INFORME.md` parte 1, `distribucion/INFORME.md` y sus `salidas/`), cuando estén las versiones corregidas | `docs_old/recorridos_2026-12/` (nueva) | Por qué: (a) y (b), con las corridas afectadas (`r20261126`, `line_shapes` 087d276, días 09-15, 09-16, 09-19, 10-04, `red` 0.2.0, commits 44ff5b8, 32bcb4b, 1f3d402 y lo sin commitear del 2026-12-05); qué números quedaron inválidos (titular, estratos, causas y fuera de V de §5; E1 de §11.2; etapas 2/2b si cambian); qué reemplaza a cada uno. Estilo de `docs_old/vara_titular_2026-12/README.md`. |
| E2, E3, E12, E25 (estudios cerrados con números válidos), E20, D14 | `docs_old/estudios_cerrados/` (informes) y fuera del árbol (código, modelos) | Una línea por estudio: pregunta, conclusión, que los números siguen valiendo y dónde se citan. |
| E1, código de §2 | fuera del árbol, en el tag `pre-auditoria-2026-12` | – |
| X1, X2, X5 | fuera del árbol (quedan en git) | Anotado en §6.1. |

### 4.2 Registros de error a agregar (en RESULTADOS, «Registros de error»)

- **2026-12-05: recorridos sin `official_ref` descartados.** Del 2026-11-26 al 2026-12-05 faltaron 47 · 3075311, 4119935, 19912253, 19912254 y 132 · 10768848, 10768850. Afectó: producción `path_v4_l1_s1_r20261126` (2026-11-27 → 12-05), fixture de paridad, y las corridas E9, E10, E13, E14, E15, E17, E21–E24, R5–R7, V1 y lo que `caballitos/` haya medido con G2. Corrección: `r20261205`; re-corridas de §3.2.
- **2026-12-05: geometría de otra fecha.** Días de 2026-09/10 medidos con los recorridos del 2026-11-26. Mismas corridas que el anterior más E8. Corrección: G1 para días ≤ 2026-11-24; recorridos fechados (§3.3).

### 4.3 Consolidación del código de la vara

Cuando termine `caballitos/` (lo importa): mover a `experiments/vara_capa1/` (o a `prediccion/capa1/`, por ser la vara vigente) `replay_e1.py`, `metricas.py`, `fuentes.py`, `e1_analisis.py`, `verdad39.py` y sus tests, y las constantes que `replay_e1.py` toma de `replay_recorrido.py`; `etapa0_lineas.csv` va con la vara (lo lee `correr.py` como `ETAPA0`). Después archivar el resto de `servicio_recorrido/`.

### 4.4 Lo que se borra (con tamaño)

| Grupo | Tamaño |
|---|---|
| Ya, sin dependencias: E6, E11, E18, E26, E28, R1 y R2 (parquet), R4, R6, X7 | 8,5 GB |
| Datasets superados: D5, D6 y D7 (intermedios), D9–D13, D15 | 103,3 GB |
| **Total sin dependencias** | **~112 GB** |
| Después de §3.2 y de que termine `caballitos/`: R5, R7, R8, V1 viejos | ~1,0 GB |
| Opcional: D4 (`v4_sub/training`) | 11,2 GB |

`.gitignore`: sumar `data/ml/replay/**/*.parquet` ya está cubierto por `*.parquet`; agregar las carpetas nuevas de §3.2 (`*_g1/`) solo si hace falta para sus logs.

## 5. Referencias a actualizar

**ARQUITECTURA.md**
- §3, recorridos: hoy dice «129 líneas, OSM; las 7 históricas con datos de junio 2026, el resto OSM 2026-10-20»; falta la rehechura de CABA del 2026-11-26, la regla «`official_ref` es etiqueta» y la regla de vigencia por fecha (§3.3).
- §4.4: ruta de `lineas_caba.py` (E25).
- §5: línea de base de la capa 1 y «Pasos fuera de V» (I1); «Vara de producto del titular»: puntero a `RESULTADOS_vara_titular.md`.
- §6.1: producción y registro (I3; lo cambia el agente de `r20261205`).
- §10.4: «Vara de producto» con `replay.run` + `report_vara` → comandos de la capa 1; sacar la mención a `report_v3.py` y `report_consistencia.py`.
- §10.5 paso 6: el ejemplo `r20261126` y «activarlo cuando el nuevo es el vigente en la calle» → vigencias (§3.3).
- §10, «Corridas históricas»: lanzadores sacados → tag `pre-auditoria-2026-12`.
- §11: ítem 0 (párrafo «Los recorridos de CABA se rehicieron…»: medir con G1 en sep/oct y con la geometría de cada día después), 0b (reescrito con §3.3), 2 (E1 en revisión), 3, 12 (rutas de `explore_168` y `ramal_persistencia_39`).

**RESULTADOS.md:** aviso inicial e índice; secciones de I4 → una línea cada una; los dos registros de §4.2; «Piso de gemelos» ya dice que usó G1 (sin cambio).

**CLAUDE.md:** línea 1 («producción: `path_v4_l1_s1`») → `r20261205`; «Mapa»: `replay/` ya no es «vara de producto», agregar la vara de la capa 1; regla de recorridos fechados en «Reglas».

**Skills (`../.claude/skills/`):**
- `shapes_fuente.md`: «no se vuelve a consultar OSM» y «OSM 2026-10-20» → CABA rehecha desde OSM el 2026-11-26 (`arreglar OSM/scripts_official_ref/`), `official_ref` etiqueta y no filtro, vigencias (§3.3), `backup_line_shapes_2026-11-26` = G1.
- `proyectos_estado.md`: «modelo ETA en producción `path_v4_l1_s1`» → `r20261205`.
- `ml_timeline.md`: «vara de producto (replay): §5» → vara por capas.

**Otros repos (no se tocan desde acá; aviso a quien corresponda):** `bondi/docs/contratos/paquete.md` (ejemplos con `r20261126` en `modelo.version` y en la tabla de fuentes; `fuentes.recorridos.huella`), spec de F1.3 en `bondi/docs/ROADMAP.md` (vigencias), `proyectoconsola/data/backup_line_shapes_2026-11-26/` sin versionar (es G1: hay que versionarlo o reemplazarlo por el commit previo a c2bb8ec antes de depender de él).

## 6. Orden de ejecución propuesto (cada bloque se aprueba aparte)

1. Decidir P1 y P2 (§3.1, §3.3).
2. Re-corridas de §3.2 (pasos 0–8), en carpetas nuevas.
3. Registros de error (§4.2) e informes corregidos; actualizar §5 y §11.2 de ARQUITECTURA.
4. Archivo de §4.1 (versionado: commits separados por destino) y referencias de §5.
5. Tag `pre-auditoria-2026-12`; sacar el código de §2 con la suite en verde.
6. Borrado de §4.4, primero el grupo «sin dependencias»; el resto cuando termine `caballitos/`.
7. Implementar §3.3 en `red` (spec en `bondi`, test, tag) e índice interino, si se aprueba.
