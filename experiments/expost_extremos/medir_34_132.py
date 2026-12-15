"""Tarea 1c: 34 (contra el corto Liniers-Palermo medido en caballitos/34) y 132 (132ME contra los episodios de caballitos/132: la excursión
solo existe en días hábiles, 7-11 y 15-19 h; ninguna en fin de semana). Entrada: data/ml/expost_extremos/<sub>/*.parquet. Escribe salidas/linea_34_132_<sub>.txt
  python -m experiments.expost_extremos.medir_34_132 [sub]  (PYTHONPATH=.)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FINDE = {"2026-10-04", "2026-10-10", "2026-10-12"}   # dom, sáb, feriado
HABIL = {"2026-10-05", "2026-10-07", "2026-10-08", "2026-10-09"}


def main():
    sub = sys.argv[1] if len(sys.argv) > 1 else "oct7"
    v = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/ml/expost_extremos" / sub).glob("*.parquet"))], ignore_index=True)
    out = []

    def P(*a):
        out.append(" ".join(str(x) for x in a))
        print(*a, flush=True)
    g = v[v.line == "34"].copy()
    P(f"## Línea 34 ({sub}): viajes {len(g)}")
    # servicio corto por la regla de caballitos/34/servicios.py aproximada con el ex post viejo: ida B/CU con fin a 12-14 km de 3877980;
    # vuelta de 3877981 con inicio a 6,5-8 km. (No se vuelven a mirar pings exclusivos de C: n C == 0 se aproxima por sh_old == B.)
    ida_corto = (g.sh_old == "3877980") & (g.d0_old < 1500) & g.d1_old.between(12000, 14000)
    vue_corto = (g.sh_old == "3877981") & g.d0_old.between(6500, 8000)
    g["corto_viejo"] = ida_corto | vue_corto
    g["desde_liniers"] = ((g.sh_old.isin(["3877980", "16774109"])) & (g.d0_old < 1500)) | ((g.sh_new == "propio_34A_ida") & (g.d0_new < 1500))
    P(f"viajes que el ex post anterior mandaba a 34B y cumplen el corto de caballitos (ida: termina a 12-14 km; vuelta: arranca a 6,5-8 km): {int(g.corto_viejo.sum())} (ida {int(ida_corto.sum())}, vuelta {int(vue_corto.sum())})")
    P("de esos, ex post nuevo:")
    P(g[g.corto_viejo].sh_new.value_counts().to_string())
    P("\nex post viejo -> nuevo (todos los viajes de la 34):")
    P(pd.crosstab(g.sh_old.replace("", "(sin)"), g.sh_new.replace("", "(sin)")).to_string())
    a = g[g.sh_new.str.startswith("propio_34A")]
    P(f"\nviajes que el nuevo manda a 34A: {len(a)} ({100 * len(a) / len(g):.1f} % de los viajes de la 34); de ellos, cumplen el corto de caballitos: {a.corto_viejo.mean():.3f}")
    P(f"34A: largo recorrido {a.len_new.iloc[0] if len(a) else float('nan'):.0f} m; recorrido cubierto por viaje (d1-d0) p10/p50/p90: " + "/".join(f"{x:.0f}" for x in (a.d1_new - a.d0_new).quantile([.1, .5, .9])))
    li = g[g.desde_liniers]
    P(f"\nviajes desde Liniers (ida): {len(li)}; ex post nuevo 34A {(li.sh_new == 'propio_34A_ida').mean():.3f} (caballitos/34: corto 56,1 % de 1 536 viajes desde Liniers en 4 días)")
    P("por día: " + ", ".join(f"{d} {(g[g.day == d].sh_new.str.startswith('propio_34A')).mean():.3f}" for d in sorted(g.day.unique())))
    # 132
    h = v[v.line == "132"].copy()
    h["me_old"] = h.sh_old.isin(["10768848", "10768850"])
    h["me_new"] = h.sh_new.isin(["10768848", "10768850"])
    h["finde"] = h.day.isin(FINDE)
    h["hora"] = pd.to_datetime(h.t_ini, unit="s", utc=True).dt.tz_convert("America/Argentina/Buenos_Aires").dt.hour
    P(f"\n## Línea 132 ({sub}): viajes {len(h)}")
    P("viajes etiquetados 132ME por el ex post (ME = 10768848 / 10768850), fin de semana y feriado (caballitos/132: 0 episodios reales) y días hábiles:")
    for nombre, w in (("fin de semana/feriado", h[h.finde]), ("hábiles", h[~h.finde])):
        P(f"  {nombre}: viajes {len(w)}; ME viejo {int(w.me_old.sum())} ({100 * w.me_old.mean():.2f} %); ME nuevo {int(w.me_new.sum())} ({100 * w.me_new.mean():.2f} %)")
    P("ex post viejo -> nuevo (132):")
    P(pd.crosstab(h.sh_old.replace("", "(sin)"), h.sh_new.replace("", "(sin)")).to_string())
    hb = h[~h.finde & h.hora.between(7, 11) | ~h.finde & h.hora.between(15, 19)]
    P(f"hábiles 7-11 y 15-19 h: viajes {len(hb)}; ME viejo {100 * hb.me_old.mean():.2f} %, ME nuevo {100 * hb.me_new.mean():.2f} %")
    (HERE / f"salidas/linea_34_132_{sub}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
