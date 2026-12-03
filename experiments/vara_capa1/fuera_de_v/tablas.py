"""Tablas de la parte 1 sobre data/ml/vara_capa1/fuera_de_v/ (salida de `diagnostico.py`).

Salida: experiments/vara_capa1/fuera_de_v/salidas/ (parte1.md, por_linea.csv, lineas_sentido.csv).
  python -m experiments.vara_capa1.fuera_de_v.tablas
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1.correr import CAB_M, ETAPA0
from experiments.vara_capa1.fuera_de_v.clasificar import CATEGORIAS, ETIQUETA
from experiments.vara_capa1.fuera_de_v.diagnostico import OUT as FDV
from experiments.vara_capa1.fuera_de_v.historial import SALIDAS

BANDAS = ((0.0, 180.0, "0-3"), (180.0, 420.0, "3-7"), (420.0, 900.0, "7-15"))


def cargar() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(f) for f in sorted(FDV.glob("*.parquet"))], ignore_index=True)
    e0 = pd.read_csv(ETAPA0, dtype={"line": str})
    unicas = set(e0.line[e0.n_ramales == 1])
    d["lineas"] = np.where(d.line.isin(unicas), "un recorrido", "multi-ramal")
    d["cabecera"] = np.where(d.cab_m <= CAB_M, "parada a <= 2 km", "parada a > 2 km")
    tp = d.tp.to_numpy(float)
    d["banda"] = np.select([(tp > lo) & (tp <= hi) for lo, hi, _ in BANDAS], [b for _, _, b in BANDAS], "")
    return d


def por_categoria(g: pd.DataFrame) -> dict:
    """% de los pasos reales de g fuera de V con ping, y por causa (en % de los pasos)."""
    n = len(g)
    f = g[g.estado == "fuera"]
    r = {"pasos": n, "fuera con ping %": round(100 * len(f) / n, 2)}
    for c in CATEGORIAS:
        r[c + " %"] = round(100 * (f.cat == c).sum() / n, 2)
    return r


def main():
    d = cargar()
    SALIDAS.mkdir(exist_ok=True)
    f = d[d.estado == "fuera"]
    n = len(d)
    md = []
    est = d.estado.value_counts()
    md += [f"Pasos reales en (t, t + 15]: {n}; en V {est.get('en_V', 0)} ({100 * est.get('en_V', 0) / n:.2f} %), "
           f"sin ping vigente {est.get('sin_ping', 0)} ({100 * est.get('sin_ping', 0) / n:.2f} %), fuera con ping "
           f"{len(f)} ({100 * len(f) / n:.2f} %)."]
    # definicion de V: «algun candidato tiene la parada en su lista» en vez de «por delante»
    nl = int(f.en_lista.sum())
    md += [f"V con «algun candidato tiene la parada en su lista»: entran {nl} pasos ({100 * nl / n:.2f} % de los pasos, "
           f"{100 * nl / len(f):.1f} % de los de fuera con ping); fuera con ping queda en {100 * (len(f) - nl) / n:.2f} %."]
    # causas
    rows = []
    for (c, s), g in f.groupby(["cat", "sub"]):
        rows.append({"causa": ETIQUETA[c], "detalle": s, "n": len(g), "% de los pasos": round(100 * len(g) / n, 2),
                     "% de fuera con ping": round(100 * len(g) / len(f), 1),
                     "detenido %": round(100 * np.nanmean(g.detenido), 1) if g.detenido.notna().any() else np.nan,
                     "viaje del paso empezo <= 10 min antes del ping %":
                         round(100 * float(((g.espera_s <= 0) & (g.espera_s >= -600)).mean()), 1)})
    ca = pd.DataFrame(rows)
    ca["_o"] = ca.causa.map({ETIQUETA[c]: i for i, c in enumerate(CATEGORIAS)})
    ca = ca.sort_values(["_o", "n"], ascending=[True, False]).drop(columns="_o")
    tot = f.groupby("cat").size().reindex(CATEGORIAS).fillna(0).astype(int)
    md += ["## Causas (todas las lineas, 4 dias)", M.md(ca.astype(str)),
           M.md(pd.DataFrame({"causa": [ETIQUETA[c] for c in CATEGORIAS], "n": tot.values,
                              "% de los pasos": (100 * tot.values / n).round(2),
                              "% de fuera con ping": (100 * tot.values / len(f)).round(1)}).astype(str))]
    # estratos
    rows = []
    for dim in ("lineas", "cabecera", "banda"):
        for v, g in d.groupby(dim):
            if v:
                rows.append({"estrato": dim, "valor": v, **por_categoria(g)})
    md += ["## Estratos (en % de los pasos reales del estrato)", M.md(pd.DataFrame(rows).astype(str))]
    # por linea
    pl = pd.DataFrame([{"line": ln, **por_categoria(g)} for ln, g in d.groupby("line")])
    pl = pl.sort_values("fuera con ping %", ascending=False)
    pl.to_csv(SALIDAS / "por_linea.csv", index=False)
    md += ["## 20 lineas con mas pasos fuera de V con ping (en % de sus pasos)", M.md(pl.head(20).astype(str))]
    # distancias y tiempos
    q = [0.1, 0.25, 0.5, 0.75, 0.9]
    at = -f.loc[f.cat == "atras", "rem_atras_m"].dropna()
    cb = f[f.cat == "cabecera"]
    rf = f[(f.cat == "real_fuera") & (f["sub"] == "coche_fuera_del_recorrido")]
    dist = pd.DataFrame({
        "c) parada atras: metros detras del coche": at.quantile(q).round(0).values,
        "b) espera hasta el viaje del paso (s)": cb.espera_s.dropna().quantile(q).round(0).values,
        "b) fin_viaje_anterior: metros al final del recorrido": cb.loc[cb["sub"] == "fin_viaje_anterior",
                                                                       "falta_fin_m"].dropna().quantile(q).round(0).values,
        "d) perp. al recorrido real (m)": rf.perp_real_m.dropna().quantile(q).round(0).values}, index=q)
    md += ["## Distribuciones (cuantiles)", M.md(dist.reset_index().rename(columns={"index": "cuantil"}).astype(str)),
           f"c) parada atras: n = {len(at)}; a <= 10 m {100 * (at <= 10).mean():.1f} %, <= 30 m "
           f"{100 * (at <= 30).mean():.1f} %, <= 100 m {100 * (at <= 100).mean():.1f} %."]
    # lineas para la parte 2
    ls = f[f.cat == "sentido"].groupby("line").size().sort_values(ascending=False).rename("sentido").reset_index()
    ls15 = f[(f.cat == "sentido") & (f.day == "2026-09-15")].groupby("line").size().rename("sentido_0915")
    ls = ls.merge(ls15, on="line", how="left").fillna(0)
    ls.to_csv(SALIDAS / "lineas_sentido.csv", index=False)
    md += ["## Lineas con mas pasos de sentido equivocado", M.md(ls.head(20).astype(str))]
    (SALIDAS / "parte1.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print("\n\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
