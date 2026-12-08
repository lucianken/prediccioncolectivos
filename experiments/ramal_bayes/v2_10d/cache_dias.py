"""Cache local de los dias grabados: cada dia se lee de `Z:/grabaciones` UNA vez.

Por dia, en `data/ml/cache_dias/`:
- `{dia}.ndjson.gz`: copia byte a byte de `Z:/grabaciones/{dia}.ndjson.gz` (la leen `red.grabacion` y el parseo de abajo).
- `{dia}/{geom}/{linea}.pkl`: salida de `prediccion.replay.run.load_day` (pings por coche, `core.Veh`, con los viajes ex post
  geo2 + geo3) con los recorridos `geom`, una linea por archivo. `replay_e1 --cache` y `ramal_bayes.v2.extraer --cache` leen de
  aca en lugar de releer el dia. La segmentacion es por coche, asi que el resultado de una linea no depende de con que otras
  lineas se parseo el dia.
- `{dia}/cobertura.json`: pings y coches por hora (hora de Buenos Aires) de las lineas parseadas, para verificar que el dia este
  completo.
  python -m experiments.ramal_bayes.v2_10d.cache_dias --days 2026-09-15,... --lines 1,2,... --shapes-dir ... --geom g1p
"""
from __future__ import annotations

import argparse
import json
import pickle
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "data/ml/cache_dias"
FUENTE = Path("Z:/grabaciones")


def copiar(day: str, cache=CACHE) -> Path:
    dst = Path(cache) / f"{day}.ndjson.gz"
    if not dst.exists():
        tmp = dst.with_suffix(".tmp")
        shutil.copyfile(FUENTE / f"{day}.ndjson.gz", tmp)
        tmp.replace(dst)
    return dst


def dir_linea(day: str, geom: str, cache=CACHE) -> Path:
    return Path(cache) / day / geom


def cargar(day: str, lines, geom: str, cache=CACHE) -> dict:
    """{linea: {vid: core.Veh}} desde la cache (lineas sin coches: ausentes, como en load_day)."""
    d = dir_linea(day, geom, cache)
    if not (d / "LISTO").exists():
        raise FileNotFoundError(f"cache incompleta: {d}")
    out = {}
    for ln in lines:
        f = d / f"{ln}.pkl"
        if f.exists():
            with open(f, "rb") as fh:
                v = pickle.load(fh)
            if v:
                out[ln] = v
    return out


def tarea(a):
    day, lines, shapes_dir, geom, cache = a
    d = dir_linea(day, geom, cache)
    if (d / "LISTO").exists():
        return day, 0.0, 0.0
    t0 = time.time()
    src = copiar(day, cache)
    t_copia = time.time() - t0
    from prediccion.replay import run
    per = run.load_day(day, set(lines), str(src.parent), str(ROOT / "LABEL_LINE_MAP.json"), str(shapes_dir))
    d.mkdir(parents=True, exist_ok=True)
    base = int(np.datetime64(day, "s").astype(int)) + 3 * 3600
    pings, coches = np.zeros(24, int), [set() for _ in range(24)]
    for ln in lines:
        v = per.get(ln, {})
        with open(d / f"{ln}.pkl", "wb") as fh:
            pickle.dump(v, fh, protocol=pickle.HIGHEST_PROTOCOL)
        for vid, x in v.items():
            h = np.clip(((x.ts - base) // 3600).astype(int), 0, 23)
            np.add.at(pings, h, 1)
            for k in np.unique(h):
                coches[k].add(vid)
    json.dump({"dia": day, "geom": geom, "shapes_dir": str(shapes_dir), "lineas": len(lines),
               "pings_por_hora": pings.tolist(), "coches_por_hora": [len(c) for c in coches],
               "copia_s": t_copia, "parseo_s": time.time() - t0 - t_copia}, open(d.parent / "cobertura.json", "w"), indent=1)
    (d / "LISTO").write_text("ok")
    return day, t_copia, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--shapes-dir", required=True)
    ap.add_argument("--geom", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--cache", default=str(CACHE))
    a = ap.parse_args()
    Path(a.cache).mkdir(parents=True, exist_ok=True)
    lines = a.lines.split(",")
    with ProcessPoolExecutor(a.workers) as ex:
        for day, tc, tt in ex.map(tarea, [(d, lines, a.shapes_dir, a.geom, a.cache) for d in a.days.split(",")]):
            print(f"{day}: copia {tc:.0f}s, total {tt:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
