"""Cache local de pings (con route_id) y viajes ex post por (dia, linea), para el experimento de sentido por route_id.

Cada dia se copia de Z:/grabaciones una sola vez a data/ml/sentido_route_id/raw/ y se lee de ahi (`run.load_day`: segmentador
geo2 + asignacion geo3, recorridos G1). Salida en data/ml/sentido_route_id/cache/:
  {dia}_{linea}.pings.parquet  vid, ts, lat, lon, speed, rid (route_id del feed CABA, "" si vacio), k (indice del viaje ex post
                               que contiene el ping, -1 si ninguno)
  {dia}_{linea}.trips.parquet  vid, k, a, b (ts del primer y ultimo ping), sid (recorrido ex post, "" sin recorrido),
                               grupo (grupo de cabecera de `core.direction_groups` sobre los recorridos G1, -1 sin recorrido)
  python -m experiments.sentido_route_id.cache [--workers 6]
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from prediccion.replay import core, geometria, run
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/ml/sentido_route_id"
RAW, CACHE = DATA / "raw", DATA / "cache"
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
DIAS = ("2026-09-16", "2026-09-17", "2026-09-19", "2026-10-04")  # 2026-09-15 excluido: sin route_id de 03 a 14 h


def lineas() -> list[str]:
    return sorted({f.stem.split("_")[1] for f in E1.glob("*.parquet")}, key=lambda x: (len(x), x))


def copiar(day: str) -> Path:
    dst = RAW / f"{day}.ndjson.gz"
    if not dst.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix(".tmp")
        shutil.copyfile(f"Z:/grabaciones/{day}.ndjson.gz", tmp)
        tmp.replace(dst)
    return dst


def tablas_linea(vs: dict, shapes: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    grupos = core.direction_groups(shapes)
    P, T = [], []
    for vid, v in vs.items():
        k = np.full(len(v.ts), -1, np.int32)
        for i, (a, b, sid) in enumerate(v.trips):
            k[(v.ts >= a) & (v.ts <= b)] = i
            T.append((vid, i, a, b, sid, grupos.get(sid, -1) if sid else -1))
        P.append(pd.DataFrame({"vid": vid, "ts": v.ts, "lat": v.lat, "lon": v.lon, "speed": v.speed.astype("float32"),
                               "rid": v.rid, "k": k}))
    p = pd.concat(P, ignore_index=True) if P else pd.DataFrame(columns=["vid", "ts", "lat", "lon", "speed", "rid", "k"])
    t = pd.DataFrame(T, columns=["vid", "k", "a", "b", "sid", "grupo"])
    return p, t


def tarea(a):
    day, lines, model, shapes_dir = a
    todo = [ln for ln in lines if not (CACHE / f"{day}_{ln}.trips.parquet").exists()]
    if not todo:
        return day, 0, 0.0
    t0 = time.time()
    bundle = PR.load_bundle(str(model))
    per_line = run.load_day(day, set(todo), str(RAW), str(ROOT / "LABEL_LINE_MAP.json"), str(shapes_dir))
    for ln in todo:
        p, t = tablas_linea(per_line.get(ln, {}), bundle.lines[ln])
        p.to_parquet(CACHE / f"{day}_{ln}.pings.parquet", index=False)
        t.to_parquet(CACHE / f"{day}_{ln}.trips.parquet", index=False)
    return day, len(todo), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default=",".join(DIAS))
    ap.add_argument("--chunks", type=int, default=8)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    days = a.days.split(",")
    CACHE.mkdir(parents=True, exist_ok=True)
    shapes = geometria.g1_dir()
    run.write_run_meta(str(CACHE), {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "days": days,
                                     "geometria": geometria.meta(geometria.G1_EXPORT, shapes)})
    for d in days:
        t0 = time.time()
        copiar(d)
        print(f"copia {d} {time.time() - t0:.0f}s", flush=True)
    ls = lineas()
    k = min(a.chunks, len(ls))
    tareas = [(d, ls[i::k], geometria.G1_EXPORT, shapes) for d in days for i in range(k)]
    with ProcessPoolExecutor(a.workers) as ex:
        for day, n, el in ex.map(tarea, tareas):
            print("hecho", day, n, f"{el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
