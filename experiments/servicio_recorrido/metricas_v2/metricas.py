"""Metricas v2 (PLAN_METRICAS.md, secciones B y E0): funciones puras sobre filas (coche, parada, t).

Columnas que usan: listed, visible, eta0 (ETA anunciado en hora comun, s), tp (s hasta el paso real, NaN sin cruce firme en
40 min), past (cruzo entre su ultimo ping y t) y la no verificabilidad: `unv_s` (s hasta el hueco de GPS que encierra la
parada) o, en las corridas viejas, `unv` (bool). `legado(veh)` traduce un rows_veh de `prediccion.replay`.
Una consulta es (line, day, stop_id, t). Cada metrica devuelve (num, den) por fila: la tasa es sum(num)/sum(den), y los
intervalos salen de las sumas por cluster (line, day, stop_id) con `Boot`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

H40, W10, CHAMFER_C = 2400.0, 600.0, 600.0
INF = float("inf")
KEY = ["line", "day", "stop_id"]
BANDAS = ((0.0, 180.0, "0-3"), (180.0, 420.0, "3-7"), (420.0, 900.0, "7-15"), (900.0, H40, "15-40"))
GRUPOS = ("seguro", "puede_venir", "provisional")
EPS_LL = 1e-3


def legado(veh: pd.DataFrame) -> pd.DataFrame:
    """rows_veh de prediccion.replay (eta0_s, tp2_s, unv bool) -> columnas de este modulo. No hay V: solo `listed`."""
    return veh.rename(columns={"eta0_s": "eta0", "tp2_s": "tp"})


def _b(df, c):
    return df[c].to_numpy(bool)


def _f(df, c):
    return df[c].to_numpy(float)


def pasa(df, H=H40):
    return _f(df, "tp") <= H


def no_verificable(df, H=H40):
    """Sin paso dentro de H y con un hueco de GPS que encierra la parada antes de H."""
    if "unv_s" in df.columns:
        u = _f(df, "unv_s") < H
    else:
        u = _b(df, "unv")
    return u & ~pasa(df, H)


def verdad(df, H=H40, nv="excluir", past="error") -> np.ndarray:
    """y por fila: 1 pasa en (t, t+H], 0 no, NaN fuera de la evaluacion.
    nv: excluir | 1 | 0. past: "error" (el que ya paso y no vuelve cuenta como y=0) | "fuera" (se excluyen los que ya pasaron)."""
    y = pasa(df, H).astype(float)
    u = no_verificable(df, H)
    y[u] = np.nan if nv == "excluir" else float(nv)
    if past == "fuera":
        y[_b(df, "past")] = np.nan
    elif past != "error":
        raise ValueError(past)
    return y


def brier_terms(p, y, mask=None):
    p, y = np.asarray(p, float), np.asarray(y, float)
    m = ~np.isnan(y) & ~np.isnan(p)
    if mask is not None:
        m &= mask
    return np.where(m, (p - np.where(m, y, 0.0)) ** 2, 0.0), m.astype(float)


def logloss_terms(p, y, mask=None):
    p, y = np.asarray(p, float), np.asarray(y, float)
    m = ~np.isnan(y) & ~np.isnan(p)
    if mask is not None:
        m &= mask
    q = np.clip(np.where(m, p, 0.5), EPS_LL, 1 - EPS_LL)
    yy = np.where(m, y, 0.0)
    return np.where(m, -(yy * np.log(q) + (1 - yy) * np.log(1 - q)), 0.0), m.astype(float)


def _acierto(df, delta, H):
    h = pasa(df, H)
    if np.isfinite(delta):
        h = h & (np.abs(_f(df, "tp") - _f(df, "eta0")) <= delta)
    return h


def _den_prec(df, A, delta, H, nv, past):
    """Denominador y aciertos de precision. past: "hoy" (como metrics.false_alarms: el que ya paso no es falla con delta = inf
    y sale del denominador con delta finito), "error" (es falla), "fuera" (se excluyen todos los que ya pasaron)."""
    den = np.asarray(A, bool) & ~(_f(df, "eta0") > H)
    u = no_verificable(df, H)
    hit = _acierto(df, delta, H)
    if nv == "excluir":
        den &= ~u
    elif nv == "1":
        hit = hit | u
    elif nv != "0":
        raise ValueError(nv)
    ya = _b(df, "past") & ~pasa(df, H)
    if past == "hoy":
        if np.isfinite(delta):
            den &= ~ya
        else:
            hit = hit | ya
    elif past == "fuera":
        den &= ~_b(df, "past")
    elif past != "error":
        raise ValueError(past)
    return den, hit


def prec_terms(df, A, delta=INF, H=H40, nv="excluir", past="hoy"):
    """Prec(delta): de los coches anunciados (A, ETA <= H), cuantos pasan con |paso - ETA| <= delta."""
    den, hit = _den_prec(df, A, delta, H, nv, past)
    return (den & hit).astype(float), den.astype(float)


def _den_cob(df, W, past):
    den = _b(df, "visible") & (_f(df, "tp") <= W)
    if past == "fuera":
        den &= ~_b(df, "past")
    return den


def cob_terms(df, A, delta=INF, W=W10, past="hoy"):
    """Cob(delta): de los pasos reales en (t, t+W] de coches con ping vigente, cuantos estan anunciados (A) con
    |paso - ETA| <= delta."""
    den = _den_cob(df, W, past)
    num = den & np.asarray(A, bool)
    if np.isfinite(delta):
        num &= np.abs(_f(df, "tp") - _f(df, "eta0")) <= delta
    return num.astype(float), den.astype(float)


def soft_prec_terms(df, p, A, delta=INF, H=H40, nv="excluir", past="error"):
    """Precision ponderada por p: sum(p * acierto) / sum(p) sobre A."""
    den, hit = _den_prec(df, A, delta, H, nv, past)
    w = np.where(den, np.nan_to_num(np.asarray(p, float)), 0.0)
    return w * hit, w


def soft_cob_terms(df, p, A, delta=INF, W=W10, past="error"):
    """Cobertura ponderada por p: masa de probabilidad puesta sobre cada paso real (0 si no esta en A)."""
    num, den = cob_terms(df, A, delta, W, past)
    return num * np.nan_to_num(np.asarray(p, float)), den


def _mas_cercano(consultas: pd.DataFrame, objetivos: pd.DataFrame, C: float) -> np.ndarray:
    """consultas (q, x, i) y objetivos (q, y): |x - y| minimo dentro de la misma q, con tope C (C si no hay objetivos)."""
    out = np.full(len(consultas), C)
    if len(consultas) and len(objetivos):
        a = consultas.assign(_o=np.arange(len(consultas))).sort_values("x")
        b = objetivos.sort_values("y")
        m = pd.merge_asof(a, b, left_on="x", right_on="y", by="q", direction="nearest")
        d = (m.x - m.y).abs().to_numpy(float)
        out[m._o.to_numpy()] = np.where(np.isnan(d), C, np.minimum(d, C))
    return out


def chamfer_terms(df, A, H=H40, W=W10, C=CHAMFER_C):
    """Sin identidad. Devuelve ((num, den) anunciado->paso mas cercano de la consulta, (num, den) paso real -> ETA anunciado
    mas cercano), con tope C. Mismas exclusiones que Prec (past "hoy") y Cob."""
    A = np.asarray(A, bool)
    q = df.groupby(["line", "day", "stop_id", "t"], sort=False).ngroup().to_numpy()
    tp, eta = _f(df, "tp"), _f(df, "eta0")
    n = len(df)
    ya = _b(df, "past") & ~pasa(df, H)
    anun = A & ~(eta > H) & ~np.isnan(eta) & ~no_verificable(df, H) & ~ya
    pasos = pasa(df, H)
    n1 = np.zeros(n)
    i = np.flatnonzero(anun)
    n1[i] = _mas_cercano(pd.DataFrame({"q": q[i], "x": eta[i].astype(float)}),
                         pd.DataFrame({"q": q[pasos], "y": tp[pasos].astype(float)}), C)
    real = _den_cob(df, W, "hoy")
    n2 = np.zeros(n)
    j = np.flatnonzero(real)
    obj = A & ~np.isnan(eta)
    n2[j] = _mas_cercano(pd.DataFrame({"q": q[j], "x": tp[j].astype(float)}),
                         pd.DataFrame({"q": q[obj], "y": eta[obj].astype(float)}), C)
    return (n1, anun.astype(float)), (n2, real.astype(float))


def banda_idx(eta0) -> np.ndarray:
    """Indice de banda de ETA anunciado (BANDAS); -1 sin ETA o por encima de 40 min."""
    e = np.asarray(eta0, float)
    out = np.full(len(e), -1, np.int8)
    for k, (lo, hi, _) in enumerate(BANDAS):
        out[(e >= lo) & ((e < hi) | ((hi == H40) & (e <= hi)))] = k
    return out


def sumas(df: pd.DataFrame, terms: dict) -> pd.DataFrame:
    """terms: {nombre: (num, den)} por fila -> sumas por cluster (line, day, stop_id): columnas nombre|n y nombre|d."""
    cols = {}
    for k, (n, d) in terms.items():
        cols[k + "|n"], cols[k + "|d"] = n, d
    x = pd.DataFrame(cols, index=df.index)
    return x.groupby([df[c] for c in KEY], sort=False).sum()


class Boot:
    """Estimador macro (cada linea pesa igual; dentro de la linea cada parada pesa igual, juntando sus dias) y bootstrap por
    cluster linea -> dia -> parada. Los mismos remuestreos sirven para todas las metricas: las diferencias son pareadas."""

    def __init__(self, claves: pd.MultiIndex, B: int = 1000, seed: int = 0):
        k = claves.to_frame(index=False).drop_duplicates()
        self.B, self.seed = B, seed
        self.lineas = sorted(k.line.unique(), key=lambda x: (len(str(x)), str(x)))
        rng = np.random.default_rng(seed)
        self.dias, self.paradas, self.wd, self.ws = {}, {}, {}, {}
        for ln in self.lineas:
            g = k[k.line == ln]
            d, s = pd.Index(sorted(g.day.unique())), pd.Index(sorted(g.stop_id.unique()))
            self.dias[ln], self.paradas[ln] = d, s
            self.wd[ln] = rng.multinomial(len(d), np.full(len(d), 1 / len(d)), size=B).astype(float)
            self.ws[ln] = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=B).astype(float)

    def lineas_valores(self, s: pd.DataFrame, nombre: str):
        """(punto[L], remuestreos[B, L]) del valor por linea de la metrica `nombre` de una tabla de `sumas`."""
        L = len(self.lineas)
        punto, draws = np.full(L, np.nan), np.full((self.B, L), np.nan)
        por_linea = dict(tuple(s[[nombre + "|n", nombre + "|d"]].groupby(level=0, sort=False)))
        for i, ln in enumerate(self.lineas):
            g = por_linea.get(ln)
            if g is None:
                continue
            d, st = self.dias[ln], self.paradas[ln]
            di = d.get_indexer(g.index.get_level_values(1))
            si = st.get_indexer(g.index.get_level_values(2))
            N, D = np.zeros((len(d), len(st))), np.zeros((len(d), len(st)))
            np.add.at(N, (di, si), g[nombre + "|n"].to_numpy(float))
            np.add.at(D, (di, si), g[nombre + "|d"].to_numpy(float))
            n, dd = N.sum(0), D.sum(0)
            ok = dd > 0
            if not ok.any():
                continue
            punto[i] = np.mean(n[ok] / dd[ok])
            bn, bd = self.wd[ln] @ N, self.wd[ln] @ D
            w = np.where(bd > 0, self.ws[ln], 0.0)
            r = bn / np.where(bd > 0, bd, 1.0)
            tot = w.sum(1)
            draws[:, i] = np.where(tot > 0, (w * r).sum(1) / np.where(tot > 0, tot, 1.0), np.nan)
        return punto, draws

    def macro(self, s: pd.DataFrame, nombre: str, lineas=None):
        """(punto, remuestreos[B]) del promedio entre lineas (todas o el subconjunto `lineas`)."""
        punto, draws = self.lineas_valores(s, nombre)
        sel = np.array([lineas is None or ln in lineas for ln in self.lineas]) & ~np.isnan(punto)
        idx = np.flatnonzero(sel)
        if not len(idx):
            return np.nan, np.full(self.B, np.nan)
        u = np.random.default_rng([self.seed, len(idx), int(idx.sum())]).integers(0, len(idx), (self.B, len(idx)))
        v = draws[np.arange(self.B)[:, None], idx[u]]
        ok = ~np.isnan(v)
        return float(punto[idx].mean()), np.where(ok, v, 0).sum(1) / np.maximum(ok.sum(1), 1)


def ic(draws, q=(2.5, 97.5)):
    d = draws[~np.isnan(draws)]
    return (np.nan, np.nan) if not len(d) else tuple(float(x) for x in np.percentile(d, q))


def con_ic(punto, draws, k=1.0, nd=4, signo=False):
    lo, hi = ic(draws)
    f = f"{{:{'+' if signo else ''}.{nd}f}}"
    return f"{f.format(k * punto)} [{f.format(k * lo)}, {f.format(k * hi)}]"


def micro(s: pd.DataFrame, nombre: str) -> float:
    n, d = s[nombre + "|n"].sum(), s[nombre + "|d"].sum()
    return float(n / d) if d else np.nan


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{x:.4g}" if isinstance(x, float) else str(x) for x in r) + " |")
    return "\n".join(out)


class HistError:
    """M2: error de ETA (paso - anunciado) de los que pasan, por banda de ETA anunciada; cuantiles desde histograma de 1 s."""

    LIM = 3000

    def __init__(self):
        self.h: dict = {}

    def sumar(self, clave: str, e: np.ndarray):
        h = np.bincount(np.clip(np.round(e).astype(int), -self.LIM, self.LIM) + self.LIM, minlength=2 * self.LIM + 1)
        self.h[clave] = self.h.get(clave, 0) + h

    def resumen(self, clave: str) -> dict:
        h = self.h.get(clave)
        if h is None or h.sum() == 0:
            return {"n": 0}
        x = np.arange(-self.LIM, self.LIM + 1)
        n = h.sum()

        def q(v, w, p):
            return float(v[np.searchsorted(np.cumsum(w), p * w.sum())])

        a = np.zeros(self.LIM + 1)
        np.add.at(a, np.abs(x), h)
        return {"n": int(n), "MAE_s": float((np.abs(x) * h).sum() / n), "P50_abs_s": q(np.arange(self.LIM + 1), a, 0.5),
                "P90_abs_s": q(np.arange(self.LIM + 1), a, 0.9), "sesgo_s": float((x * h).sum() / n),
                "antes_60_%": float(100 * h[x < -60].sum() / n), "despues_60_%": float(100 * h[x > 60].sum() / n),
                "espera_extra_s": float((np.clip(x, 0, None) * h).sum() / n)}
