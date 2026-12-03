"""Vara de la capa 1 (identificacion de recorrido, ARQUITECTURA §5): funciones puras sobre filas (coche, parada, t).

P = probabilidad informada de que el coche pase por la parada (suma de las p de sus candidatos que la tienen por delante);
y = 1 si cruza firme la parada en (t, t + 40 min], 0 si no («ya paso» = 0), NaN no verificable (fuera de la medicion).
Cada metrica devuelve (num, den) por fila: la tasa es sum(num) / sum(den); los intervalos salen de las sumas por cluster
(line, day, stop_id) con `metricas.Boot` (bootstrap linea -> dia -> parada).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M

H40 = 2400.0
# Conjuntos por ETA = ETA del modelo - antiguedad del ping, sin CABA_TS_OFFSET_S (columna `eta0` de replay_e1.py; el piso en 0
# viene de la referencia: max(0, ETA del modelo - antiguedad)). Principal 2-15 min (120 s < ETA <= 900 s), 15-40 min aparte y
# la franja «llegando» (0 <= ETA <= 120 s, incluye el ETA consumido), que se informa aparte y no entra en el fantasma ni en
# el no anunciado titulares.
H2 = 120.0
CONJUNTOS = (("2-15", H2, 900.0), ("15-40", 900.0, H40), ("<2", 0.0, H2))
BANDAS = (("2-3", H2, 180.0), ("3-7", 180.0, 420.0), ("7-15", 420.0, 900.0))

# Causas de la masa de bondi fantasma, sum P * (1 - y), segun el oraculo (recorrido ex post del viaje en curso).
CAUSAS_FANTASMA = (
    ("ya_paso", "no-ramal", "ya paso (cruzo entre su ultimo ping y t)"),
    ("espera", "no-ramal", "coche entre viajes (el recorrido ex post es el del proximo viaje)"),
    ("se_corta", "no-ramal", "el viaje ex post termina antes de llegar a la parada"),
    ("despues_40", "no-ramal", "el viaje llega a la parada despues de 40 min"),
    ("sin_cruce_firme", "no-ramal", "llega a la parada en 40 min sin cruce firme (verdad)"),
    ("no_ramal_otro", "no-ramal", "otro (sin dato de llegada)"),
    ("ramal", "ramal", "el recorrido ex post no sirve la parada (mismo sentido)"),
    ("sentido", "ramal", "el recorrido ex post es del otro sentido"),
    ("atras", "ramal", "el recorrido ex post sirve la parada pero la tiene atras"),
    ("sin_ex_post", "sin ex post", "sin recorrido ex post (pD NaN)"),
)
# Causas de la masa de bondi no anunciado dentro de V, sum (1 - P) * y.
CAUSAS_NO_ANUNCIADO = (
    ("ramal", "ramal", "el recorrido ex post sirve la parada (pD = 1): P < 1 por no saber el ramal"),
    ("oraculo_0", "no-ramal", "el recorrido ex post del ping no la sirve (pD = 0) y pasa igual"),
    ("sin_ex_post", "sin ex post", "sin recorrido ex post (pD NaN)"),
)


def asignar_conjunto(eta) -> np.ndarray:
    """Nombre del conjunto (CONJUNTOS) de cada ETA en segundos; "" si es NaN, negativa o mayor a 40 min.
    (0, 120] -> "<2" (el 0 incluido), (120, 900] -> "2-15", (900, 2400] -> "15-40"."""
    eta = np.asarray(eta, float)
    c = np.full(eta.shape, "", dtype=object)
    for nombre, lo, hi in CONJUNTOS:
        c[((eta > lo) if lo else (eta >= lo)) & (eta <= hi)] = nombre
    return c


def terminos(P, y, mask=None) -> dict:
    """{fantasma, no_anunciado, brier}: (num, den) por fila. Filas con y o P NaN, o fuera de `mask`, no cuentan."""
    P, y = np.asarray(P, float), np.asarray(y, float)
    m = ~np.isnan(P) & ~np.isnan(y)
    if mask is not None:
        m &= np.asarray(mask, bool)
    p, yy = np.where(m, P, 0.0), np.where(m, y, 0.0)
    return {"fantasma": (p * (1 - yy), p), "no_anunciado": ((1 - p) * yy, yy), "brier": M.brier_terms(P, y, m)}


def tasa(t) -> float:
    n, d = t
    d = float(np.sum(d))
    return float(np.sum(n)) / d if d else np.nan


def calibracion(P, y, k: int = 10) -> pd.DataFrame:
    """Diagrama de calibracion: P en k intervalos iguales de [0, 1] (el ultimo cerrado); n, P media y frecuencia de y."""
    P, y = np.asarray(P, float), np.asarray(y, float)
    m = ~np.isnan(P) & ~np.isnan(y)
    b = np.minimum((P[m] * k).astype(int), k - 1)
    rows = []
    for i in range(k):
        s = b == i
        if s.any():
            rows.append({"P": f"{i / k:.1f}-{(i + 1) / k:.1f}", "n": int(s.sum()), "P_media": float(P[m][s].mean()),
                         "y_media": float(y[m][s].mean())})
    return pd.DataFrame(rows)


def causa_fantasma(pD, past, espera, alcanza_s, sentido_ok) -> np.ndarray:
    """Causa (CAUSAS_FANTASMA) de cada fila de V que no pasa. Orden: sin ex post, ya paso, ramal / sentido / atras (pD = 0),
    y para pD = 1: espera, se corta, despues de 40 min, sin cruce firme, otro."""
    pD, alc, sok = np.asarray(pD, float), np.asarray(alcanza_s, float), np.asarray(sentido_ok, float)
    past, espera = np.asarray(past, bool), np.asarray(espera, bool)
    n = len(pD)
    c = np.full(n, "no_ramal_otro", dtype=object)
    uno = pD == 1
    c[uno & ~np.isnan(alc) & (alc <= H40)] = "sin_cruce_firme"
    c[uno & (alc > H40)] = "despues_40"
    c[uno & np.isinf(alc)] = "se_corta"
    c[uno & espera] = "espera"
    cero = pD == 0
    c[cero] = "ramal"
    c[cero & (sok == 0)] = "sentido"
    c[cero & (sok == 1) & ~np.isnan(alc)] = "atras"
    c[past] = "ya_paso"
    c[np.isnan(pD)] = "sin_ex_post"
    return c


def causa_no_anunciado(pD) -> np.ndarray:
    pD = np.asarray(pD, float)
    return np.where(np.isnan(pD), "sin_ex_post", np.where(pD == 1, "ramal", "oraculo_0")).astype(object)


def micro_boot(boot: M.Boot, s: pd.DataFrame, nombre: str, lineas=None):
    """(punto, remuestreos[B]) de la tasa micro (sum num / sum den) con el mismo bootstrap por cluster que `Boot.macro`:
    remuestreo de lineas, y dentro de cada una de dias y paradas (pesos de `boot`, asi las diferencias quedan pareadas)."""
    L = len(boot.lineas)
    bn, bd = np.zeros((boot.B, L)), np.zeros((boot.B, L))
    pn, pdn = np.zeros(L), np.zeros(L)
    por_linea = dict(tuple(s[[nombre + "|n", nombre + "|d"]].groupby(level=0, sort=False)))
    for i, ln in enumerate(boot.lineas):
        g = por_linea.get(ln)
        if g is None or (lineas is not None and ln not in lineas):
            continue
        d, st = boot.dias[ln], boot.paradas[ln]
        di = d.get_indexer(g.index.get_level_values(1))
        si = st.get_indexer(g.index.get_level_values(2))
        N, D = np.zeros((len(d), len(st))), np.zeros((len(d), len(st)))
        np.add.at(N, (di, si), g[nombre + "|n"].to_numpy(float))
        np.add.at(D, (di, si), g[nombre + "|d"].to_numpy(float))
        pn[i], pdn[i] = N.sum(), D.sum()
        bn[:, i] = ((boot.wd[ln] @ N) * boot.ws[ln]).sum(1)
        bd[:, i] = ((boot.wd[ln] @ D) * boot.ws[ln]).sum(1)
    idx = np.flatnonzero(pdn > 0)
    if not len(idx):
        return np.nan, np.full(boot.B, np.nan)
    u = np.random.default_rng([boot.seed, 7, len(idx)]).integers(0, len(idx), (boot.B, len(idx)))
    num = bn[np.arange(boot.B)[:, None], idx[u]].sum(1)
    den = bd[np.arange(boot.B)[:, None], idx[u]].sum(1)
    return float(pn.sum() / pdn.sum()), np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)
