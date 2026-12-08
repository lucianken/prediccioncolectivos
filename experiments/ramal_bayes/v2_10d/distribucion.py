"""Distribucion por linea de lo que queda despues del filtro: masa de error de F2 por encima del oraculo, contra la de v0.

Masas absolutas (sumas de los terminos por fila de la vara, 10 dias, sin ponderar por tipo de dia) del conjunto 2-15 min, de
`data/ml/ramal_bayes/v2_10d/sumas_todo.parquet` (vara.py):
- Brier: sum (P - y)^2; fantasma: sum P (1 - y); no anunciado: sum (1 - P) y (filas de V).
- Residuo de una fuente X = masa de X - masa de D (oraculo) por linea. Concentracion (como `vara_capa1/distribucion/`): cuantas
  lineas, de mayor a menor residuo, hacen el 50 % / 80 % del residuo positivo total; top 15 con su parte del residuo y su
  parte de las filas de V. Lineas con residuo negativo (X mejor que el oraculo en esa metrica) no suman y se cuentan aparte.
Salidas: salidas/distribucion_por_linea.csv, salidas/distribucion_concentracion.csv, salidas/distribucion_top15.csv.
  python -m experiments.ramal_bayes.v2_10d.distribucion
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2_10d.vara import DATA, OUT

FUENTES = ("A", "F2-cal", "F2-mlb")
METRICAS = {"brier": "Brier", "fantasma": "fantasma", "no_anunciado": "no anunciado"}


def tabla():
    s = pd.read_parquet(DATA / "sumas_todo.parquet").xs(("2-15", "todo"), level=(0, 1)).groupby(level=0).sum()
    t = pd.DataFrame(index=s.index)
    t["filas"] = s["n|n"]
    for m in METRICAS:
        t[f"{m}_D"] = s[f"D_{m}|n"]
        for f in FUENTES:
            t[f"{m}_{f}"] = s[f"{f}_{m}|n"]
            t[f"{m}_{f}-D"] = t[f"{m}_{f}"] - t[f"{m}_D"]
    return t


def concentracion(t, col, n_top=15):
    v = t[col]
    pos = v.clip(lower=0)
    tot = pos.sum()
    o = (pos / tot).sort_values(ascending=False)
    cum = o.cumsum().to_numpy()
    sb = t.filas / t.filas.sum()
    top = o.head(n_top)
    fila = {"residuo": col, "masa_total": float(v.sum()), "masa_positiva": float(tot), "lineas_negativas": int((v < 0).sum()),
            "masa_negativa": float(v[v < 0].sum()), "n_lineas_50": int((cum < 0.5 - 1e-12).sum() + 1),
            "n_lineas_80": int((cum < 0.8 - 1e-12).sum() + 1),
            "ref_filas_n50": int((sb.sort_values(ascending=False).cumsum().to_numpy() < 0.5 - 1e-12).sum() + 1),
            "ref_filas_n80": int((sb.sort_values(ascending=False).cumsum().to_numpy() < 0.8 - 1e-12).sum() + 1),
            f"top{n_top}_share": 100 * float(top.sum()), f"top{n_top}_share_filas": 100 * float(sb[top.index].sum()),
            f"top{n_top}": ", ".join(f"{ln} ({100 * x:.1f}/{100 * sb[ln]:.1f})" for ln, x in top.items())}
    tops = pd.DataFrame({"residuo": col, "rank": range(1, len(top) + 1), "linea": top.index, "masa": v[top.index].to_numpy(),
                         "share_residuo": 100 * top.to_numpy(), "share_filas": 100 * sb[top.index].to_numpy()})
    return fila, tops


def main():
    t = tabla()
    t.reset_index(names="linea").round(3).to_csv(OUT / "distribucion_por_linea.csv", index=False)
    filas, tops = [], []
    for m in METRICAS:
        for f in FUENTES:
            r = concentracion(t, f"{m}_{f}-D")
            filas.append(r[0]); tops.append(r[1])
    c = pd.DataFrame(filas)
    c.round(4).to_csv(OUT / "distribucion_concentracion.csv", index=False)
    pd.concat(tops).round(4).to_csv(OUT / "distribucion_top15.csv", index=False)
    # cuanto del residuo de A cierra F2-cal en las lineas que concentran el residuo de F2-cal
    print(c.drop(columns=[x for x in c.columns if x.startswith("top15") and x != "top15_share"]).to_string(), flush=True)


if __name__ == "__main__":
    sys.exit(main())
