"""Mapa de control de una línea: recorridos G1 + 34A (gris), set actual (celeste, punteado), tramos fuera de cada grupo
(colores) y giros anticipados agrupados (puntos). PNG en salidas/mapas/ (fuera de git).
  python -m experiments.fraccionados.relevamiento.mapa 176 [--grupos 0,2] [--zoom lat,lon,radio_km]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np   # noqa: E402
import pandas as pd   # noqa: E402

from experiments.fraccionados.relevamiento.extraer import OUT as DIAS, SETS   # noqa: E402

AQUI = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("linea")
    ap.add_argument("--grupos", default="")
    ap.add_argument("--zoom", default="")
    ap.add_argument("--max", type=int, default=150)
    a = ap.parse_args()
    ln = a.linea
    fig, ax = plt.subplots(figsize=(11, 11))
    for conj, kw in (("actual", dict(color="#7fc8f8", lw=3, ls=":")), ("g1p", dict(color="0.45", lw=1))):
        f = SETS[conj] / f"{ln}.json"
        if f.exists():
            for r in json.loads(f.read_text(encoding="utf-8"))["ramales"]:
                p = np.array(r["points"])
                ax.plot(p[:, 1], p[:, 0], **kw)
                if conj == "g1p":
                    ax.annotate(str(r["shapeId"]), (p[-1, 1], p[-1, 0]), fontsize=6, color="0.3")
    F = pd.read_parquet(DIAS.parent / "fuera_grupos.parquet", filters=[("line", "=", ln)])
    gs = [int(x) for x in a.grupos.split(",")] if a.grupos else sorted(g for g in F.grupo.unique() if g >= 0)
    cm = plt.get_cmap("tab10")
    dias = sorted(f.name.split("_")[0] for f in DIAS.glob("*_fuera.parquet"))
    pts = pd.concat([pd.read_parquet(DIAS / f"{d}_fuera.parquet", filters=[("line", "=", ln)]) for d in dias])
    pts = pts.merge(F[["dia", "vehicle", "ta", "grupo"]], on=["dia", "vehicle", "ta"])
    for i, g in enumerate(gs):
        sub = pts[pts.grupo == g]
        sub = sub.sample(min(a.max, len(sub)), random_state=0) if len(sub) else sub
        for la, lo in zip(sub.lats, sub.lons):
            ax.plot(lo, la, color=cm(i % 10), lw=0.6, alpha=0.4)
        if len(sub):
            ax.plot([], [], color=cm(i % 10), label=f"fuera grupo {g} ({(pts.grupo == g).sum()})")
    T = pd.read_csv(AQUI / "salidas/grupos.csv")
    T = T[(T.line.astype(str) == ln) & (T.tipo == "fraccionado")]
    ax.scatter(T.lon, T.lat, s=np.clip(T.eventos, 10, 400), facecolors="none", edgecolors="red")
    for r in T.itertuples():
        ax.annotate(f"g{r.grupo} {r.clase[:5]} {r.eventos}", (r.lon, r.lat), fontsize=7, color="red")
    if a.zoom:
        la, lo, rk = map(float, a.zoom.split(","))
        ax.set_xlim(lo - rk / 92, lo + rk / 92)
        ax.set_ylim(la - rk / 111, la + rk / 111)
    ax.set_aspect(1 / np.cos(np.radians(-34.6)))
    ax.legend(fontsize=7)
    ax.set_title(f"Línea {ln}")
    out = AQUI / "salidas/mapas"
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{ln}{'_' + a.grupos.replace(',', '-') if a.grupos else ''}{'_zoom' if a.zoom else ''}.png"
    fig.savefig(f, dpi=90, bbox_inches="tight")
    print(f)


if __name__ == "__main__":
    main()
