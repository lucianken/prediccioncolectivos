"""Filas de la capa 1 de la linea 39 (v2_10d, recorridos g1p) con la verdad ex post y la verdad CuandoSubo, por dia.

Reusa las filas (coche, parada, t), pA, pD (oraculo ex post) de `data/ml/replay/metricas_v2/e1_g1p_10d/{dia}_39.parquet` y
F2-cal de `data/ml/ramal_bayes/v2_10d/pF/`. Los cruces se recalculan de la cache del dia (`data/ml/cache_dias/{dia}/g1p/39.pkl`)
con las funciones de `prediccion.replay.core` (crossings_v2 + merge_crossings) ANTES del filtro por recorrido, y se filtran
dos veces: por el recorrido ex post (`core._expost_filter`, la verdad vigente; se verifica que reproduce el y de e1) y por el
viaje de verdad_39 (`verdad_cs.filtrar`). Escribe data/ml/vara_capa1/verdad_cs_39/filas/{dia}.parquet y cont_{dia}.json.
  python -m experiments.vara_capa1.verdad_cs_39.calcular [--days ...] [--workers 5]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2_10d import cache_dias
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1.verdad_cs_39 import verdad_cs as V
from prediccion.replay import core
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
PF = ROOT / "data/ml/ramal_bayes/v2_10d/pF"
MODEL = ROOT / "data/ml/export/path_v4_l1_s1_g1p"
SHAPES = ROOT / "data/ml/recorridos/g1_mas_propios/line_shapes"
WT = ROOT.parent / "proyectoconsola-39def/data/line_shapes/39.json"
VERDAD = ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet"
OUT = ROOT / "data/ml/vara_capa1/verdad_cs_39"
DIAS = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-09",
        "2026-10-10", "2026-10-12"]
IDA = {"382202", "382208", "382210"}


def paradas_de():
    j = json.loads(WT.read_text(encoding="utf-8"))
    return {str(r["shapeId"]): {s["id"] for s in r["stops"]} for r in j["ramales"]}


def viajes_cs(day):
    v = pd.read_parquet(VERDAD)
    d0, d1 = (pd.Timestamp(day) + pd.Timedelta(days=k) for k in (-1, 1))
    v = v[(pd.to_datetime(v.day) >= d0) & (pd.to_datetime(v.day) <= d1)].sort_values(["vehicle_id", "t_ini"])
    rec = [V.RECORRIDO.get((a, b), V.NO_USABLE) if u else V.NO_USABLE
           for a, b, u in zip(v.ramal_cs, v.sentido_cs, v.usable)]
    v = v.assign(rec=rec)
    fuente = v.groupby("vehicle_id").mapa_fuente.first().to_dict()
    return ({vid: list(zip(g.t_ini.astype(float), g.t_fin.astype(float), g.rec)) for vid, g in v.groupby("vehicle_id")},
            v[v.day == day].mapa_fuente.dropna().unique().tolist(), fuente)


def tarea(day):
    t0 = time.time()
    OUT.joinpath("filas").mkdir(parents=True, exist_ok=True)
    bundle = PR.load_bundle(str(MODEL))
    shapes = bundle.lines["39"]
    vehs = list(cache_dias.cargar(day, ["39"], "g1p")["39"].values())
    by_id = {v.vid: v for v in vehs}
    stops = core.prepare_stops(bundle, "39", str(SHAPES), 40)
    st_by = {s.id: s for s in stops}
    pd_ = paradas_de()
    viajes, fuentes_dia, _ = viajes_cs(day)
    df = pd.read_parquet(E1 / f"{day}_39.parquet")
    g = pd.read_parquet(PF / f"{day}_39.parquet")
    assert len(g) == len(df) and (g.fila.to_numpy() == np.arange(len(df))).all()
    assert set(df.stop_id) <= set(st_by), "paradas de e1 distintas de prepare_stops"
    compat = core.compat_for(vehs, shapes)
    cont_ex, cont_cs = {}, {}
    ex, cs, crudo = {}, {}, {}
    for st in stops:
        for v in vehs:
            items = []
            for sid, ds in st.serving.items():
                d, ok = compat[(v.vid, sid)]
                tc, a, b, fm = core.crossings_v2(v.ts, d, ok, ds, float(shapes[sid].cum[-1]))
                items += [(float(w), float(x), float(y), bool(z)) for w, x, y, z in zip(tc, a, b, fm)]
            firm, gaps = core.merge_crossings(items)
            crudo[(st.id, v.vid)] = firm
            if v.expost or bool(v.trips):   # misma condicion que core._passes
                kf, kg = core._expost_filter(v, st, list(firm), list(gaps), cont_ex)
                kf.sort(key=lambda x: x[0])
                ex[(st.id, v.vid)] = (kf, kg)
            else:
                ex[(st.id, v.vid)] = (firm, gaps)
            cs[(st.id, v.vid)] = V.filtrar(firm, gaps, viajes.get(v.vid, []), pd_, st.id, cont_cs)
    y_e1 = M.verdad(df, C.H40, "excluir", "error")
    conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "")
    k = np.flatnonzero(conj != "")
    rows = []
    for i in k:
        r = df.iloc[i]
        vid, sid_, t = str(r.vehicle), r.stop_id, float(r.t)
        st, v = st_by[sid_], by_id[vid]
        y_ex = V.verdad_en(*ex[(sid_, vid)], t)
        y_cs = V.verdad_en(*cs[(sid_, vid)], t)
        # verdad CS «restringida»: el cruce que cuenta para la verdad ex post, con el ramal de CuandoSubo (solo puede quitar)
        y_r = y_e1[i]
        if y_r == 1:
            x = next(c for c in ex[(sid_, vid)][0] if c[0] > t)
            rr = V.viaje_de(viajes.get(vid, []), x[1], x[2])
            y_r = np.nan if rr is None or rr == V.NO_USABLE else float(sid_ in pd_[rr])
        # cruce crudo (sin filtro de recorrido) en (t, t+40]
        cr = next((c for c in crudo[(sid_, vid)] if c[0] > t), None)
        crudo_40 = cr is not None and cr[0] - t <= C.H40
        r_cs_cruce = V.viaje_de(viajes.get(vid, []), cr[1], cr[2]) if crudo_40 else None
        r_ex_cruce = v.trip_shape_between(cr[1], cr[2]) if crudo_40 else None
        # oraculo CS (control): recorrido de CuandoSubo del viaje en curso, sirve la parada y la tiene por delante
        j = int(np.searchsorted(v.ts, t, side="right")) - 1
        ts = float(v.ts[j])
        rc = V.en_curso(viajes.get(vid, []), ts)
        if rc is None or rc == V.NO_USABLE:
            d_cs = np.nan
        elif sid_ not in pd_[rc]:
            d_cs = 0.0
        else:
            b = V.BASE.get(rc, rc)
            d_cs = float(b in st.serving and st.serving[b] - shapes[b].project(float(v.lat[j]), float(v.lon[j]))[0] >= 0)
        rows.append({"day": day, "stop_id": sid_, "t": int(t), "vehicle": vid, "conj": conj[i], "stop_class": r.stop_class,
                     "cab_m": float(r.cab_m), "sentido_parada": "ida" if set(st.serving) & IDA else "vuelta",
                     "pA": float(r.pA), "F2-cal": float(g["F2-cal"].iat[i]) if not np.isnan(g["F2-cal"].iat[i]) else float(r.pA),
                     "pD": float(r.pD), "D_cs": d_cs, "y": y_e1[i], "y_ex": y_ex, "y_cs": y_cs, "y_cs_r": y_r,
                     "r_ex_curso": v.true_shape(ts) or "", "r_cs_curso": rc or "", "crudo_40": crudo_40,
                     "r_cs_cruce": r_cs_cruce or "", "r_ex_cruce": r_ex_cruce or ""})
    out = pd.DataFrame(rows)
    out["mapa"] = "foto" if fuentes_dia == ["foto"] else "inferido" if fuentes_dia == ["inferido"] else "+".join(sorted(fuentes_dia))
    out.to_parquet(OUT / "filas" / f"{day}.parquet", index=False)
    a, b = out.y.to_numpy(), out.y_ex.to_numpy()
    iguales = bool(((a == b) | (np.isnan(a) & np.isnan(b))).all())
    info = {"dia": day, "filas": len(out), "y_ex_reproduce_e1": iguales, "difieren": int((~((a == b) | (np.isnan(a) & np.isnan(b)))).sum()),
            "cruces_ex": cont_ex, "cruces_cs": cont_cs, "mapa": fuentes_dia, "seg": round(time.time() - t0)}
    (OUT / f"cont_{day}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(json.dumps(info), flush=True)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default=",".join(DIAS))
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    days = a.days.split(",")
    if a.workers == 1:
        for d in days:
            tarea(d)
    else:
        with ProcessPoolExecutor(a.workers) as ex:
            list(ex.map(tarea, days))


if __name__ == "__main__":
    sys.exit(main())
