"""Cobertura de route_id por hora en el NDJSON crudo de CABA (todas las lineas), para elegir dias con el dato completo.

Reconstruye el estado del feed (new / upd / del) y, por cada frame, cuenta coches con route_id no vacio. Imprime por hora
(hora local) la fraccion media y el numero medio de coches.
  python -m experiments.sentido_route_id.elegir_dia 2026-09-16 2026-09-17 ...
"""
from __future__ import annotations

import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

TZ_S = 3 * 3600


def cobertura(day: str, carpeta: str = "Z:/grabaciones") -> tuple[str, np.ndarray, np.ndarray]:
    st: dict[str, str] = {}
    frac, n = np.zeros(24), np.zeros(24)
    cnt = np.zeros(24)
    with gzip.open(f"{carpeta}/{day}.ndjson.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            for x in d.get("new", []):
                st[x["id"]] = x.get("route_id", "") or ""
            for x in d.get("upd", []):
                if "route_id" in x:
                    st[x["id"]] = x["route_id"] or ""
            for i in d.get("del", []):
                st.pop(i, None)
            if st:
                h = int(((d["t"] - TZ_S) % 86400) // 3600)
                frac[h] += sum(1 for r in st.values() if r) / len(st)
                n[h] += len(st)
                cnt[h] += 1
    c = np.maximum(cnt, 1)
    return day, frac / c, n / c


def main():
    days = sys.argv[1:]
    with ProcessPoolExecutor(min(6, len(days))) as ex:
        res = list(ex.map(cobertura, days))
    print("hora " + " ".join(f"{d[5:]:>6}" for d in days))
    for h in range(24):
        print(f"{h:>4} " + " ".join(f"{r[1][h]:6.2f}" for r in res))
    print("coches medios 12 h: " + " ".join(f"{r[2][12]:.0f}" for r in res))


if __name__ == "__main__":
    sys.exit(main())
