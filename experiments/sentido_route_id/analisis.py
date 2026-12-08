"""Sentido de marcha por route_id del feed CABA: cobertura, pureza, vuelta en la cabecera (route_id contra la geometria de
v0) y techo cubierto en la vara de la capa 1 (2-15 min) con las reglas R0-R3. La linea sigue saliendo solo del sufijo del
label; esto es medicion.

Entrada: cache de `cache.py` (pings con route_id y viajes ex post con grupo de cabecera), filas de la capa 1 (`replay_e1` +
`enriquecer`, via `vara_capa1.correr.filas`) y pasos fuera de V (`fuera_de_v.diagnostico`): las de `vara_capa1` para
09-16, 09-19 y 10-04, y las de data/ml/sentido_route_id/vara/ (mismo codigo y config, `vara_dia.ps1`) para 09-17.
Salida por (dia, linea) en data/ml/sentido_route_id/res/; tablas con `tablas.py`.
  python -m experiments.sentido_route_id.analisis [--workers 8]
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.sentido_route_id import logica as L
from experiments.sentido_route_id.cache import CACHE, DATA, DIAS, lineas
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1 import correr as CR
from experiments.vara_capa1.fuera_de_v import diagnostico as DG
from experiments.vara_capa1.fuera_de_v.clasificar import viaje_de
from prediccion.replay import core, geometria
from red import path_reference as PR
from red import recorrido as REC

RES = DATA / "res"
SAL = Path(__file__).resolve().parent / "salidas"
VARA = DATA / "vara"
CIRC = {"61", "62"}  # circulares invertidas: aparte
MAX_GEO_S = 2400.0   # se busca la confirmacion geometrica hasta 40 min despues de la salida (o el fin del viaje)
_BUNDLE = None


def fuentes(day: str) -> tuple[Path, Path, Path]:
    """(filas e1, enriquecido, fuera de V) del dia."""
    if (VARA / "e1" / f"{day}_39.parquet").exists():
        return VARA / "e1", VARA / "enr", VARA / "fuera_de_v"
    return CR.E1, CR.ENR, DG.OUT


def bundle():
    global _BUNDLE
    if _BUNDLE is None:
        _BUNDLE = PR.load_bundle(str(geometria.G1_EXPORT))
    return _BUNDLE


class _Veh:
    def __init__(self, vid, ts, lat, lon, speed):
        self.vid, self.ts, self.lat, self.lon, self.speed = vid, ts, lat, lon, speed


def _grupo_cruce(trips, tc: float) -> int:
    """Grupo del viaje ex post que contiene la hora del cruce (o el mas cercano), como `clasificar`."""
    if trips is None or not len(trips):
        return -1
    k = viaje_de(list(zip(trips.a, trips.b, trips.sid)), tc, cercano=True)
    return int(trips.grupo.iloc[k]) if k is not None else -1


def sentido_geo(bu, ln, v, j, dirs, g_nuevo) -> str:
    """Estado del sentido de v0 (ventana de 15 min, la de la vara) en el ping j respecto del grupo nuevo."""
    rc, _ = DG.estado_servicio(bu, ln, v, float(v.ts[j]))
    return L.estado_sentido(rc.sentido == REC.ADELANTE, [dirs[e.shape_id] for e in rc.candidatos], g_nuevo)


def procesar(day: str, ln: str) -> dict:
    bu = bundle()
    shapes = bu.lines[ln]
    dirs = core.direction_groups(shapes)
    cabeceras = [tuple(s.pts[0]) for s in shapes.values()]
    p = pd.read_parquet(CACHE / f"{day}_{ln}.pings.parquet")
    tr = pd.read_parquet(CACHE / f"{day}_{ln}.trips.parquet")
    p["vid"], tr["vid"] = p.vid.astype(str), tr.vid.astype(str)
    p = p.sort_values(["vid", "ts"], kind="stable").reset_index(drop=True)
    g = tr.set_index(["vid", "k"]).grupo
    p["grupo"] = -1
    en = p.k.to_numpy() >= 0
    if en.any():
        p.loc[en, "grupo"] = g.reindex(pd.MultiIndex.from_arrays([p.vid[en], p.k[en]])).fillna(-1).to_numpy(int)
    p["cab"] = L.cerca_de(p.lat, p.lon, cabeceras)
    trips = {vid: x.sort_values("k").reset_index(drop=True) for vid, x in tr.groupby("vid", sort=False)}
    veh = {}
    fase = np.empty(len(p), dtype=object)
    for vid, idx in p.groupby("vid", sort=False).indices.items():
        x = p.iloc[idx]
        t = trips.get(vid)
        veh[vid] = (x.ts.to_numpy(float), x.rid.tolist(), t, x.cab.to_numpy(bool),
                    _Veh(vid, x.ts.to_numpy(float), x.lat.to_numpy(float), x.lon.to_numpy(float), x.speed.to_numpy(float)))
        a = t.a.to_numpy(float) if t is not None else np.array([])
        b = t.b.to_numpy(float) if t is not None else np.array([])
        fase[idx] = L.fase_ping(x.ts.to_numpy(float), x.k.to_numpy(int), a, b)
    p["fase"] = fase
    p["con"] = p.rid != ""
    base = {"day": day, "line": ln}
    q = p[p.con & (p.grupo >= 0)]
    mapa = L.mapa_dia(q.rid.tolist(), q.grupo.to_numpy(int))

    # 1. cobertura
    cob = p.groupby("fase").agg(n=("con", "size"), n_rid=("con", "sum")).reset_index().assign(**base)
    cd = p.groupby("vid").con.any()
    coches = pd.DataFrame({"n_coche_dia": [len(cd)], "n_coche_dia_rid": [int(cd.sum())],
                           "n_rids": [p.rid[p.con].nunique()]}).assign(**base)

    # viajes y 3. vueltas (route_id y geometria de v0)
    vrows, trows = [], []
    with core.memoized():
        for vid, (ts, rids, t, cab, vv) in veh.items():
            if t is None:
                continue
            rr = list(t.itertuples(index=False))
            tv = {}
            for x in rr:
                m = (ts >= x.a) & (ts <= x.b)
                sub = [r for r, mm in zip(rids, m) if mm]
                tv[x.k] = {"vid": vid, "k": x.k, "grupo": x.grupo, "n": len(sub), "n_rid": sum(1 for r in sub if r),
                           "rid_central": L.rid_central(ts, rids, x.a, x.b), "rid_viaje": L.rid_mayoritario(sub)}
                trows.append(tv[x.k])
            for x0, x1 in zip(rr[:-1], rr[1:]):
                if x0.grupo < 0 or x1.grupo < 0 or x0.grupo == x1.grupo or x1.a - x0.b > L.HUECO_MAX_S:
                    continue
                r0, r1 = tv[x0.k]["rid_central"], tv[x1.k]["rid_central"]
                ev = {"vid": vid, "a1": x1.a, "b1": x1.b, "b0": x0.b, "g1": x1.grupo, "hueco_s": x1.a - x0.b,
                      "rid0": r0, "rid1": r1}
                if not r0 or not r1:
                    ev["tipo"] = "sin route_id en algun viaje"
                elif r0 == r1:
                    ev["tipo"] = "mismo route_id en los dos sentidos"
                else:
                    ev["tipo"] = "cambia"
                    ev.update(L.vuelta(ts, rids, (x0.a, x0.b, r0), (x1.a, x1.b, r1)))
                # primer ping (desde el fin del viaje anterior) cuyo route_id mapea al grupo nuevo
                sel = np.flatnonzero((ts > x0.b) & (ts <= x1.b))
                t_rid = next((ts[i] for i in sel if rids[i] and mapa.get(rids[i], (-1,))[0] == x1.grupo), np.nan)
                ev["t_rid"] = t_rid - x1.a
                # geometria: estados desde la salida hasta el primer `correcto`
                js = np.flatnonzero((ts >= x1.a) & (ts <= min(x1.b, x1.a + MAX_GEO_S)))
                est, t_geo, t_viejo = "", np.nan, 0.0
                prev_t, prev_e = None, None
                for n_, j in enumerate(js):
                    e = sentido_geo(bundle(), ln, vv, j, dirs, x1.grupo)
                    if n_ == 0:
                        est = e
                    if prev_e == "viejo":
                        t_viejo += ts[j] - prev_t
                    if e == "correcto":
                        t_geo = ts[j] - x1.a
                        break
                    prev_t, prev_e = ts[j], e
                ev.update(estado_salida=est, t_geo=t_geo, t_viejo=t_viejo)
                vrows.append(ev)
            core.MEMO.clear()
    viajes = pd.DataFrame(trows).assign(**base) if trows else pd.DataFrame()
    vueltas = pd.DataFrame(vrows).assign(**base) if vrows else pd.DataFrame()

    # 2. pureza
    pur_p = q.groupby(["rid", "grupo"]).size().rename("n").reset_index().assign(unidad="pings", **base)
    pur_v = (viajes[(viajes.rid_viaje != "") & (viajes.grupo >= 0)].groupby(["rid_viaje", "grupo"]).size().rename("n")
             .reset_index().rename(columns={"rid_viaje": "rid"}).assign(unidad="viajes", **base)) if len(viajes) else None
    pureza = pd.concat([pur_p, pur_v], ignore_index=True)

    # 4. techo: F (fantasma por otro sentido), N (fuera de V a y b), D (pasos hoy anunciados, para el dano)
    mc = L.MapaCausal(q.ts.to_numpy(float), q.vid.to_numpy(object), q.rid.to_numpy(object), q.grupo.to_numpy(int))
    sid_g = dict(zip(tr.sid, tr.grupo))
    e1, enr, fdv = fuentes(day)
    CR.ENR = enr
    t_rows = []
    f = e1 / f"{day}_{ln}.parquet"
    if f.exists():
        df = CR.filas(f)
        y = M.verdad(df, C.H40, "excluir", "error")
        conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "")
        pA = df.pA.to_numpy(float)
        causa = C.causa_fantasma(df.pD.to_numpy(float), df.past.to_numpy(bool), df.espera.to_numpy(bool),
                                 df.alcanza_s.to_numpy(float), df.sentido_ok.to_numpy(float))
        k215 = (conj == "2-15") & ~np.isnan(y)
        fant = pA * (1 - np.nan_to_num(y))
        for clase, sel, peso in (("F_sentido", k215 & (causa == "sentido") & (fant > 0), fant),
                                 ("D_bien", k215 & (y == 1) & (pA > 0), pA)):
            s = df[sel]
            for r, w in zip(s.itertuples(index=False), peso[sel]):
                v = veh.get(str(r.vehicle))
                gr = (int(sid_g.get(r.sid_real, -1)) if r.sid_real else -1) if clase == "F_sentido" else \
                    _grupo_cruce(v[2] if v else None, float(r.t) + float(r.tp))
                t_rows.append((clase, str(r.vehicle), float(r.t), r.stop_id, float(w), gr))
    fv = fdv / f"{day}_{ln}.parquet"
    if fv.exists():
        d = pd.read_parquet(fv)
        tp = d.tp.to_numpy(float)
        d = d[(d.estado == "fuera") & d.cat.isin(["sentido", "cabecera"]) & (tp > 120) & (tp <= 900)]
        for r in d.itertuples(index=False):
            v = veh.get(str(r.vehicle))
            t_rows.append((f"N_{r.cat}_{r.sub}", str(r.vehicle), float(r.t), r.stop_id, 1.0,
                           _grupo_cruce(v[2] if v else None, float(r.t) + float(r.tp))))
    memo, out = {}, []
    for clase, vid, t, stop, w, gr in t_rows:
        key = (vid, t)
        if key not in memo:
            v = veh.get(vid)
            mm = {}
            for R in L.REGLAS:
                rid = L.regla(R, v[0], v[1], t, v[3]) if v is not None else ""
                mm[R] = (rid, mapa[rid][0] if rid in mapa else -1, mc.grupo(rid, t, vid))
            memo[key] = mm
        row = {"clase": clase, "vid": vid, "t": t, "stop_id": stop, "peso": w, "grupo_real": gr}
        for R, (rid, gd, gc) in memo[key].items():
            row[f"rid_{R}"] = rid
            row[f"dia_{R}"] = L.resultado(gd, gr)
            row[f"causal_{R}"] = L.resultado(gc, gr)
        out.append(row)
    techo = pd.DataFrame(out).assign(**base) if out else pd.DataFrame()
    return {"cobertura": cob, "coches": coches, "viajes": viajes, "vueltas": vueltas, "pureza": pureza, "techo": techo}


def tarea(a):
    day, ln = a
    dst = RES / f"{day}_{ln}"
    if (dst / "listo").exists():
        return a
    dst.mkdir(parents=True, exist_ok=True)
    for k, x in procesar(day, ln).items():
        x.to_parquet(dst / f"{k}.parquet", index=False)
    (dst / "listo").write_text("ok")
    return a


def cargar(nombre: str) -> pd.DataFrame:
    xs = [pd.read_parquet(f) for d in DIAS for f in sorted(RES.glob(f"{d}_*/{nombre}.parquet"))]
    xs = [x for x in xs if len(x)]
    return pd.concat(xs, ignore_index=True) if xs else pd.DataFrame()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    RES.mkdir(parents=True, exist_ok=True)
    tareas = [(d, ln) for d in DIAS for ln in lineas() if (CACHE / f"{d}_{ln}.trips.parquet").exists()]
    # las lineas mas pesadas primero
    tareas.sort(key=lambda x: -(CACHE / f"{x[0]}_{x[1]}.pings.parquet").stat().st_size)
    with ProcessPoolExecutor(a.workers) as ex:
        for i, x in enumerate(ex.map(tarea, tareas)):
            if i % 25 == 0:
                print(i, len(tareas), x, flush=True)
    print("listo", flush=True)


if __name__ == "__main__":
    sys.exit(main())
