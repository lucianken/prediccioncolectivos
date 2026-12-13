"""Cobertura y validez del mapa route_id -> terna por día, para las 12 líneas del parche (solo diagnóstico).

Por (día, línea, foto del ROUTE_AGENCY_MAP): pings, % con route_id, % cuyo route_id da terna de la línea (csRamalOf), % con terna en la
tabla, y acuerdo del recorrido de la terna con el recorrido ex post del viaje del ping (geo2 + geo3 de la caché): si la foto no rige
ese día, el route_id apunta a otra ruta y el acuerdo se cae.
  python -m experiments.cs_app_capa1.mapeo  (desde `prediccion colectivos`, PYTHONPATH=.)
"""
from __future__ import annotations

import json
import pickle
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.cs_app_capa1 import regla as R

ROOT = Path(__file__).resolve().parents[2]
PC = ROOT.parent / "proyectoconsola"
CACHE = ROOT / "data/ml/cache_dias"
OUT = Path(__file__).resolve().parent / "salidas"
LINEAS = ["26", "39", "42", "50", "92", "106", "107", "108", "124", "132", "151", "168"]
DIAS = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-09",
        "2026-10-10", "2026-10-12"]
FOTOS = {"8b313f3": "2026-11-13", "75cd601": "2026-08-02"}


def routes_foto(commit: str) -> dict:
    return json.loads(subprocess.check_output(["git", "-C", str(PC), "show", f"{commit}:ROUTE_AGENCY_MAP.json"]))["routes"]


def tabla() -> dict:
    return json.loads((PC / "public/config/ramal_cuandosubo.json").read_text(encoding="utf-8"))["ramales"]


def main():
    tab = tabla()
    fotos = {c: routes_foto(c) for c in FOTOS}
    rows = []
    for day in DIAS:
        for ln in LINEAS:
            f = CACHE / day / "g1p" / f"{ln}.pkl"
            if not f.exists():
                continue
            vs = pickle.load(open(f, "rb"))
            for c, routes in fotos.items():
                memo = {}
                n = con = ter = en_t = conoc = ok = 0
                for v in vs.values():
                    for i, rid in enumerate(v.rid):
                        n += 1
                        if not rid:
                            continue
                        con += 1
                        if rid not in memo:
                            memo[rid] = R.terna(routes, rid, ln)
                        k = memo[rid]
                        if k is None:
                            continue
                        ter += 1
                        if k not in tab:
                            continue
                        en_t += 1
                        sid = None
                        for a, b, s in v.trips:
                            if a <= v.ts[i] <= b:
                                sid = s or None
                                break
                        if sid is None:
                            continue
                        conoc += 1
                        ok += sid in tab[k]["shape_ids"]
                rows.append(dict(day=day, line=ln, foto=c, pings=n, con_rid=con / max(n, 1), terna_linea=ter / max(n, 1),
                                 en_tabla=en_t / max(n, 1), n_acuerdo=conoc, acuerdo=ok / conoc if conoc else np.nan))
        print(day, flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "mapeo.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_rows", 500):
        print(df.pivot_table(index=["line"], columns=["foto", "day"], values="acuerdo").round(3).T)
        print(df[df.foto == "8b313f3"].pivot_table(index="line", columns="day", values="en_tabla").round(3))


if __name__ == "__main__":
    main()
