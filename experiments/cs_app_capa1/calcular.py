"""P de CS-app por fila de la capa 1 (filas de `ramal_bayes/v2_10d`, recorridos g1p), con la regla de la app replicada (`regla.py`).

Por (día, línea): para cada coche vigente en t (último ping <= t, antigüedad <= 600 s) se rehace la identificación de v0 con
`red.recorrido.recorrido_coche` (último ping, historial de 15 min, como el replay) y se le aplica el parche con el route_id del último
ping <= t y el ROUTE_AGENCY_MAP de la foto vigente. P = 1/n entre los candidatos que tienen la parada en su lista y por delante
(la misma regla que `pA`). Las filas, el conjunto (eta0 de v0), y la verdad son las de e1: CS-app se mide sobre el mismo V que A, F2
y D. Las filas que CS-app agregaría a V (parada adelante solo en un candidato que v0 no tenía) se cuentan aparte.
Salida: data/ml/cs_app_capa1/pcs/{día}_{línea}.parquet (una fila por fila de e1, columna `fila`) y nuevas_{día}_{línea}.parquet.
  python -m experiments.cs_app_capa1.calcular [--workers 6]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.cs_app_capa1 import mapeo
from experiments.cs_app_capa1 import regla as R
from experiments.ramal_bayes.v2_10d import cache_dias
from prediccion.replay import core
from red import path_reference as PR
from red.recorrido import recorrido_coche

ROOT = Path(__file__).resolve().parents[2]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1_g1p"
SHAPES = ROOT / "data/ml/recorridos/g1_mas_propios/line_shapes"
EVENTOS = ROOT / "data/ml/replay/prior/etapa1/P_eventos.parquet"
OUT = ROOT / "data/ml/cs_app_capa1/pcs"
FOTO = "8b313f3"     # ROUTE_AGENCY_MAP del 2026-11-13: rige en los 7 días de octubre (mapeo.py, salidas/mapeo.csv)
DIAS = ["2026-10-04", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-10", "2026-10-12"]
SALIDA_S = 300.0
_B = {}


def _bundle():
    if "b" not in _B:
        _B["b"] = PR.load_bundle(str(EXPORT))
        _B["routes"] = mapeo.routes_foto(FOTO)
        _B["tabla"] = mapeo.tabla()
        _B["ev"] = pd.read_parquet(EVENTOS, columns=["day", "line", "vid", "det_ts", "reveal_ts"])
    return _B["b"], _B["routes"], _B["tabla"], _B["ev"]


def viaje_actual(trips, ts):
    """Índice del viaje ex post en curso en ts (o el próximo a <= 1200 s, como Veh.true_shape); None si no hay."""
    for i, (a, b, _) in enumerate(trips):
        if a <= ts <= b:
            return i
        if ts < a:
            return i if a - ts <= 1200 else None
    return None


def rid_ultimo(v, a, b):
    """Último route_id no vacío de los pings del coche en [a, b]."""
    i0, i1 = np.searchsorted(v.ts, a, side="left"), np.searchsorted(v.ts, b, side="right")
    for i in range(i1 - 1, i0 - 1, -1):
        if v.rid and v.rid[i]:
            return v.rid[i]
    return ""


def tarea(a):
    day, line = a
    out = OUT / f"{day}_{line}.parquet"
    if out.exists():
        return day, line, 0.0, {}
    t0 = time.time()
    bundle, routes, tabla, ev = _bundle()
    df = pd.read_parquet(E1 / f"{day}_{line}.parquet")
    vs = cache_dias.cargar(day, [line], "g1p").get(line, {})
    shapes = bundle.lines[line]
    dirs = core.direction_groups(shapes)
    ramal = {sid: sh.short_name.replace(" ", "") for sid, sh in shapes.items()}
    stops = {s.id: s for s in core.prepare_stops(bundle, line, str(SHAPES), 40)}
    assert set(df.stop_id) <= set(stops), (day, line)
    us = {sid: PR.user_shapes(bundle, line, (s.lat, s.lon), "parada", s.recorridos) for sid, s in stops.items()}
    dT = {sid: {k: sh.project(s.lat, s.lon)[0] for k, sh in shapes.items()} for sid, s in stops.items()}
    evl = ev[(ev.day == day) & (ev.line == line)].sort_values("det_ts")
    evby = {str(k): (g.det_ts.to_numpy(), g.reveal_ts.to_numpy()) for k, g in evl.groupby("vid")}

    def pasa_f(stop):
        u, d = us[stop], dT[stop]
        return lambda e: bool(u[e.shape_id][0]) and d[e.shape_id] - e.d_m >= 0

    # filas de V por (t, coche)
    df["fila"] = np.arange(len(df))
    inv = df[df.in_v]
    filas_por = {k: g for k, g in inv.groupby(["t", "vehicle"], sort=False)}
    fuera_v = set(map(tuple, df.loc[~df.in_v & df.tp.notna() & (df.tp <= 2400), ["t", "vehicle", "stop_id"]].itertuples(index=False)))
    rec = {c: np.full(len(df), np.nan) for c in ("pCS", "p0", "n0", "ncs")}
    obj = {c: np.full(len(df), "", dtype=object) for c in ("rid", "terna", "only", "true", "error")}
    flags = {c: np.zeros(len(df), bool) for c in ("en_tabla", "aplica", "forzado", "salida5", "rid_anterior", "revelado_ev", "con_ev")}
    nuevas = []
    insts = sorted(set(df.t))
    for t in insts:
        for vid, v in vs.items():
            j = int(np.searchsorted(v.ts, t, side="right")) - 1
            if j < 0 or t - v.ts[j] > core.MAX_PING_AGE_S:
                continue
            lo = int(np.searchsorted(v.ts, t - core.HISTORY_S, side="left"))
            hist = [{"ts": float(v.ts[i]), "lat": float(v.lat[i]), "lon": float(v.lon[i])} for i in range(lo, j)]
            veh = {"lat": float(v.lat[j]), "lon": float(v.lon[j]), "speed_mps": float(v.speed[j]), "ts": float(v.ts[j])}
            rc0 = recorrido_coche(bundle, line, veh, hist, None)
            r = R.identificar(rc0, routes, tabla, line, v.ts, v.rid, float(t))
            g = filas_por.get((t, str(vid)))
            if g is None:
                g = filas_por.get((t, vid))
            ids_v = set() if g is None else set(g.stop_id)
            if r["only"] is not None:   # filas que CS-app agregaria a V
                for sid in stops:
                    if sid in ids_v:
                        continue
                    p, _ = R.p_parada(r["rc"], pasa_f(sid))
                    if p > 0:
                        nuevas.append({"t": t, "vehicle": str(vid), "stop_id": sid, "pCS": p, "y40": (t, str(vid), sid) in fuera_v})
            if g is None:
                continue
            ts_j = float(v.ts[j])
            true = v.true_shape(ts_j)
            k = viaje_actual(v.trips, ts_j)
            rid_ant = False
            if k is not None and k > 0 and r["rid"]:
                pa, pb, ps = v.trips[k - 1]
                rid_ant = rid_ultimo(v, pa, pb) == r["rid"]
            e = evby.get(str(vid))
            salida5 = revel = con_ev = False
            if e is not None:
                i = int(np.searchsorted(e[0], t, side="right")) - 1
                if i >= 0 and t - e[0][i] <= 9000:
                    con_ev = True
                    salida5 = t - e[0][i] <= SALIDA_S
                    revel = bool(e[1][i] <= t)
            cands_cs = r["rc"].candidatos
            ev0 = {x.shape_id: x for x in rc0.evaluados}
            forz = r["only"] is not None and any(not ev0[c.shape_id].sentido_conocido for c in cands_cs)
            err = ""
            if r["only"] is not None and true:
                o = r["only"][0]
                if true in r["only"]:
                    err = "ok"
                elif true not in shapes:
                    err = "real fuera de la geometria"
                elif ramal[true] == ramal[o]:
                    err = "mismo ramal, otro sentido"
                elif dirs.get(true) == dirs.get(o):
                    err = "otro ramal, mismo sentido"
                else:
                    err = "otro ramal, otro sentido"
            for row in g.itertuples(index=False):
                i = row.fila
                pas = pasa_f(row.stop_id)
                p0, _ = R.p_parada(rc0, pas)
                pc, _ = R.p_parada(r["rc"], pas)
                rec["pCS"][i], rec["p0"][i], rec["n0"][i], rec["ncs"][i] = pc, p0, len(rc0.candidatos), len(cands_cs)
                obj["rid"][i], obj["terna"][i] = r["rid"], r["terna"] or ""
                obj["only"][i] = ",".join(r["only"] or [])
                obj["true"][i], obj["error"][i] = true or "", err
                flags["en_tabla"][i], flags["aplica"][i], flags["forzado"][i] = r["en_tabla"], r["only"] is not None, forz
                flags["salida5"][i], flags["rid_anterior"][i] = salida5, rid_ant
                flags["revelado_ev"][i], flags["con_ev"][i] = revel, con_ev
    res = pd.DataFrame({"fila": df.fila.to_numpy(), **rec, **obj, **flags})
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    res.to_parquet(tmp, index=False)
    pd.DataFrame(nuevas, columns=["t", "vehicle", "stop_id", "pCS", "y40"]).to_parquet(OUT / f"nuevas_{day}_{line}.parquet", index=False)
    tmp.replace(out)
    m = df.in_v.to_numpy()
    st = {"filas_v": int(m.sum()), "p0_igual_pA": float(np.mean(np.abs(res.p0.to_numpy()[m] - df.pA.to_numpy(float)[m]) <= 2e-3)),
          "aplica": float(res.aplica.to_numpy()[m].mean()), "nuevas": len(nuevas)}
    return day, line, time.time() - t0, st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--days", default=",".join(DIAS))
    ap.add_argument("--lines", default=",".join(mapeo.LINEAS))
    a = ap.parse_args()
    tareas = [(d, ln) for d in a.days.split(",") for ln in a.lines.split(",")]
    t0 = time.time()
    log = []
    if a.workers == 1:
        it = map(tarea, tareas)
    else:
        ex = ProcessPoolExecutor(a.workers)
        it = ex.map(tarea, tareas)
    for day, ln, el, st in it:
        print(day, ln, f"{el:.0f}s", json.dumps(st), flush=True)
        log.append({"day": day, "line": ln, "s": el, **st})
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT.parent / f"calcular_log_{int(time.time())}.csv", index=False)
    print(f"total {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
