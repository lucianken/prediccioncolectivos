"""Recorrido ex post de cada viaje extraído por `viajes.py`, con tres criterios, más el route_id de sus pings.
  old    `best_shape_for_trip` + geo3 (`prediccion.v2.day.geometry_for_trip`, el del pipeline hoy)
  noext  `red.geo_assign.best_trip_shape(use_extent=False)` (aísla el cambio de refactor: sin prefiltro de 16 puntos)
  new    `red.geo_assign.best_trip_shape` con extensión (los parámetros de `red` salvo los que pase --terminal / --tie)
Recorridos: proyectoconsola/data/line_shapes (solo lectura). `red`: worktree bondi-expost-extremos.
Columnas: day, line, vehicle_id, t_ini, t_fin, n_pings, sh_old, sh_noext, sh_new, inicio_m, fin_m, n_equiv (del new), path_m,
lat0/lon0/lat1/lon1, d0_/d1_/len_ de old y new (distancia a lo largo del primer/último ping compatible y largo del recorrido),
rid_counts (json {route_id: pings}, '' = sin route_id), rid_ini (idem, pings a <= 300 s de t_ini), rid_prev, gap_prev_s.
  python -m experiments.expost_extremos.evaluar --tag oct7 [--out oct7] [--terminal 300] [--tie 100] [--workers 7]   (PYTHONPATH=.)"""
import argparse
import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "bondi-expost-extremos" / "red" / "python"))
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from red import geo_assign  # noqa: E402

from prediccion.v2.day import geometry_for_trip  # noqa: E402
from prediccion.v2.shapes import LineShapes  # noqa: E402

SHAPES_DIR = ROOT.parent / "proyectoconsola" / "data" / "line_shapes"
BASE = ROOT / "data/ml/expost_extremos"
INI_S = 300


def _ext(idx, sid, dist, valid):
    if not sid or dist is None:
        return (np.nan, np.nan, np.nan)
    ix = np.flatnonzero(valid)
    L = idx[sid].total_length_m
    return (float(dist[ix[0]]), float(dist[ix[-1]]), L) if len(ix) else (np.nan, np.nan, L)


def dia(args):
    tag, out, day, terminal, tie = args
    if terminal is not None:
        geo_assign.TERMINAL_M = terminal
    if tie is not None:
        geo_assign.EXT_TIE_M = tie
    shapes = LineShapes(SHAPES_DIR)
    trips = pickle.load(open(BASE / "pings" / tag / f"{day}.pkl", "rb"))
    rows = []
    for t in trips:
        idx = shapes.indices(t["line"])
        lats, lons, ts = t["lats"], t["lons"], t["ts"]
        fake = SimpleNamespace(points=[SimpleNamespace(lat=a, lon=b) for a, b in zip(lats, lons)])
        g = geometry_for_trip(fake, idx, assign="geo3")
        old = str(g["shape_id"]) if g and int(g["valid"].sum()) >= 2 else ""
        s0, _ = geo_assign.best_trip_shape(lats, lons, idx, use_extent=False)
        s1, info = geo_assign.best_trip_shape(lats, lons, idx, use_extent=True)
        cum = geo_assign._cum_path_m(lats, lons)
        e_old = _ext(idx, old, g["dist"] if old else None, g["valid"] if old else None)
        e_new = _ext(idx, s1, info.get("dist"), info.get("valid"))
        rid = t["rid"]
        ini = [r for tt, r in zip(ts, rid) if tt - ts[0] <= INI_S]
        rows.append(dict(
            day=day, line=t["line"], vehicle_id=t["vehicle_id"], t_ini=t["t_ini"], t_fin=t["t_fin"], n_pings=len(ts),
            sh_old=old, sh_noext=s0 or "", sh_new=s1 or "",
            inicio_m=info.get("inicio_m"), fin_m=info.get("fin_m"),
            n_equiv=info.get("n_equiv", 0), path_m=float(cum[-1]),
            lat0=float(lats[0]), lon0=float(lons[0]), lat1=float(lats[-1]), lon1=float(lons[-1]),
            d0_old=e_old[0], d1_old=e_old[1], len_old=e_old[2], d0_new=e_new[0], d1_new=e_new[1], len_new=e_new[2],
            rid_counts=json.dumps(dict(Counter(rid))), rid_ini=json.dumps(dict(Counter(ini))),
            rid_prev=t["rid_prev"], gap_prev_s=t["gap_prev_s"]))
    d = pd.DataFrame(rows)
    (BASE / out).mkdir(parents=True, exist_ok=True)
    d.to_parquet(BASE / out / f"{day}.parquet", index=False)
    print(day, len(d), flush=True)
    return len(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out")
    ap.add_argument("--terminal", type=float)
    ap.add_argument("--tie", type=float)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--stride", type=int, default=1, help="un día de cada N (barridos de parámetros)")
    a = ap.parse_args()
    days = sorted(f.stem for f in (BASE / "pings" / a.tag).glob("*.pkl"))[::a.stride]
    print("red", geo_assign.__file__, "TERMINAL_M", a.terminal or geo_assign.TERMINAL_M, "EXT_TIE_M", a.tie or geo_assign.EXT_TIE_M, flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        n = sum(ex.map(dia, [(a.tag, a.out or a.tag, d, a.terminal, a.tie) for d in days]))
    print("viajes", n)


if __name__ == "__main__":
    main()
