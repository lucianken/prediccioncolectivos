"""Pasos fuera de V con ping vigente en el conjunto 2-15 min y en la franja <2 min (vara por capas, ARQUITECTURA §5).

Reusa la clasificacion de `diagnostico.py` (por paso, no depende del conjunto). Los pasos fuera de V no tienen ETA: se asignan
por el tiempo real de paso `tp` (120 s < tp <= 900 s: 2-15; tp <= 120 s: <2). Denominador: los pasos reales del conjunto de
`../correr.py` (los de coches en V se asignan por su ETA en t; data/ml/vara_capa1/pasos.parquet).
  python -m experiments.vara_capa1.fuera_de_v.conjunto
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1.correr import DATA
from experiments.vara_capa1.fuera_de_v.clasificar import CATEGORIAS, ETIQUETA
from experiments.vara_capa1.fuera_de_v.diagnostico import OUT as FDV
from experiments.vara_capa1.fuera_de_v.historial import SALIDAS


def tablas(d: pd.DataFrame, pasos: pd.Series) -> list[str]:
    """d: pasos del diagnostico con `conj` (por tp); pasos: pasos reales por conjunto (todos los coches)."""
    md = []
    for c in ("2-15", "<2"):
        g, n = d[d.conj == c], float(pasos[c])
        f = g[g.estado == "fuera"]
        sp = (g.estado == "sin_ping").sum()
        md += [f"## Conjunto {c}: pasos {int(n)}; fuera de V sin ping vigente {int(sp)} ({100 * sp / n:.2f} %), fuera de V con "
               f"ping {len(f)} ({100 * len(f) / n:.2f} %)"]
        rows = []
        for (k, s), x in f.groupby(["cat", "sub"]):
            rows.append({"causa": ETIQUETA[k], "detalle": s, "n": len(x), "% de los pasos": round(100 * len(x) / n, 2),
                         "% de fuera con ping": round(100 * len(x) / len(f), 1)})
        r = pd.DataFrame(rows)
        r["_o"] = r.causa.map({ETIQUETA[k]: i for i, k in enumerate(CATEGORIAS)})
        tot = f.groupby("cat").size().reindex(CATEGORIAS).fillna(0).astype(int)
        md += [M.md(pd.DataFrame({"causa": [ETIQUETA[k] for k in CATEGORIAS], "n": tot.values,
                                  "% de los pasos": (100 * tot.values / n).round(2),
                                  "% de fuera con ping": (100 * tot.values / max(len(f), 1)).round(1)}).astype(str)),
               M.md(r.sort_values(["_o", "n"], ascending=[True, False]).drop(columns="_o").astype(str))]
    return md


def main():
    d = pd.concat([pd.read_parquet(f) for f in sorted(FDV.glob("*.parquet"))], ignore_index=True)
    d["conj"] = C.asignar_conjunto(d.tp.to_numpy(float))
    pasos = pd.read_parquet(DATA / "pasos.parquet").groupby(level=0).pasos.sum()
    md = tablas(d, pasos)
    (SALIDAS / "conjunto_2_15.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print("\n\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
