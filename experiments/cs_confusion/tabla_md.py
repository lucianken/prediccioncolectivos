"""Tabla resumen por línea en markdown (salidas/resumen_lineas.md) a partir de salidas/resumen_lineas.csv y data/ml/expost_extremos/oct7_terna.parquet."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def util(c):
    return not (c in ("SIN_DATO", "FUERA_MAPA") or c.startswith("OTRA_LINEA:"))


def main():
    r = pd.read_csv(HERE / "salidas/resumen_lineas.csv", dtype={"linea": str}).fillna("")
    t = pd.read_parquet(ROOT / "data/ml/expost_extremos/oct7_terna.parquet")
    rows = []
    for _, x in r.iterrows():
        g = t[t.line == x.linea]
        gi = g[g.T_ini.map(util) & g.T_post.map(util)]
        dif = float((gi.T_ini != gi.T_post).mean()) if len(gi) else np.nan
        pr = []
        if x.cob_viajes < 0.05:
            pr.append("sin dato útil (" + (f"{x.pings_otra_linea:.0%} route_id de otra línea" if x.pings_otra_linea > 0.2 else f"{x.pings_sin_dato:.0%} sin route_id") + ")")
        if x.ternas_sin_recorrido:
            pr.append(f"{x.ternas_sin_recorrido.count('(n ')} terna(s) sin recorrido")
        if x.recorridos_sin_terna:
            pr.append(f"{x.recorridos_sin_terna.count('(')} recorrido(s) sin terna")
        if x.H_R_dado_sentido < 0.05 and x.cob_viajes >= 0.05:
            pr.append("un solo ramal por sentido")
        rows.append((x.linea, int(x.viajes), int(x.recorridos), int(x.ternas), 100 * x.cob_viajes, 100 * x.cob_pings, 100 * x.pureza if x.pureza != "" else np.nan,
                     x.H_R_dado_sentido, x.ganancia_cv_bits, 100 * dif, "; ".join(pr)))
    out = ["| Línea | Viajes | Recorridos | Ternas | Cob. viajes % | Cob. pings % | Pureza % | H(R\\|sentido) bits | Ganancia bits/viaje | Ventana ≠ resto % | Problemas |", "|" + "---|" * 11]
    for l, v, nr, nt, cv, cp, pu, h, g_, d, pr in rows:
        f = lambda z, n=1: "—" if (isinstance(z, float) and np.isnan(z)) else f"{z:.{n}f}"
        out.append(f"| {l} | {v} | {nr} | {nt} | {f(cv)} | {f(cp)} | {f(pu)} | {f(h, 2)} | {f(g_, 3)} | {f(d)} | {pr} |")
    (HERE / "salidas/resumen_lineas.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:12]))


if __name__ == "__main__":
    main()
