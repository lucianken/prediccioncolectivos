"""Masa de fantasma del oraculo (sum pD_eff * (1 - y)) por causa, por linea y conjunto. Reusa filas() y las causas de la capa 1.
  python -m experiments.vara_capa1.distribucion.oraculo_causas
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1.correr import E1, FC, filas
from experiments.vara_capa1.distribucion import SALIDAS


def por_archivo(f) -> pd.DataFrame:
    df = filas(f)
    y = M.verdad(df, C.H40, "excluir", "error")
    conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "").astype(object)
    pA, pDr = df.pA.to_numpy(float), df.pD.to_numpy(float)
    pD = np.where(np.isnan(pDr), pA, pDr)
    ok = (conj != "") & ~np.isnan(y) & ~np.isnan(pD)
    cf = C.causa_fantasma(pDr, df.past.to_numpy(bool), df.espera.to_numpy(bool), df.alcanza_s.to_numpy(float),
                          df.sentido_ok.to_numpy(float))
    m = np.where(ok, pD * (1 - np.where(ok, y, 0.0)), 0.0)
    x = pd.DataFrame({"line": df.line.to_numpy(), "conj": conj, **{f"fcD_{c}": m * (cf == c) for c in FC}})
    return x[conj != ""].groupby(["conj", "line"]).sum()


def main():
    t = pd.concat([por_archivo(f) for f in sorted(E1.glob("*.parquet"))]).groupby(level=[0, 1]).sum()
    t.to_csv(SALIDAS / "oraculo_causas_por_linea.csv")
    print(t.groupby(level=0).sum().T)


if __name__ == "__main__":
    sys.exit(main())
