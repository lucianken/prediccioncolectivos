# Plan de métricas del replay y revisión del plan de ramal (2026-12-01)

Auditoría estructural de cómo se mide todo lo que **no** es el ETA puro del modelo. Solo lectura de código y datos; no se corrió ningún replay ni se modificó código existente. Los pocos cálculos chicos que sustentan argumentos están en `experiments/prior_ramal_cabecera/metricas_aux/ilustra_metricas.py` (salida: `ilustra_metricas_out.txt`) y se marcan **[ILUSTRATIVO]** en este documento: se hicieron sobre el replay de 5a (`data/ml/replay/recorrido/run/`, 120 línea-días, 78 líneas, variante `base`/`ctrl_min`), sin intervalos de confianza y sin pretender ser la vara nueva.

Marco fijado por el usuario (no se discute acá): la app **siempre muestra la lista de todos los coches que vienen**; el diseño del producto (cómo se agrupa, cuántos se listan, si hay titular) no es tema de este plan. El ETA por coche del modelo y su MAE tampoco se discuten. Lo que se mide es el modelo de asignación y ramal en su salida: para cada (coche, parada) **P(pasa por la parada)** y **su ETA si pasa**, y la **lista completa de la parada como conjunto**.

---

## F. Resumen de 10 líneas

1. El replay mide sobre todo **presentación**, no modelo: `first_any` es «el primer coche del grupo Viene, y si no hay, el primero de Puede venir» (no el de menor ETA; `core.py` l. 658–661), y mezcla cómo se agrupa y ordena con qué se anuncia. Como métrica de modelo no sirve.
2. La «mejora» de `ctrl_min` (MAE 3–7 min de 139,8 a 82,5 s) es mecánica: cambia cuál de dos coches ya listados se llama primero (en 6,3–6,9 % de los instantes) y por eso no cambia ni fantasma ni no anunciado. Además la banda 3–7 min se arma con el **tiempo real** del próximo paso, o sea se selecciona por el resultado. **[ILUSTRATIVO]** Con la banda definida por lo **anunciado** (lo que se sabe en t) la ventaja desaparece: 165,8 s `ctrl_min` contra 161,9 s `base`.
3. Lo mismo pasa con el error por coche: 54–55 s por banda de ETA **real** contra **90 s** por banda de ETA **anunciada** (solo coches que pasan, 3–7 min). **[ILUSTRATIVO]** El número que importa para el usuario es el segundo; el del modelo puro es el primero (no se discute).
4. Fantasma y no anunciado son tasas duras (horizonte 40 min, ventana 10 min, 5 coches, cruce firme) que binarizan algo continuo. Los 0,2 / 0,8 / 0,5 son los umbrales con que las reglas i / ii / iii del prior convierten P en grupos y orden: son presentación y esconden si P está bien.
5. La unidad correcta es **P(pasa) por coche con regla de scoring propia** (Brier / logloss y calibración por deciles, sin umbral), más el ETA por coche solo de los que pasan, más **dos curvas de conjunto** (precisión de lo anunciado y cobertura de los pasos reales, en función de una tolerancia δ). Con δ = ∞ se recuperan exactamente fantasma y no anunciado de hoy.
6. **[ILUSTRATIVO]** El grupo «Puede venir» tiene P de pasar de ~0,49 en todas las bandas de ETA: es una moneda al aire (Brier 0,246 con P = frecuencia del grupo; el máximo sin información es 0,25). El grupo «Viene» pasa 88–96 %. Ahí está el margen del modelo de asignación y es lo que el prior de cabecera tiene que mejorar.
7. Conclusiones que siguen en pie sin tocar: etapas 0, 1, 2 y 2b (logloss de ramal en cabecera, etiquetas ex post, no dependen de la vara del replay). Hay que volver a medir 5a y 5a-bis (todo lo que sale de reglas i / ii / iii, `ctrl_min`, criterios C1–C5 y umbrales 0,3 / 0,6).
8. El prior de cabecera sigue siendo prometedor **bajo la métrica nueva**, pero no está demostrado: su ganancia de logloss por cabecera casi no predijo la ganancia en el replay (correlación 0,03 a −0,24) y el efecto absoluto medido fue chico (−1,26 pp de fantasma, −0,58 pp de no anunciado).
9. Experimento mínimo que lo decide (etapa E1, costo: un replay chico con persistencia de P): Brier de P(pasa por la parada) para los coches de «Puede venir» y «Viene» con 4 fuentes (1/n de `ReglaV0`, frecuencia por grupo, prior causal, oráculo de ramal), por validación cruzada por bloques de días y macro por línea. Criterio propuesto en E1.
10. Orden de trabajo: E0 (métricas nuevas sobre los parquets que ya existen, sin replay), E1 (persistir P y decidir el prior), E2 (robustez de la verdad), E3 (qué hacer con el prior: mezcla calibrada, no «activar por línea»), E4 (re-diagnóstico de líneas débiles y coche que ya pasó), E5 (solo si el prior gana: función en línea y P unificada del ítem 3).

---

## A. Problema contra medición

### A.1 Problema de usuario, en sus palabras

El usuario está en una parada y quiere saber **cuánto tarda en venir el bondi** (¿10 minutos o 20?). Le importa, en este orden: (a) identificar el ramal o, si no se puede, dar la información más correcta posible; (b) minimizar el **bondi fantasma** (se anuncia y no pasa); (c) minimizar el **no anunciado** (pasa y no estaba).

Traducido a lo que debe medirse del modelo, para una parada s en el instante t:

1. Por cada coche i con ping vigente que podría servir la parada: **p_i = P(pasa por s en (t, t+H])**, bien calibrada. (a) y (b) son la misma pregunta vista desde el ramal y desde la parada.
2. **eta_i**: su ETA si pasa (no se discute el modelo; sí cómo se reporta, ver A.3).
3. El **conjunto** de lo anunciado como lista: que no falte un coche que pasa, que no sobre uno que no pasa, y que los tiempos hasta cada paso real estén bien cubiertos por los ETA anunciados.

### A.2 Qué mide cada métrica existente (leído del código)

Fuentes: `prediccion/replay/core.py` (`build_list`, `evaluate_line`, `truth_at`, `crossings_v2`, `prepare_stops`), `prediccion/replay/metrics.py`, `prediccion/replay/prior_ramal.py`, `ARQUITECTURA.md` §5.

Hechos del código que condicionan todo lo demás:
- La lista: `shown` = seguros por ETA (hasta 5) y luego «puede venir» + provisionales por ETA hasta completar 5 (`LIST_MAX = 5`). Se guardan en `rows_veh` solo los coches **listados o que pasan** (`set(shown_ids) | set(tp_by) | set(tp2_by)`); un coche visible, no listado y que no pasa **no queda registrado**, así que no se puede calcular calibración sobre todos los candidatos con lo que hay.
- `first_any` = ETA del primer «seguro» si hay alguno; si no, el primero de `otros`. **No es el mínimo.** `ctrl_min` (`prior_ramal.CTRL`) sí toma el mínimo entre seguros y «puede venir» (excluye provisionales) sin tocar la lista.
- Verdad: `crossings_v2` (cruce firme = par consecutivo de pings compatibles, ≤ 600 s, velocidad media ≤ 25 m/s + 50 m, parada en el último tramo = llegar a 50 m del final), horizonte 2400 s, «no verificable» = hueco de 10–40 min que encierra la parada.
- Paradas: `prepare_stops`, 40 por línea, **mitad tronco compartido y mitad tramo exclusivo**, parejas a lo largo de la línea, descartando las que quedan a < 300 m del inicio; instantes cada 10 min, 6–23 h. No hay ponderación por uso.

| Métrica | Definición exacta en el código | Decisión que representa | Sesgos y artefactos | ¿Sirve? |
|---|---|---|---|---|
| `first_any` / `ann0_any_s` («primer arribo anunciado») | ETA (hora común, sin el descuento de 60 s) del primer seguro; si no hay seguros, del primer «puede venir»/provisional. Variantes prior: lo fija la regla iii | Qué se llama «primero». No es una decisión de modelo | Depende del **agrupamiento** (seguro / puede venir) y no del ETA mínimo: un «puede venir» con ETA menor queda ignorado si hay un seguro. Mezcla qué se anuncia con cómo se ordena | **No** (como métrica de modelo) |
| MAE del próximo coche, banda 3–7 min (`next_bus`) | |real_next2 − ann0_any| sobre instantes con `real_next2` en [180, 420] s y anuncio presente; excluye no verificables | «Qué tan bien se anuncia el próximo paso» | La banda se arma con el **resultado** (selección por la variable que se predice). Sobre instantes con anuncio: los sin anuncio caen fuera. El próximo paso real puede ser de un coche que no estaba en la lista | **No** |
| MAE 3–7 min de `ctrl_min` (82,5 s) contra `base` (139,8 s) | Misma métrica con el titular = mínimo | — | Mecánica pura: la lista, el fantasma y el no anunciado son idénticos; solo cambia cuál de dos coches listados se llama primero (6,3 % de los instantes, 1028 s → 115 s). Además cambia qué instantes caen en la banda al cambiar el valor comparado | **No** |
| % llega antes / después > 60 s (`antes_pct`, `despues_pct`) | err = real_next2 − ann; antes si err < −60 s, después si > +60 s, misma banda | Asimetría del error (perder el bondi contra esperar de más) | Hereda la banda por resultado y el titular. Aplicada al **error por coche** (no al «primer anunciado») es útil | **Parcial** (reformular por coche y por banda anunciada) |
| Bondi fantasma (`false_alarms(corrected=True)`) | Coche **listado** (5), con `eta0_s` ≤ 2400, sin cruce firme en (t, t+40 min], sin `unv` (no verificable) y sin `past`; % sobre los listados evaluados | (b) del usuario | Binariza con un horizonte arbitrario; denominador = listados (más coches por instante pesan más; depende de la ETA de los listados: 3–7 min 14,6 % contra 26 % en 20–40 min, `FALSAS_ALARMAS.md`); no mide la confianza: un «puede venir» con P = 0,5 y un seguro con P = 0,95 cuentan igual de falla. Un coche que ya pasó no cuenta (es «llega antes») | **Parcial**: sirve como medición en δ = ∞ de la curva de precisión (B.3) |
| Bondi no anunciado (`omissions(corrected=True)`) | Coches con `tp2_s ≤ 600` y ping vigente (`visible`) que no están en los 5 listados; % sobre los que pasan | (c) del usuario | Ventana de 10 min arbitraria; confunde dos cosas distintas: coche que el modelo ve y no lista porque **otros 5 tienen ETA menor** (tope), y coche al que el modelo le da P baja. Los coches sin ping vigente (1,1 % de los pasos, **[ILUSTRATIVO]**) quedan fuera del denominador | **Parcial** (curva de cobertura, B.3) |
| «Sin aviso firme» (`seguro_vacio`) | Instantes con pasos ≤ 10 min en que `has_seguro` es falso | Cómo agrupa la app | Depende de un umbral de agrupamiento (qué es «seguro»); el propio ARQUITECTURA §5 lo declara «problema de la app, no del modelo» | **No** como métrica de modelo |
| `within_tol` ±60/120/180 s del primer arribo | |ann0_any − real_next2| ≤ tol en la banda 3–7 min, con anuncio | «El primer anunciado es correcto» | Banda por resultado + titular | **Parcial**: la idea de curva en tolerancia es buena, aplicada a cada paso real (B.3) |
| Descomposición (a)–(f) del MAE del próximo coche (`DESCOMPOSICION.md`) | Reparte el MAE del titular según el estado del 1.º | Diagnóstico | Descompone una cantidad que no es de modelo | **Reformular**: las causas se conservan como diagnóstico de errores de P (A.2b) |
| Tasas por línea (`descomposicion_lineas.csv`, `5a_por_linea_*.csv`) | Fantasma, no anunciado, MAE por línea; en 5a, diferencias pareadas con IC95 (bootstrap por cluster línea-día-parada) | Priorizar líneas | n chico por línea (1 día × 40 paradas en 64 de 78 líneas), muchas comparaciones (78 líneas × 3 métricas × 3 reglas); el orden por logloss de ramal no predijo el efecto en el replay (correlación 0,03 / −0,24 / 0,04) | **Parcial** (macro con IC; por línea solo con n y corrección por multiplicidad) |
| Reglas i / ii / iii (`prior_ramal.list_for`) | i: P < 0,2 baja al final de la lista; ii: i, y P ≥ 0,8 pasa a «viene»; iii: primer arribo = mínimo ETA con P ≥ 0,5 | Cómo usar P para agrupar y ordenar | Convierten P en grupo con umbrales no ajustados (5a) o ajustados en 2 días (5a-bis); iii no gana contra `ctrl_min`; i y ii mezclan modelo y presentación | **No** (se mide P directamente) |
| Umbrales 0,2 / 0,8 / 0,5, 0,3 / 0,6 | Parámetros de i / ii / iii | — | Arbitrarios y de borde de grilla (0,3 y 0,6 en el borde) | **No** |
| `coverage` (coches evaluados, `con_paso_20min_pct`) | Instantes con algún paso ≤ 20 min | Diagnóstico de cuán a menudo hay algo que predecir | — | **Sí** (diagnóstico) |

**A.2b. Causas de los errores de P (conservar como diagnóstico).** La clasificación de `FALSAS_ALARMAS.md` (R1 otro ramal, S sentido contrario, T1/T2 el viaje termina antes, C coche sin viaje/detenido, X0–X4 artefactos de la verdad, P ya había pasado) sigue siendo la mejor explicación de por qué un coche listado no pasa. Es de la vara anterior: la vara corregida ya absorbió X0, X2a, X3 y P; quedan R1 (32 % de los fantasmas viejos, 41 % en la banda 3–7), S, T1/T2 y C. Se usa para explicar el error de P por línea, no como métrica.

### A.3 Dos problemas estructurales de la medición actual

**(1) Selección por el resultado.** `next_bus` y `within_tol` toman los instantes cuyo **tiempo real** al próximo paso cae en 3–7 min. Es válido para decir «cuando el próximo paso real está en 3–7 min, el modelo yerra tanto». No es lo que el usuario experimenta: él ve lo anunciado, no lo real. Un anuncio de 5 min con paso real a 25 min queda fuera de la banda; uno de 25 min con paso real a 5 min entra con error enorme. **[ILUSTRATIVO]**, mismos instantes:

| Medida (3–7 min) | banda por real | banda por anunciado |
|---|---|---|
| `base`, titular `first_any`, MAE | 143,1 s (n = 120 697) | 161,9 s (n = 122 597) |
| `ctrl_min`, MAE | 82,9 s | 165,8 s |
| Error por coche (solo los que pasan), MAE | ~54–55 s (`ERROR_POR_COCHE.md`) | 90 s (n = 254 779), P90 146 s, sesgo +46 s |

En la banda por anunciado se cuenta como error `2400 − ann` el 2,1 % de los instantes sin paso en 40 min (cota arbitraria que infla el MAE; por eso el |err| > 120 s también se informó: 21,0 % contra 21,7 %). El punto no es el nivel absoluto sino que la ventaja de `ctrl_min` es un efecto de qué instantes entran en cada banda. Parte de la brecha 54 → 90 s del error por coche es error de asignación (el coche pasa pero por otro ramal u otro momento) y parte regresión a la media por seleccionar en la variable predicha; no se separaron. El ETA puro del modelo (eval congelado, ~54 s) no se toca; lo que se propone es **reportar siempre por banda de ETA anunciada**, que es lo que se conoce en t.

**(2) El estimando está mal definido para un modelo de conjunto.** Fantasma y no anunciado se calculan sobre los 5 listados y sobre «pasa en ≤ 10 min» con hard-thresholds. Una mejora real de P (por ejemplo, bajar de 0,5 a 0,2 la P de un «puede venir» que de hecho no pasa) puede no mover ninguna de las dos tasas si no cambia la lista, y una reordenación puede moverlas sin que P mejore. Por eso en 5a la regla ii bajó fantasma −1,2 pp porque **mueve coches de lugar**, no porque se haya medido que P mejora.

---

## B. Cómo se mediría de forma profesional

Principio: **reglas de scoring propias sobre probabilidades** (Brier, logloss) y **curvas en vez de umbrales**; cada cifra de producto de hoy (fantasma, no anunciado) debe poder recuperarse como un punto de una curva para que lo anterior siga siendo comparable.

Notación. Una *consulta* es (parada s, instante t). V(s,t) = coches con ping vigente (≤ 600 s) que tienen al menos un candidato de recorrido que sirve la parada. Para cada i ∈ V: p_i, eta_i (ETA anunciado en hora común, ver nota de offset en D). Verdad por coche: y_i = 1 si cruza firme en (t, t+H], 0 si no cruza, NV si es no verificable (hueco 10–40 min que encierra la parada); τ_i el instante del cruce. H = 40 min (de hoy; ver preguntas abiertas). Lista anunciada A(s,t) ⊆ V: la que muestra la app (hoy 5) o, para separar modelo de tope, **todo V** (se informa de las dos formas).

### B.1 Calidad de P(pasa por la parada), por coche (M1)

- **Definición.** Brier = media de (p_i − y_i)² y logloss = −media de [y_i log p_i + (1−y_i) log(1−p_i)] (p recortada a [0,001; 0,999]), sobre los (coche, consulta) con y_i ∈ {0, 1}. Se informa también el skill sobre dos bases: **S_grupo** = Brier si p_i = frecuencia observada del grupo (seguro / puede venir / provisional) en la misma banda de ETA, y **S_1/n** = Brier con p = 1/n repartido entre los candidatos compatibles (`ReglaV0`). Un modelo de P es útil si le gana a las dos con IC que excluye 0.
- **Calibración sin umbral.** Diagrama de confiabilidad por 10 deciles de p (o por cuantiles de p con ≥ 5000 casos), ECE = Σ (n_b/n)|media(p) − media(y)| y pendiente/ordenada de la regresión logística de y contra logit(p). Por línea solo si hay ≥ 500 casos.
- **Cómo se trata «ya pasó» (`past`).** El coche que cruzó entre su último ping y t no pasará en (t, t+H]: para P es y = 0 (es un error real de P: se anuncia algo que ya pasó). Se informa **con** y **sin** esos coches, y por separado su frecuencia (5,5–7,0 % de los instantes con un primer coche que ya pasó, `RESULTADOS.md`).
- **Qué dato existente la permite.** Con lo que hay se puede calcular **solo sobre los coches listados** (los 5), porque `rows_veh` no guarda los visibles no listados que no pasan. Es una calibración *condicional a estar listado*: válida para decir si p es confiable donde se muestra, pero no mide qué pasa con los candidatos que quedan afuera. P por coche **no está persistida**: en 5a sale de `red.grabacion` (`candidatos[].p`) y de `prior_ramal.probs` y se descarta. Falta emitirla (E1). Para los grupos sin P, la proxy es la frecuencia del grupo.
- **[ILUSTRATIVO]** Con P = frecuencia del grupo, sobre los listados con ETA ≤ 40 min (sin no verificables):

| Grupo | ETA anunciada | P(pasa) observada | n |
|---|---|---|---|
| seguro | 0–3 / 3–7 / 7–15 / 15–40 min | 0,94 / 0,96 / 0,95 / 0,88 | 211 k / 216 k / 315 k / 355 k |
| puede venir | 0–3 / 3–7 / 7–15 / 15–40 min | 0,53 / 0,49 / 0,46 / 0,40 | 38 k / 89 k / 199 k / 348 k |
| provisional | 3–7 / 7–15 min | 0,47 / 0,45 | 7 k / 16 k |

  Brier por grupo con P = frecuencia: seguro 0,066, puede venir 0,246, provisional 0,237 (Brier de decir siempre 1: 0,071 / 0,567 / 0,612). La precisión por línea (1 − fantasma) va de 0,41 (mínimo) a 0,97 con mediana 0,73 (78 líneas).
- **Qué decisión informa.** Cuánto vale cada fuente de información de ramal (prior, CuandoSubo, historial) para el objetivo (a)/(b) del usuario, sin mezclarla con agrupamiento ni orden. Es la **función de pérdida natural** del ítem 3 de ARQUITECTURA §11 (clasificador calibrado por candidato).
- **Costo.** Bajo (una pasada de pandas) si el replay emite p y los candidatos de V; el costo está en re-emitir (E1).

### B.2 Error de ETA por coche, solo de los que pasan (M2)

- **Definición.** Sobre coches con y_i = 1: e_i = τ_i − eta_i (< 0 llega antes de lo anunciado). MAE, P50, P90, sesgo, % llega antes > 60 s, % llega después > 60 s y espera extra media, **por banda de ETA anunciada** (0–3, 3–7, 7–15, 15–40 min), por grupo, por línea y por edad del ping. Mantiene la tabla de §5 pero con la banda correcta.
- **Condicionado a P.** Misma tabla cortada por tramos de p_i (p ≥ 0,9, 0,5–0,9, < 0,5): un buen modelo de conjunto no puede tener su error de ETA concentrado en coches que además tienen P baja y por eso no se ven.
- **Cobertura de intervalos (opcional).** El modelo es L1 y da la mediana; no hay cuantiles. Se puede publicar la distribución empírica del error por banda y medir en días no vistos si el 50 % / 80 % central de esa distribución cubre el 50 % / 80 % de los casos (calibración de intervalos «empíricos»). Solo tiene sentido si el producto va a mostrar rango; si no, no se hace. **[Pregunta de modelo en G.]**
- **Dato existente.** Completo en `rows_veh` (`eta0_s`, `tp2_s`, `group`). Costo: nulo.
- **Nota.** Esta métrica no discute el MAE por coche del modelo; solo fija en qué banda se reporta.

### B.3 La lista como conjunto: precisión y cobertura en función de la tolerancia (M3)

Idea: reemplazar los dos números duros por **dos curvas** que dependen de una tolerancia δ de tiempo, de modo que ningún umbral se esconda.

- **Precisión de lo anunciado, Prec(δ).** Fracción de los coches de A que pasan por la parada con |τ_i − eta_i| ≤ δ (δ = ∞: pasa, a secas). Los que no pasan cuentan como falla; los no verificables se excluyen. **1 − Prec(∞) = fantasma de hoy**, sobre los mismos coches, mismo horizonte y mismo tratamiento de `past`, `unv` y ETA > 40 min.
- **Cobertura de los pasos reales, Cob(δ).** Entre los pasos reales k en (t, t+W] de coches con ping vigente (W = 10 min como hoy; 20 min como segunda lectura): fracción en que el coche k está anunciado con |τ_k − eta_k| ≤ δ. **1 − Cob(∞) = no anunciado de hoy.** Se informa aparte la porción de pasos de coches **sin ping vigente** (1,1 % **[ILUSTRATIVO]**), que ningún modelo de asignación puede cubrir.
- **Versión sin identidad (Chamfer en tiempo).** Dos errores direccionales que **no exigen que el coche anunciado sea el mismo** que el que pasó: para cada eta_i, la distancia al paso real más cercano en la parada, y para cada τ_k, la distancia al ETA anunciado más cercano, con tope C = 10 min (un fantasma o una omisión valen C). Cubre el reclamo del usuario de que «lo que importa es cuánto tarda, no cuál coche», y es robusto a dos coches amontonados que se intercambian (62,6 % del caso (d) son coches con separación ≤ 120 s, `RESULTADOS.md`). Se informa junto con la versión por identidad; si difieren mucho, el modelo es bueno en tiempos y malo en identidad (o al revés).
- **Conteos esperados.** Σ p_i sobre A (precisión esperada) contra los que pasan; Σ p_i sobre los no listados (omisión esperada) contra los pasos reales no listados. Son los equivalentes sin umbral de fantasma y no anunciado: se comparan con los observados y la diferencia es el error de calibración **a nivel conjunto**.
- **Truncamiento.** Se calcula con A = 5 (lo que muestra la app) y con A = V (todos los candidatos con p > 0): la diferencia es lo que el tope de 5 le cuesta a la cobertura, separado de lo que le cuesta al modelo.
- **[ILUSTRATIVO]** Sobre los pasos ≤ 10 min de coches visibles: 88,7 % están listados; 80,3 % están listados con |ETA − real| ≤ 120 s; 59,9 % con ≤ 60 s. En 68,5 % de los instantes la lista está llena (5 coches). Es una foto de `base`, no una vara.
- **Dato existente.** Prec(δ) y Cob(δ) por identidad se calculan con `rows_veh` actual (listados, pasan). El Chamfer necesita el conjunto de pasos reales por (s, t), también presente en `rows_veh` (`tp2_s`). Para A = V y para los conteos esperados hace falta P persistida y el conjunto V (E1). Costo: bajo.
- **Decisión que informa.** Cuánta información de ramal agrega un cambio al modelo sin pasar por qué se muestre primero: si mueve Prec(δ) o Cob(δ), mejoró el conjunto.

### B.4 Calidad conjunta de la distribución de espera (M4, opcional)

Si M1–M3 muestran mejoras, se puede cerrar con un solo número de **calibración conjunta**: dados los p_i y una distribución de error por coche (empírica por banda), la distribución predictiva del tiempo al k-ésimo paso real de la parada (supuesto de independencia entre coches, falso en bunching) y su CRPS / PIT. Costo medio (requiere los F_i), valor incierto, **difiere** hasta que E1 decida. No sustituye a M1–M3.

### B.5 Verdad: qué usar y qué hacer con los casos difíciles

- **Cruce firme** (`crossings_v2`) sigue siendo la verdad primaria. Es una verdad con ruido propio: 0,7–2,4 s de MAE de interpolación (1–4 % del error del modelo, `RESULTADOS.md` «Ruido de la verdad»); no lo corrige este plan.
- **Etiqueta ex post de ramal.** La verdad de «el viaje fue por el ramal X» sale del viaje ex post (geo2 + geo3), con un acuerdo de 90,7 % contra CuandoSubo en la 39 (A: 74 %). Para P(pasa por la parada) importa menos: un error entre dos ramales que **ambos** sirven la parada no cambia y. Es una razón más para medir sobre la parada (M1–M3) y no sobre el ramal. Sensibilidad en E2: recalcular M1 solo en paradas de tramo exclusivo, donde la etiqueta es más firme.
- **No verificable.** Excluir de y (como hoy) pero **informar la fracción** por línea y correr una **cota**: M1 con NV = 1 y con NV = 0. Si las conclusiones no cambian, quedan firmes.
- **Coche que ya pasó.** y = 0 para P (ver B.1); excluido de Prec(δ) como hoy (el modelo vio un coche que llegó antes), contado aparte.
- **Coche sin ping vigente en t.** No es culpa del modelo de ramal: se informa aparte en Cob(δ) y se excluye del macro principal.
- **Horizonte.** H = 40 min: los coches con ETA anunciada > 40 min salen del denominador de Prec, como en la vara corregida (X0 era 4,5 pp del fantasma viejo). Probar H = 20 min como sensibilidad.

### B.6 Muestreo, ponderación y estratificación

- **Paradas e instantes.** Hoy: 40 paradas por línea (la mitad compartida, la mitad exclusiva), instantes cada 10 min, 6–23 h. Es una muestra **estratificada**, no representativa: una línea de 1 ramal tiene paradas «únicas», una de 8 ramales tiene mitad de paradas en tramos exclusivos. Se mantiene (es lo que permite comparar con todo lo anterior) y se reporta con **pesos explícitos**: (i) macro por línea (cada línea pesa igual; 129 líneas), (ii) micro por consulta, (iii) por frecuencia de servicio (coches por hora en la franja), como proxy de uso mientras no haya boardings. Pasajeros reales: el repo no los tiene; **pregunta abierta**.
- **Estratos fijos en todas las tablas:** línea; cantidad de shapes (1–2 / 3–4 / 5–6 / ≥ 7, en `DESCOMPOSICION.md` esta partición ya explica el aporte de c + d con Spearman +0,74); clase de parada (compartida / exclusiva / única); franja horaria (pico, valle, noche); tipo de día (hábil, sábado, domingo / feriado); banda de ETA anunciada; edad del ping; `start_unknown`; grupo.
- **Líneas de un solo ramal.** Son el control: su P debe ser ≈ 1 salvo causas T1 / C / S (terminal, coche detenido, sentido). Las diferencias prior − v0 ahí deben ser exactamente 0 (se verificó en 26, 92 y 108). Se incluyen en el macro global pero se reportan **por separado** (1–2 shapes frente a ≥ 3), para que un buen promedio no oculte un problema en las multi-ramal ni al revés.
- **Intervalos de confianza.** Bootstrap por *cluster* con el nivel de arriba hacia abajo: línea → día → parada (remuestrear paradas dentro de línea-día, días dentro de línea y, para el macro, líneas). Los instantes de una misma parada están autocorrelados (cada 10 min, los mismos coches); nunca remuestrear instantes sueltos. 5a ya usa (línea, día, parada); falta el nivel línea para el macro. Para diferencias entre variantes, remuestreo **pareado** sobre los mismos clusters.
- **Multiplicidad y sobreajuste de umbrales.** (i) Se elimina el umbral de la métrica principal (curvas). (ii) Cualquier umbral que quede (δ, W, H) se elige en una mitad de los días y se valida en la otra, con tres particiones como en 5a-bis; se publica la curva completa, no el punto elegido. (iii) El período de validación 2026-09-15 → 10-14 está **sobreusado** (ARQUITECTURA §11, ítem 7): la confirmación final de cualquier decisión se hace en días posteriores a 2026-11-10 cuando haya ≥ 30 (mediados de diciembre). (iv) Con 78 líneas × 3 métricas, esperar ~4 «significativas» por azar con IC95; para decisiones por línea usar shrinkage o Benjamini–Hochberg, no el IC crudo.

---

## C. Auditoría de las métricas de ARQUITECTURA §5 / §11 y RESULTADOS.md

| Métrica | Veredicto | Motivo |
|---|---|---|
| MAE / P50 / P90 / sesgo del modelo por bucket de ETA real y distancia (eval congelado, `eval_seen` / `eval_heldout`) | **Conservar** | Vara del modelo de ETA; fuera de alcance de este plan |
| % llega antes / después > 60 s, espera extra media | **Conservar, reformular** | Útil como asimetría del error; se aplica **por coche** y por banda de ETA anunciada (M2) |
| MAE del próximo coche anunciado (banda 3–7 min) | **Descartar** | Banda por resultado; mide presentación del primero |
| MAE 3–7 de `ctrl_min` (82,5 s) | **Descartar** | Efecto mecánico del titular; ilustrado en A.3 |
| Bondis fantasma (vara corregida, 17,1 % global) | **Reformular** | Pasa a Prec(δ) y a calibración de P; se conserva el valor de δ = ∞ para continuidad |
| Bondi no anunciado | **Reformular** | Pasa a Cob(δ), separando coches sin ping vigente y tope de 5 |
| Sin aviso firme | **Descartar** (como métrica de modelo) | Depende del umbral de agrupamiento; ya reconocida como problema de la app |
| Coberturas (`coverage`, `con_paso_20min_pct`) | **Conservar** | Diagnóstico de cuántas consultas tienen algo que predecir |
| Descomposición (a)–(f) del MAE del próximo coche | **Descartar la descomposición, conservar sus causas** | Las causas (otro ramal, sentido, terminó antes, detenido, ya pasó) explican errores de P (A.2b) |
| `within_tol` (±60/120/180 s del primer arribo) | **Reformular** | Se vuelve Cob(δ) / Prec(δ) por paso, sin titular |
| Descomposición por tramo exclusivo / tronco compartido | **Conservar** | Estrato obligatorio (B.6); donde está R1 |
| Clasificación de causas de `FALSAS_ALARMAS.md` | **Conservar** | Diagnóstico por línea de errores de P |
| Tasas por línea, bandas de línea por cantidad de shapes | **Conservar con cambios** | Macro con IC por cluster; por línea con shrinkage |
| Reglas i / ii / iii y umbrales 0,2 / 0,8 / 0,5 (y 0,3 / 0,6) | **Descartar** | Presentación; binarizan P |
| Criterios de activación C1–C5 de 5a-bis | **Descartar** como mecanismo; ver D | Selección por línea con 2 días; sobreajuste |
| Vara de producto con verdad `real_next` (anterior, sin corregir) | **Descartada ya** (`VARA_CORREGIDA.md`) | Se mantiene descartada |
| Oráculo de ramal como techo | **Conservar** | Sigue siendo el techo de M1 / M3 (cuánto de la brecha cierra una fuente) |
| Referencias de producción por línea (umbral de avisos de calidad, p. ej. MAE ≥ 159 s) | **Rehacer** cuando exista la vara nueva | Hoy se deciden avisos de calidad con una métrica de titular (la descomposición); conviene decidirlos con Prec / Cob / Brier |

---

## D. Revisión de los experimentos y del plan de ramal

Qué sigue en pie y qué se vuelve a medir:

**Siguen en pie (no dependen de la vara del replay):**
- Etapa 0 (clasificación de 129 líneas: 51 `unico`, 4 `separable`, 74 `compartido`; solo 106, 62, 64, 107 divergen a ≤ 5 km).
- Etapa 1 (logloss de ramal en cabecera, 78 líneas: techo 0,717 / 0,630 contra freq 0,596 / 0,794 y causal D = 300 s 0,645 / 0,713; 48 de 78 líneas ≥ 0,05 de logloss mejor que freq; revelación del propio coche 12 % a 5 min).
- Etapa 2 y 2b (techo con más contexto: L = 3–4 y 90 min alcanzan; ventana larga no; día de la semana y feriado propio no; lo único que rinde es el **origen móvil**, +0,0048 de logloss sobre cq).
Estas conclusiones valen para «qué tan bien se predice el ramal que sale de la cabecera». Lo que **no** dicen es cuánto sirve eso para P(pasa por la parada) (ver abajo).

**Hay que volver a medir:** todo lo de 5a y 5a-bis que pasa por reglas i / ii / iii, por `ctrl_min`, por los criterios C1–C5 y por los umbrales 0,3 / 0,6. Sus números absolutos son descriptivos de cómo cambia la **lista** y la **agrupación**, no del modelo.

### D.1 Etapas de `PLAN_EXPERIMENTOS.md`

| Etapa | Veredicto | Por qué / qué cambia |
|---|---|---|
| 0 Clasificación de líneas | **Conservar** | Geometría pura. Útil como estrato (nivel) de la vara nueva |
| 1 Prior causal en 78 líneas | **Conservar**; **rehacer la lectura** a nivel parada | El logloss por cabecera es un buen indicador del ramal, no de P(pasa). La correlación entre el orden por Δlogloss y el efecto en el replay fue ≈ 0 (0,03 no anunciado, −0,24 fantasma, 0,04 MAE). Falta recalcular a nivel P(sirve la parada) = Σ p de los shapes compatibles que sirven la parada |
| 2 Más contexto (techo) | **Conservar** | Ya resuelta (L = 3–4, 90 min) |
| 2b Granularidad temporal | **Conservar**; **adoptar origen móvil** si el prior sigue | Único resultado consistente (+0,005 de logloss sobre cq; mejora ≥ 0,005 en 10 de 29 líneas, sin empeorar ≥ 0,005 ninguna) |
| 3 Parámetros causales (revelación, detector, token / cadena) | **Diferir** | Solo tiene sentido si E1 muestra ganancia de Brier a nivel parada; entonces se optimiza con M1 (no con el replay) |
| 4 Evidencia CuandoSubo | **Diferir / reformular como diagnóstico** | El producto no consume CuandoSubo (ARQUITECTURA §11: «El producto no consume CuandoSubo»). Queda como verdad independiente de etiquetas ex post (90,7 % en la 39), no como entrada |
| 5 Función en línea (`PriorCabecera` como `IdentificadorRamal`) | **Diferir** hasta que E1 decida | Es la etapa cara; el criterio de promoción pasa a M1 y M3 |
| 5a (replay de las reglas con P de `red.grabacion`) | **Rehacer** con M1–M3 | La versión con i / ii / iii no responde la pregunta. El código sirve (el enchufe `PriorCabecera`, `ReglaV0`, los parquets) |
| 5a-bis (`ctrl_min`, C1–C5, umbrales) | **Rechazar** la conclusión sobre el primer arribo y la selección por línea; **conservar** la observación estructural | Sí vale: «usar P para sacar coches de una lista empeora el primero» y «el prior baja fantasma −1,26 pp y no anunciado −0,58 pp en la lista»; no vale como evidencia de mérito del prior por las razones de A |
| 2b / 3 sobre las 129 líneas, 151 y 168 | **Diferir** | Pendientes declarados en el informe; se corren solo si E1 sigue |

### D.2 Ítems de ARQUITECTURA §11 relacionados con asignación, ramal y replay

| # | Ítem | Veredicto | Qué cambia con la métrica nueva |
|---|---|---|---|
| 0 | Líneas débiles (prioridad máxima) | **Rehacer el diagnóstico** | Los avisos de calidad se decidieron con la descomposición del titular. Re-priorizar con Brier / Prec / Cob por línea y causas (R1, S, T1, C) |
| 0b | Reentrenar con recorridos que cambiaron | **Sin cambios** | Dato del modelo de ETA, fuera de alcance |
| 1 | Piso del ETA («gemelos») | **Cerrado, sin cambios** | Es de ETA por coche |
| 2 | Prior de ramal por cabecera | **Seguir, con otra métrica** (E1) | Ver D.3 |
| 3 | Asignación probabilística unificada | **Conservar; este plan es su especificación de medición** | La métrica de entrenamiento es el logloss de y (cruce firme) y la de evaluación M1–M3; la etiqueta ya está definida |
| 4 | Coche que ya pasó | **Rehacer la medición** | La mejora medida (−3,3 s en MAE 3–7 min, P > 0,5 «baja») se midió con la vara del titular. Reformular como calibración de P(ya pasó) y su efecto en Prec / Cob; decisión del usuario pendiente sigue siendo de producto |
| 5 | Ritmo propio del coche | **Sin cambios** (prioridad baja) | Es del ETA |
| 6 | Corrección de hora con registros «Pasó» | **Conservar** | Afecta la verdad y el sesgo de M2. **[ILUSTRATIVO]** el sesgo medio de error (real − anunciado, solo los que pasan) es +35 a +46 s en todas las bandas de ETA anunciada (hora común, sin el descuento de 60 s); no se concluye nada, pero es la primera cifra que el ítem 6 debería explicar |
| 7 | Drift fuera de validación | **Bloqueado → ahora también confirmación final** | Los días > 2026-11-10 serán el hold-out de cualquier decisión que salga de este plan |
| 8 | Errores en colas y lluvia | **Diferir** | Del ETA |
| 9 | Prueba de generalización | **Diferir** | Del ETA y del modelo; la vara nueva se aplica igual cuando se haga |
| 10 | Primer minuto con un solo ping | **Rehacer la medición** | Se midió con fantasma 35 % y MAE 3–7 de 230 s (titular). Con M1: calibración de P por número de pings / edad |
| 11 | Atributos de calle OSM por tramo | **Sin cambios** | Del ETA |
| 12 | Ramal desconocido en tiempo real | **Seguir** | Es el ítem 2 / 3; la persistencia por coche (62 % en 168, 35,7 % en 39) sigue descartada, no depende de la vara |
| 13 | Tránsito por zona y grilla | **Sin cambios** | Del ETA |

### D.3 ¿El prior de cabecera sigue siendo una línea prometedora?

**Sí, pero la afirmación se sostiene hoy más por la estructura del problema que por la medición del replay.**

A favor:
- El margen de P está donde el prior actúa: «Puede venir» tiene P(pasa) ≈ 0,40–0,53 en todas las bandas **[ILUSTRATIVO]**, o sea sin información; es el grupo que concentra 62 % de los fantasmas de la banda 3–7 (`FALSAS_ALARMAS.md`) y la causa R1 (otro ramal) es 32–41 % de ellos. El oráculo de ramal bajó el fantasma de 14,6 a 6,7 % en la banda 3–7 (vara vieja): hay techo.
- A nivel de cabecera el prior recupera ~49 % de la ganancia de logloss del techo a D = 300 s (etapa 1).
- En el replay el prior le gana a `ReglaV0` con la misma regla (−1,00 pp de fantasma, −0,54 pp de no anunciado, IC95 < 0 en los 4 días, sábado y domingo incluidos), lo cual indica que su P es mejor que 1/n.

En contra / incertidumbre:
- La ganancia absoluta es chica y heterogénea: 16–25 de 78 líneas empeoran el no anunciado; la correlación entre Δlogloss de ramal y efecto en la parada es ≈ 0 (se desconoce por qué; hipótesis: la parada muestreada no siempre depende del ramal ambiguo, y la identidad del coche en la cabecera se revela tarde: 12 % a 5 min).
- Puede que el prior mejore P en cabecera y no cambie P en la parada porque la divergencia ya ocurrió (el coche ya reveló el ramal con sus pings) o porque la parada cae antes de la divergencia (no hace falta el ramal). Medirlo por **distancia a la divergencia** es parte de E1.

**Experimento mínimo que lo decide (E1).** Sobre las 14 líneas × 4 días (primero) y luego las 78 líneas × 4 días de 5a-bis:
1. Emitir p_i y eta_i para **todos** los coches de V (no solo los 5 listados) y los y_i; fuentes de P: (A) `ReglaV0` (1/n), (B) frecuencia por grupo (el piso informativo), (C) prior causal (`PriorCabecera`, token, D según tiempo), (D) oráculo de ramal (techo), (E) C calibrada con shrinkage hacia A.
2. Medir Brier, logloss y calibración (M1) por validación cruzada **por bloques de días** (la calibración se ajusta en días de entrenamiento y se mide en otros), macro por línea y por estrato (≥ 3 shapes, distancia a la divergencia, banda de ETA, edad del ping, `revelado` o no), con IC por cluster; y Prec(δ), Cob(δ) y Chamfer sobre A = 5 y A = V.
3. **Criterio propuesto (a confirmar con el usuario):** el prior **sigue** si (i) cierra al menos 25 % de la brecha A → D en Brier macro sobre las líneas con ≥ 3 shapes, con IC95 excluyendo 0, (ii) mejora Cob(120 s) o Prec(120 s) con IC95 excluyendo 0 y no empeora la otra, y (iii) ninguna línea empeora más de 0,01 de Brier con la versión calibrada (E). **Se descarta** si no cierra ≥ 10 % de la brecha. Entre 10 y 25 %: quedaría solo para las líneas de la lista C3-like, pero elegidas por **shrinkage** y no por on/off.
Los umbrales 25 % / 10 % / 0,01 son una propuesta mía, no un resultado.

---

## E. Plan de implementación por etapas (de barato a caro)

Reglas de ejecución comunes: Python313 (`C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe`); los agentes no cambian de rama, no commitean, no tocan `prediccion/requirements-train.txt` ni nada de `../bondi`; salidas en carpetas nuevas (`experiments/servicio_recorrido/metricas_v2/` o `experiments/prior_ramal_cabecera/metricas_aux/`); tests de comportamiento observable (sin change detectors), por ejemplo: P perfecta → Brier 0; P = 0,5 constante → 0,25; una lista que repite el paso real con error δ' < δ da Prec(δ) = 1; fantasma recuperado de Prec(∞) coincide con `metrics.false_alarms(corrected=True)` sobre la misma muestra.

### E0. Métricas nuevas sobre lo que ya existe (sin replay; horas)
- **Entregable:** `metricas_v2.py` (funciones puras sobre `rows_veh` / `rows_inst`) con M2, Prec(δ), Cob(δ), Chamfer, calibración de grupos, bootstrap por cluster (línea → día → parada); tests; tabla de la vara actual vista con M1′ (solo listados) / M2 / M3 para `base`, `v0_token_ii`, `prior_token_ii` y la tabla de consistencia (δ = ∞ reproduce `false_alarms` y `omissions`).
- **Datos:** `data/ml/replay/recorrido/run/` y `run_bis/` (78 líneas × 4 días), `data/ml/replay/v4prod/v4/` (126 líneas × 10 días; `DENTRO_2MIN.md`, `descomposicion_lineas.csv`).
- **Costo:** bajo (lectura de parquets; ~121 línea-días en minutos). Sin GPU.
- **Éxito:** consistencia exacta con las cifras de 17,1 % de fantasma y 9,5 % de no anunciado en el replay de v4 (vara corregida) y con 26,41 % / 12,16 % en 5a; tablas por estrato y macro con IC.
- **Descarte / parada:** si la consistencia no cierra, hay un error de definición; no avanzar.

### E1. Persistir P y decidir el prior (el experimento mínimo; costo: un replay chico)
- **Entregable:** variante de replay en `experiments/servicio_recorrido/` (sin tocar `core.py`) que, para cada (parada, t), registre **todo V**: p de cada fuente, ETA, grupo, shapes que sirven la parada, distancia a la divergencia, edad del ping, `past`, y la verdad (τ, y, NV). Tablas de B.1 y B.3 y el veredicto de D.3.
- **Datos:** reutilizar los parquets de 5a / 5a-bis para las `P_eventos` (`data/ml/replay/prior/etapa1/`) y `data/ml/replay/recorrido/*.parquet` (`candidatos[].p` por lote); el replay de predicciones de `base` es la parte cara (`prior_*` se derivan de base sin volver a predecir). El costo del replay no se midió acá: es el de `replay_recorrido.py` sobre 14 × 4 días (referencia: el de 5a, no registrado en los informes; estimar con una línea-día antes de lanzar).
- **Éxito / descarte:** criterio de D.3.
- **Riesgo conocido:** las P de eventos de 5a son del día entero (detector de salidas con pings ≤ t, pero sin las restricciones del servicio en línea); si el veredicto es positivo, E5 lo repite con la función en línea.

### E2. Robustez de la verdad (barato, en paralelo con E1)
- **Entregable:** M1–M3 con (i) NV como 1 y como 0 (cota), (ii) H = 20 y 40 min, (iii) solo paradas de tramo exclusivo (etiqueta ex post más firme), (iv) con y sin `past`, (v) pasos de coches sin ping vigente aparte.
- **Éxito:** las conclusiones de E1 no cambian de signo en ninguna.
- **Descarte:** si cambian, la decisión del prior se aplaza hasta resolver la etiqueta (p. ej. línea 39, ramal A).

### E3. Qué se hace con el prior (si E1 es positivo)
- **Entregable:** mezcla calibrada p = λ·prior + (1 − λ)·(1/n) con λ por línea regularizada (o calibración isotónica global por grupo), validada por bloques de días; origen móvil de las tablas (único resultado de 2b que rindió); el criterio C3 se reemplaza por esta mezcla, sin umbral de activación.
- **Éxito:** Brier y Cob / Prec mejoran en macro y no empeoran en la cola de líneas.

### E4. Re-diagnóstico de líneas débiles y coche que ya pasó (ítems 0 y 4)
- **Entregable:** por línea Brier, Prec(120 s), Cob(120 s), causa dominante (R1 / S / T / C / ya pasó). Re-medir el «P(ya pasó)» como calibración y su efecto en los conjuntos. Alimenta la decisión de avisos de calidad del usuario.
- **Datos:** `v4prod/v4` (126 líneas × 10 días) + persistencia de E1 en las líneas débiles (22 con aviso + 164, 61, 88).

### E5. Solo si E1–E3 son positivos: función en línea y P unificada (ítem 3)
- `PriorCabecera` como `red.ramal.IdentificadorRamal` en línea; se mide con M1–M3 sobre los **mismos** días y con `python -m red.grabacion`. El clasificador unificado de P del ítem 3 se entrena con el logloss de y (cruce firme) y se evalúa con esta vara. Es la etapa cara; se planifica recién con el resultado de E1.
- **Hold-out final:** días posteriores a 2026-11-10 (≥ 30, desde ~mediados de diciembre).

### Orden de agentes / tareas sugerido
1. Agente A (implementación): E0, con sus tests de comportamiento. Termina con la tabla de consistencia.
2. Agente B (replay): E1, empezar por 1 línea-día para medir costo, luego 14 × 4 y recién después 78 × 4.
3. Agente C (análisis): E2 en paralelo con B, sobre los mismos parquets.
4. Agente D (análisis y decisión): D.3 y, si sigue, E3.
5. Agente E (diagnóstico): E4 sobre `v4prod`.
6. E5 se lanza solo con la decisión del usuario sobre el veredicto.

---

## G. Preguntas abiertas (solo de modelo y medición)

1. **Horizonte H de P:** ¿40 min (como la vara corregida) o 20 min? Se propone medir ambas y decidir por la que sea más estable.
2. **«Ya pasó» y P:** ¿contar el coche que ya cruzó entre su último ping y t como error de P (y = 0), como propongo, o dejarlo fuera como hoy y medirlo solo como calibración de «ya pasó»?
3. **Ponderación:** macro por línea (propuesto como principal) contra ponderación por uso. No hay pasajeros en el repo: ¿existe una fuente de uso por línea o por parada (boardings, frecuencia comercial) para ponderar?
4. **Tolerancia δ:** ¿qué error de tiempo considerás «bien cubierto» (propongo reportar 60 / 120 / 300 s / ∞ y no elegir uno)? ¿Y si debería ser relativo al ETA (p. ej. 20 %) en lugar de absoluto?
5. **Conjunto de evaluación:** ¿evaluar sobre todos los coches visibles (V) o solo los 5 de hoy? Se propone informar ambos para aislar el tope.
6. **Líneas de un solo ramal en el macro:** ¿incluirlas o informar multi-ramal por separado? Se propone ambos.
7. **Intervalos de ETA:** ¿se va a mostrar rango o solo punto? Si solo punto, se omite la cobertura de intervalos de B.2.
8. **Hold-out:** ¿reservar los días posteriores a 2026-11-10 como confirmación final y no usarlos para elegir parámetros?
9. **Criterio de decisión del prior (D.3):** ¿te parecen aceptables 25 % / 10 % de brecha cerrada y 0,01 de Brier como cota por línea, o preferís otro costo de error (más peso a fantasma o a no anunciado)?
10. **Verdad de la 39 (ramal A, 74 % de acuerdo con CuandoSubo):** ¿vale correr M1 con etiqueta corregida para esa línea, o se acepta el ruido?

---

## Anexo. Reproducción de los cálculos ilustrativos

`experiments/prior_ramal_cabecera/metricas_aux/ilustra_metricas.py` (se corre con `python -I` desde la raíz del proyecto; lee solo `data/ml/replay/recorrido/run/*.parquet`, no escribe más que `ilustra_metricas_out.txt`). Cuatro cálculos: (1) MAE del titular por banda real contra banda anunciada, para `base` y `ctrl_min`; (2) en qué fracción de los instantes el titular de `base` difiere del menor ETA entre seguros y «puede venir» (6,9 % de los instantes con anuncio; el titular de `base` es en mediana 13,7 min mayor cuando difiere); (3) error del mínimo ETA de toda la lista en banda anunciada 3–7 (n = 130 118; MAE 182 s con `2400 − ann` para los sin paso; la espera real es mayor que la anunciada en > 120 s en 19,6 % y menor en 3,3 %); (4) frecuencia de pasar por grupo y banda, Brier con P = frecuencia del grupo, error por coche por banda anunciada, cobertura de pasos ≤ 10 min, precisión por línea (mín 0,41, mediana 0,73, máx 0,97) y coches listados por instante (4,12 de promedio; lista llena en 68,5 %). Salvedades: sin IC; una sola corrida de `base` (v4, `path_v4_l1_s1_r20261126`); los instantes sin paso en 40 min se cuentan con `2400 − ann` solo en los cálculos 1 y 3; la exclusión de no verificables replica `metrics._unverifiable`. No son resultados de la vara nueva.
