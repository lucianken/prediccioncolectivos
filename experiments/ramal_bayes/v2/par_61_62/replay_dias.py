"""Filas del replay por vehiculo (patente) del par para dias que `../unidad_61_62/` no corrio (10-08 y 10-09 de v2_10d). Mismo
codigo (`unidad_61_62.replay_par.preparar / correr_dia`, importado sin cambios); escribe en data/ml/ramal_bayes/v2/par_61_62/.
  python -m experiments.ramal_bayes.v2.par_61_62.replay_dias DIA [DIA...]"""
from __future__ import annotations
import sys
import time
from experiments.ramal_bayes.v2.par_61_62 import comun_par as CP


def main():
    from experiments.ramal_bayes.v2.unidad_61_62 import replay_par as RP
    CP.DATA.mkdir(parents=True, exist_ok=True)
    b, stops, owner, shp, propias = RP.preparar()
    for day in sys.argv[1:]:
        f = CP.DATA / f"filas_{day}.parquet"
        if f.exists():
            continue
        t0 = time.time()
        df, est = RP.correr_dia(day, b, stops, owner, shp, propias)
        est.to_parquet(CP.DATA / f"estados_{day}.parquet")
        df.to_parquet(f)
        print(day, len(df), len(est), f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
