"""Etapa 5a-bis: mismo replay que `replay_recorrido.py` (misma `p` de red.grabacion, mismas predicciones de `base`), con mas variantes
(solo cambia la presentacion de la lista, no las predicciones) y salida compacta.

Variantes extra sobre las de 5a (base, v0_token_{i,ii,iii}, prior_token_{i,ii,iii}, ctrl_min):
  ctrl_min_tok01/02/05  primer arribo = menor ETA entre «viene» y los «puede venir» con P_prior >= umbral (existen en prior_ramal.CTRL: 02/05)
  ctrl_min_v02/v05      lo mismo con P = 1/n (v0), para separar el efecto del umbral del efecto del prior
  pthr_{L}_{H}          regla ii con umbrales L/100 (baja al final si P < L) y H/100 (sube a «viene» si P >= H); P del prior. L en 10,20,30; H en 60,80,90.
Salida: veh solo con las filas que usa la vara (listado o paso en <= 600 s), columnas numericas en float32.
Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.replay_recorrido_bis --days d1,d2 --lines 39,168 --workers 3
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from experiments.servicio_recorrido import replay_recorrido as R
from prediccion.replay import core, prior_ramal, run
from red import path_reference as PR

ROOT = R.ROOT
OUT = ROOT / "data/ml/replay/recorrido/run_bis"
THR_GRID = [(l, h) for l in (10, 20, 30) for h in (60, 80, 90)]
EXTRA_CTRL = {"ctrl_min_tok01": ("prior", "token", 0.1), "ctrl_min_v02": ("v0", "token", 0.2), "ctrl_min_v05": ("v0", "token", 0.5)}
VAR_NAMES = R.VAR_NAMES + ("ctrl_min_tok02", "ctrl_min_tok05") + tuple(EXTRA_CTRL) + tuple(f"pthr_{l}_{h}" for l, h in THR_GRID)

_parse_base = R._parse
_list_for0 = prior_ramal.list_for


def _parse(var):
    if var.startswith("pthr_"):
        return ("prior", "token", "ii")
    return _parse_base(var)


def _list_for(var, base_lst, preds, ctx, t):
    if not var.startswith("pthr_"):
        return _list_for0(var, base_lst, preds, ctx, t)
    _, l, h = var.split("_")
    lo, hi = prior_ramal.THR_LOW, prior_ramal.THR_HIGH
    prior_ramal.THR_LOW, prior_ramal.THR_HIGH = int(l) / 100, int(h) / 100
    try:
        return _list_for0("prior_token_ii", base_lst, preds, ctx, t)
    finally:
        prior_ramal.THR_LOW, prior_ramal.THR_HIGH = lo, hi


def _patch():
    prior_ramal.CTRL.update(EXTRA_CTRL)
    prior_ramal.VARIANTS = tuple(prior_ramal.VARIANTS) + tuple(v for v in VAR_NAMES if v not in prior_ramal.VARIANTS)
    prior_ramal.parse = _parse
    prior_ramal.list_for = _list_for


def _slim(df):
    for c in df.columns:
        if df[c].dtype == "float64":
            df[c] = df[c].astype("float32")
    return df


def run_tarea(a):
    day, lines, kw = a
    out = Path(kw["out"])
    todo = [ln for ln in lines if not (out / f"{day}_{ln}.inst.parquet").exists()]
    if not todo:
        return day, lines, 0.0
    _patch()
    t0 = time.time()
    bundle = PR.load_bundle(kw["model"])
    per_line = run.load_day(day, set(todo), kw["data_dir"], kw["label_map"], kw["shapes_dir"])
    insts = core.instants_for_day(day, step_min=10)
    variants = ("base",) + VAR_NAMES
    for ln in todo:
        vs = list(per_line.get(ln, {}).values())
        if not vs:
            continue
        stops = core.prepare_stops(bundle, ln, kw["shapes_dir"], 40)
        pctx = R.RecorridoCtx(day, ln)
        with core.memoized():
            rv, ri = core.evaluate_line(bundle, ln, vs, stops, insts, variants, day, prior_ctx=pctx)
            core.MEMO.clear()
        v = pd.DataFrame(rv)
        v = v[v.listed | (v.tp2_s <= 600)]
        _slim(v).to_parquet(out / f"{day}_{ln}.veh.parquet")
        _slim(pd.DataFrame(ri)).to_parquet(out / f"{day}_{ln}.inst.parquet")
        print(f"{day} {ln}: {len(stops)} paradas, {len(vs)} coches, {time.time()-t0:.0f}s", flush=True)
    return day, todo, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--chunks", type=int, default=6)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--model", default=str(ROOT / "data/ml/export/path_v4_l1_s1_r20261126"))
    ap.add_argument("--shapes-dir", default=str(ROOT.parent / "proyectoconsola/data/line_shapes"))
    ap.add_argument("--data-dir", default="Z:/grabaciones")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    kw = dict(out=a.out, model=a.model, shapes_dir=a.shapes_dir, data_dir=a.data_dir, label_map=str(ROOT / "LABEL_LINE_MAP.json"))
    (Path(a.out) / f"run_meta_{time.strftime('%H%M%S')}.json").write_text(json.dumps(
        {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": a.model, "days": a.days, "lines": a.lines, "variants": ["base", *VAR_NAMES],
         "etapa": "5a-bis"}, indent=1), encoding="utf-8")
    lines = a.lines.split(",")
    chunks = [lines[i::a.chunks] for i in range(a.chunks)]
    tareas = [(d, c, kw) for d in a.days.split(",") for c in chunks]
    with ProcessPoolExecutor(a.workers) as ex:
        for day, ls, el in ex.map(run_tarea, tareas):
            print("hecho", day, ls, f"{el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
