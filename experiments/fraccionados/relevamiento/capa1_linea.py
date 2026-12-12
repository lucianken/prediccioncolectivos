"""Capa 1 (ARQUITECTURA §5) por línea, antes / después de cargar los propios de medición: v0 (pA) y oráculo (pD; sin ex post
usa pA), conjunto 2–15 min, mismas paradas y mismos 10 días.

Antes = `data/ml/replay/metricas_v2/e1_g1p_10d` (G1 + 34A); después = `data/ml/relevamiento/e1_despues` (G1 + 34A + propios de
`propios/`, `replay_fijo.py`). Verdad, conjuntos y términos: `experiments/vara_capa1/capa1.py` y `metricas_v2/metricas.py`
(cruce firme en (t, t + 40 min], no verificables fuera, «ya pasó» = 0).
Métricas: bondi fantasma Σ P(1 − y) / Σ P; bondi no anunciado dentro de V Σ (1 − P) y / Σ y; no anunciado sobre todos los
pasos (los fuera de V cuentan 1); Brier. Micro (sumas) y macro por parada (promedio entre paradas de la tasa de cada parada,
juntando sus días; días sin ponderar por tipo). IC95 de después − antes: bootstrap pareado por parada (B = 1000).
Salida: salidas/capa1_lineas.csv
  python -m experiments.fraccionados.relevamiento.capa1_linea --lineas 117,152,164,194
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[3]
ANTES = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
DESPUES = ROOT / "data/ml/relevamiento/e1_despues"
OUT = Path(__file__).resolve().parent / "salidas"
COLS = ["line", "day", "stop_id", "t", "vehicle", "in_v", "visible", "eta0", "tp", "unv_s", "past", "pA", "pD"]
MET = ("fantasma", "no_anunciado", "brier", "noan_pasos")


def sumas(f: Path) -> pd.DataFrame:
    df = pd.read_parquet(f)
    y = M.verdad(df, C.H40, "excluir", "error")
    inv = df.in_v.to_numpy(bool)
    eta = df.eta0.to_numpy(float)
    conj = np.where(inv, C.asignar_conjunto(eta), "")
    k = conj == "2-15"
    pA = df.pA.to_numpy(float)
    pDr = df.pD.to_numpy(float)
    pD = np.where(np.isnan(pDr), pA, pDr)
    cols = {}
    for s, P in (("A", pA), ("D", pD)):
        for m, (n, d) in C.terminos(P, y, k).items():
            cols[f"{s}_{m}|n"], cols[f"{s}_{m}|d"] = np.asarray(n, float), np.asarray(d, float)
        # no anunciado sobre todos los pasos: los coches que cruzan firme en (t, t + 40]; fuera de V por tiempo real de paso
        tp = df.tp.to_numpy(float)
        cr = np.where(inv, conj, C.asignar_conjunto(tp))
        paso = (cr == "2-15") & (tp <= C.H40)
        cols[f"{s}_noan_pasos|n"] = np.where(paso, np.where(inv, 1 - np.nan_to_num(P), 1.0), 0.0)
        cols[f"{s}_noan_pasos|d"] = paso.astype(float)
    x = pd.DataFrame(cols)
    x["stop_id"] = df.stop_id.to_numpy()
    return x.groupby("stop_id").sum()


def linea(ln: str, dias: list[str]) -> dict:
    S = {}
    for nombre, d in (("antes", ANTES), ("despues", DESPUES)):
        fs = [d / f"{dia}_{ln}.parquet" for dia in dias]
        fs = [f for f in fs if f.exists()]
        S[nombre] = pd.concat([sumas(f) for f in fs]).groupby(level=0).sum()
        S[nombre + "_dias"] = len(fs)
    paradas = S["antes"].index.intersection(S["despues"].index)
    a, b = S["antes"].loc[paradas], S["despues"].loc[paradas]

    def tasas(x, idx=None):
        x = x if idx is None else x.iloc[idx]
        out = {}
        for s in ("A", "D"):
            for m in MET:
                n, d = x[f"{s}_{m}|n"].to_numpy(), x[f"{s}_{m}|d"].to_numpy()
                out[f"{s}_{m}_micro"] = n.sum() / d.sum() if d.sum() else np.nan
                with np.errstate(invalid="ignore", divide="ignore"):
                    out[f"{s}_{m}_macro"] = np.nanmean(np.where(d > 0, n / d, np.nan))
        return out

    ta, tb = tasas(a), tasas(b)
    rng = np.random.default_rng(0)
    boot = []
    for _ in range(1000):
        idx = rng.integers(0, len(paradas), len(paradas))
        xa, xb = tasas(a, idx), tasas(b, idx)
        boot.append({k: xb[k] - xa[k] for k in xa})
    B = pd.DataFrame(boot)
    fila = {"linea": ln, "dias": S["antes_dias"], "dias_despues": S["despues_dias"], "paradas": len(paradas),
            "n_2_15_antes": int(a["A_brier|d"].sum()), "n_2_15_despues": int(b["A_brier|d"].sum())}
    for k in ta:
        lo, hi = np.nanpercentile(B[k], [2.5, 97.5])
        fila[f"{k}|antes"] = ta[k]
        fila[f"{k}|despues"] = tb[k]
        fila[f"{k}|dif"] = tb[k] - ta[k]
        fila[f"{k}|ic"] = f"[{lo:+.4f}, {hi:+.4f}]"
    return fila


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lineas", required=True)
    ap.add_argument("--dias", default="2026-09-15,2026-09-16,2026-10-08,2026-10-09,2026-10-05,2026-10-07,2026-09-19,"
                                      "2026-10-10,2026-10-04,2026-10-12")
    a = ap.parse_args()
    R = pd.DataFrame([linea(ln, a.dias.split(",")) for ln in a.lineas.split(",")])
    OUT.mkdir(exist_ok=True)
    R.to_csv(OUT / "capa1_lineas.csv", index=False)
    cols = ["linea", "paradas", "n_2_15_antes", "n_2_15_despues"]
    for s in ("A", "D"):
        for m in ("fantasma", "no_anunciado", "noan_pasos", "brier"):
            k = f"{s}_{m}_macro"
            cols += [f"{k}|antes", f"{k}|despues", f"{k}|ic"]
    with pd.option_context("display.width", 300, "display.max_columns", 60):
        print(R[cols].round(4).T.to_string())
    return R


if __name__ == "__main__":
    sys.exit(main())
