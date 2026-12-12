"""Relevamiento de ramales faltantes, paso 1: por día y línea, viajes ex post, tramos fuera de recorrido y coches.

Entrada: la caché de días de `experiments/ramal_bayes/v2_10d/cache_dias.py` (`data/ml/cache_dias/{día}/g1p/{línea}.pkl`):
pings completos por coche y viajes ex post de `prediccion.replay.run.load_day` (segmentador geo2 + geo3) con los recorridos
vigentes en el período (G1 + 34A, `data/ml/recorridos/g1_mas_propios/line_shapes`). Los recorridos posteriores (G2 =
proyectoconsola 087d276; «actual» = `proyectoconsola/data/line_shapes`, G3 + 34A) se usan solo para saber si un tramo fuera de
G1 + 34A quedó cubierto después (cambio de recorrido o carga tardía).

Salidas en `data/ml/relevamiento/dias/` (fuera de git), una por día:
- `{día}_viajes.parquet`: un registro por viaje ex post (línea, coche, t0, t1, recorrido o "" si geo3 no asignó, km de inicio
  y fin sobre él, largo, extremos, fracción de pings en movimiento a <= 45 m del recorrido asignado, y el enlace con el viaje
  siguiente del mismo coche: hueco de pings, tiempo y distancia hasta su inicio, cambio de rumbo).
- `{día}_fuera.parquet`: un registro por tramo fuera de recorrido: >= 2 pings consecutivos a > 45 m de TODOS los recorridos de
  la línea (G1 + 34A), sin hueco > 5 min entre ellos, con >= 200 m recorridos entre el primero y el último. Con sus puntos
  (para agrupar por trazado), cobertura por G2 y por el set actual, y el viaje anterior / siguiente del coche.
- `{día}_coches.parquet`: coche, primer y último ping, cantidad de viajes (para «todos los coches a la vez»).
  python -m experiments.fraccionados.relevamiento.extraer --days 2026-09-15,... [--lines 1,2,...] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from red.geometria import ShapeIndex

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "data/ml/cache_dias"
GEOM = "g1p"
OUT = ROOT / "data/ml/relevamiento/dias"
SETS = {"g1p": ROOT / "data/ml/recorridos/g1_mas_propios/line_shapes",
        "g2": ROOT / "data/ml/recorridos/087d276/line_shapes",
        "actual": ROOT.parent / "proyectoconsola/data/line_shapes"}
LINEAS = ROOT / "data/ml/ramal_bayes/v2_10d/lineas129.txt"
TOL = 45.0          # T de geo_assign
MIN_FUERA_M = 200.0
MAX_HUECO_S = 300.0
RUMBO_M = 300.0     # largo del tramo con que se mide el rumbo al final / al inicio de un viaje


def xy(lat, lon):
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    return lon * 111_320.0 * np.cos(np.radians(-34.6)), lat * 110_540.0


def dist_m(la1, lo1, la2, lo2):
    x1, y1 = xy(la1, lo1)
    x2, y2 = xy(la2, lo2)
    return np.hypot(x1 - x2, y1 - y2)


def indices(ln: str, conj: str) -> dict:
    f = SETS[conj] / f"{ln}.json"
    if not f.exists():
        return {}
    rs = json.loads(f.read_text(encoding="utf-8"))["ramales"]
    return {str(r["shapeId"]): ShapeIndex([tuple(p) for p in r["points"]], fast=True) for r in rs if len(r["points"]) >= 2}


def rumbo(la, lo, desde_final: bool) -> float:
    """Rumbo (grados) del tramo de ~RUMBO_M al final (desde_final) o al inicio de una secuencia de pings."""
    if len(la) < 2:
        return np.nan
    x, y = xy(la, lo)
    if desde_final:
        x, y = x[::-1], y[::-1]
    d = np.hypot(x - x[0], y - y[0])
    j = np.argmax(d >= RUMBO_M) if (d >= RUMBO_M).any() else len(d) - 1
    if d[j] < 50:
        return np.nan
    dx, dy = x[j] - x[0], y[j] - y[0]
    if desde_final:
        dx, dy = -dx, -dy
    return float(np.degrees(np.arctan2(dx, dy)) % 360)


def corridas(off: np.ndarray, ts: np.ndarray):
    """Secuencias maximales de pings `off` consecutivos sin hueco > MAX_HUECO_S: [(i, j)] inclusive."""
    res, i, n = [], 0, len(off)
    while i < n:
        if not off[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and off[j + 1] and ts[j + 1] - ts[j] <= MAX_HUECO_S:
            j += 1
        res.append((i, j))
        i = j + 1
    return res


def linea_dia(ln: str, dia: str, vs: dict):
    idx = indices(ln, "g1p")
    if not idx:
        return [], [], []
    otros = {c: indices(ln, c) for c in ("g2", "actual")}
    sids = list(idx)
    viajes, fuera, coches = [], [], []
    for vid, v in vs.items():
        o = np.argsort(v.ts, kind="stable")
        ts, la, lo, sp = v.ts[o], v.lat[o], v.lon[o], v.speed[o]
        if len(ts) < 2:
            continue
        pr = {s: idx[s].project_many(la, lo) for s in sids}
        P = np.vstack([pr[s][1] for s in sids])
        pmin = P.min(0)
        trips = [t for t in v.trips]
        coches.append({"line": ln, "dia": dia, "vehicle": vid, "ts0": ts[0], "ts1": ts[-1], "pings": len(ts),
                       "viajes": len(trips)})
        mov = sp >= 2
        # ---- viajes
        for k, (a, b, s) in enumerate(trips):
            m = (ts >= a) & (ts <= b)
            if m.sum() == 0:
                continue
            ii = np.flatnonzero(m)
            r = {"line": ln, "dia": dia, "vehicle": vid, "k": k, "nk": len(trips), "t0": a, "t1": b, "shape_id": s,
                 "n": len(ii), "n_mov": int(mov[ii].sum()), "lat0": la[ii[0]], "lon0": lo[ii[0]], "lat1": la[ii[-1]],
                 "lon1": lo[ii[-1]], "fuera_n": int((pmin[ii] > TOL).sum()),
                 "rumbo_fin": rumbo(la[ii], lo[ii], True), "rumbo_ini": rumbo(la[ii], lo[ii], False)}
            if s in idx:
                d, p = pr[s][0][ii], pr[s][1][ii]
                mm = mov[ii]
                r.update({"km0": d[0] / 1000, "km1": d[-1] / 1000, "L_km": idx[s].total_length_m / 1000,
                          "frac_compat": float((p[mm] <= TOL).mean()) if mm.any() else np.nan,
                          "perp_med": float(np.median(p))})
            # siguiente ping después del viaje y viaje siguiente
            r["hueco_despues_s"] = float(ts[ii[-1] + 1] - ts[ii[-1]]) if ii[-1] + 1 < len(ts) else np.nan
            if k + 1 < len(trips):
                a2, b2, s2 = trips[k + 1]
                m2 = (ts >= a2) & (ts <= b2)
                if m2.any():
                    j2 = np.flatnonzero(m2)
                    r.update({"sig_shape": s2, "sig_dt_s": float(a2 - b), "sig_d_m": float(dist_m(la[ii[-1]], lo[ii[-1]],
                                                                                                   la[j2[0]], lo[j2[0]])),
                              "sig_rumbo_ini": rumbo(la[j2], lo[j2], False),
                              "sig_hueco_max_s": float(np.diff(ts[ii[-1]:j2[0] + 1]).max()) if j2[0] > ii[-1] else 0.0})
            viajes.append(r)
        # ---- tramos fuera de todo recorrido G1 + 34A
        for i, j in corridas(pmin > TOL, ts):
            if j - i + 1 < 2:
                continue
            xx, yy = xy(la[i:j + 1], lo[i:j + 1])
            L = float(np.hypot(np.diff(xx), np.diff(yy)).sum())
            if L < MIN_FUERA_M:
                continue
            ta, tb = ts[i], ts[j]
            cov = {}
            for c, ix in otros.items():
                if ix:
                    pp = np.min(np.vstack([q.project_many(la[i:j + 1], lo[i:j + 1])[1] for q in ix.values()]), 0)
                    cov[f"cub_{c}"] = float((pp <= TOL).mean())
                else:
                    cov[f"cub_{c}"] = np.nan
            prev = [t for t in trips if t[0] <= ta]
            nxt = [t for t in trips if t[1] >= tb]
            dentro = [t for t in trips if t[0] <= tb and t[1] >= ta]
            r = {"line": ln, "dia": dia, "vehicle": vid, "ta": ta, "tb": tb, "n": j - i + 1, "len_m": L,
                 "n_mov": int(mov[i:j + 1].sum()),
                 "lat_a": la[i], "lon_a": lo[i], "lat_b": la[j], "lon_b": lo[j],
                 "perp_max": float(pmin[i:j + 1].max()), "perp_med": float(np.median(pmin[i:j + 1])),
                 "lats": np.round(la[i:j + 1], 5).tolist(), "lons": np.round(lo[i:j + 1], 5).tolist(),
                 "antes_primer_viaje": bool(not trips or ta < trips[0][0]),
                 "despues_ultimo_viaje": bool(not trips or tb > trips[-1][1]),
                 "en_viaje": dentro[0][2] if dentro else None,
                 "prev_shape": prev[-1][2] if prev else None, "sig_shape": nxt[0][2] if nxt else None, **cov}
            # punto sobre el recorrido justo antes y justo después (km sobre el recorrido del viaje anterior / siguiente)
            if i > 0 and r["prev_shape"] in idx:
                r["km_sale"] = float(pr[r["prev_shape"]][0][i - 1] / 1000)
            if j + 1 < len(ts) and r["sig_shape"] in idx:
                r["km_vuelve"] = float(pr[r["sig_shape"]][0][j + 1] / 1000)
            fuera.append(r)
    return viajes, fuera, coches


def tarea(a):
    dia, lineas, out = a
    out = Path(out)
    if (out / f"{dia}_viajes.parquet").exists():
        return dia, 0.0
    t0 = time.time()
    d = CACHE / dia / GEOM
    if not (d / "LISTO").exists():
        raise FileNotFoundError(f"cache incompleta: {d}")
    V, F, C = [], [], []
    for ln in lineas:
        f = d / f"{ln}.pkl"
        if not f.exists():
            continue
        with open(f, "rb") as fh:
            vs = pickle.load(fh)
        if not vs:
            continue
        v, fu, c = linea_dia(ln, dia, vs)
        V += v
        F += fu
        C += c
    pd.DataFrame(F).to_parquet(out / f"{dia}_fuera.parquet", index=False)
    pd.DataFrame(C).to_parquet(out / f"{dia}_coches.parquet", index=False)
    pd.DataFrame(V).to_parquet(out / f"{dia}_viajes.parquet", index=False)   # último: marca el día como hecho
    return dia, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--lines", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    lineas = a.lines.split(",") if a.lines else LINEAS.read_text().strip().split(",")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    dias = a.days.split(",")
    with ProcessPoolExecutor(a.workers) as ex:
        for dia, el in ex.map(tarea, [(d, lineas, a.out) for d in dias]):
            print(f"{dia}: {el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
