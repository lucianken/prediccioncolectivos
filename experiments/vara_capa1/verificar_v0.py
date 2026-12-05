"""Compara pA de `replay_e1.py` con la p de v0 grabada por `red.grabacion` (por defecto G1: data/ml/replay/recorrido_g1/{dia}_v0*.parquet).

Para cada fila de V (coche, parada, t) junta los candidatos de v0 del lote t del mismo coche y calcula
  P_lista    = suma de p de los candidatos que tienen la parada en su lista (definicion de ARQUITECTURA §5),
  P_adelante = idem, solo los que ademas la tienen por delante (d_parada - d_m >= 0).
  python -m experiments.vara_capa1.verificar_v0 --day 2026-09-15 --line 39
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from prediccion.replay import core, geometria
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[2]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
GRAB = ROOT / "data/ml/replay/recorrido_g1"
MODEL = geometria.G1_EXPORT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default="2026-09-15")
    ap.add_argument("--line", default="39")
    ap.add_argument("--e1", default=str(E1))
    ap.add_argument("--grab", default=str(GRAB))
    ap.add_argument("--model", default=str(MODEL))
    ap.add_argument("--shapes-dir", default="", help="line_shapes; por defecto G1")
    a = ap.parse_args()
    E1_, GRAB_, SHAPES = Path(a.e1), Path(a.grab), a.shapes_dir or str(geometria.g1_dir())
    df = pd.read_parquet(E1_ / f"{a.day}_{a.line}.parquet")
    df = df[df.in_v].copy()
    g = pd.concat([pd.read_parquet(f, filters=[("line", "=", a.line)]) for f in sorted(GRAB_.glob(f"{a.day}_v0*.parquet"))])
    g = g[g.p.notna()]
    bundle = PR.load_bundle(a.model)
    stops = {s.id: s for s in core.prepare_stops(bundle, a.line, str(SHAPES), 40)}
    cand = {(int(t), str(v)): list(zip(x.shape_id, x.p, x.d_m)) for (t, v), x in g.groupby(["lote_ts", "id"])}
    pl, pad, nc = [], [], []
    for r in df.itertuples():
        c = cand.get((int(r.t), str(r.vehicle)))
        if c is None:
            pl.append(np.nan); pad.append(np.nan); nc.append(0)
            continue
        sv = stops[r.stop_id].serving
        pl.append(sum(p for s, p, d in c if s in sv))
        pad.append(sum(p for s, p, d in c if s in sv and sv[s] - d >= 0))
        nc.append(len(c))
    df["P_lista"], df["P_adelante"], df["n_v0"] = pl, pad, nc
    m = df.n_v0 > 0
    print(f"filas V: {len(df)}; con coche en la grabacion v0: {m.sum()} ({m.mean():.1%})")
    x = df[m]
    for c in ("P_lista", "P_adelante"):
        dif = (x[c] - x.pA).abs()
        print(f"{c}: |dif| <= 0.002 en {np.mean(dif <= 2e-3):.2%}; media pA {x.pA.mean():.4f} vs {x[c].mean():.4f}")
    print(f"n_comp == n candidatos v0: {np.mean(x.n_comp == x.n_v0):.2%}")
    dif = x[(x.P_adelante - x.pA).abs() > 2e-3]
    print("ejemplos de diferencia P_adelante vs pA:")
    print(dif[["stop_id", "t", "vehicle", "pA", "n_comp", "n_pasa", "P_lista", "P_adelante", "n_v0", "age_s"]].head(15).to_string())


if __name__ == "__main__":
    main()
