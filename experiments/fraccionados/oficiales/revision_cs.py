"""Revisión de propuestas, paso 1: viajes de CuandoSubo (route_id de los pings) contra las relaciones de producción de cada línea.

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/revision_cs.py"
Para cada viaje (ventana de viaje de los pings de cache_dias) con route_id de la línea: código CS = shortName del route_id del ÚLTIMO ping
con route_id dentro del viaje (regla del usuario: si cambia a mitad de viaje vale el último), según proyectoconsola/ROUTE_AGENCY_MAP.json
(idéntico al del 2026-11-13, 8b313f3). Por relación de la línea: fracción de pings del viaje a <= 50 m de la relación.
Salida: datos/revision_cs.pkl {línea: {"rels": [shapeId], "trips": [(día, coche, código CS, n pings, fracs)]}}.
"""
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402
import revision_comun as C  # noqa: E402

MIN_PINGS = 8


def tarea(linea):
    routes = json.load(open("proyectoconsola/ROUTE_AGENCY_MAP.json", encoding="utf-8"))["routes"]
    rels = C.cargar_produccion(linea)
    ids = [str(r["shapeId"]) for r in rels]
    trees = [cKDTree(C.densificar(G.xy([p[0] for p in r["points"]], [p[1] for p in r["points"]]))) for r in rels]
    out = []
    cache = {}
    for dia in G.dias_cache(linea):
        for vid, v in G.cargar_dia(dia, linea).items():
            ts = np.asarray(v.ts, float)
            if len(ts) < MIN_PINGS or not v.trips:
                continue
            o = np.argsort(ts, kind="stable")
            ts = ts[o]
            rid = [v.rid[i] for i in o] if v.rid else [""] * len(ts)
            Q = G.xy(np.asarray(v.lat, float)[o], np.asarray(v.lon, float)[o])
            for a, b, _s in v.trips:
                i0, i1 = np.searchsorted(ts, a, side="left"), np.searchsorted(ts, b, side="right")
                if i1 - i0 < MIN_PINGS:
                    continue
                last = ""
                for k in range(i1 - 1, i0 - 1, -1):
                    if rid[k]:
                        last = rid[k]
                        break
                if not last:
                    continue
                if last not in cache:
                    r = routes.get(last)
                    num, cod = C.cs_codigo(r.get("shortName")) if isinstance(r, dict) else (None, None)
                    cache[last] = (cod or ("txt:" + str(r.get("shortName")))) if num == str(int(linea)) else None
                cs = cache[last]
                if cs is None:
                    continue
                P = Q[i0:i1]
                fr = np.array([np.isfinite(t.query(P, distance_upper_bound=C.RADIO)[0]).mean() for t in trees], np.float32)
                out.append((dia, vid, cs, int(i1 - i0), fr))
    return linea, {"rels": ids, "trips": out}


def main():
    lineas = sorted({r["Línea"] for r in C.filas_objetivo()})
    print(len(lineas), "líneas", flush=True)
    res = {}
    t0 = time.time()
    with ProcessPoolExecutor(5) as ex:
        for ln, d in ex.map(tarea, [str(x) for x in lineas]):
            res[ln] = d
            print(ln, len(d["trips"]), "viajes con CS", f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(res, open(os.path.join(HERE, "datos", "revision_cs.pkl"), "wb"))


if __name__ == "__main__":
    main()
