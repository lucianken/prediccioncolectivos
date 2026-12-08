"""Etapa 0 de sentido por route_id: funciones puras (fase del ping, route_id de un viaje, vuelta en la cabecera, route_id
causal del coche, mapeo route_id -> grupo de cabecera del dia y causal, resultado contra el sentido real).

Sentido = grupo de cabecera de salida del recorrido (`core.direction_groups`). route_id = string del feed CABA ("" = vacio).
Los ts son los del ping (CABA estampa por lote, ~1/min); nunca se suma CABA_TS_OFFSET_S.
"""
from __future__ import annotations

from collections import Counter

import numpy as np

BORDE_S = 300.0       # inicio / fin del viaje: primeros / ultimos 5 min
HUECO_MAX_S = 3600.0  # entre viajes: hueco entre el fin de un viaje y el inicio del siguiente del mismo coche
VENTANA_S = 900.0     # route_id causal: pings de los ultimos 15 min (ts <= t)
MIN_N = 3             # pings minimos para un route_id de viaje o para el mapeo causal

FASES = ("inicio", "medio", "fin", "entre_viajes", "fuera_de_viaje")


def fase_ping(ts, k, a, b, borde_s: float = BORDE_S, hueco_max_s: float = HUECO_MAX_S) -> np.ndarray:
    """Fase de cada ping de un coche. ts, k: ts y viaje (-1 ninguno) de los pings; a, b: inicio y fin de los viajes (orden
    ascendente). En viaje: `inicio` si faltan < borde_s desde a (gana sobre `fin` en viajes cortos), `fin` si quedan < borde_s
    hasta b, si no `medio`. Fuera de viaje: `entre_viajes` si cae entre dos viajes separados <= hueco_max_s, si no
    `fuera_de_viaje`."""
    ts, k = np.asarray(ts, float), np.asarray(k, int)
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = np.full(len(ts), "fuera_de_viaje", dtype=object)
    en = k >= 0
    if en.any():
        aa, bb = a[k[en]], b[k[en]]
        x = np.where(ts[en] - aa < borde_s, "inicio", np.where(bb - ts[en] < borde_s, "fin", "medio"))
        f[en] = x
    if len(a) >= 2:
        fuera = np.flatnonzero(~en)
        j = np.searchsorted(a, ts[fuera], side="right")  # viaje siguiente = j, anterior = j - 1
        ok = (j >= 1) & (j < len(a))
        jj = np.where(ok, j, 1)
        ok &= (a[np.minimum(jj, len(a) - 1)] - b[jj - 1]) <= hueco_max_s
        f[fuera[ok]] = "entre_viajes"
    return f


def rid_mayoritario(rids, min_n: int = MIN_N) -> str:
    """route_id mas frecuente entre los no vacios; "" si hay menos de min_n no vacios."""
    c = Counter(r for r in rids if r)
    if sum(c.values()) < min_n:
        return ""
    return c.most_common(1)[0][0]


def rid_central(ts, rids, a: float, b: float, min_n: int = MIN_N) -> str:
    """route_id del viaje [a, b]: mayoria en su mitad central por tiempo (lejos de la cabecera, donde puede arrastrar el del
    viaje anterior o adelantar el del siguiente)."""
    ts = np.asarray(ts, float)
    q = (b - a) / 4.0
    m = (ts >= a + q) & (ts <= b - q)
    return rid_mayoritario([r for r, x in zip(rids, m) if x], min_n)


def vuelta(ts, rids, viejo: tuple, nuevo: tuple) -> dict:
    """Cambio de route_id en una vuelta en la cabecera. viejo = (a, b, rid) del viaje que termina, nuevo = (a, b, rid) del
    siguiente (rids distintos y no vacios). Mira los pings entre el centro de cada viaje. Devuelve, en segundos respecto del
    inicio del viaje nuevo (a del nuevo; negativo = antes de salir):
      d_nuevo  primer ping con el rid nuevo; d_viejo ultimo ping con el rid viejo; d_nuevo_fin = primer ping con el rid
      nuevo respecto del fin del viaje viejo; momento = categoria de d_nuevo; vacios = fraccion de pings sin route_id entre el
      fin del viaje viejo y el inicio del nuevo (NaN si no hay pings ahi)."""
    ts = np.asarray(ts, float)
    a0, b0, r0 = viejo
    a1, b1, r1 = nuevo
    m = (ts >= (a0 + b0) / 2) & (ts <= (a1 + b1) / 2)
    t_n = [t for t, r, x in zip(ts, rids, m) if x and r == r1]
    t_v = [t for t, r, x in zip(ts, rids, m) if x and r == r0]
    d_n = (t_n[0] - a1) if t_n else np.nan
    d_v = (t_v[-1] - a1) if t_v else np.nan
    entre = (ts > b0) & (ts < a1)
    vac = float(np.mean([not r for r, x in zip(rids, entre) if x])) if entre.any() else np.nan
    return {"d_nuevo": d_n, "d_viejo": d_v, "d_nuevo_fin": (t_n[0] - b0) if t_n else np.nan,
            "momento": momento(d_n, b0 - a1), "vacios": vac}


MOMENTOS = ("antes de terminar el viaje anterior", "en la cabecera (entre viajes)", "al salir (<= 2 min)",
            "2-10 min despues de salir", "> 10 min despues de salir", "no aparece")


def momento(d_nuevo: float, d_fin_viejo: float) -> str:
    """Categoria del primer ping con el rid nuevo. d_nuevo: respecto del inicio del viaje nuevo; d_fin_viejo: fin del viaje
    viejo respecto del inicio del nuevo (<= 0)."""
    if np.isnan(d_nuevo):
        return MOMENTOS[5]
    if d_nuevo < d_fin_viejo:
        return MOMENTOS[0]
    if d_nuevo <= 0:
        return MOMENTOS[1]
    if d_nuevo <= 120:
        return MOMENTOS[2]
    if d_nuevo <= 600:
        return MOMENTOS[3]
    return MOMENTOS[4]


def rid_causal(ts, rids, t: float, ventana_s: float = VENTANA_S) -> str:
    """route_id del ultimo ping con route_id no vacio entre t - ventana_s y t (ts <= t: sin mirar el futuro); "" si ninguno.
    ts ascendente."""
    ts = np.asarray(ts, float)
    hi = int(np.searchsorted(ts, t, side="right"))
    lo = int(np.searchsorted(ts, t - ventana_s, side="left"))
    for i in range(hi - 1, lo - 1, -1):
        if rids[i]:
            return rids[i]
    return ""


def mapa_dia(rids, grupos) -> dict:
    """{rid: (grupo mayoritario, pureza, n)} con todos los pings del dia (rid no vacio, grupo >= 0)."""
    c: dict = {}
    for r, g in zip(rids, grupos):
        if r and g >= 0:
            c.setdefault(r, Counter())[int(g)] += 1
    out = {}
    for r, cc in c.items():
        (g, n1), = cc.most_common(1)
        n = sum(cc.values())
        out[r] = (g, n1 / n, n)
    return out


class MapaCausal:
    """Mapeo rid -> grupo por mayoria con los pings de OTROS coches estrictamente anteriores a t (variante causal)."""

    def __init__(self, ts, vids, rids, grupos):
        ts, grupos = np.asarray(ts, float), np.asarray(grupos, int)
        vids, rids = np.asarray(vids, object), np.asarray(rids, object)
        m = (rids != "") & (grupos >= 0)
        ts, vids, rids, grupos = ts[m], vids[m], rids[m], grupos[m]
        self.G = int(grupos.max()) + 1 if len(grupos) else 0
        self.por_rid, self.por_rv = {}, {}
        o = np.argsort(ts, kind="stable")
        ts, vids, rids, grupos = ts[o], vids[o], rids[o], grupos[o]
        for r in np.unique(rids):
            s = rids == r
            self.por_rid[r] = self._cum(ts[s], grupos[s])
            for v in np.unique(vids[s]):
                sv = s & (vids == v)
                self.por_rv[(r, v)] = self._cum(ts[sv], grupos[sv])

    def _cum(self, ts, g):
        oh = np.zeros((len(ts) + 1, self.G), np.int32)
        oh[np.arange(1, len(ts) + 1), g] = 1
        return ts, np.cumsum(oh, axis=0)

    @staticmethod
    def _cuenta(x, t):
        ts, cum = x
        return cum[int(np.searchsorted(ts, t, side="left"))]

    def grupo(self, rid: str, t: float, vid, min_n: int = MIN_N) -> int:
        """Grupo mayoritario de rid con pings de otros coches con ts < t; -1 si hay menos de min_n o empate."""
        if not rid or rid not in self.por_rid:
            return -1
        c = self._cuenta(self.por_rid[rid], t).copy()
        own = self.por_rv.get((rid, vid))
        if own is not None:
            c -= self._cuenta(own, t)
        if c.sum() < min_n:
            return -1
        top = np.sort(c)[::-1]
        if len(top) > 1 and top[0] == top[1]:
            return -1
        return int(np.argmax(c))


def resultado(grupo_rid: int, grupo_real: int) -> str:
    """correcto / incorrecto / sin_dato del sentido que da el route_id contra el sentido real del paso."""
    if grupo_rid < 0 or grupo_real < 0:
        return "sin_dato"
    return "correcto" if grupo_rid == grupo_real else "incorrecto"
