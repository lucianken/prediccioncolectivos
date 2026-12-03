# Archivo: vara de producto del titular (2026-11-14 → 2026-12-03)

Informes medidos con la vara de producto del titular, superada el 2026-12-03 por la vara por capas (ARQUITECTURA §5; `../bondi/docs/adr/0009-medicion-por-capas.md`). No se usan para decidir ni hace falta leerlos para trabajar.

## Por qué se superó

La vara evaluaba una copia de la presentación de la app vieja (grupos «Viene» / «Puede venir», tope de 5, orden por ETA) y decidía con:
- **MAE del próximo coche** (primer anunciado contra primer coche que llega, banda de ETA real 3–7 min). Cobra como error el orden entre coches («otro coche de la lista llega antes»: 18 de 117 s en v4), cobra en segundos contra otro coche los fallos de la lista (fantasma 563 s, ya pasó 277 s, no anunciado 484 s de error medio) y arma la banda con el tiempo real de paso (selección por el resultado: con banda por ETA anunciado la ventaja de `ctrl_min`, 82 contra 140 s, pasa a 166 contra 162 s).
- **Bondi fantasma / no anunciado sobre la lista de 5** y **sin aviso firme**: cambian con el agrupamiento y el tope sin que cambie la identificación.

## Qué hay acá

- `replay/`: informes de `data/ml/replay/` (oráculo de ramal, filtro de CuandoSubo, barrido de sentido, falsas alarmas, omisiones, error por coche, coche detenido, historial del coche de adelante, factor de anuncio, consistencia, producción v3 y v4, vara corregida, recorridos nuevos de la 42) y `replay/v4prod/` (descomposición del próximo coche, dentro de 2 min, ya pasó). Las tablas crudas y los parquets siguen en `data/ml/replay/`.
- `prior_ramal/`: `PLAN_METRICAS.md` (auditoría de métricas que llevó a la vara por capas) y `PLAN_EXPERIMENTOS.md` (plan de etapas del prior).
- `servicio_recorrido/`: salidas de las etapas 5a y 5a-bis del prior de ramal.

## Qué sigue sirviendo

- La **verdad**: cruce firme, no verificable y recorrido real ex post (`replay/VARA_CORREGIDA.md`; resumida en ARQUITECTURA §5). La usan las tres capas.
- La **clasificación de causas** de un coche anunciado que no pasa (`replay/FALSAS_ALARMAS.md`: otro ramal, sentido contrario, viaje que termina antes, coche en cabecera, artefactos de la verdad) como diagnóstico de la capa 1.
- Como **descripción** de la app vieja (no para decidir): por grupo, el «Viene» pasa 88–96 % y el «Puede venir» ~50 % en todas las bandas de ETA; con el ramal perfecto (oráculo) los fantasmas de la lista bajan de 24 % a 17 % y casi toda la ganancia está en el tramo exclusivo.
- El código del replay (`prediccion/replay/`) sigue: su verdad (`truth_at`, `crossings_v2`) es la base de la vara de la capa 1. Lo que copia la presentación (`build_list`, `first_any`, `prior_ramal.list_for`, `next_bus`) no se usa para decidir.
