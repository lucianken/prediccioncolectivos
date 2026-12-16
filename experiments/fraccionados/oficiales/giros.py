"""Prueba del giro: motor compartido por la calibración (39) y la aplicación a los fraccionados.

Un giro es un coche que viaja en un sentido de la madre y reaparece, sin hueco que lo explique, viajando en el
sentido contrario de la misma madre, en un punto que no es hueco de señal. Se mide sobre pings crudos:
cada ping en movimiento se etiqueta con el sentido (0 / 1) de la forma del recorrido madre a que se ajusta (perp <= TOL
y rumbo del coche alineado con la tangente); el giro es un cambio de etiqueta entre dos pings ancla consecutivos.

Robustez a huecos: si el coche pasa por el punto durante un hueco y reaparece del mismo lado en el mismo sentido, la
etiqueta no cambia y no hay evento. Si cambia la etiqueta pero los dos anclas están a más de MAX_SALTO_M uno del otro
(el giro quedó escondido en el hueco, el punto no se puede ubicar) el evento es «indeterminado» y no se cuenta en ninguna
parada.
"""
from __future__ import annotations

import os
import pickle
import sys
from dataclasses import dataclass

import numpy as np

sys.path.insert(0, "prediccion colectivos")

TOL = 45.0            # m, perp. máxima a la madre (T de geo_assign)
COS_MIN = 0.5         # alineación mínima rumbo-tangente
MIN_MOV_M = 40.0      # desplazamiento mínimo para tener rumbo
MAX_SALTO_M = 300.0   # distancia máxima entre anclas para ubicar el giro
MAX_ESPERA_S = 7200.0 # tiempo máximo entre anclas (incluye espera en cabecera)
MAX_EXC_M = 350.0     # excursión máxima fuera del recorrido entre anclas (vuelta a la manzana)
RADIO_PARADA_M = 250.0
LAT0 = -34.6
KX = 111_320.0 * np.cos(np.radians(LAT0))
KY = 110_540.0


def xy(lat, lon):
    return np.column_stack([np.asarray(lon, float) * KX, np.asarray(lat, float) * KY])


class Poly:
    def __init__(self, pts_latlon):
        P = xy([p[0] for p in pts_latlon], [p[1] for p in pts_latlon])
        keep = np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 0.01]
        P = P[keep]
        self.P = P
        self.A = P[:-1]
        self.D = P[1:] - P[:-1]
        self.L = np.hypot(self.D[:, 0], self.D[:, 1])
        self.L2 = np.maximum(self.L ** 2, 1e-9)
        self.cum = np.r_[0.0, np.cumsum(self.L)]
        self.T = self.D / np.maximum(self.L, 1e-9)[:, None]
        self.total = float(self.cum[-1])

    def project(self, Q, chunk=1500):
        n = len(Q)
        perp = np.empty(n)
        s = np.empty(n)
        tan = np.empty((n, 2))
        for i in range(0, n, chunk):
            q = Q[i:i + chunk]
            R = q[:, None, :] - self.A[None, :, :]
            t = np.clip((R * self.D[None]).sum(2) / self.L2[None], 0, 1)
            C = self.A[None] + t[..., None] * self.D[None]
            d = np.hypot(*(q[:, None, :] - C).transpose(2, 0, 1))
            j = d.argmin(1)
            r = np.arange(len(q))
            perp[i:i + chunk] = d[r, j]
            s[i:i + chunk] = self.cum[j] + t[r, j] * self.L[j]
            tan[i:i + chunk] = self.T[j]
        return perp, s, tan


def rumbos(P, ts):
    """Vector de movimiento por ping (diferencia entre el ping previo y el siguiente a >= 20 m)."""
    n = len(P)
    H = np.zeros((n, 2))
    ok = np.zeros(n, bool)
    cum = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for i in range(n):
        a = np.searchsorted(cum, cum[i] - 20.0, side="right") - 1
        b = np.searchsorted(cum, cum[i] + 20.0, side="left")
        a = max(a, 0)
        b = min(b, n - 1)
        v = P[b] - P[a]
        if np.hypot(*v) >= MIN_MOV_M and (cum[b] - cum[a]) >= MIN_MOV_M:
            H[i] = v / np.hypot(*v)
            ok[i] = True
    return H, ok


@dataclass
class Madre:
    shapes: list      # [(poly, dir, nombre_ramal)]
    paradas: list     # [dict(dir, name, lat, lon, xy, ramales)]  paradas fusionadas por (dir, <40 m)


def fusionar_paradas(stops_por_shape):
    """stops_por_shape: [(dir, ramal, [ {name, lat, lng} ])] -> paradas fusionadas por dir y cercanía < 40 m."""
    cl = []
    for d, ram, stops in stops_por_shape:
        for st in stops:
            p = xy([st["lat"]], [st["lng"]])[0]
            for c in cl:
                if c["dir"] == d and np.hypot(*(c["xy"] - p)) < 40:
                    if ram not in c["ramales"]:
                        c["ramales"].append(ram)
                    break
            else:
                cl.append({"dir": d, "name": st["name"], "lat": st["lat"], "lon": st["lng"], "xy": p, "ramales": [ram]})
    return cl


def etiquetar(madre: Madre, lat, lon, ts):
    """Etiqueta por ping: 0/1 = sentido de la madre; -1 = en movimiento fuera de la madre; -2 = quieto. + posiciones."""
    Q = xy(lat, lon)
    H, ok = rumbos(Q, ts)
    n = len(Q)
    best_perp = np.full(n, np.inf)
    lab = np.full(n, -1)
    for poly, d, _ in madre.shapes:
        perp, s, tan = poly.project(Q)
        cosv = (tan * H).sum(1)
        cand = ok & (perp <= TOL) & (cosv >= COS_MIN) & (perp < best_perp)
        lab[cand] = d
        best_perp[cand] = perp[cand]
    lab[~ok] = -2
    return Q, lab


def eventos_vehiculo(madre: Madre, lat, lon, ts):
    """Eventos de giro de un coche en un día. Devuelve (eventos, indeterminados)."""
    o = np.argsort(ts, kind="stable")
    lat, lon, ts = np.asarray(lat)[o], np.asarray(lon)[o], np.asarray(ts)[o]
    if len(ts) < 4:
        return [], []
    Q, lab = etiquetar(madre, lat, lon, ts)
    anc = np.flatnonzero((lab == 0) | (lab == 1))
    ev, ind = [], []
    for k in range(len(anc) - 1):
        ia, ib = anc[k], anc[k + 1]
        if lab[ia] == lab[ib]:
            continue
        dist = float(np.hypot(*(Q[ia] - Q[ib])))
        dt = float(ts[ib] - ts[ia])
        mid = (Q[ia] + Q[ib]) / 2
        exc = 0.0
        if ib - ia > 1:
            inter = np.arange(ia + 1, ib)
            fuera = inter[lab[inter] == -1]
            if len(fuera):
                exc = float(np.hypot(*(Q[fuera] - mid).T).max())
        e = {"ts_a": float(ts[ia]), "ts_b": float(ts[ib]), "dir_sale": int(lab[ia]), "dir_entra": int(lab[ib]),
             "dist_m": dist, "dt_s": dt, "exc_m": exc,
             "lat": float(lat[ia]), "lon": float(lon[ia])}
        if dist > MAX_SALTO_M or dt > MAX_ESPERA_S or exc > MAX_EXC_M:
            e["motivo"] = "salto" if dist > MAX_SALTO_M else ("espera" if dt > MAX_ESPERA_S else "excursion")
            ind.append(e)
        else:
            ev.append(e)
    return ev, ind


def asignar_parada(madre: Madre, ev):
    """Parada fusionada más cercana (del sentido que sale) a <= RADIO_PARADA_M; None si no hay."""
    p = xy([ev["lat"]], [ev["lon"]])[0]
    mejor, md = None, 1e18
    for i, c in enumerate(madre.paradas):
        if c["dir"] != ev["dir_sale"]:
            continue
        d = float(np.hypot(*(c["xy"] - p)))
        if d < md:
            mejor, md = i, d
    return (mejor, md) if mejor is not None and md <= RADIO_PARADA_M else (None, md)


DEDUP_S = 900.0   # un coche que vuelve a girar en el mismo lugar dentro de este tiempo cuenta una sola «salida»


def dedup(eventos):
    """Une los giros repetidos de un mismo coche en el mismo lugar (jitter de GPS en cabecera, maniobras): 1 por visita."""
    out = []
    ult = {}
    for e in sorted(eventos, key=lambda e: (e["dia"], e["vehiculo"], e["ts_a"])):
        k = (e["dia"], e["vehiculo"])
        p = xy([e["lat"]], [e["lon"]])[0]
        prev = ult.get(k)
        if prev is not None and e["ts_a"] - prev[0] <= DEDUP_S and np.hypot(*(p - prev[1])) <= MAX_SALTO_M:
            ult[k] = (e["ts_a"], p)   # sigue la misma visita
            continue
        ult[k] = (e["ts_a"], p)
        out.append({**e, "x": p[0], "y": p[1]})
    return out


def contar_cerca(eventos, punto_xy, radio, dias):
    """{día: n} de eventos (ya deduplicados) a <= radio del punto."""
    c = {d: 0 for d in dias}
    for e in eventos:
        if np.hypot(e["x"] - punto_xy[0], e["y"] - punto_xy[1]) <= radio:
            c[e["dia"]] += 1
    return c


def resumen_conteo(c, dias, n_coches=None):
    hab = [c[d] for d in dias if es_habil(d)]
    fin = [c[d] for d in dias if not es_habil(d)]
    r = {"giros_hab": float(np.mean(hab)) if hab else np.nan, "pct_dias_hab": 100 * float(np.mean([x > 0 for x in hab])) if hab else np.nan,
         "giros_fin": float(np.mean(fin)) if fin else np.nan, "total": int(sum(c.values())), "max_dia": max(c.values()) if c else 0}
    return r


def cargar_dia(dia, linea, geom="g1p"):
    f = f"prediccion colectivos/data/ml/cache_dias/{dia}/{geom}/{linea}.pkl"
    if not os.path.exists(f):
        return {}
    with open(f, "rb") as fh:
        return pickle.load(fh)


def dias_cache(linea):
    base = "prediccion colectivos/data/ml/cache_dias"
    return sorted(d for d in os.listdir(base) if os.path.exists(f"{base}/{d}/g1p/{linea}.pkl"))


FERIADOS = {"2026-10-12"}


def es_habil(dia):
    import datetime
    d = datetime.date.fromisoformat(dia)
    return d.weekday() < 5 and dia not in FERIADOS
