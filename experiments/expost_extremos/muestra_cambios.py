"""Muestra para revisión manual de cambios fuera de 34/39/132 (7 días de octubre, ex post nuevo). Estratos por evidencia de extremos del
recorrido elegido (inicio_m / fin_m de red.geo_assign.best_trip_shape; ambos <= 300 m: fuerte; alguno <= 300 m: media; ambos <= TERMINAL_M: débil;
alguno > TERMINAL_M: sin extremos). Escribe salidas/muestra_cambios.csv y salidas/cambios_por_evidencia.csv.
  python -m experiments.expost_extremos.muestra_cambios  (PYTHONPATH=.)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT.parent / "bondi-expost-extremos" / "red" / "python"))
from red import geo_assign as G  # noqa: E402


def main():
    v = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/ml/expost_extremos/oct7").glob("*.parquet"))], ignore_index=True)
    cs = pd.read_parquet(ROOT / "data/ml/expost_extremos/oct7_cat.parquet")[["day", "line", "vehicle_id", "t_ini", "T"]]
    v = v.merge(cs, on=["day", "line", "vehicle_id", "t_ini"], how="left")
    c = v[(v.sh_old != v.sh_new) & ~v.line.isin(["34", "39", "132"])].copy()
    cl = pd.read_csv(HERE / "salidas/validar_cs_cambios_oct7.csv")
    cl = cl[~cl.madre]
    ini, fin = c.inicio_m.fillna(1e9), c.fin_m.fillna(1e9)

    def ev(a, b):
        if a <= 300 and b <= 300:
            return "1_fuerte"
        if a <= 300 or b <= 300:
            return "2_media"
        if a <= G.TERMINAL_M and b <= G.TERMINAL_M:
            return "3_debil"
        return "4_sin_extremos" if c.n_equiv.iloc[0] is not None else ""
    c["evidencia"] = [("0_old_vacio" if o == "" else ev(a, b)) for o, a, b in zip(c.sh_old, ini, fin)]
    c["dlen_pct"] = 100 * (c.len_new - c.len_old) / c.len_old
    tot = len(v[~v.line.isin(["34", "39", "132"])])
    r = c.groupby("evidencia").agg(n=("line", "size"), npings=("n_pings", "median"), ini=("inicio_m", "median"), fin=("fin_m", "median"))
    r["pct_de_viajes"] = 100 * r.n / tot
    r.to_csv(HERE / "salidas/cambios_por_evidencia.csv")
    print(f"viajes fuera de 34/39/132: {tot}; cambian {len(c)} ({100 * len(c) / tot:.2f} %)")
    print(r.round(2).to_string())
    m = (c.groupby("evidencia", group_keys=False).apply(lambda g: g.sample(min(len(g), 12), random_state=1), include_groups=False)
         .reset_index().rename(columns={"index": "i"}))
    cols = ["line", "day", "evidencia", "n_pings", "path_m", "sh_old", "len_old", "d0_old", "d1_old", "sh_new", "len_new", "d0_new", "d1_new", "inicio_m", "fin_m", "n_equiv", "T"]
    c2 = c.copy()
    muestra = pd.concat([g.sample(min(len(g), 12), random_state=1).assign(evidencia=k) for k, g in c2.groupby("evidencia")])
    muestra[cols].round(0).to_csv(HERE / "salidas/muestra_cambios.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_columns", 30, "display.max_rows", 100):
        print(muestra[cols].round(0).to_string(index=False))


if __name__ == "__main__":
    main()
