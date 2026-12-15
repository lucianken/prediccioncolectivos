"""Tareas 1b y 1c: todas las líneas, 7 días de octubre. Entrada: data/ml/expost_extremos/oct7/*.parquet (viajes.py).
Salidas: salidas/cambios_por_linea.csv, salidas/transiciones.csv, salidas/muestra_espurios.csv, salidas/linea_34.txt, salidas/linea_132.txt
  python -m experiments.expost_extremos.medir_oct7  (PYTHONPATH=.)"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "salidas"


def main():
    v = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/ml/expost_extremos/oct7").glob("*.parquet"))], ignore_index=True)
    v["ch"] = v.sh_old != v.sh_new
    v["ch_ref"] = v.sh_old != v.sh_noext
    v["frac_old"] = v.len_old.notna()
    # lineas con fraccionados: shape ids 'propio_' o recorridos de largo muy distinto en la misma linea
    prop = v.groupby("line").apply(lambda g: bool(g.sh_new.str.startswith("propio_").any() or g.sh_old.str.startswith("propio_").any()), include_groups=False)
    por = v.groupby("line").agg(viajes=("ch", "size"), cambian=("ch", "sum"), cambia_refactor=("ch_ref", "sum")).assign(
        pct=lambda d: 100 * d.cambian / d.viajes, pct_refactor=lambda d: 100 * d.cambia_refactor / d.viajes)
    por["con_propios"] = prop
    por = por.sort_values("pct", ascending=False)
    por.to_csv(OUT / "cambios_por_linea.csv")
    sin = por[~por.con_propios]
    print(f"viajes {len(v)}; cambian {int(v.ch.sum())} ({100 * v.ch.mean():.2f} %); por refactor (noext) {int(v.ch_ref.sum())}")
    print(f"líneas sin recorridos propios: viajes {int(sin.viajes.sum())}, cambian {int(sin.cambian.sum())} ({100 * sin.cambian.sum() / sin.viajes.sum():.2f} %), refactor {int(sin.cambia_refactor.sum())}")
    print(por.head(40).round(2).to_string())
    # transiciones
    c = v[v.ch].copy()
    c["dir"] = np.where(c.len_new < 0.98 * c.len_old, "a_mas_corto", np.where(c.len_new > 1.02 * c.len_old, "a_mas_largo", "similar"))
    tr = c.groupby(["line", "sh_old", "sh_new", "dir"]).size().rename("n").reset_index().sort_values("n", ascending=False)
    tr.to_csv(OUT / "transiciones.csv", index=False)
    print(tr.head(40).to_string())
    print(c.groupby(["con_propios" if False else "dir"]).size())


if __name__ == "__main__":
    main()
