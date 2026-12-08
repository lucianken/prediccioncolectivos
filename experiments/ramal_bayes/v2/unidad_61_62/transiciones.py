"""Matriz de transiciones del vehiculo (patente): recorrido del viaje anterior -> recorrido del viaje siguiente, en los dias fit.
Pares de viajes ex post consecutivos de la misma patente con hueco <= 60 min. Salidas: salidas/transiciones.csv (cuentas) y
salidas/transiciones_por_zona.csv (con la zona donde termina el anterior).
  python -m experiments.ramal_bayes.v2.unidad_61_62.transiciones"""
from __future__ import annotations
import sys
import pandas as pd
from experiments.ramal_bayes.v2.unidad_61_62 import comun as K

GAP_MAX_S = 3600


def main():
    rows = []
    for day in K.FIT:
        vehs, _ = K.cargar_dia(day)
        for pl, v in vehs.items():
            tr = []
            for (a, b, s), vid in zip(v.trips, v.trip_ids):      # tramos del mismo viaje original -> un viaje
                if s not in K.RECORRIDOS:
                    continue
                if tr and tr[-1][3] == vid:
                    tr[-1] = (tr[-1][0], b, tr[-1][2], vid)
                else:
                    tr.append((a, b, K.RECORRIDOS[s], vid))
            tr = [x[:3] for x in tr]
            for (a0, b0, s0), (a1, b1, s1) in zip(tr[:-1], tr[1:]):
                rows.append({"day": day, "plate": pl, "ant": s0, "sig": s1, "hueco_min": (a1 - b0) / 60.0, "hora": ((a1 - 3 * 3600) % 86400) / 3600.0})
        print(day, len(rows), flush=True)
    d = pd.DataFrame(rows)
    d = d[d.hueco_min <= GAP_MAX_S / 60.0]
    K.OUT.mkdir(exist_ok=True)
    c = pd.crosstab(d.ant, d.sig).reindex(index=K.R4, columns=K.R4, fill_value=0)
    c.to_csv(K.OUT / "transiciones.csv")
    p = c.div(c.sum(1), axis=0).round(3)
    print(c.to_string()); print(p.to_string())
    d.to_parquet(K.DATA / "pares_fit.parquet")
    print("pares", len(d), "mediana hueco", d.hueco_min.median())


if __name__ == "__main__":
    sys.exit(main())
