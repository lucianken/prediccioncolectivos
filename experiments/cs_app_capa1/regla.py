"""Réplica de la regla de la app: parche de producción «desambiguación por ramal CuandoSubo» (proyectoconsola).

Fuente de verdad del comportamiento replicado (solo lectura):
- `proyectoconsola/lib/vehicles.js`: `lineOfShortName`, `routeFor`, `csRamalOf` (route_id -> terna `longName|shortName|description`,
  espacios colapsados; solo si el número del shortName es la línea del coche; 99A -> 106).
- `proyectoconsola/public/prediccion/core.js`: `ramalCsShapes` (terna -> shape_ids de `config/ramal_cuandosubo.json`, intersección
  con los compatibles por geo_assign; vacía o sin dato -> null) y `predictFromRaw` con `onlyShapes` (solo esos shapes; un shape de
  la intersección `sin_sentido` se toma hacia adelante; `sentido_incoherente` no se fuerza).

En t se usa el route_id del ÚLTIMO ping del coche <= t (el que viaja en `/api/vehicles` con ese ping); nunca pings posteriores.
p = 1/n entre los candidatos resultantes (como v0). Funciones puras; los objetos de identificación son los de `red.recorrido`.
"""
from __future__ import annotations

import re
from dataclasses import replace

import numpy as np
from red import geo_assign as G
from red.recorrido import RecorridoCoche

SIN_SENTIDO = G.REASON_NO_DIRECTION          # 'sin_sentido'
SHORTNAME_LINE = {"99A": "106"}              # vehicles.js SHORTNAME_LINE


def _n(x) -> str:
    """String(s ?? '').replace(/\\s+/g, ' ').trim()"""
    return re.sub(r"\s+", " ", "" if x is None else str(x)).strip()


def linea_de_shortname(sn) -> str | None:
    """lineOfShortName: la de SHORTNAME_LINE o el número inicial sin ceros; None si no es string o no empieza con número."""
    if not isinstance(sn, str):
        return None
    t = _n(sn)
    if t in SHORTNAME_LINE:
        return SHORTNAME_LINE[t]
    m = re.match(r"^(\d+)", t)
    return str(int(m.group(1))) if m else None


def terna(routes: dict, rid, line: str) -> str | None:
    """csRamalOf(routeFor(routes, rid, line)): terna de la ruta o None (sin rid, rid fuera del map, shortName de otra línea)."""
    if not rid or not routes or rid not in routes:
        return None
    r = routes[rid]
    if not isinstance(r, dict):
        return None
    ln = linea_de_shortname(r.get("shortName"))
    if ln is None or ln != str(int(line)):
        return None
    k = "|".join(_n(r.get(f)) for f in ("longName", "shortName", "description"))
    return None if k == "||" else k


def ramal_cs_shapes(terna_: str | None, tabla: dict | None, compatibles: list[str]) -> list[str] | None:
    """ramalCsShapes: shape_ids de la terna en la tabla (`ramales` de ramal_cuandosubo.json) ∩ compatibles por geo_assign, en el
    orden de los compatibles. None = sin restricción (sin terna, terna fuera de la tabla, sin shape_ids o intersección vacía)."""
    if not isinstance(terna_, str) or not terna_ or not tabla or terna_ not in tabla:
        return None
    ids = tabla[terna_].get("shape_ids")
    if not isinstance(ids, list) or not ids:
        return None
    want = {str(i) for i in ids}
    inter = [s for s in compatibles if s in want]
    return inter or None


def rid_en(ts: np.ndarray, rids: list, t: float) -> str:
    """route_id del último ping con ts <= t ('' si no hay ping o el ping no trae route_id)."""
    j = int(np.searchsorted(ts, t, side="right")) - 1
    if j < 0 or not rids:
        return ""
    return rids[j] or ""


def aplicar(rc: RecorridoCoche, only: list[str] | None) -> RecorridoCoche:
    """predictFromRaw con onlyShapes sobre la identificación de v0 (`red.recorrido.recorrido_coche` sin restricción): solo los
    shapes de `only`; los `sin_sentido` pasan a sentido conocido (hacia adelante); `sentido_incoherente` queda descartado.
    only None: la misma identificación (v0)."""
    if only is None:
        return rc
    keep = set(only)
    ev = []
    for e in rc.evaluados:
        if e.shape_id not in keep:
            continue
        if not e.sentido_conocido and e.motivo == SIN_SENTIDO:
            e = replace(e, sentido_conocido=True, motivo=None)
        ev.append(e)
    return RecorridoCoche(rc.line, rc.vehicle, rc.en_modelo, rc.geo, ev, rc.n_pings)


def p_parada(rc: RecorridoCoche, pasa) -> tuple[float, list[str]]:
    """P = 1/n entre los candidatos (`rc.candidatos`: sentido conocido o, si no hay, sin_sentido) que pasan por la parada.
    pasa(evaluado) -> bool. Devuelve (P, shape_ids que pasan); sin candidatos (0.0, [])."""
    cands = rc.candidatos
    if not cands:
        return 0.0, []
    si = [e.shape_id for e in cands if pasa(e)]
    return len(si) / len(cands), si


def identificar(rc_v0: RecorridoCoche, routes: dict, tabla: dict, line: str, ts: np.ndarray, rids: list, t: float) -> dict:
    """La regla completa para un coche en t. rc_v0: identificación sin restricción con el último ping <= t.
    Devuelve {rid, terna, en_tabla, only, rc}: rc = identificación con el parche (la de v0 si only es None)."""
    rid = rid_en(ts, rids, t)
    k = terna(routes, rid, line)
    comp = [e.shape_id for e in rc_v0.evaluados if e.d_m is not None]
    # orden de compatibleShapes (perp creciente): la intersección no depende del orden para la P
    only = ramal_cs_shapes(k, tabla, comp)
    return {"rid": rid, "terna": k, "en_tabla": bool(k and tabla and k in tabla), "only": only, "rc": aplicar(rc_v0, only)}
