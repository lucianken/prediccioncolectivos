"""Datos ex post por fila de V de `replay_e1.py`, para descomponer el bondi fantasma de la capa 1 por causa.

Solo medicion (usa pings futuros y viajes ex post). Por cada fila de V (coche, parada, t) de
`data/ml/replay/metricas_v2/e1_g1/{dia}_{linea}.parquet` (`--e1`) escribe, en el mismo orden de filas (columna `fila`):
  sid_real    recorrido ex post del viaje en curso al ultimo ping (o del proximo, si esta en espera <= 20 min); "" sin dato.
              Es el mismo que usa `pD` (`Veh.true_shape`).
  espera      el ultimo ping no cae dentro de ningun viaje ex post (coche entre viajes; sid_real es el del proximo).
  detenido    se movio < 50 m entre el ultimo ping y un ping de 4-10 min antes; NaN sin ese ping.
  sentido_ok  el sentido de sid_real (grupo de cabecera, `core.direction_groups`) es el de algun recorrido que sirve la parada.
  alcanza_s   segundos desde t hasta el primer ping del viaje de sid_real (desde el ultimo ping <= t) que llega a 50 m de la
              parada sobre sid_real; inf si el viaje termina antes; NaN si sid_real no sirve la parada o no hay dato.
Geometria: la misma de la corrida de `--e1` (por defecto G1, `prediccion/replay/geometria.py`); `--model` y `--shapes-dir`
la cambian. Salida en `--out` con meta.json (recorridos con commit y sha256, export).
  python -m experiments.vara_capa1.enriquecer --days 2026-09-15 --lines 39 --workers 1
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from prediccion.replay import core, geometria, run
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[2]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
OUT = ROOT / "data/ml/vara_capa1_g1/enr"
MODEL = geometria.G1_EXPORT
SHAPES = geometria.G1_DIR
QUIETO_M, QUIETO_MIN_S, QUIETO_MAX_S, LLEGA_TOL_M = 50.0, 240.0, 600.0, 50.0
DIAS_OK_HASTA = "2026-11-10"


def viaje_en(v: core.Veh, ts: float, wait_max_s: float = 1200.0):
    """(a, b, sid, en_espera) del viaje que usa `Veh.true_shape(ts)`; None si no hay."""
    for a, b, sid in v.trips:
        if a <= ts <= b:
            return (a, b, sid, False) if sid else None
        if ts < a:
            return (a, b, sid, True) if sid and a - ts <= wait_max_s else None
    return None


def _dist_m(la0, lo0, la1, lo1):
    dy = (la1 - la0) * 111_320.0
    dx = (lo1 - lo0) * 111_320.0 * np.cos(np.radians(la0))
    return float(np.hypot(dx, dy))


def enriquecer_linea(df: pd.DataFrame, vehicles: list, shapes: dict, stops: dict) -> pd.DataFrame:
    by_id = {v.vid: v for v in vehicles}
    dirs = core.direction_groups(shapes)
    proy: dict = {}
    porvt: dict = {}
    out = []
    for i, r in zip(df.index, df.itertuples(index=False)):
        if not r.in_v:
            continue
        vid, t = str(r.vehicle), float(r.t)
        k = (vid, t)
        info = porvt.get(k)
        if info is None:
            v = by_id.get(vid)
            info = None
            if v is not None:
                j = int(np.searchsorted(v.ts, t, side="right")) - 1
                if j >= 0:
                    ts = float(v.ts[j])
                    vj = viaje_en(v, ts)
                    det = np.nan
                    m = np.flatnonzero((v.ts <= ts - QUIETO_MIN_S) & (v.ts >= ts - QUIETO_MAX_S))
                    if len(m):
                        q = m[-1]
                        det = float(_dist_m(v.lat[q], v.lon[q], v.lat[j], v.lon[j]) < QUIETO_M)
                    info = (v, j, vj, det)
            porvt[k] = info
        row = {"fila": i, "sid_real": "", "espera": False, "detenido": np.nan, "sentido_ok": np.nan, "alcanza_s": np.nan}
        if info is not None:
            v, j, vj, det = info
            row["detenido"] = det
            if vj is not None and vj[2] in shapes:
                a, b, sid, esp = vj
                st = stops[r.stop_id]
                row.update(sid_real=sid, espera=esp,
                           sentido_ok=float(dirs[sid] in {dirs[s] for s in st.serving}))
                if sid in st.serving:
                    kk = (v.vid, a, sid)
                    d = proy.get(kk)
                    if d is None:
                        idx = np.flatnonzero((v.ts >= a) & (v.ts <= b))
                        sh = shapes[sid]
                        d = proy[kk] = (idx, np.array([sh.project(float(v.lat[x]), float(v.lon[x]))[0] for x in idx]))
                    idx, dd = d
                    sel = idx >= j
                    ok = np.flatnonzero(sel & (dd >= st.serving[sid] - LLEGA_TOL_M))
                    row["alcanza_s"] = float(v.ts[idx[ok[0]]] - t) if len(ok) else np.inf
        out.append(row)
    e = pd.DataFrame(out, columns=["fila", "sid_real", "espera", "detenido", "sentido_ok", "alcanza_s"])
    for c in ("detenido", "sentido_ok", "alcanza_s"):
        e[c] = e[c].astype("float32")
    return e


def tarea(a):
    day, lines, out, e1, model, shapes = a
    out, e1 = Path(out), Path(e1)
    todo = [ln for ln in lines if not (out / f"{day}_{ln}.parquet").exists() and (e1 / f"{day}_{ln}.parquet").exists()]
    if not todo:
        return day, lines, 0.0
    t0 = time.time()
    bundle = PR.load_bundle(str(model))
    per_line = run.load_day(day, set(todo), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(shapes))
    print(f"{day}: lectura {time.time()-t0:.0f}s ({len(todo)} lineas)", flush=True)
    for ln in todo:
        t1 = time.time()
        df = pd.read_parquet(e1 / f"{day}_{ln}.parquet", columns=["stop_id", "t", "vehicle", "in_v"])
        vs = list(per_line.get(ln, {}).values())
        stops = {s.id: s for s in core.prepare_stops(bundle, ln, str(shapes), 40)}
        e = enriquecer_linea(df, vs, bundle.lines[ln], stops)
        tmp = out / f"{day}_{ln}.tmp"
        e.to_parquet(tmp, index=False)
        tmp.replace(out / f"{day}_{ln}.parquet")
        print(f"{day} {ln}: {len(e)} filas V, {time.time()-t1:.0f}s", flush=True)
    return day, todo, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="2026-09-15,2026-09-16,2026-09-19,2026-10-04")
    ap.add_argument("--lines", default="", help="lista separada por comas; vacio = todas las de e1")
    ap.add_argument("--chunks", type=int, default=8)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--e1", default=str(E1), help="filas de replay_e1.py")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--model", default=str(MODEL), help="export; por defecto G1 (el mismo que la corrida de --e1)")
    ap.add_argument("--shapes-dir", default="", help="line_shapes; por defecto G1")
    a = ap.parse_args()
    days = a.days.split(",")
    assert all(d <= DIAS_OK_HASTA for d in days), "dias posteriores a 2026-11-10 reservados (hold-out)"
    shapes = a.shapes_dir or str(geometria.g1_dir())
    e1 = Path(a.e1)
    run.write_run_meta(a.out, {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "e1": a.e1, "days": days, "lines": a.lines,
                               "geometria": geometria.meta(a.model, shapes)})
    lines = a.lines.split(",") if a.lines else sorted({f.stem.split("_")[1] for f in e1.glob("*.parquet")},
                                                      key=lambda x: (len(x), x))
    k = min(a.chunks, len(lines))
    tareas = [(d, lines[i::k], a.out, a.e1, a.model, shapes) for d in days for i in range(k)]
    t0 = time.time()
    if a.workers == 1:
        for x in tareas:
            tarea(x)
    else:
        with ProcessPoolExecutor(a.workers) as ex:
            for day, ls, el in ex.map(tarea, tareas):
                print("hecho", day, ls, f"{el:.0f}s", flush=True)
    print(f"total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
