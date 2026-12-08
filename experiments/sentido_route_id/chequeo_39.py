"""Chequeo en la 39: sentido del viaje ex post (grupo de cabecera del cache) contra el sentido de CuandoSubo de verdad_39
(route_id traducido con el mapa por bloque), en los 4 dias de la vara. Empareja por coche e inicio del viaje.
  python -m experiments.sentido_route_id.chequeo_39
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from experiments.sentido_route_id.cache import CACHE, DIAS

ROOT = Path(__file__).resolve().parents[2]


def main():
    v = pd.read_parquet(ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet")
    v = v[v.day.isin(DIAS) & v.usable]
    t = pd.concat([pd.read_parquet(CACHE / f"{d}_39.trips.parquet").assign(day=d) for d in DIAS])
    t["vid"] = t.vid.astype(str)
    v = v.assign(vid=v.vehicle_id.astype(str), a=v.t_ini.astype(float))
    m = v.merge(t[t.grupo >= 0], on=["day", "vid", "a"])
    x = pd.crosstab([m.mapa_fuente, m.sentido_cs], m.grupo)
    print(f"viajes usables {len(v)}, emparejados con grupo {len(m)}")
    print(x)
    for f, g in m.groupby("mapa_fuente"):
        mapa = g.groupby("sentido_cs").grupo.agg(lambda s: s.mode().iloc[0])
        ok = (g.sentido_cs.map(mapa) == g.grupo).mean()
        print(f"{f}: acuerdo de sentido {ok:.4f} (n = {len(g)})")


if __name__ == "__main__":
    sys.exit(main())
