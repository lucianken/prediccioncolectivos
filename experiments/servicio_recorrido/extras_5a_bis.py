"""Etapa 5a-bis, extras: (a) por que ctrl_min tiene menor MAE (instantes donde su primer arribo difiere del de base); (b) lineas que empeoran con el prior
activado en todas, en la mitad de dias de validacion. Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.extras_5a_bis"""
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido import analisis_5a_bis as A
from prediccion.replay import metrics as M

ROOT = Path(__file__).resolve().parents[2]
run = ROOT / "data/ml/replay/recorrido/run_bis"
rows = []
for f in sorted(run.glob("*.inst.parquet")):
    i = pd.read_parquet(f, columns=["variant", "stop_id", "t", "ann0_any_s", "ann0_seguro_s", "real_next2_s", "unv_first_s", "has_seguro"])
    i = i[i.variant.isin(["base", "ctrl_min"])]
    real = i.real_next2_s
    ok = ~M._unverifiable(i, real) & (real >= 180) & (real <= 420)
    i = i[ok]
    b = i[i.variant == "base"].set_index(["stop_id", "t"])
    c = i[i.variant == "ctrl_min"].set_index(["stop_id", "t"])
    c = c.reindex(b.index)
    d = pd.DataFrame({"eb": (b.ann0_any_s - b.real_next2_s).abs(), "ec": (c.ann0_any_s - c.real_next2_s).abs(), "hs": b.has_seguro, "ab": b.ann0_any_s, "ac": c.ann0_any_s})
    rows.append(d.dropna(subset=["eb", "ec"]))
d = pd.concat(rows)
dif = (d.ab != d.ac)
print(f"instantes con anuncio en banda: {len(d)}; el primer arribo de ctrl_min difiere del de base en {100*dif.mean():.1f} %")
print(f"MAE base/ctrl_min en los que difieren: {d.eb[dif].mean():.1f} / {d.ec[dif].mean():.1f} s (n={int(dif.sum())}); en los que no difieren: {d.eb[~dif].mean():.1f} s (n={int((~dif).sum())})")
print(f"con «viene» (seguro) vacio en base: {100*(~d.hs).mean():.1f} % de los instantes; MAE base/ctrl_min ahi: {d.eb[~d.hs].mean():.1f} / {d.ec[~d.hs].mean():.1f} s; con seguro: {d.eb[d.hs].mean():.1f} / {d.ec[d.hs].mean():.1f}")
print(f"ctrl_min anuncia un coche mas temprano que base en {100*(d.ac<d.ab).mean():.1f} % de los instantes")

df = pd.read_parquet(ROOT / "data/ml/replay/recorrido/cl/bis.parquet")
days = sorted(df.day.unique())
lines = sorted(df.line.unique(), key=int)
print("\nPrior (regla ii 0,2/0,8) activado en las 78 lineas; lineas que empeoran en validacion (IC95 > 0) por mitad de dias:")
for hold in ([days[2], days[3]], [days[0], days[1]], [days[1], days[3]]):
    for v in (A.PRI, "pthr_30_60"):
        w = A.per_line(df[df.day.isin(hold)], v, A.BASE, lines)
        print(f"{hold} {v}: empeora sig fantasma {int((w.fa_lo>0).sum())}, no anunciado {int((w.om_lo>0).sum())}, alguna {int(((w.fa_lo>0)|(w.om_lo>0)).sum())}; "
              f"mejora sig fantasma {int((w.fa_hi<0).sum())}, no anunciado {int((w.om_hi<0).sum())}; MAE empeora sig {int((w.mae_lo>0).sum())}")
