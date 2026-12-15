"""Validación independiente del cambio de ex post con CuandoSubo (7 días de octubre, todas las líneas).
Por cada par (línea, recorrido viejo X, recorrido nuevo Y) de los viajes que cambian: distribución de ternas de CuandoSubo (terna modal del
viaje; route_id -> terna con la foto 8b313f3 del ROUTE_AGENCY_MAP, ver cs_confusion/confusion.py) de (C) los viajes que cambian, (X) los
que quedan en X en los dos ex post y (Y) los que quedan en Y en los dos. Con >= 20 viajes con terna en X y en Y:
  indistinguible  X e Y comparten ternas (solapamiento de distribuciones > 0,8): CuandoSubo no separa X de Y, no valida ni refuta
  genuino         C se parece más a Y que a X (solapamiento con Y > solapamiento con X + 0,2)
  espurio         C se parece más a X que a Y (idem al revés)
  mixto           el resto
  sin_referencia  menos de 20 viajes con terna en X o en Y (p. ej. Y no existía en el ex post anterior: 34A, 39D/E/F)
No usa los extremos de los viajes ni la geometría de CuandoSubo. Se informa por categoría de evidencia de extremos (A/B/C/D, T = 300 m).
  python -m experiments.expost_extremos.validar_cs  (PYTHONPATH=.)"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from experiments.cs_confusion.confusion import categoria, moda, routes, util  # noqa: E402

T = 300


def main():
    sub = sys.argv[1] if len(sys.argv) > 1 else "oct7"
    rt = routes()
    v = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / f"data/ml/expost_extremos/{sub}").glob("*.parquet"))], ignore_index=True)
    cache = {}

    def terna(row):
        c = Counter()
        for rid, n in json.loads(row.rid_counts).items():
            k = (rid, row.line)
            if k not in cache:
                cache[k] = categoria(rt, rid, row.line)
            c[cache[k]] += n
        m = moda(c)
        return m if util(m) else ""
    v["T"] = [terna(r) for r in v.itertuples(index=False)]
    v["ch"] = v.sh_old != v.sh_new
    v["antes_o"] = v.d0_old
    v["desp_o"] = v.len_old - v.d1_old
    v["antes_n"] = v.d0_new
    v["desp_n"] = v.len_new - v.d1_new

    def cat(r):
        if not r.ch:
            return "sin_cambio"
        if r.sh_old == "":
            return "old_vacio"
        na, nz, oa, oz = r.antes_n <= T, r.desp_n <= T, r.antes_o <= T, r.desp_o <= T
        if na and nz and not (oa and oz):
            return "A_ambos_extremos"
        if (na and not oa) or (nz and not oz):
            return "B_un_extremo"
        if na or nz:
            return "D_extremo_ya_en_old"
        return "C_ningun_extremo"
    v["cat"] = [cat(r) for r in v.itertuples(index=False)]
    def dist(g):
        c = g[g["T"] != ""]["T"].value_counts(normalize=True)
        return c, len(c) and int((g["T"] != "").sum())

    def ovl(p, q):
        return float(sum(min(p.get(k, 0), q.get(k, 0)) for k in set(p.index) | set(q.index)))
    rows = []
    for (line, x, y), c in v[v.ch].groupby(["line", "sh_old", "sh_new"]):
        g = v[v.line == line]
        gx = g[(g.sh_old == x) & (g.sh_new == x)]
        gy = g[(g.sh_old == y) & (g.sh_new == y)]
        (px, nx), (py, ny), (pc, nc) = dist(gx), dist(gy), dist(c)
        if nc == 0:
            cls = "sin_terna"
        elif x == "" or nx < 20 or ny < 20:
            cls = "sin_referencia"
        elif ovl(px, py) > 0.8:
            cls = "indistinguible"
        else:
            ox, oy = ovl(pc, px), ovl(pc, py)
            cls = "genuino" if oy > ox + 0.2 else ("espurio" if ox > oy + 0.2 else "mixto")
        for r in c.itertuples(index=False):
            rows.append(dict(line=line, x=x, y=y, cat=r.cat, cls=cls, con_terna=bool(r.T), madre=line in ("34", "39", "132")))
    d = pd.DataFrame(rows)
    d.to_csv(HERE / f"salidas/validar_cs_cambios_{sub}.csv", index=False)
    for nombre, w in (("34/39/132", d[d.madre]), ("resto", d[~d.madre])):
        print(f"\n## {nombre}: viajes que cambian {len(w)}")
        print(pd.crosstab(w.cat, w.cls, margins=True).to_string())
    print("\nresto por línea y clase (viajes):")
    w = d[~d.madre]
    print(pd.crosstab(w.line, w.cls).assign(total=lambda t: t.sum(axis=1)).sort_values("total", ascending=False).head(30).to_string())
    print("\nviajes por categoria, todos:")
    print(v.cat.value_counts().to_string())
    print("\nsin 34/39/132:")
    print(v[~v.line.isin(["34", "39", "132"])].cat.value_counts().to_string())
    v[["day", "line", "vehicle_id", "t_ini", "sh_old", "sh_new", "cat", "T"]].to_parquet(ROOT / f"data/ml/expost_extremos/{sub}_cat.parquet", index=False)


if __name__ == "__main__":
    main()
