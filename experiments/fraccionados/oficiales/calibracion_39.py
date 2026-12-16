"""Calibración de la prueba del giro con la línea 39: eventos por día en cada parada de las madres 39A/B/C.

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/calibracion_39.py"
Salida: datos/giros_39.pkl (eventos por día) y calibracion_39.xlsx.
"""
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402

LINEA = "39"
MADRES = ["39A", "39B", "39C"]
OUT_PKL = os.path.join(HERE, "datos", "giros_39.pkl")


def norm(s):
    return (s or "").replace(" ", "").upper()


def construir_madre(linea, refs):
    d = json.load(open(os.path.join(HERE, "datos", "line_shapes", f"{linea}.json"), encoding="utf-8"))
    shapes, stops = [], []
    for ref in refs:
        rs = [r for r in d["ramales"] if norm(r.get("officialRef") or r.get("shortName")) == ref]
        for k, r in enumerate(rs[:2]):
            shapes.append((G.Poly(r["points"]), k, ref))
            stops.append((k, ref, r["stops"]))
    return G.Madre(shapes, G.fusionar_paradas(stops))


def tarea(dia):
    madre = construir_madre(LINEA, MADRES)
    vs = G.cargar_dia(dia, LINEA)
    ev_all, ind_all = [], []
    for vid, v in vs.items():
        ev, ind = G.eventos_vehiculo(madre, v.lat, v.lon, v.ts)
        for e in ev:
            e["vehiculo"] = vid
            e["dia"] = dia
            i, dd = G.asignar_parada(madre, e)
            e["parada"] = i
            e["parada_dist"] = dd
            ev_all.append(e)
        for e in ind:
            e["vehiculo"] = vid
            e["dia"] = dia
            ind_all.append(e)
    return dia, ev_all, ind_all, len(vs)


def main():
    dias = G.dias_cache(LINEA)
    print(len(dias), "días")
    t0 = time.time()
    res = {}
    with ProcessPoolExecutor(4) as ex:
        for dia, ev, ind, nveh in ex.map(tarea, dias):
            res[dia] = (ev, ind, nveh)
            print(dia, len(ev), "eventos", len(ind), "indeterminados", nveh, "coches", f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(res, open(OUT_PKL, "wb"))


if __name__ == "__main__":
    main()
