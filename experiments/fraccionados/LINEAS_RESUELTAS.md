# Líneas resueltas (capa de recorridos)

Línea resuelta = sus recorridos cargados (base OSM + capa propia de `proyectoconsola/data/recorridos_propios/`) cubren los ramales que se hacen. Se marca por uno de estos criterios (usuario, 2026-12-15):

1. **Ramal único oficial**: 1 ramal oficial (`arreglar OSM/fuentes_oficiales/<línea>/ramales.json`) y CuandoSubo no ve otro (≥ 3 % de los viajes con terna, 7 días de octubre).
2. **officialRef completo** (líneas de CABA, `official_ref` cargado en OSM por el usuario): cada ramal oficial de GCBA tiene un recorrido con su `officialRef` y no queda recorrido sin `officialRef`.
3. **Confirmada por el usuario.**

Fuentes del cruce: `cs_confusion/ESTADO_RAMALES.md` y `cs_confusion/ESTADO_RAMALES_CABA.md` (recorridos r20261211). Columna «Candidatos del relevamiento»: candidatos con ≥ 10 salidas por día hábil en `relevamiento/salidas/candidatos.csv` (no variantes locales); no cambian el estado, quedan para revisar.

| Línea | Criterio | Ramales cargados | Fecha | Candidatos del relevamiento (≥ 10 salidas/día hábil) |
|---|---|---|---|---|
| 1 | 1 | 1 | 2026-12-15 | |
| 4 | 2 | 4A, 4B | 2026-12-15 | fraccionado en Plaza Constitución (16,2) |
| 7 | 2 | 7A, 7B | 2026-12-15 | |
| 10 | 1 | 10 | 2026-12-15 | |
| 12 | 3 | 12A, 12B (propio, 2026-12-15), 12C | 2026-12-15 | |
| 17 | 1 | 17 | 2026-12-15 | |
| 19 | 1 | 19 | 2026-12-15 | |
| 25 | 1, 2 | 25A | 2026-12-15 | ramal efectivo (16,1), fraccionado en Nazca y Rivadavia (10,5) |
| 26 | 1, 2 | 26A | 2026-12-15 | |
| 34 | 3 | 34A (propio, 2026-12-07), 34B, 34C | 2026-12-15 | |
| 39 | 3 | 39A, 39B, 39C, 39D/E/F (propios, 2026-12-11) | 2026-12-15 | ramal efectivo Coronel Díaz → Barracas (25,6) |
| 41 | 1 | 41 | 2026-12-15 | |
| 42 | 3 | 42A, 42B, 42C | 2026-12-15 | ramal efectivo Cantilo → Dorrego y Corrientes (19,1; posible cambio del Trambus de noviembre) |
| 44 | 1, 2 | 44A | 2026-12-15 | fraccionado en Lacroze (20,6) |
| 49 | 1 | 49 | 2026-12-15 | |
| 56 | 1 | 56 | 2026-12-15 | |
| 64 | 2 | 64A, 64B | 2026-12-15 | |
| 67 | 1 | 67 | 2026-12-15 | |
| 68 | 2 | 68A, 68B | 2026-12-15 | |
| 74 | 1 | 74 | 2026-12-15 | |
| 84 | 1, 2 | 84A | 2026-12-15 | |
| 97 | 1 | 97 | 2026-12-15 | |
| 106 | 2 | 106A, 106B | 2026-12-15 | ramal efectivo Retiro (Mitre) → Gaona y Segurola (15,1) |
| 107 | 2 | 107A, 107B | 2026-12-15 | |
| 108 | 1, 2 | 108A | 2026-12-15 | fraccionado en Triunvirato y Zabala (27,1), ramal efectivo Echeverría → Liniers (24,4) |
| 119 | 1 | 119 | 2026-12-15 | |
| 123 | 1 | 123 | 2026-12-15 | |
| 124 | 1 | 124 | 2026-12-15 | |
| 132 | 3 | 132A, 132B, 132ME, 132C (propio, 2026-12-15) | 2026-12-15 | |
| 134 | 1 | 134 | 2026-12-15 | |
| 135 | 1 | 135 | 2026-12-15 | |
| 140 | 1 | 140 | 2026-12-15 | |
| 146 | 1 | 146 | 2026-12-15 | |
| 151 | 3 | 151A, 151B, 151C (propio, 2026-12-15) | 2026-12-15 | |
| 154 | 1 | 154 | 2026-12-15 | |
| 158 | 1 | 158 | 2026-12-15 | |
| 168 | 3 | 168, 168C | 2026-12-15 | |
| 184 | 1 | 184 | 2026-12-15 | |

38 líneas. Cargada y pendiente de confirmar: 177 (177A corrección y 177B faltante, propios del 2026-12-15).

Al resolver una línea nueva: agregarla acá con criterio, ramales y fecha.
