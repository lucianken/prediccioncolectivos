"""Unidad = vehiculo fisico (patente) del par 61/62: carga de un dia con los pings y los viajes ex post de todos los vehicle id de
una patente unidos, y estado causal del vehiculo en cada instante. Cache de patentes: data/ml/ramal_bayes/v2/patente_61_62/."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "salidas"
DATA = ROOT / "data/ml/ramal_bayes/v2/unidad_61_62"
PAR = ("61", "62")
PSEUDO = "61+62"
RECORRIDOS = {"9263959": "61A", "19526096": "61B", "9263981": "62A", "19526097": "62B"}
R4 = ("61A", "61B", "62A", "62B")
SID = {v: k for k, v in RECORRIDOS.items()}
CONSTITUCION = (-34.6276, -58.3791)
RETIRO = (-34.5925, -58.3749)
ZONA_M = 600.0
FIT = ("2026-07-20", "2026-07-23", "2026-07-28", "2026-07-31", "2026-08-03", "2026-08-06", "2026-08-09", "2026-08-12",
       "2026-08-30", "2026-09-01", "2026-09-02", "2026-09-12", "2026-09-13", "2026-09-14")
MEDICION = ("2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04")
MEDICION_LARGA = ("2026-09-18", "2026-09-24", "2026-10-05", "2026-10-07", "2026-10-10", "2026-10-12")


def _m(lat, lon, p):
    return float(np.hypot((lat - p[0]) * 111_320.0, (lon - p[1]) * 111_320.0 * np.cos(np.radians(p[0]))))


def zona(lat, lon) -> str:
    if _m(lat, lon, CONSTITUCION) <= ZONA_M:
        return "Constitucion"
    if _m(lat, lon, RETIRO) <= ZONA_M:
        return "Retiro"
    return "otro"


def plate_map(day: str) -> dict:
    """vehicle id -> patente (la moda del dia; el id no cambia de patente dentro del dia, ver ../patente_61_62/)."""
    from experiments.ramal_bayes.v2.patente_61_62.leer import pings
    pg = pings(day)
    pg = pg[pg.plate != ""]
    return pg.groupby("vid").plate.agg(lambda s: s.mode().iloc[0]).to_dict()


def _viaje_por_ping(v, i):
    """Por ping de un vehicle id: i * 100000 + indice del viaje ex post que lo cubre (el ultimo que empieza <= ts), -1 si ninguno."""
    k = np.full(len(v.ts), -1, dtype=np.int64)
    for n, (a, b, _) in enumerate(v.trips):
        m = (v.ts >= a) & (v.ts <= b)
        k[m] = i * 100000 + n
    return k


def cargar_dia(day: str):
    """(vehiculos, linea_por_ping): vehiculos = {patente: core.Veh} con los pings de todos los vehicle id de la patente (ordenados,
    sin ts repetido) y sus viajes ex post unidos; linea_por_ping = {patente: array de '61'/'62' por ping}. Sin patente: clave = id."""
    from prediccion.replay import core, geometria, run
    per_line = run.load_day(day, set(PAR), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(geometria.g1_dir()))
    pm = plate_map(day)
    grupos: dict[str, list] = {}
    for ln, d in per_line.items():
        for vid, v in d.items():
            grupos.setdefault(pm.get(str(vid), "id" + str(vid)), []).append((ln, v))
    out, lin = {}, {}
    for pl, lst in grupos.items():
        ts = np.concatenate([v.ts for _, v in lst])
        order = np.argsort(ts, kind="stable")
        ts = ts[order]
        keep = np.concatenate([[True], np.diff(ts) > 0])
        sel = order[keep]

        def cat(a):
            return np.concatenate([getattr(v, a) for _, v in lst])[sel]
        rid = sum((list(v.rid) for _, v in lst), [])
        v0 = core.Veh(pl, cat("ts"), cat("lat"), cat("lon"), cat("speed"), [rid[i] for i in sel] if rid else [])
        v0.expost = True
        # viaje de cada ping = el viaje ex post de SU vehicle id que lo cubre. Un viaje que cruza un hueco del id (el coche paso a
        # otro id) no cubre los pings del otro id: los viajes de la patente se arman como tramos de pings consecutivos del mismo viaje.
        clave = np.concatenate([_viaje_por_ping(v, i) for i, (_, v) in enumerate(lst)])[sel]
        sids = {(i, k): sid for i, (_, v) in enumerate(lst) for k, (_, _, sid) in enumerate(v.trips)}
        piezas, cur, t_ini, t_ult = [], None, 0.0, 0.0
        for kk, tt in zip(clave, v0.ts):
            if kk == -1:
                continue                      # ping sin viaje: no corta el tramo
            if kk != cur:
                if cur is not None:
                    i_, k_ = divmod(int(cur), 100000)
                    piezas.append((t_ini, t_ult, sids[(i_, k_)], int(cur)))
                cur, t_ini = kk, float(tt)
            t_ult = float(tt)
        if cur is not None:
            i_, k_ = divmod(int(cur), 100000)
            piezas.append((t_ini, t_ult, sids[(i_, k_)], int(cur)))
        v0.trip_ids = [x[3] for x in piezas]       # viaje original de cada tramo (un viaje puede quedar en dos tramos)
        v0.trips = [x[:3] for x in piezas]
        out[pl] = v0
        lin[pl] = np.concatenate([np.full(len(v.ts), ln) for ln, v in lst])[sel]
    return out, lin


def estados(vehs: dict, lin: dict, instants) -> pd.DataFrame:
    """Una fila por (t, patente con ping vigente <= 15 min): linea del ultimo ping, zona, recorrido del viaje anterior (el ultimo viaje
    ex post que terminó antes del ultimo ping), hora, y el recorrido ex post del viaje en curso / proximo (<= 20 min), solo para ajustar."""
    from prediccion.replay import core
    rows = []
    for t in instants:
        for pl, v in vehs.items():
            j = int(np.searchsorted(v.ts, t, side="right")) - 1
            if j < 0 or t - v.ts[j] > core.HISTORY_S:
                continue
            tsj = float(v.ts[j])
            prev = ""
            cur = next((ti for (a, b, _), ti in zip(v.trips, v.trip_ids) if a <= tsj <= b), None)
            for (a, b, sid), ti in zip(v.trips, v.trip_ids):
                if b < tsj:
                    if ti != cur:
                        prev = RECORRIDOS.get(sid, "") if sid else ""
                else:
                    break
            k0 = int(np.searchsorted(v.ts, tsj - 300.0, side="left"))
            mov = "mov" if _m(float(v.lat[j]), float(v.lon[j]), (float(v.lat[k0]), float(v.lon[k0]))) >= 150.0 else "quieto"
            true = v.true_shape(tsj)
            h = ((int(t) - 3 * 3600) % 86400) / 3600.0
            rows.append({"t": int(t), "plate": pl, "linea": str(lin[pl][j]), "zona": zona(float(v.lat[j]), float(v.lon[j])),
                         "prev": prev, "mov": mov, "hora": "<10" if h < 10 else ("10-16" if h < 16 else ">=16"),
                         "true": RECORRIDOS.get(true, "") if true else ""})
    return pd.DataFrame(rows)
