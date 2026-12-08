"""Verificacion de la patente como identidad del coche entre 61 y 62. Tabla por dia -> salidas/verificacion.csv"""
from __future__ import annotations
import numpy as np, pandas as pd
from pathlib import Path
from experiments.ramal_bayes.v2.patente_61_62.leer import pings

DAYS = ["2026-08-04", "2026-08-05", "2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04"]
OUT = Path(__file__).parent / "salidas"


def hav(la1, lo1, la2, lo2):
    k = 111320.0
    return np.hypot((la1 - la2) * k, (lo1 - lo2) * k * np.cos(np.radians(-34.6)))


def dia(day):
    d = pings(day)
    n = len(d)
    con = (d.plate != "").mean()
    dp = d[d.plate != ""]
    por_linea = dp.groupby("plate").line.nunique()
    ambas = set(por_linea[por_linea == 2].index)
    # vid con mas de una patente
    vp = dp.groupby("vid").plate.nunique()
    vid_multi = int((vp > 1).sum())
    # patente con mas de un vid
    pv = dp.groupby("plate").vid.nunique()
    plate_multi = int((pv > 1).sum())
    # pings simultaneos > 1 km misma patente, ventana 2 min, vids distintos
    dp = dp.assign(w=(dp.ts // 120).astype(int))
    sim = 0
    ej = []
    for p, g in dp.groupby("plate"):
        if g.vid.nunique() < 2:
            continue
        for w, x in g.groupby("w"):
            if x.vid.nunique() < 2:
                continue
            lat, lon = x.lat.values, x.lon.values
            dm = max(hav(lat[i], lon[i], lat[j], lon[j]) for i in range(len(x)) for j in range(i + 1, len(x)))
            if dm > 1000:
                sim += 1
                ej.append((p, w))
    # alternancia: por patente en ambas lineas, ordenar por ts, contar cambios de linea y tiempo medio entre cambios
    cambios, horas = 0, []
    dur = []
    for p in ambas:
        g = dp[dp.plate == p].sort_values("ts")
        l = g.line.values
        ch = np.flatnonzero(l[1:] != l[:-1])
        cambios += len(ch)
        # tramos continuos
        ts = g.ts.values
        ini = np.r_[0, ch + 1]
        fin = np.r_[ch, len(g) - 1]
        dur += [(ts[b] - ts[a]) / 60 for a, b in zip(ini, fin)]
    # cobertura: pings de patentes en ambas / pings con patente
    n_amb = int(dp.plate.isin(ambas).sum())
    veh = d.vid.nunique()
    return dict(dia=day, pings=n, vehiculos=veh, pct_patente=round(100 * con, 2), patentes=dp.plate.nunique(),
                patentes_en_ambas=len(ambas), pct_pings_en_patentes_ambas=round(100 * n_amb / max(len(dp), 1), 1),
                vid_con_2_patentes=vid_multi, patentes_con_2_vid=plate_multi, ventanas_2min_simult_gt1km=sim,
                cambios_de_linea=cambios, tramo_mediano_min=round(float(np.median(dur)), 0) if dur else np.nan,
                tramo_p90_min=round(float(np.percentile(dur, 90)), 0) if dur else np.nan)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    t = pd.DataFrame([dia(d) for d in DAYS])
    t.to_csv(OUT / "verificacion.csv", index=False)
    print(t.T.to_string())
    # par del 2026-09-15
    d = pings("2026-09-15")
    for v in ("96053", "96023"):
        x = d[d.vid == v]
        print(v, x.line.unique(), x.label.unique(), x.plate.unique(), len(x))
