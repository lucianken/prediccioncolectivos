"""Fuentes de P que se ajustan con datos (B, E y las calibradas), siempre en dias distintos del que se mide.

  B     frecuencia observada por celda (grupo x banda de ETA anunciado).
  E     mezcla lambda * prior + (1 - lambda) * 1/n, lambda por linea encogido hacia el global (TAU).
  Xcal  calibracion isotonica de la fuente X dentro de cada celda.
"""
from __future__ import annotations

import numpy as np
from sklearn.isotonic import IsotonicRegression

N_CELDAS = 12          # 3 grupos x 4 bandas
N_BINS = 101           # p redondeada a 0,01
TAU = 50.0             # pseudo suma de (pC - pA)^2 con la que lambda_linea se encoge hacia el global


def cuentas_celda(celda, y):
    """(n, suma y) por celda, sobre filas con celda >= 0 e y valido."""
    m = (celda >= 0) & ~np.isnan(y)
    return np.stack([np.bincount(celda[m], minlength=N_CELDAS), np.bincount(celda[m], weights=y[m], minlength=N_CELDAS)]).astype(float)


def cuentas_iso(celda, p, y):
    """(n, suma y) por (celda, bin de p)."""
    m = (celda >= 0) & ~np.isnan(y) & ~np.isnan(p)
    k = celda[m] * N_BINS + np.round(np.clip(p[m], 0, 1) * (N_BINS - 1)).astype(int)
    L = N_CELDAS * N_BINS
    return np.stack([np.bincount(k, minlength=L), np.bincount(k, weights=y[m], minlength=L)]).astype(float).reshape(2, N_CELDAS, N_BINS)


def frecuencia(cuentas):
    n, s = cuentas
    glob = s.sum() / max(n.sum(), 1)
    return np.where(n > 0, s / np.maximum(n, 1), glob)


def tabla_isotonica(cuentas):
    """cuentas (2, celdas, bins) -> valor calibrado por (celda, bin); monotono creciente en p dentro de la celda."""
    x = np.linspace(0, 1, N_BINS)
    out = np.tile(x, (N_CELDAS, 1))
    for c in range(N_CELDAS):
        n, s = cuentas[0, c], cuentas[1, c]
        m = n > 0
        if not m.any():
            continue
        iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(x[m], s[m] / n[m], sample_weight=n[m])
        out[c] = iso.predict(x)
    return out


def calibrar(tabla, celda, p):
    out = np.full(len(p), np.nan)
    m = (celda >= 0) & ~np.isnan(p)
    out[m] = tabla[celda[m], np.round(np.clip(p[m], 0, 1) * (N_BINS - 1)).astype(int)]
    return out


def terminos_lambda(pa, pc, y, mask):
    """(suma (y - pA)(pC - pA), suma (pC - pA)^2): minimos cuadrados de Brier para la mezcla."""
    m = mask & ~np.isnan(y)
    d = pc[m] - pa[m]
    return float(np.sum((y[m] - pa[m]) * d)), float(np.sum(d * d))


def lambdas(por_linea: dict, tau: float = TAU):
    """{linea: (num, den)} de los dias de ajuste -> ({linea: lambda en [0, 1]}, lambda global)."""
    num = sum(v[0] for v in por_linea.values())
    den = sum(v[1] for v in por_linea.values())
    g = float(np.clip(num / den, 0, 1)) if den > 0 else 0.0
    return {ln: float(np.clip((n + tau * g) / (d + tau), 0, 1)) for ln, (n, d) in por_linea.items()}, g
