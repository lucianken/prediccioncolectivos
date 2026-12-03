"""Etapa 5a: replay (vara de producto) con la `p` por candidato que escribio `python -m red.grabacion`.

Reusa `prediccion.replay` tal cual: `core.evaluate_line` calcula `base` (la app de hoy) y, sobre las MISMAS predicciones, las variantes
de `prior_ramal.list_for` (reglas i, ii, iii). La unica diferencia con la variante `prior` de hoy es de donde sale P(pasa por la parada):
aca = suma de las `p` de los candidatos del coche que sirven la parada, leidas del parquet de `red.grabacion` (lote en t, coche, candidato),
renormalizada sobre los recorridos compatibles de `base`; el coche tiene que estar en «puede venir» (como `PriorCtx.probs`).
Fuentes: kind `prior` = parquet con PriorCabecera, kind `v0` = parquet con ReglaV0 (1/n). Variantes:
  prior_token_{i,ii,iii}   (prior de cabecera), v0_token_{i,ii,iii} (control: mismas reglas con 1/n), ctrl_min (control de la regla iii sin P).
Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.replay_recorrido --days d1,d2 --lines 39,168 --workers 3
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

from prediccion.replay import core, prior_ramal, run
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[2]
GRAB = ROOT / "data/ml/replay/recorrido"
LINES = "39,168,132,106,42,33,110,181,9,20,85,180,98,188"
VAR_NAMES = ("prior_token_i", "prior_token_ii", "prior_token_iii", "v0_token_i", "v0_token_ii", "v0_token_iii", "ctrl_min")
MAX_LOTE_AGE_S = 90.0

_parse0 = prior_ramal.parse


def _parse(var):
    return ("v0", "token", var.split("_")[2]) if var.startswith("v0_") else _parse0(var)


class RecorridoCtx:
    """Hace de `PriorCtx` para `list_for`: `probs(preds, t, kind, mode)` con la p de red.grabacion."""

    def __init__(self, day: str, line: str, grab_dir=GRAB):
        self.by = {}
        for kind in ("prior", "v0"):
            f = pd.concat([pd.read_parquet(x, columns=["lote_ts", "id", "line", "shape_id", "p"], filters=[("line", "=", line)])
                           for x in sorted(Path(grab_dir).glob(f"{day}_{kind}*.parquet"))])
            f = f[f.shape_id.notna()]
            d = {}
            for (ts, vid), g in f.groupby(["lote_ts", "id"]):
                d[(int(ts), str(vid))] = dict(zip(g.shape_id, g.p))
            self.by[kind] = d
        self.lotes = sorted({k[0] for k in self.by["v0"]})
        self.stats = {"coche_pv": 0, "con_p": 0, "comp_fuera_de_red": 0, "comp_total": 0, "prior_difiere_de_v0": 0}

    def probs(self, preds: dict, t: float, kind: str, mode: str) -> dict:
        i = np.searchsorted(self.lotes, t, side="right") - 1
        if i < 0 or t - self.lotes[i] > MAX_LOTE_AGE_S:
            return {}
        lote = self.lotes[i]
        out = {}
        for vid, r in preds.items():
            if not r or r.get("group") != "puede_venir" or r.get("eta_s") is None:
                continue
            pm = self.by[kind].get((lote, str(vid)))
            if pm is None:
                continue
            comp = r["compatible"]
            w = np.array([pm.get(k["shape_id"], 0.0) for k in comp])
            if kind == "v0":
                self.stats["coche_pv"] += 1
                self.stats["comp_total"] += len(comp)
                self.stats["comp_fuera_de_red"] += int((w == 0).sum())
            if w.sum() <= 0:
                continue
            out[vid] = float(sum(wi for wi, k in zip(w, comp) if k["passes"]) / w.sum())
        return out


def run_tarea(a):
    day, lines, kw = a
    out = Path(kw["out"])
    todo = [ln for ln in lines if not (out / f"{day}_{ln}.inst.parquet").exists()]
    if not todo:
        return day, lines, 0.0, {}
    prior_ramal.VARIANTS = tuple(prior_ramal.VARIANTS) + tuple(v for v in VAR_NAMES if v not in prior_ramal.VARIANTS)
    prior_ramal.parse = _parse
    t0 = time.time()
    bundle = PR.load_bundle(kw["model"])
    per_line = run.load_day(day, set(todo), kw["data_dir"], kw["label_map"], kw["shapes_dir"])
    insts = core.instants_for_day(day, step_min=10)
    variants = ("base",) + VAR_NAMES
    stats = {}
    for ln in todo:
        vs = list(per_line.get(ln, {}).values())
        if not vs:
            continue
        stops = core.prepare_stops(bundle, ln, kw["shapes_dir"], 40)
        pctx = RecorridoCtx(day, ln)
        with core.memoized():
            rv, ri = core.evaluate_line(bundle, ln, vs, stops, insts, variants, day, prior_ctx=pctx)
            core.MEMO.clear()
        pd.DataFrame(rv).to_parquet(out / f"{day}_{ln}.veh.parquet")
        pd.DataFrame(ri).to_parquet(out / f"{day}_{ln}.inst.parquet")
        stats[ln] = pctx.stats
        print(f"{day} {ln}: {len(stops)} paradas, {len(vs)} coches, {time.time()-t0:.0f}s", flush=True)
    return day, todo, time.time() - t0, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--lines", default=LINES)
    ap.add_argument("--chunks", type=int, default=3, help="partes en que se reparten las lineas de cada dia")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(GRAB / "run"))
    ap.add_argument("--model", default=str(ROOT / "data/ml/export/path_v4_l1_s1_r20261126"))
    ap.add_argument("--shapes-dir", default=str(ROOT.parent / "proyectoconsola/data/line_shapes"))
    ap.add_argument("--data-dir", default="Z:/grabaciones")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    kw = dict(out=a.out, model=a.model, shapes_dir=a.shapes_dir, data_dir=a.data_dir, label_map=str(ROOT / "LABEL_LINE_MAP.json"))
    run.write_run_meta(a.out, {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": a.model, "days": a.days, "lines": a.lines,
                               "variants": ["base", *VAR_NAMES], "shapes_dir": a.shapes_dir, "etapa": "5a"})
    lines = a.lines.split(",")
    chunks = [lines[i::a.chunks] for i in range(a.chunks)]
    tareas = [(d, c, kw) for d in a.days.split(",") for c in chunks]
    allstats = {}
    with ProcessPoolExecutor(a.workers) as ex:
        for day, ls, el, st in ex.map(run_tarea, tareas):
            allstats.update({f"{day}_{k}": v for k, v in st.items()})
            print("hecho", day, ls, f"{el:.0f}s", flush=True)
    (Path(a.out) / "stats_candidatos.json").write_text(json.dumps(allstats, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
