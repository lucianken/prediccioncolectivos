"""Comportamiento observable de las features en vivo (vivo.py) y de los modelos (modelo.py).

Lo central: ninguna feature a la hora t depende de pings posteriores a t.
"""
import numpy as np
import pytest
from red.geometria import ShapeIndex

from experiments.ramal_bayes import bayes as B
from experiments.ramal_bayes.v2 import vivo as V

LAT0, LON0 = -34.60, -58.40
DLAT = 1 / 111_320.0
DLON = 1 / (111_320.0 * np.cos(np.radians(LAT0)))


def ll(x, y):
    return [LAT0 + y * DLAT, LON0 + x * DLON]


def recta(p0, p1, paso=50.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    n = max(int(np.hypot(*(p1 - p0)) / paso), 1)
    return [p0 + (p1 - p0) * k / n for k in range(n + 1)]


# Cabecera A en (0, 0): tronco al este 2 km; X sigue al este hasta B (4 km, 0), Y dobla al norte hasta C (2 km, 2 km).
TRONCO = recta((0, 0), (2000, 0))
IDA_X = TRONCO + recta((2000, 0), (4000, 0))[1:]
IDA_Y = TRONCO + recta((2000, 0), (2000, 2000))[1:]


def export():
    def sh(i, r, nom, pts):
        return {"id": i, "short_name": r, "name": f"{r}: {nom}", "points": [c for p in pts for c in ll(*p)]}
    return {"shapes": [sh("x1", "9 X", "A → B", IDA_X), sh("y1", "9 Y", "A → C", IDA_Y),
                       sh("x2", "9 X", "B → A", IDA_X[::-1]), sh("y2", "9 Y", "C → A", IDA_Y[::-1])]}


def linea():
    ex = export()
    idx = {s["id"]: ShapeIndex([tuple(p) for p in np.asarray(s["points"]).reshape(-1, 2)], fast=True) for s in ex["shapes"]}
    return V.Linea(ex, idx)


def viaje_coche():
    """Coche: espera en A, hace A -> B (ramal X), espera en B, vuelve B -> A, espera en A, sale de nuevo por el tronco y dobla a C."""
    pts = [(0, 0)] * 5 + IDA_X[::4] + [(4000, 0)] * 5 + IDA_X[::-1][::4] + [(0, 0)] * 5 + IDA_Y[::4]
    ts = 1_000_000 + 60.0 * np.arange(len(pts))
    lat = np.array([ll(*p)[0] for p in pts]); lon = np.array([ll(*p)[1] for p in pts])
    return ts, lat, lon


def ruido():
    return B.Ruido(w=(0.83, 0.13, 0.04), s=(4.3, 12.1))


def resumen(co, t, cols):
    e = co.estado(t)
    out = dict(e)
    if e["j"] >= 0:
        for H in (600.0, 3600.0):
            S, n, r = co.evidencia(e["j"], t - H, cols)
            out[f"S{H}"] = tuple(np.round(S, 9)); out[f"n{H}"] = n; out[f"r{H}"] = r
        if np.isfinite(e["sal_ts"]):
            S, n, r = co.evidencia(e["j"], e["sal_ts"], cols)
            out["Sdep"] = tuple(np.round(S, 9)); out["ndep"] = n; out["rdep"] = r
    return out


def iguales(a, b):
    assert a.keys() == b.keys()
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and np.isnan(x):
            assert isinstance(y, float) and np.isnan(y), k
        else:
            assert x == y, k


def test_ninguna_feature_usa_pings_posteriores_a_t():
    L = linea()
    ts, lat, lon = viaje_coche()
    cols = [L.col["x1"], L.col["y1"]]
    full = V.Coche(L, ts, lat, lon, ruido())
    rng = np.random.default_rng(0)
    for t in ts[3::7] + 20.0:
        n = int(np.searchsorted(ts, t, side="right"))
        corto = V.Coche(L, ts[:n], lat[:n], lon[:n], ruido())
        # futuro distinto: los pings posteriores a t se mueven al azar a otra parte
        lat2, lon2 = lat.copy(), lon.copy()
        lat2[n:] += rng.normal(0, 0.01, len(ts) - n); lon2[n:] += rng.normal(0, 0.01, len(ts) - n)
        otro = V.Coche(L, ts, lat2, lon2, ruido())
        r = resumen(full, t, cols)
        iguales(r, resumen(corto, t, cols))
        iguales(r, resumen(otro, t, cols))


def test_viaje_anterior_se_etiqueta_en_vivo_y_la_salida_por_el_tronco_no_revela_el_ramal():
    L = linea()
    ts, lat, lon = viaje_coche()
    co = V.Coche(L, ts, lat, lon, ruido())
    cols = [L.col["x1"], L.col["y1"]]
    # recien salido de A por tercera vez, todavia en el tronco (antes de 2000 m): salida desde A, viaje anterior = B -> A (X)
    i_ultima_salida = co.sal_i[-1]
    t = ts[i_ultima_salida + 2] + 1
    e = co.estado(t)
    assert e["sal_cab"] == "A" and e["esp_cab"] is None
    assert e["ant_ramal"] == "9X" and e["ant_origen"] == "B"
    S, n, rev = co.evidencia(e["j"], e["sal_ts"], cols)
    assert rev == "" and n == 3 and S[0] == pytest.approx(S[1])
    # mas tarde, ya en el tramo exclusivo de Y: la regla dura revela Y y la evidencia favorece Y
    t = ts[-6] + 1
    e = co.estado(t)
    assert e["sal_cab"] == "A"
    S, n, rev = co.evidencia(e["j"], e["sal_ts"], cols)
    assert rev == "9Y" and S[1] > S[0]


def test_coche_que_llego_a_la_otra_cabecera_espera_ahi_con_el_viaje_recien_hecho_como_anterior():
    L = linea()
    ts, lat, lon = viaje_coche()
    co = V.Coche(L, ts, lat, lon, ruido())
    # en la espera en B (pings 5 + len(IDA_X[::4]) ... + 5)
    i = 5 + len(IDA_X[::4]) + 2
    e = co.estado(ts[i] + 1)
    assert e["esp_cab"] == "B" and e["sal_cab"] is None and e["cab"] == "B"
    assert e["ant_ramal"] == "9X" and e["ant_origen"] == "A"


# ---------------------------------------------------------------- memoria y modelos (modelo.py)
import pandas as pd  # noqa: E402

from experiments.ramal_bayes.v2 import modelo as MO  # noqa: E402


def salidas_memoria(n=400, seed=0):
    """Salidas de la cabecera A (ramales 9X, 9Y) donde el coche repite el ramal de su viaje anterior el 90 % de las veces."""
    rng = np.random.default_rng(seed)
    prev = rng.choice(["9X", "9Y"], n)
    lab = np.where(rng.random(n) < 0.9, prev, np.where(prev == "9X", "9Y", "9X"))
    det = 10_000.0 + 3600.0 * np.arange(n)
    return pd.DataFrame(dict(day="d", line="9", vid="v", cab="A", det_ts=det, cerca_ts=det - 60, label=lab, ant_ramal=prev,
                             ant_origen="B", ant_fin=det - 600, ant_cerca_ts=det - 3000.0, xp_ramal=prev, xp_origen="B",
                             xp_fin=det - 600))


def test_la_memoria_solo_usa_el_viaje_anterior_si_su_salida_entra_en_el_historial():
    rc = {("9", "A"): ["9X", "9Y"]}
    sal = salidas_memoria()
    P, f = MO.tablas_memoria(sal, 7200, rc)[("9", "A")]
    fi, g = MO.fichas(["9X", "9Y"], ["9X"], ["B"], "A", [600.0], [True])
    assert P[fi[0], 0] > 0.8 and g[0] == 3            # otro sentido, <= 30 min
    # con un historial de 30 min la salida del viaje anterior (50 min antes) no se ve: todo es "sin anterior" = freq
    P30, f30 = MO.tablas_memoria(sal, 1800, rc)[("9", "A")]
    fi30, g30 = MO.fichas(["9X", "9Y"], ["9X"], ["B"], "A", [600.0], [False])
    assert g30[0] == 6 and P30[fi30[0]] == pytest.approx(f30, abs=0.02)
    ll = MO.logloss_memoria(salidas_memoria(seed=1), MO.tablas_memoria(sal, 7200, rc), 7200, rc)
    ll30 = MO.logloss_memoria(salidas_memoria(seed=1), MO.tablas_memoria(sal, 1800, rc), 1800, rc)
    assert ll["logloss_mem"] < ll30["logloss_mem"] == pytest.approx(ll30["logloss_freq"], abs=0.01)


def test_los_modelos_dan_p_por_candidato_con_suma_a_lo_sumo_1_y_cero_en_los_huecos():
    rng = np.random.default_rng(0)
    N, K = 50, 3
    mask = np.ones((N, K), bool); mask[::2, 2] = False
    M = dict(mask=mask, y=rng.integers(-1, 2, N), zcal=rng.normal(size=(N, K)).astype(np.float32), gcal=rng.integers(0, 6, N),
             X=rng.normal(size=(N, K, 16)).astype(np.float32), Z=rng.normal(size=(N, 11)).astype(np.float32),
             linea=np.array(["9"] * N, object), K=K)
    for m in (MO.Cal().fit(M, slice(None)), MO.ML("a").fit(M, slice(None)), MO.ML("c", lam=10.0, lineas=["9"]).fit(M, slice(None))):
        p0, pc = MO.probs(m, M)
        assert np.all(pc[~mask] < 1e-12)
        assert np.allclose(p0 + pc.sum(1), 1.0, atol=1e-5) and np.all(pc.sum(1) <= 1 + 1e-6)
