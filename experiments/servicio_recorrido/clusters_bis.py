"""Etapa 5a-bis: de las corridas de replay (inst/veh por linea-dia) a una tabla chica por (variante, linea, dia, parada).

Por cluster y variante se guardan sumas y conteos de:
  e_*   MAE del primer arribo anunciado en la banda 3-7 min (vara corregida; sin pasos previos no verificables)
        own = instantes de la banda donde ESA variante anuncia algo; S = instantes de la banda donde TODAS las variantes de la corrida anuncian
        (el conjunto comparable); band_n = instantes de la banda (verificables), igual para todas.
  fa_*  bondi fantasma (coches listados, ETA anunciado <= HORIZON, verificables, sin paso real ni paso previo): all = todos los instantes,
        S = solo los instantes del conjunto S.
  om_*  no anunciado (coche con ping vigente que pasa en <= 10 min y no esta listado): all / S.
Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.clusters_bis --run data/ml/replay/recorrido/run [--out cl.parquet]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from prediccion.replay import metrics as M

KEY = ["stop_id", "t"]


def one(inst, veh):
    real = inst.real_next2_s
    unv = M._unverifiable(inst, real)
    band = inst[~unv & (real >= 180) & (real <= 420)]
    vs = sorted(inst.variant.unique())
    ann = band.pivot(index=KEY, columns="variant", values="ann0_any_s")
    real_b = band[band.variant == vs[0]].set_index(KEY).real_next2_s
    ann = ann.reindex(real_b.index)
    S = ann.notna().all(axis=1)
    err = ann.sub(real_b, axis=0).abs()
    rows = []
    sidx = ann.index[S]
    bn = ann.groupby(level=0).size()
    for v in vs:
        e = err[v]
        own = e.dropna()
        r = pd.concat({"band_n": bn, "e_own_sum": own.groupby(level=0).sum(), "e_own_n": own.groupby(level=0).size(),
                       "e_S_sum": e[S].groupby(level=0).sum(), "e_S_n": e[S].groupby(level=0).size()}, axis=1)
        r.index.name = "stop_id"
        cols = {}
        w = veh[veh.variant == v]
        l = w[w.listed]
        fuera = l.eta0_s > M.HORIZON_S
        unvv = ~fuera & l.tp2_s.isna() & l.unv
        b = l[~fuera & ~unvv]
        fa = (b.tp2_s.isna() & ~b.past).astype("float32")
        inS = pd.MultiIndex.from_frame(b[KEY]).isin(sidx)
        cols["fa_sum"] = fa.groupby(b.stop_id).sum()
        cols["fa_n"] = fa.groupby(b.stop_id).size()
        cols["fa_S_sum"] = fa[inS].groupby(b.stop_id[inS]).sum()
        cols["fa_S_n"] = fa[inS].groupby(b.stop_id[inS]).size()
        p = w[(w.tp2_s <= 600) & w.visible]
        om = (~p.listed).astype("float32")
        inS = pd.MultiIndex.from_frame(p[KEY]).isin(sidx)
        cols["om_sum"] = om.groupby(p.stop_id).sum()
        cols["om_n"] = om.groupby(p.stop_id).size()
        cols["om_S_sum"] = om[inS].groupby(p.stop_id[inS]).sum()
        cols["om_S_n"] = om[inS].groupby(p.stop_id[inS]).size()
        r = pd.concat([r, pd.concat(cols, axis=1)], axis=1)
        r["variant"] = v
        rows.append(r.fillna(0).reset_index().rename(columns={"index": "stop_id"}))
    return pd.concat(rows, ignore_index=True)


def build(run, out=None):
    run = Path(run)
    res = []
    for f in sorted(run.glob("*.inst.parquet")):
        veh = run / f.name.replace(".inst.", ".veh.")
        if not veh.exists():
            continue
        inst = pd.read_parquet(f)
        r = one(inst, pd.read_parquet(veh))
        r["line"], r["day"] = inst.line.iloc[0], inst.day.iloc[0]
        res.append(r)
    df = pd.concat(res, ignore_index=True)
    if out:
        df.to_parquet(out)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = build(a.run, a.out)
    print(d.shape, d.variant.nunique(), d.line.nunique(), d.day.nunique())
