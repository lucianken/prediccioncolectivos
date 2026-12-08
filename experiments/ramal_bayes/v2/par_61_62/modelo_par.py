"""F2-par: la forma y los parametros globales de F2-cal (`../salidas/ajuste.json`: T por grupo, pi, tau = 0,2, peso 1 de la
memoria, H = 4 h, Hev = 1 h) con las tablas de datos del par ajustadas en sus dias fit (2026-07-20 -> 09-14):
- freq: viajes ex post por recorrido del par (coche unido por patente);
- memoria: P(ramal | ficha) por cabecera multi-ramal del par (`../modelo.tablas_memoria`, misma forma), con salidas del coche
  unido por patente y viaje anterior en vivo (`features.salidas`);
- prior token de la etapa 1: no hay para el par (sus tablas son por linea); el prior es revelado (regla dura desde la salida sobre
  los recorridos que salen de esa cabecera) > freq. Grupos de T: revelado / freq x con / sin memoria.
Coche detenido en cabecera C: candidatos = los recorridos compatibles que salen de C (si no hay, los compatibles), sin evidencia.
- F2-par0: p = (1 - pi) softmax(z / T_g) para todos.
- F2-par:  igual, salvo el coche detenido: p = P(sale en <= N | ...) softmax(z / T_g), N = 40 min - ETA del modelo (`salida.py`).
"""
from __future__ import annotations

import glob
import json

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2 import modelo as MO
from experiments.ramal_bayes.v2.par_61_62 import comun_par as CP
from experiments.ramal_bayes.v2.par_61_62 import features as FE
from experiments.ramal_bayes.v2.par_61_62.salida import Salida

PSEUDO = "+".join(CP.PAR)
HORIZONTE_S = 2400.0


def leer(tipo, dias):
    fs = [FE.FEAT / f"{d}.{tipo}.parquet" for d in dias]
    return pd.concat([pd.read_parquet(f) for f in fs if f.exists()], ignore_index=True)


class Par:
    def __init__(self):
        a = json.load(open(CP.HERE.parent / "salidas/ajuste.json", encoding="utf8"))
        self.logT = np.asarray(a["parametros"]["F2-cal"]["logT"], float)
        self.pi = 1.0 / (1.0 + np.exp(-a["parametros"]["F2-cal"]["lpi"]))
        self.geo = FE.pseudo_linea()
        g = self.geo
        self.rc = {(PSEUDO, c): r for c, r in g.ramales_cab.items() if len(r) >= 2}
        sal = leer("sal", CP.FIT)
        self.mem = MO.tablas_memoria(sal, FE.H, self.rc)
        tr = leer("trips", CP.FIT)
        self.freq = tr.sid.astype(str).value_counts().to_dict()
        self.salida = Salida().fit(leer("esp", CP.FIT))
        self.n_sal, self.n_trips = len(sal), len(tr)

    def p_consulta(self, q: dict):
        """(cands, p por cand sin la masa externa, masa externa) para F2-par0 y el detenido (para F2-par se reescala afuera)."""
        g, t = self.geo, float(q["t"])
        comp = q["comp"].split(",")
        S = np.array([float(x) for x in q["S"].split(",")])
        det = q["det_cab"] is not None
        cab = q["cab"]
        if det:
            keep = [i for i, c in enumerate(comp) if g.origen[c] == q["det_cab"]] or list(range(len(comp)))
            comp, S = [comp[i] for i in keep], np.zeros(len(keep))
        rams = [g.ramal[c] for c in comp]
        if len(set(rams)) <= 1:
            return comp, np.full(len(comp), 1.0 / len(comp)), det
        sal_vis = q["sal_ts"] == q["sal_ts"] and q["sal_cerca_ts"] >= t - FE.H
        esp_vis = q["esp_cab"] is not None and (det or q["ant_cerca_ts"] >= t - FE.H)
        if esp_vis:
            S = np.zeros(len(comp))
        orig = {g.origen[c] for c in comp}
        todos = next(iter(orig)) if len(orig) == 1 else ""
        # prior
        rev = q["rev"] if (sal_vis and todos == q["sal_cab"]) else ""
        if rev and rev in rams:
            cnt = rams.count(rev)
            lp = np.log(np.where(np.array(rams) == rev, 1.0 / cnt, MO.EPS))
            tipo = 0
        else:
            fr = np.array([self.freq.get(c, 0) + 1.0 for c in comp])
            lp = np.log(fr / fr.sum())
            tipo = 2
        # memoria
        mem = np.zeros(len(comp))
        tiene = False
        if (sal_vis or esp_vis) and todos == cab and (PSEUDO, cab) in self.mem:
            P, f = self.mem[(PSEUDO, cab)]
            rc = self.rc[(PSEUDO, cab)]
            ant_vis = q["ant_ramal"] is not None and q["ant_cerca_ts"] >= t - FE.H
            gap = (q["sal_ts"] if sal_vis else t) - (q["ant_fin"] if q["ant_fin"] == q["ant_fin"] else t)
            fi, _ = MO.fichas(rc, np.array([q["ant_ramal"]], object), np.array([q["ant_origen"]], object), cab,
                              np.array([gap]), np.array([ant_vis]))
            m = {r: i for i, r in enumerate(rc)}
            for i, r in enumerate(rams):
                if r in m:
                    mem[i] = np.log(P[fi[0], m[r]]) - np.log(f[m[r]])
            tiene = True
        z = lp + MO.W_MEM * mem + MO.TAU * S
        T = np.exp(self.logT[tipo * 2 + int(tiene)])
        zz = z / T
        p = np.exp(zz - zz.max())
        return comp, p / p.sum(), det


def aplicar(par: Par, filas: pd.DataFrame, q: pd.DataFrame, A1: np.ndarray):
    """p de pasar por fila para F2-par0 y F2-par (filas sin consulta o con ping > 10 min: A1). Devuelve tambien P(sale) y la
    marca de coche detenido por fila."""
    res = {}
    for r in q.to_dict("records"):
        if r["t"] - r["ts_j"] > FE.MAX_EDAD_S:
            continue
        res[(r["plate"], int(r["t"]))] = (par.p_consulta(r), r)
    n = len(filas)
    p0, p1, ps, det = A1.copy(), A1.copy(), np.full(n, np.nan), np.zeros(n, bool)
    eta = np.clip(filas.eta0.to_numpy(float), 0, None)       # eta0 ya es desde t (ETA del modelo - antiguedad)
    N = np.clip(HORIZONTE_S - eta, 0, None)
    idx_det, rec_det = [], []
    for i, (pl, t, pas) in enumerate(zip(filas.plate, filas.t.astype(int), filas.pasan)):
        x = res.get((pl, t))
        if x is None or np.isnan(A1[i]):
            continue
        (comp, p, d), r = x
        pa = set(pas.split(",")) if pas else set()
        s = float(sum(pi for c, pi in zip(comp, p) if c in pa))
        unico = len({par.geo.ramal[c] for c in comp}) <= 1
        p0[i] = s if unico and not d else (1 - par.pi) * s
        p1[i] = p0[i]
        if d:
            det[i] = True
            idx_det.append(i)
            rec_det.append(dict(cab=r["det_cab"], parado_s=r["parado_s"], hora=FE.hora_local(t),
                                prev=r["ant_ramal"] if (r["ant_ramal"] is not None and r["ant_cerca_ts"] >= t - FE.H) else "sin"))
            p1[i] = s
    if idx_det:
        ix = np.array(idx_det)
        ps[ix] = par.salida.p(pd.DataFrame(rec_det), N[ix])
        p1[ix] = ps[ix] * p1[ix]
    return p0, p1, ps, det
