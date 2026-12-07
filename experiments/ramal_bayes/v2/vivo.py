"""Features en vivo de un coche a la hora t, solo con sus pings <= t (historial del servidor). Ver INFORME.md.

Todo es causal por construccion: `Coche` precalcula cosas por ping que dependen solo de ese ping y de los anteriores
(salidas de cabecera, compatibilidad, log-verosimilitud acumulada); `Coche.estado(t)` y `Coche.evidencia(t, ...)` leen solo
los pings con ts <= t. El test `test_v2.py` verifica que cambiar o agregar pings posteriores a t no cambia nada.

- Cabeceras: todos los origenes de shapes del export (como la etapa 1, pero tambien las de un solo ramal), centro = media del
  primer punto de sus shapes.
- Salida: detector de la etapa 1 (`causal/eventos.py: detect`), devolviendo ademas el ping "cerca" que la habilita (el historial
  tiene que contenerlo para detectarla).
- Viaje anterior en vivo: pings entre la salida anterior y la actual ([i_{k-1}, i_k)); si desde la ultima salida el coche llego a
  otra cabecera (ping a <= R_IN), el viaje anterior es [i_k, llegada] y el coche esta esperando en esa cabecera. Etiqueta = la regla
  del ex post (`prediccion.v2.day.geometry_for_trip`, geo3: menor error perpendicular mediano entre los recorridos compatibles)
  aplicada solo a esos pings, que estan todos antes de t.
- Evidencia: suma de log L por shape (ruido de `../ajuste.json`, con sentido de marcha) sobre una ventana; regla dura: ultimo ping
  de la ventana cuyos shapes compatibles (perp <= 45 m y <= minimo de la linea + 20 m) entre los candidatos son de un solo ramal.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from experiments.ramal_bayes import bayes as B
from experiments.ramal_bayes.capa1 import fuente_f as F

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments/prior_ramal_cabecera/causal"))
import eventos as EV  # noqa: E402

R_IN, R_OUT, FAR_M, GAP_MAX_S, LOOKBACK_S = EV.R_IN, EV.R_OUT, EV.FAR_M, EV.GAP_MAX_S, EV.LOOKBACK_S
TOL_M, MARGIN_M = EV.TOL_M, EV.MARGIN_M


class Linea(F.GeoLinea):
    """Geometria de la linea (export G1) + cabeceras (todas) + indices para la etiqueta geo3."""

    def __init__(self, export_line_json: dict, line_indices: dict | None = None):
        super().__init__(export_line_json)
        sh = export_line_json["shapes"]
        first = {}
        for s in sh:
            p = np.asarray(s["points"], float).reshape(-1, 2)
            first.setdefault(self.origen[str(s["id"])], []).append(self.xy(p[:1, 0], p[:1, 1])[0])
        self.cabs = sorted(first)
        self.centro = np.array([np.mean(first[c], axis=0) for c in self.cabs])
        self.ramales_cab = {c: sorted({self.ramal[i] for i in self.ids if self.origen[i] == c}) for c in self.cabs}
        self.multi = {c for c, r in self.ramales_cab.items() if len(r) >= 2}
        self.idx = line_indices or {}
        self.ramal_ids = sorted(set(self.ramal.values()))


def detectar(ts, dist):
    """Salidas (cabecera k, ping i, ping cerca j) con la regla de la etapa 1, para todas las cabeceras. dist: (n, n_cab)."""
    out = []
    for k in range(dist.shape[1]):
        d = dist[:, k]
        near = np.flatnonzero(d <= R_IN)
        if not len(near):
            continue
        cand = np.flatnonzero((d[:-1] <= R_OUT) & (d[1:] > R_OUT) & (ts[1:] - ts[:-1] <= GAP_MAX_S) & (d[1:] <= FAR_M)) + 1
        last_i = -1
        for i in cand:
            q = np.searchsorted(near, i) - 1
            if q < 0:
                continue
            j = near[q]
            if j <= last_i or ts[i] - ts[j] > LOOKBACK_S:
                continue
            out.append((k, int(i), int(j)))
            last_i = int(i)
    out.sort(key=lambda e: e[1])
    return out


class Coche:
    def __init__(self, linea: Linea, ts, lat, lon, ruido):
        self.L = linea
        self.ts = np.asarray(ts, float)
        self.lat = np.asarray(lat, float)
        self.lon = np.asarray(lon, float)
        xy = linea.xy(self.lat, self.lon)
        self.dist = np.column_stack([np.hypot(xy[:, 0] - c[0], xy[:, 1] - c[1]) for c in linea.centro])
        self.sal = detectar(self.ts, self.dist)
        self.sal_i = np.array([s[1] for s in self.sal], int)
        rb = B.rumbos(self.ts, xy)
        dd = np.column_stack([B.dist_shape(s, xy, rb) for s in linea.dir])
        L = ruido.logpdf(dd)
        self.cum = np.vstack([np.zeros((1, L.shape[1])), np.cumsum(L, axis=0)])
        dp = np.column_stack([s.tree.query(xy)[0] for s in linea.dir])
        lim = np.minimum(TOL_M, dp.min(axis=1) + MARGIN_M)
        self.compat = dp <= lim[:, None]
        self._etq = {}

    # -- etiqueta de un tramo de pings ya pasados (regla del ex post, solo esos pings)
    def etiqueta(self, i0: int, i1: int):
        """(shape_id, ramal, origen) del tramo de pings [i0, i1] con geometry_for_trip (geo3); None si no hay pings o indices."""
        key = (i0, i1)
        if key not in self._etq:
            r = None
            if i1 >= i0 and self.L.idx:
                from prediccion.v2.day import geometry_for_trip
                pts = [SimpleNamespace(lat=float(a), lon=float(b)) for a, b in zip(self.lat[i0:i1 + 1], self.lon[i0:i1 + 1])]
                g = geometry_for_trip(SimpleNamespace(points=pts), self.L.idx, assign="geo3")
                if g is not None and g["shape_id"] in self.L.ramal:
                    s = g["shape_id"]
                    r = (s, self.L.ramal[s], self.L.origen[s])
            self._etq[key] = r
        return self._etq[key]

    def ultimo(self, t):
        return int(np.searchsorted(self.ts, t, side="right")) - 1

    def _llegada(self, i_desde: int, j_hasta: int, cab_excluida: int):
        """Primer ping en (i_desde, j_hasta] a <= R_IN de una cabecera distinta de cab_excluida: (indice, cabecera) o None."""
        if j_hasta <= i_desde:
            return None
        d = self.dist[i_desde + 1:j_hasta + 1].copy()
        d[:, cab_excluida] = np.inf
        m = np.flatnonzero((d <= R_IN).any(axis=1))
        if not len(m):
            return None
        r = int(m[0])
        return i_desde + 1 + r, int(np.argmin(d[r]))

    def estado(self, t):
        """Estado del coche a la hora t (solo pings <= t). Claves:
        j, ts_j; sal_cab, sal_ts, sal_cerca_ts (salida en curso; None si no hay o si ya llego a otra cabecera);
        esp_cab (cabecera donde espera tras llegar, o None), cab (cabecera para el prior/memoria: la de la salida o la de espera);
        ant_sid, ant_ramal, ant_origen, ant_fin, ant_cerca_ts (viaje anterior en vivo; ant_cerca_ts = ping que habilito su salida)."""
        j = self.ultimo(t)
        e = dict(j=j, ts_j=float(self.ts[j]) if j >= 0 else np.nan, sal_cab=None, sal_ts=np.nan, sal_cerca_ts=np.nan,
                 esp_cab=None, cab=None, ant_sid=None, ant_ramal=None, ant_origen=None, ant_fin=np.nan, ant_cerca_ts=np.nan)
        if j < 0:
            return e
        k = int(np.searchsorted(self.sal_i, j, side="right")) - 1
        if k < 0:
            return e
        ck, ik, jk = self.sal[k]
        lleg = self._llegada(ik, j, ck)
        if lleg is not None:
            m, c = lleg
            et = self.etiqueta(ik, m)
            e.update(esp_cab=self.L.cabs[c], cab=self.L.cabs[c], ant_fin=float(self.ts[m]), ant_cerca_ts=float(self.ts[jk]))
            if et:
                e.update(ant_sid=et[0], ant_ramal=et[1], ant_origen=et[2])
            return e
        e.update(sal_cab=self.L.cabs[ck], sal_ts=float(self.ts[ik]), sal_cerca_ts=float(self.ts[jk]), cab=self.L.cabs[ck])
        if k >= 1:
            cp, ip, jp = self.sal[k - 1]
            lleg = self._llegada(ip, ik - 1, cp)
            fin = lleg[0] if lleg is not None else ik - 1
            et = self.etiqueta(ip, fin)
            e.update(ant_fin=float(self.ts[fin]), ant_cerca_ts=float(self.ts[jp]))
            if et:
                e.update(ant_sid=et[0], ant_ramal=et[1], ant_origen=et[2])
        return e

    def evidencia(self, j: int, desde_ts: float, cols):
        """(S por candidato, n pings, ramal revelado por la regla dura o '') sobre los pings [desde_ts, ts_j]."""
        i0 = int(np.searchsorted(self.ts, desde_ts, side="left"))
        i0 = min(i0, j + 1)
        S = self.cum[j + 1, cols] - self.cum[i0, cols]
        n = j + 1 - i0
        rev = ""
        if n > 0:
            C = self.compat[i0:j + 1][:, cols]
            rams = [self.L.ramal[self.L.ids[c]] for c in cols]
            u = sorted(set(rams))
            oh = np.array([[r == x for x in u] for r in rams], float)
            nr = (C.astype(float) @ oh > 0).sum(axis=1)
            ok = np.flatnonzero(nr == 1)
            if len(ok):
                row = C[ok[-1]].astype(float) @ oh
                rev = u[int(np.argmax(row))]
        return S, n, rev
