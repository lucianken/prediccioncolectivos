"""Vara de la capa 1 (2-15 min) restringida a 61 y 62, antes y despues de unir el historial por patente. Bootstrap dia -> parada
por linea (pareado antes/despues); macro = promedio de las 2 lineas (sin remuestrear lineas), micro = puntos pooled.
  python -m experiments.ramal_bayes.v2.patente_61_62.vara_61_62"""
from __future__ import annotations
import sys
import numpy as np, pandas as pd
from experiments.ramal_bayes.v2 import vara as VA
from experiments.ramal_bayes.v2.correr import MEDICION
from experiments.ramal_bayes.v2.patente_61_62.leer import CACHE
from experiments.servicio_recorrido.metricas_v2 import metricas as M

OUT = VA.HERE / "patente_61_62/salidas"
LIN = ("61", "62")
SRC = VA.SRC


def sumas(carpeta):
    t = []
    for day in MEDICION:
        for ln in LIN:
            df = pd.read_parquet(VA.E1 / f"{day}_{ln}.parquet", columns=VA.COLS)
            g = pd.read_parquet(CACHE / carpeta / f"{day}_{ln}.parquet")
            x, _, _ = VA.terminos_archivo(df, g)
            num = [c for c in x.columns if "|" in c]
            t.append(x.groupby(["conj", "todo", "line", "day", "stop_id"])[num].sum())
    return pd.concat(t).groupby(level=[0, 1, 2, 3, 4]).sum()


def main():
    OUT.mkdir(exist_ok=True)
    S = {k: sumas(f"pF_{k}") for k in ("antes", "despues")}
    boot = M.Boot(S["antes"].index.droplevel([0, 1]).unique(), B=1000)
    rows = []
    for conj in ("2-15",):
        s = {k: v.xs((conj, "todo"), level=(0, 1)) for k, v in S.items()}
        for m in VA.MET:
            k = 1.0 if m == "brier" else 100.0
            nd = 3 if m == "brier" else 1
            for src in SRC:
                if src in ("A", "D"):
                    # A y D no dependen del historial: iguales antes y despues
                    pass
                for cond in ("antes", "despues"):
                    pu, dr = boot.lineas_valores(s[cond], f"{src}_{m}")
                    for i, ln in enumerate(boot.lineas):
                        rows.append(dict(m=m, src=src, cond=cond, linea=ln, v=pu[i], dr=dr[:, i]))
                    rows.append(dict(m=m, src=src, cond=cond, linea="macro", v=np.nanmean(pu), dr=np.nanmean(dr, axis=1)))
                    n = s[cond][f"{src}_{m}|n"].sum(); d = s[cond][f"{src}_{m}|d"].sum()
                    rows.append(dict(m=m, src=src, cond=cond, linea="micro", v=n / d, dr=np.full(1000, np.nan)))
    R = pd.DataFrame(rows)
    out = []
    for (m, src, linea), g in R.groupby(["m", "src", "linea"], sort=False):
        a, b = g[g.cond == "antes"].iloc[0], g[g.cond == "despues"].iloc[0]
        k = 1.0 if m == "brier" else 100.0
        nd = 3 if m == "brier" else 2
        lo, hi = M.ic(b.dr - a.dr)
        out.append(dict(metrica=m, fuente=src, linea=linea, antes=round(k * a.v, nd + 1), despues=round(k * b.v, nd + 1),
                        dif=round(k * (b.v - a.v), nd + 1), lo=round(k * lo, nd + 1), hi=round(k * hi, nd + 1)))
    o = pd.DataFrame(out)
    o.to_csv(OUT / "efecto_vara.csv", index=False)
    n = {c: int(S[c].xs(("2-15", "todo"), level=(0, 1))["n|n"].sum()) for c in S}
    print(n)
    for m in VA.MET:
        print(o[(o.metrica == m)].pivot(index="fuente", columns="linea", values=["antes", "despues", "dif"]).to_string())
    print(o[o.linea.isin(["macro"])].to_string())


if __name__ == "__main__":
    sys.exit(main())
