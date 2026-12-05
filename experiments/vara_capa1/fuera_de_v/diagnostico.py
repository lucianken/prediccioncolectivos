"""Parte 1: clasifica los pasos reales en (t, t + 15 min] de coches con ping vigente que no estan en V (`clasificar.py`).

Entrada: filas de `replay_e1.py` (`--e1`, por defecto data/ml/replay/metricas_v2/e1_g1/{dia}_{linea}.parquet; guardan tambien los coches que
cruzan la parada en 40 min y no estan en V). Para cada paso fuera de V con ping vigente reconstruye el estado del servicio en
t con la misma entrada que el replay (ultimo ping <= t e historial de `core.HISTORY_S`, `red.recorrido.recorrido_coche`) y
los viajes ex post del coche (`run.load_day`). Salida por (dia, linea): `--out` (por defecto
data/ml/vara_capa1_g1/fuera_de_v/{dia}_{linea}.parquet), una fila por paso real <= 15 min (en V, sin ping vigente o fuera con
ping: categoria y datos). Geometria: la de la corrida de `--e1` (por defecto G1; `--model`, `--shapes-dir`).
  python -m experiments.vara_capa1.fuera_de_v.diagnostico --days 2026-09-15 --lines 39 --workers 1
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.vara_capa1.enriquecer import E1, MODEL, SHAPES, QUIETO_M, QUIETO_MAX_S, QUIETO_MIN_S, _dist_m
from experiments.vara_capa1.fuera_de_v import clasificar as K
from prediccion.replay import core, geometria, run
from red import path_reference as PR
from red import recorrido as REC

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/ml/vara_capa1_g1/fuera_de_v"
H15 = 900.0
DIAS_OK_HASTA = "2026-11-10"
COLS = ["line", "day", "stop_id", "t", "vehicle", "in_v", "visible", "tp", "cab_m"]


def estado_servicio(bundle, line, v, t, hist_s=None):
    """(RecorridoCoche, j) del coche en t con la entrada del replay: ultimo ping <= t e historial [t - hist_s, ping)."""
    hist_s = core.HISTORY_S if hist_s is None else hist_s
    j = int(np.searchsorted(v.ts, t, side="right")) - 1
    lo = int(np.searchsorted(v.ts, t - hist_s, side="left"))
    hist = [{"ts": float(v.ts[i]), "lat": float(v.lat[i]), "lon": float(v.lon[i])} for i in range(lo, j)]
    veh = {"lat": float(v.lat[j]), "lon": float(v.lon[j]), "speed_mps": float(v.speed[j]), "ts": float(v.ts[j])}
    return REC.recorrido_coche(bundle, line, veh, hist), j


def detenido(v, j) -> float:
    m = np.flatnonzero((v.ts <= v.ts[j] - QUIETO_MIN_S) & (v.ts >= v.ts[j] - QUIETO_MAX_S))
    if not len(m):
        return np.nan
    return float(_dist_m(v.lat[m[-1]], v.lon[m[-1]], v.lat[j], v.lon[j]) < QUIETO_M)


def diagnosticar_linea(df: pd.DataFrame, vehicles: list, bundle, line: str, stops: dict) -> pd.DataFrame:
    """Una fila por paso real <= 15 min de `df` (filas de e1) con estado (en_V | sin_ping | fuera) y, para `fuera`, la causa."""
    shapes = bundle.lines[line]
    dirs = core.direction_groups(shapes)
    by_id = {v.vid: v for v in vehicles}
    df = df[df.tp.to_numpy(float) <= H15].reset_index(drop=True)
    inv, vis = df.in_v.to_numpy(bool), df.visible.to_numpy(bool)
    est = np.where(inv, "en_V", np.where(vis, "fuera", "sin_ping")).astype(object)
    n = len(df)
    out = {c: np.full(n, np.nan) for c in ("n_cand", "rem_atras_m", "perp_real_m", "espera_s", "falta_fin_m", "detenido")}
    cat = np.full(n, "", dtype=object)
    sub = np.full(n, "", dtype=object)
    sentido = np.full(n, "", dtype=object)
    en_lista = np.zeros(n, bool)
    memo: dict = {}
    for i in np.flatnonzero(est == "fuera"):
        r = df.iloc[i]
        vid, t = str(r.vehicle), float(r.t)
        v = by_id.get(vid)
        if v is None:
            cat[i], sub[i] = "otro", "sin_coche"
            continue
        key = (vid, t)
        if key not in memo:
            memo[key] = estado_servicio(bundle, line, v, t)
        rc, j = memo[key]
        ts_ping = float(v.ts[j])
        cands = [e.shape_id for e in rc.candidatos]
        ev = {e.shape_id: e for e in rc.evaluados}
        st = stops[r.stop_id]
        rem = {e.shape_id: st.serving[e.shape_id] - e.d_m for e in rc.candidatos if e.shape_id in st.serving}
        k_ping = K.viaje_de(v.trips, ts_ping)
        tc = t + float(r.tp)
        k_cruce = K.viaje_de(v.trips, tc, cercano=True)
        a_c, _, sid_c = v.trips[k_cruce] if k_cruce is not None else (np.nan, np.nan, "")
        sen = rc.sentido
        cat[i], sub[i] = K.clasificar(
            k_ping=k_ping, k_cruce=k_cruce, a_cruce=a_c, ts_ping=ts_ping, candidatos=cands, sentido=sen,
            fuente=("geometria" if rc.geo else "historial") if sen == REC.ADELANTE else None, dir_de=dirs,
            motivo_de={s: e.motivo for s, e in ev.items()}, sid_cruce=sid_c, rem_lista=rem)
        sentido[i] = sen or ""
        en_lista[i] = bool(rem)
        out["n_cand"][i] = len(cands)
        atras = [x for x in rem.values() if x < 0]
        if atras:
            out["rem_atras_m"][i] = max(atras)
        if sid_c in ev:
            out["perp_real_m"][i] = ev[sid_c].perp_m
        if k_cruce is not None:
            out["espera_s"][i] = a_c - ts_ping
        if k_ping is not None and v.trips[k_ping][2] in ev and ev[v.trips[k_ping][2]].d_m is not None:
            sp = v.trips[k_ping][2]
            out["falta_fin_m"][i] = float(shapes[sp].length_m) - ev[sp].d_m
        out["detenido"][i] = detenido(v, j)
    res = pd.DataFrame({"line": df.line.to_numpy(), "day": df.day.to_numpy(), "stop_id": df.stop_id.to_numpy(),
                        "t": df.t.to_numpy(), "vehicle": df.vehicle.to_numpy(), "tp": df.tp.to_numpy(float),
                        "cab_m": df.cab_m.to_numpy(float), "estado": est, "cat": cat, "sub": sub, "sentido": sentido,
                        "en_lista": en_lista, **{c: x.astype("float32") for c, x in out.items()}})
    return res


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
        df = pd.read_parquet(e1 / f"{day}_{ln}.parquet", columns=COLS)
        stops = {s.id: s for s in core.prepare_stops(bundle, ln, str(shapes), 40)}
        with core.memoized():
            e = diagnosticar_linea(df, list(per_line.get(ln, {}).values()), bundle, ln, stops)
            core.MEMO.clear()
        tmp = out / f"{day}_{ln}.tmp"
        e.to_parquet(tmp, index=False)
        tmp.replace(out / f"{day}_{ln}.parquet")
        print(f"{day} {ln}: {len(e)} pasos, {(e.estado == 'fuera').sum()} fuera, {time.time()-t1:.0f}s", flush=True)
    return day, todo, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="2026-09-15,2026-09-16,2026-09-19,2026-10-04")
    ap.add_argument("--lines", default="", help="lista separada por comas; vacio = todas las de e1")
    ap.add_argument("--chunks", type=int, default=8)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--e1", default=str(E1))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--model", default=str(MODEL))
    ap.add_argument("--shapes-dir", default="", help="line_shapes; por defecto G1")
    a = ap.parse_args()
    days = a.days.split(",")
    assert all(d <= DIAS_OK_HASTA for d in days), "dias posteriores a 2026-11-10 reservados (hold-out)"
    shapes = a.shapes_dir or str(geometria.g1_dir())
    run.write_run_meta(a.out, {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "e1": a.e1, "days": days, "lines": a.lines,
                               "geometria": geometria.meta(a.model, shapes)})
    e1 = Path(a.e1)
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
