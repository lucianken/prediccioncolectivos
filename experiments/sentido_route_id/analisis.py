"""Etapa 0: ¿el route_id del feed CABA sirve para el SENTIDO del coche? Cobertura, consistencia, vuelta en la cabecera y techo
cubierto en la vara de la capa 1 (2-15 min). Experimento: la linea sigue saliendo solo del sufijo del label.

Entrada: cache de `cache.py` (pings con route_id, viajes ex post con grupo de cabecera), filas de la capa 1
(`data/ml/replay/metricas_v2/e1_g1` + `data/ml/vara_capa1_g1/enr`, via `vara_capa1.correr.filas`) y pasos fuera de V
(`data/ml/vara_capa1_g1/fuera_de_v`). Resultados por (dia, linea) en data/ml/sentido_route_id/res/; tablas en `salidas/`.
  python -m experiments.sentido_route_id.analisis [--workers 8] [--B 1000]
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
from experiments.vara_capa1.correr import E1, filas
from experiments.vara_capa1.fuera_de_v.clasificar import viaje_de
from experiments.vara_capa1.fuera_de_v.diagnostico import OUT as FDV

RES = DATA / "res"
SAL = Path(__file__).resolve().parent / "salidas"
CIRC = {"61", "62"}  # circulares invertidas: aparte


def _vehiculos(p: pd.DataFrame, tr: pd.DataFrame):
    trips = {vid: g.sort_values("k") for vid, g in tr.groupby("vid", sort=False)}
    out = {}
    for vid, g in p.groupby("vid", sort=False):
        out[vid] = (g.ts.to_numpy(float), g.rid.tolist(), trips.get(vid))
    return out


def procesar(day: str, ln: str) -> dict:
    p = pd.read_parquet(CACHE / f"{day}_{ln}.pings.parquet")
    tr = pd.read_parquet(CACHE / f"{day}_{ln}.trips.parquet")
    p["vid"], tr["vid"] = p.vid.astype(str), tr.vid.astype(str)
    p = p.sort_values(["vid", "ts"], kind="stable").reset_index(drop=True)
    g = tr.set_index(["vid", "k"]).grupo
    p["grupo"] = -1
    en = p.k.to_numpy() >= 0
    if en.any():
        p.loc[en, "grupo"] = g.reindex(pd.MultiIndex.from_arrays([p.vid[en], p.k[en]])).fillna(-1).to_numpy(int)
    veh = _vehiculos(p, tr)
    fase = np.empty(len(p), dtype=object)
    for vid, idx in p.groupby("vid", sort=False).indices.items():
        t = veh[vid][2]
        a = t.a.to_numpy(float) if t is not None else np.array([])
        b = t.b.to_numpy(float) if t is not None else np.array([])
        fase[idx] = L.fase_ping(p.ts.to_numpy(float)[idx], p.k.to_numpy(int)[idx], a, b)
    p["fase"] = fase
    p["con"] = p.rid != ""
    base = {"day": day, "line": ln}

    # 1. cobertura
    cob = p.groupby("fase").agg(n=("con", "size"), n_rid=("con", "sum")).reset_index().assign(**base)
    cd = p.groupby("vid").con.any()
    vrows, trows = [], []
    for vid, (ts, rids, t) in veh.items():
        if t is None:
            continue
        rr = list(t.itertuples(index=False))
        for x in rr:
            m = (ts >= x.a) & (ts <= x.b)
            sub = [r for r, mm in zip(rids, m) if mm]
            nr = sum(1 for r in sub if r)
            trows.append({"vid": vid, "k": x.k, "grupo": x.grupo, "n": len(sub), "n_rid": nr,
                          "rid_central": L.rid_central(ts, rids, x.a, x.b), "rid_viaje": L.rid_mayoritario(sub)})
        # 3. vueltas: viajes consecutivos con recorrido, de distinto grupo, separados <= HUECO_MAX_S
        tv = {r["k"]: r for r in trows if r["vid"] == vid}
        for x0, x1 in zip(rr[:-1], rr[1:]):
            if x0.grupo < 0 or x1.grupo < 0 or x0.grupo == x1.grupo or x1.a - x0.b > L.HUECO_MAX_S:
                continue
            r0, r1 = tv[x0.k]["rid_central"], tv[x1.k]["rid_central"]
            ev = {"vid": vid, "hueco_s": x1.a - x0.b, "rid0": r0, "rid1": r1}
            if not r0 or not r1:
                ev["tipo"] = "sin route_id en algun viaje"
            elif r0 == r1:
                ev["tipo"] = "mismo route_id en los dos sentidos"
            else:
                ev["tipo"] = "cambia"
                ev.update(L.vuelta(ts, rids, (x0.a, x0.b, r0), (x1.a, x1.b, r1)))
            vrows.append(ev)
    viajes = pd.DataFrame(trows).assign(**base) if trows else pd.DataFrame()
    vueltas = pd.DataFrame(vrows).assign(**base) if vrows else pd.DataFrame()

    # 2. pureza (pings en viaje con route_id y grupo)
    q = p[p.con & (p.grupo >= 0)]
    pur_p = q.groupby(["rid", "grupo"]).size().rename("n").reset_index().assign(unidad="pings", **base)
    pur_v = (viajes[(viajes.get("rid_viaje", pd.Series(dtype=str)) != "") & (viajes.get("grupo", -1) >= 0)]
             .groupby(["rid_viaje", "grupo"]).size().rename("n").reset_index().rename(columns={"rid_viaje": "rid"})
             .assign(unidad="viajes", **base)) if len(viajes) else pd.DataFrame()
    pureza = pd.concat([pur_p, pur_v], ignore_index=True)

    # 4. techo
    mapa = L.mapa_dia(q.rid.tolist(), q.grupo.to_numpy(int))
    mc = L.MapaCausal(q.ts.to_numpy(float), q.vid.to_numpy(object), q.rid.to_numpy(object), q.grupo.to_numpy(int))
    sid_g = dict(zip(tr.sid, tr.grupo))
    t_rows = []
    f = E1 / f"{day}_{ln}.parquet"
    if f.exists():
        df = filas(f)
        y = M.verdad(df, C.H40, "excluir", "error")
        inv = df.in_v.to_numpy(bool)
        conj = np.where(inv, C.asignar_conjunto(df.eta0.to_numpy(float)), "")
        pA = df.pA.to_numpy(float)
        causa = C.causa_fantasma(df.pD.to_numpy(float), df.past.to_numpy(bool), df.espera.to_numpy(bool),
                                 df.alcanza_s.to_numpy(float), df.sentido_ok.to_numpy(float))
        k215 = (conj == "2-15") & ~np.isnan(y)
        sel_f = k215 & (causa == "sentido") & (pA * (1 - np.nan_to_num(y)) > 0)
        sel_d = k215 & (y == 1) & (pA > 0)
        for clase, sel, peso in (("F_sentido", sel_f, pA * (1 - np.nan_to_num(y))), ("D_bien", sel_d, pA)):
            s = df[sel]
            for r, w in zip(s.itertuples(index=False), peso[sel]):
                if clase == "F_sentido":
                    gr = int(sid_g.get(r.sid_real, -1)) if r.sid_real else -1
                else:
                    gr = _grupo_cruce(veh.get(str(r.vehicle)), float(r.t) + float(r.tp))
                t_rows.append((clase, str(r.vehicle), float(r.t), r.stop_id, float(w), gr))
    fv = FDV / f"{day}_{ln}.parquet"
    if fv.exists():
        d = pd.read_parquet(fv)
        tp = d.tp.to_numpy(float)
        d = d[(d.estado == "fuera") & d.cat.isin(["sentido", "cabecera"]) & (tp > 120) & (tp <= 900)]
        for r in d.itertuples(index=False):
            gr = _grupo_cruce(veh.get(str(r.vehicle)), float(r.t) + float(r.tp))
            t_rows.append((f"N_{r.cat}_{r.sub}", str(r.vehicle), float(r.t), r.stop_id, 1.0, gr))
    memo = {}
    out = []
    for clase, vid, t, stop, w, gr in t_rows:
        key = (vid, t)
        if key not in memo:
            v = veh.get(vid)
            rid = L.rid_causal(v[0], v[1], t) if v is not None else ""
            memo[key] = (rid, mapa[rid][0] if rid in mapa else -1, mapa[rid][1] if rid in mapa else np.nan,
                         mc.grupo(rid, t, vid))
        rid, gd, pd_, gc = memo[key]
        out.append({"clase": clase, "vid": vid, "t": t, "stop_id": stop, "peso": w, "grupo_real": gr, "rid": rid,
                    "g_dia": gd, "pureza_rid": pd_, "g_causal": gc, "res_dia": L.resultado(gd, gr),
                    "res_causal": L.resultado(gc, gr)})
    techo = pd.DataFrame(out).assign(**base) if out else pd.DataFrame()
    coches = pd.DataFrame({"n_coche_dia": [len(cd)], "n_coche_dia_rid": [int(cd.sum())],
                           "n_rids": [p.rid[p.con].nunique()]}).assign(**base)
    return {"cobertura": cob, "coches": coches, "viajes": viajes, "vueltas": vueltas, "pureza": pureza, "techo": techo}


def _grupo_cruce(v, tc: float) -> int:
    """Grupo del viaje ex post que contiene la hora del cruce (o el mas cercano), como `clasificar`."""
    if v is None or v[2] is None:
        return -1
    trips = list(zip(v[2].a, v[2].b, v[2].sid))
    k = viaje_de(trips, tc, cercano=True)
    return int(v[2].grupo.iloc[k]) if k is not None else -1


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
    xs = [pd.read_parquet(f) for f in sorted(RES.glob(f"*/{nombre}.parquet"))]
    xs = [x for x in xs if len(x)]
    return pd.concat(xs, ignore_index=True) if xs else pd.DataFrame()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    RES.mkdir(parents=True, exist_ok=True)
    tareas = [(d, ln) for d in DIAS for ln in lineas() if (CACHE / f"{d}_{ln}.trips.parquet").exists()]
    with ProcessPoolExecutor(a.workers) as ex:
        for i, x in enumerate(ex.map(tarea, tareas)):
            if i % 50 == 0:
                print(i, len(tareas), x, flush=True)
    print("listo", flush=True)


if __name__ == "__main__":
    sys.exit(main())
