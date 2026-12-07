"""Viajes ex post de la 152 en un día, con todos sus pings (lectura del NDJSON: el daily v4 muestrea pares y su
proyección no sirve para ver dónde empieza o termina un viaje; ver INFORME §3).

`prediccion.replay.run.load_day` (lectura + segmentador geo2 + geo3, igual que la vara) con G1
(data/ml/recorridos/89bdc9c/line_shapes, idéntico a backup_line_shapes_2026-11-26). Por viaje: coche, t0, t1, recorrido ex
post, km de inicio y fin sobre él, lat/lon de inicio y fin, pings, y pings en movimiento vistos solo sobre el tramo propio del
común o del semirrápido (a <= 45 m de uno y > 45 m del otro, del mismo sentido).
Salida: salidas/dias/{dia}.parquet
  python experiments/fraccionados/152/viajes_dia.py 2026-09-19 [...]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from red.geometria import ShapeIndex

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[2]
G1 = ROOT / "data/ml/recorridos/89bdc9c/line_shapes"
GRAB = "Z:/grabaciones"
OUT = AQUI / "salidas/dias"
TOL = 45.0
PARES = {"2499214": "13945386", "13945386": "2499214", "2499200": "13945387", "13945387": "2499200"}
COMUN = {"2499214", "2499200"}


def main(dias):
    from prediccion.replay import run
    OUT.mkdir(parents=True, exist_ok=True)
    rs = json.loads((G1 / "152.json").read_text(encoding="utf-8"))["ramales"]
    idx = {str(r["shapeId"]): ShapeIndex([tuple(p) for p in r["points"]], fast=True) for r in rs}
    for d in dias:
        t0 = time.time()
        per = run.load_day(d, {"152"}, GRAB, str(ROOT / "LABEL_LINE_MAP.json"), str(G1))
        rows = []
        for vid, v in per.get("152", {}).items():
            for a, b, s in v.trips:
                if s not in idx:
                    continue
                m = (v.ts >= a) & (v.ts <= b)
                la, lo, sp = v.lat[m], v.lon[m], v.speed[m]
                dist, perp = idx[s].project_many(la, lo)
                _, perp_c = idx[COMUN.intersection({s, PARES[s]}).pop()].project_many(la, lo)
                _, perp_s = idx[({s, PARES[s]} - COMUN).pop()].project_many(la, lo)
                mov = sp >= 2
                rows.append({"dia": d, "vehicle": vid, "t0": a, "t1": b, "shape_id": s, "km0": dist[0] / 1000,
                             "km1": dist[-1] / 1000, "L_km": idx[s].total_length_m / 1000, "lat0": la[0], "lon0": lo[0],
                             "lat1": la[-1], "lon1": lo[-1], "n": int(m.sum()),
                             "solo_comun": int((mov & (perp_c <= TOL) & (perp_s > TOL)).sum()),
                             "solo_semi": int((mov & (perp_s <= TOL) & (perp_c > TOL)).sum())})
        pd.DataFrame(rows).to_parquet(OUT / f"{d}.parquet", index=False)
        print(d, len(rows), "viajes", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
