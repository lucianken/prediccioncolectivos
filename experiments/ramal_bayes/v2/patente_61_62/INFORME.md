# Historial de 61 y 62 unido por patente, medido en el filtro de ramal F2 (2026-12-07)

## Pregunta
La 61 y la 62 son circulares invertidas: el mismo coche hace un circuito como 61 y el siguiente como 62 con otro vehicle id (2026-09-15, par 61/96053 – 62/96023, patente AG695QU). Eso parte la historia del coche y la memoria del viaje anterior de F2 (`../INFORME.md`) pierde o pone mal el viaje anterior. Decisión de producto (2026-12-07): el id del coche se mantiene en todas las líneas (la línea sale del label; un coche vendido a otra empresa cambia de label y su historia no sigue); solo entre 61 y 62 se une el historial por patente (`license_plate` de la API CABA), como dato declarado. ¿La patente es confiable y unir mejora F2 en 61 y 62?

## 1. Verificación de la patente (`verificar.py`, `salidas/verificacion.csv`)
Pings de 61 y 62 por label (`leer.py`: mismo reconstructor de snapshots que `read_day`, más `license_plate`). Ventana de 2 min = ts // 120.

| Día | Pings | Vehículos | Pings con patente | Patentes | Patentes en 61 y 62 | % de pings en esas patentes | Vehicle id con 2 patentes | Ventanas con la misma patente a > 1 km | Cambios de línea | Tramo en una línea, mediana / p90 (min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-08-04 (mar) | 13 059 | 56 | 100 % | 46 | 10 | 16,4 | 0 | 0 | 61 | 19 / 100 |
| 2026-08-05 (mié) | 18 212 | 64 | 100 % | 47 | 17 | 35,7 | 0 | 0 | 95 | 26 / 221 |
| 2026-09-15 (mar) | 19 372 | 63 | 100 % | 47 | 16 | 30,0 | 0 | 0 | 97 | 20 / 200 |
| 2026-09-16 (mié) | 18 102 | 63 | 100 % | 46 | 17 | 33,3 | 0 | 0 | 97 | 26 / 247 |
| 2026-09-19 (sáb) | 6 425 | 23 | 100 % | 20 | 3 | 13,9 | 0 | 0 | 15 | 36 / 161 |
| 2026-10-04 (dom) | 2 430 | 11 | 100 % | 9 | 2 | 22,8 | 0 | 0 | 7 | 17 / 395 |

- Todo ping trae patente no vacía. Ningún vehicle id cambia de patente en el día. Ninguna patente aparece en dos lugares a la vez (> 1 km en la misma ventana de 2 min): 0 en 6 días.
- Las patentes con 2 vehicle id son exactamente las que están en las dos líneas: el único motivo por el que una patente tiene dos ids es el cambio 61 ↔ 62.
- El par 96053 (label 222-4870, 61) y 96023 (222-4871, 62) comparten AG695QU el 2026-09-15; los labels son distintos y la patente no.
- Un coche alterna 61 ↔ 62 entre 7 y 97 veces por día en el conjunto; entre una cuarta parte y un tercio de los pings de un día hábil son de coches que cambian de línea. Los tramos son cortos (mediana 17–36 min, un circuito) y a veces de horas (p90 100–395 min).
- Límite: son 6 días de 2 meses; no se verificó que la patente no cambie entre días para un mismo id (solo dentro del día).

## 2. Efecto en F2 (`efecto.py`, `vara_61_62.py`)
- **Modelos:** los ya ajustados de `../salidas/ajuste.json` (F2-cal, F2-ml a / b / c; H = 4 h) con las tablas de memoria de los 14 días fit, reconstruidos sin re-ajustar. Control: las p reconstruidas sobre las consultas sin tocar igualan el `pF` guardado de la corrida original (diferencia máxima 3e-7).
- **Cambio:** en las 911 consultas de 61 y 62 de los 4 días de medición (386 + 386 + 99 + 40), solo se recalculan `ant_ramal`, `ant_origen`, `ant_fin`, `ant_cerca_ts` (viaje anterior en vivo) con el Coche de `vivo.py` armado sobre la unión de los pings de todos los vehicle id con la misma patente en 61 y 62. El viaje anterior se etiqueta (geo3) contra los recorridos de la línea de la consulta: 61A y 62A (y 61B y 62B) son las mismas calles (mediana 5 y 20 m entre shapes), así que un viaje hecho como 62 cae en el ramal de la 61 con la misma letra. Salida en curso, cabecera, token, evidencia y candidatos no se tocan.
- **Se usa el viaje anterior unido solo si coincide con la salida en curso (o la cabecera de espera) del coche sin unir.** De las consultas cuyo viaje anterior cambia con la unión (119), 35 cumplen eso y se usan (25 cambian el ramal anterior, 15 pasan de «sin anterior» a tener uno); 84 no (el detector de salida de la unión ve otra salida; 28 de ellas el coche sin unir no tenía salida visible) y quedan como estaban. Cambio medido por día: 09-15 16, 09-16 17, 09-19 2, 10-04 0. El efecto medido es una cota baja: la unión podría además rescatar salidas que hoy no se ven, pero eso exige token y evidencia por la salida unida y no se calculó.
- **Vara:** capa 1, conjunto 2–15 min, 61 y 62 (n = 23 145 filas), verdad y filas de `vara_capa1`. Bootstrap día → parada por línea, pareado antes/después; macro = promedio de las dos líneas (IC sin remuestrear líneas); el IC95 es de la diferencia después − antes.

| Brier macro (61, 62) | Antes | Después | Diferencia [IC95] |
|---|---|---|---|
| A (v0) | 0,1138 | 0,1138 | 0 |
| F2-cal | 0,1265 | 0,1265 | +0,0001 [−0,0000, +0,0003] |
| F2-ml (a) | 0,1289 | 0,1289 | −0,0000 [−0,0004, +0,0002] |
| F2-ml (b) | 0,1302 | 0,1301 | −0,0001 [−0,0010, +0,0002] |
| F2-ml (c), el elegido | 0,1319 | 0,1320 | +0,0001 [−0,0001, +0,0003] |
| D (oráculo) | 0,1123 | 0,1123 | 0 |

| Fantasma macro (%) | Antes | Después | Diferencia [IC95] | No anunciado macro (%) | Antes | Después | Diferencia [IC95] |
|---|---|---|---|---|---|---|---|
| A | 12,76 | 12,76 | 0 | A | 7,59 | 7,59 | 0 |
| F2-cal | 12,75 | 12,75 | +0,004 [−0,001, +0,018] | F2-cal | 5,40 | 5,41 | +0,007 [−0,005, +0,031] |
| F2-ml (b) | 12,92 | 12,92 | −0,004 [−0,033, +0,017] | F2-ml (b) | 5,10 | 5,08 | −0,016 [−0,106, +0,018] |
| F2-ml (c) | 13,04 | 13,04 | −0,001 [−0,014, +0,016] | F2-ml (c) | 4,29 | 4,29 | −0,002 [−0,035, +0,027] |
| D | 12,02 | 12,02 | 0 | D | 3,42 | 3,42 | 0 |

Por línea (Brier antes → después): 61: A 0,0816; F2-cal 0,0955 → 0,0955; F2-ml (c) 0,0994 → 0,0994; D 0,0876. 62: A 0,1460; F2-cal 0,1574 → 0,1575; F2-ml (b) 0,1664 → 0,1661; F2-ml (c) 0,1643 → 0,1645; D 0,1371. Todas las columnas (a, b, c, micro, por línea) en `salidas/efecto_vara.csv`; contadores por día en `salidas/efecto_features.csv`.

## Lectura
- La patente es una identidad confiable entre 61 y 62 en los 6 días verificados.
- Unir el historial por patente no mueve la vara: ninguna diferencia tiene IC95 que excluya 0; la mayor es −0,016 puntos de no anunciado (F2-ml b). Cambia el viaje anterior de 35 de 911 consultas, y el ramal anterior en 25.
- La pérdida de F2 en 61 y 62 (Brier +0,013 a +0,018 sobre A, antes y después) no viene de la historia partida: con el historial unido sigue igual. D también está en 0,1123 contra A 0,1138, o sea que el ramal no se gana ni con la verdad ex post (62: la verdad no tiene ramal que acertar), como ya decía `../INFORME.md`.

## Propuesta para `bondi/red` (no es código)
El dato declarado es una lista de pares de líneas cuyo coche se une por patente, hoy `[["61", "62"]]`, junto a los datos de líneas de `red/` (no en el código del servicio): con la fuente de verdad de líneas y `LABEL_LINE_MAP`, versionada con fecha de vigencia como el resto de las reglas. El servicio de estado mantiene el historial por vehicle id para todas las líneas; para una línea que pertenece a un par, la clave del historial pasa a ser la patente (`license_plate` del ping) en vez del id, de modo que el viaje anterior que consume el filtro de ramal incluye los pings de los ids de las dos líneas del par con esa patente; el viaje se etiqueta siempre con los recorridos de la línea de la consulta (las dos líneas del par comparten calles letra a letra). Reglas de borde: ping sin patente → clave = id; si dos ids con la misma patente tienen pings simultáneos (> 1 km en 2 min) la unión se descarta para ese coche y esa ventana; un id cuyo label sale del par (otra empresa, otra línea) no se une aunque conserve la patente. Dado el resultado, este cambio es de corrección de datos y no mueve la vara; conviene hacerlo por consistencia del historial, no por ganancia de Brier.

## Archivos
`leer.py` (pings con patente; caché en `data/ml/ramal_bayes/v2/patente_61_62/`), `verificar.py`, `efecto.py`, `vara_61_62.py`; `salidas/verificacion.csv`, `salidas/efecto_features.csv`, `salidas/efecto_vara.csv`. Sin tocar `../salidas/`.
