"""Tarea 1a: la 39 contra verdad_39, con el ex post anterior (old = best_shape_for_trip + geo3), el refactor sin extensión (noext) y el
nuevo (new). Mismos viajes (geo2 con los 12 recorridos de produccion). Entrada: data/ml/expost_extremos/v39/*.parquet (viajes.py).
Escribe salidas/acuerdo_39.txt. Emparejamiento con verdad_39 como en acuerdo_12.py: mismo coche, t_ini y t_fin.
  python -m experiments.expost_extremos.medir_39  (PYTHONPATH=.)"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V39 = ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet"
CORTO = {"382202": "39A", "382203": "39A", "382208": "39B", "382209": "39B", "382210": "39C", "382211": "39C"}
CORTO.update({f"propio_39{r}_{s}": f"39{r}" for r in "DEF" for s in ("ida", "vuelta")})
BASE = {"39A": "A", "39B": "B", "39C": "C", "39D": "A", "39E": "B", "39F": "C"}
VAR = ("old", "noext", "new")


def main():
    sub = sys.argv[1] if len(sys.argv) > 1 else "v39"
    v = pd.read_parquet(V39)
    n = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / f"data/ml/expost_extremos/{sub}").glob("*.parquet"))])
    n = n[["day", "vehicle_id", "t_ini", "t_fin", "n_pings", "sh_old", "sh_noext", "sh_new", "inicio_m", "fin_m"]]
    j = v.merge(n, on=["day", "vehicle_id", "t_ini", "t_fin"], how="left")
    out = []

    def P(*a):
        out.append(" ".join(str(x) for x in a))
        print(*a, flush=True)
    P(f"viajes nuevos {len(n)}; viajes de verdad_39 sin par (coche, t_ini, t_fin) {int(j.sh_old.isna().sum())} de {len(v)}")
    u = j[j.usable & j.sh_old.notna()].copy()
    for k in VAR:
        u["c_" + k] = u["sh_" + k].map(CORTO)
        u["r_" + k] = u["c_" + k].map(BASE)
    P(f"usables que empatan: {len(u)}")
    P(f"viajes cuyo recorrido cambia, old -> new: {(u.sh_old != u.sh_new).mean():.4f}; old -> noext: {(u.sh_old != u.sh_noext).mean():.4f}")
    for nombre, w in (("todos", u), ("mapa de foto", u[u.mapa_fuente == "foto"]), ("mapa inferido", u[u.mapa_fuente == "inferido"])):
        P(f"\n## {nombre}: n {len(w)}")
        for k in VAR:
            P(f"[{k}] ramal base (D/E/F como A/B/C): {(w['r_' + k] == w.ramal).mean():.4f}; ramal A-F: {(w['c_' + k] == w.ramal_cs).mean():.4f}")
        for R in ("39A", "39B", "39C", "39D", "39E", "39F"):
            a = w[w.ramal_cs == R]
            fila = " | ".join(f"{k} {(a['c_' + k] == R).mean():.4f}" for k in VAR)
            conf = " | ".join(f"{k} {(w[w['c_' + k] == R].ramal_cs == R).mean() if (w['c_' + k] == R).any() else float('nan'):.4f}" for k in VAR)
            P(f"  CS={R} (n {len(a)}): ex post acierta {fila}; de los ex post={R} (n {', '.join(str(int((w['c_' + k] == R).sum())) for k in VAR)}), CS coincide {conf}")
        for k in ("old", "new"):
            P(f"matriz [{k}] (filas CS, columnas ex post):")
            P(pd.crosstab(w.ramal_cs, w["c_" + k]).to_string())
    (HERE / f"salidas/acuerdo_39_{sub}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
