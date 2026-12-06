"""Evidencia blanda de ramal ping a ping: distancia al shape con sentido de marcha, modelo de ruido GPS y posterior.

Una sola funcion para todas las lineas. Ver INFORME.md.
- `ShapeDir`: shape densificado a 2 m con el rumbo local de cada punto.
- `rumbos`: rumbo de marcha de cada ping (desplazamiento desde el ping anterior del mismo coche; causal).
- `dist_shape`: distancia del ping al shape; con rumbo conocido, al punto mas cercano del shape que va en el mismo sentido
  (si el mas cercano va en sentido contrario, inf = "contramano").
- `Ruido`: densidad de la distancia de un ping a su recorrido verdadero: 2 semi-normales + piso uniforme en [0, RMAX]
  (outliers: un ping malo no mata un ramal). Distancias > RMAX o inf valen como RMAX (solo el piso).
- `posterior`: softmax(log prior + tau * suma de log L).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

PASO_M = 2.0
W_RUMBO_M = 20.0       # peso del rumbo en el arbol 4D: un punto en sentido contrario "queda" a >= 2*W m
MIN_MOV_M = 30.0       # desplazamiento minimo desde el ping anterior para tener rumbo
MAX_DT_S = 180.0       # ping anterior a mas de esto: sin rumbo
RMAX = 500.0


class ShapeDir:
    def __init__(self, xy):
        xy = np.asarray(xy, float)
        seg = np.diff(xy, axis=0)
        L = np.hypot(seg[:, 0], seg[:, 1])
        keep = L > 0
        seg, L, a = seg[keep], L[keep], xy[:-1][keep]
        n = np.maximum(np.ceil(L / PASO_M).astype(int), 1)
        idx = np.repeat(np.arange(len(L)), n)
        frac = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n, n)
        self.pts = a[idx] + seg[idx] * frac[:, None]
        th = np.arctan2(seg[:, 1], seg[:, 0])[idx]
        self.cos, self.sin = np.cos(th), np.sin(th)
        self.tree = cKDTree(self.pts)
        self.tree4 = cKDTree(np.column_stack([self.pts, W_RUMBO_M * self.cos, W_RUMBO_M * self.sin]))


def rumbos(ts, xy, min_mov=MIN_MOV_M, max_dt=MAX_DT_S):
    """(n, 2) vector unitario de marcha de cada ping (desde el anterior); NaN si no se mueve lo suficiente o hay hueco."""
    ts = np.asarray(ts, float); xy = np.asarray(xy, float)
    out = np.full((len(ts), 2), np.nan)
    if len(ts) < 2:
        return out
    d = np.diff(xy, axis=0); L = np.hypot(d[:, 0], d[:, 1]); dt = np.diff(ts)
    ok = (L >= min_mov) & (dt <= max_dt)
    out[1:][ok] = d[ok] / L[ok, None]
    return out


def dist_shape(sh: ShapeDir, xy, rumbo):
    """Distancia (m) de cada ping al shape respetando el sentido: inf si el punto mas cercano en el arbol con rumbo va a contramano."""
    xy = np.asarray(xy, float); rumbo = np.asarray(rumbo, float)
    d = sh.tree.query(xy)[0]
    con = np.isfinite(rumbo[:, 0])
    if con.any():
        q = np.column_stack([xy[con], W_RUMBO_M * rumbo[con]])
        _, j = sh.tree4.query(q)
        dd = np.hypot(*(xy[con] - sh.pts[j]).T)
        contra = (rumbo[con, 0] * sh.cos[j] + rumbo[con, 1] * sh.sin[j]) < 0
        d[con] = np.where(contra, np.inf, dd)
    return d


def _hn_logpdf(d, s):
    return np.log(2.0) - 0.5 * np.log(2 * np.pi) - np.log(s) - 0.5 * (d / s) ** 2


class Ruido:
    """Mezcla 2 semi-normales + uniforme [0, RMAX] para la distancia ping -> recorrido verdadero."""

    def __init__(self, w=(0.8, 0.15, 0.05), s=(4.0, 15.0), rmax=RMAX):
        self.w = np.asarray(w, float); self.s = np.asarray(s, float); self.rmax = rmax

    def _comp(self, d):
        d = np.minimum(np.where(np.isfinite(d), d, self.rmax), self.rmax)
        return np.column_stack([np.log(self.w[0]) + _hn_logpdf(d, self.s[0]), np.log(self.w[1]) + _hn_logpdf(d, self.s[1]),
                                np.full(len(d), np.log(self.w[2]) - np.log(self.rmax))])

    def logpdf(self, d):
        d = np.asarray(d, float)
        c = self._comp(d.ravel())
        return np.logaddexp.reduce(c, axis=1).reshape(d.shape)

    def fit(self, d, iters=200, tol=1e-7):
        d = np.asarray(d, float)
        dd = np.minimum(np.where(np.isfinite(d), d, self.rmax), self.rmax)
        prev = -np.inf
        for _ in range(iters):
            c = self._comp(dd)
            lse = np.logaddexp.reduce(c, axis=1)
            r = np.exp(c - lse[:, None])
            self.w = np.clip(r.mean(0), 1e-6, None); self.w /= self.w.sum()
            for k in range(2):
                self.s[k] = max(np.sqrt((r[:, k] * dd ** 2).sum() / max(r[:, k].sum(), 1e-12)), 0.5)
            ll = lse.mean()
            if ll - prev < tol:
                break
            prev = ll
        o = np.argsort(self.s)
        self.s = self.s[o]; self.w = np.concatenate([self.w[:2][o], self.w[2:]])
        return self


def posterior(log_prior, S, tau=1.0):
    """Softmax por fila de log_prior + tau * S (S = suma de log L por ramal)."""
    z = np.asarray(log_prior, float) + tau * np.asarray(S, float)
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)
