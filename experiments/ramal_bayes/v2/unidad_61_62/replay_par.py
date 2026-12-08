"""Replay por vehiculo (patente) del par 61/62: una pseudo-linea '61+62' con los 4 recorridos, coches = patentes (pings y viajes de los
dos vehicle id unidos), paradas = union de las del muestreo de E1 de 61 y de 62. Por (parada, t, patente): ETA del modelo, candidatos
compatibles y los que pasan (A1 = 1/n, A0 = solo los de la linea del label), pD (oraculo por vehiculo), verdad por patente.
Escribe data/ml/ramal_bayes/v2/unidad_61_62/filas_{dia}.parquet y estados_{dia}.parquet.
  python -m experiments.ramal_bayes.v2.unidad_61_62.replay_par DIA [DIA...]"""
from __future__ import annotations
import json
import sys
import time
import numpy as np
import pandas as pd
from experiments.ramal_bayes.v2.unidad_61_62 import comun as K


def preparar():
    from prediccion.replay import core, geometria
    from red import path_reference as PR
    b = PR.load_bundle(str(geometria.G1_EXPORT))
    gd = geometria.g1_dir()
    propias = {ln: {s.id: s for s in core.prepare_stops(b, ln, str(gd), 40)} for ln in K.PAR}
    names = {}
    for ln in K.PAR:
        d = json.loads((gd / f"{ln}.json").read_text(encoding="utf-8"))
        for r in d["ramales"]:
            for s in r["stops"]:
                names.setdefault(s["id"], []).append(r["name"])
    owner = {}
    for ln in K.PAR:
        for sid, sh in b.lines[ln].items():
            owner[sid] = ln
    b.lines[K.PSEUDO] = {**b.lines["61"], **b.lines["62"]}
    shapes = b.lines[K.PSEUDO]
    stops = []
    for sid in sorted({i for d in propias.values() for i in d}):
        st0 = next(d[sid] for d in propias.values() if sid in d)
        st = core.Stop(sid, st0.name, st0.lat, st0.lon, list(dict.fromkeys(names.get(sid, st0.recorridos))))
        us = PR.user_shapes(b, K.PSEUDO, (st.lat, st.lon), "parada", st.recorridos)
        st.serving = {s: shapes[s].project(st.lat, st.lon)[0] for s, (ok, _) in us.items() if ok}
        if st.serving and max(st.serving.values()) >= 300.0:
            st.cls = "par"
            stops.append(st)
    # ETA con el indice de linea de cada recorrido (el de su linea, no el de la pseudo-linea)
    orig = PR.eta_on_shapes

    def eta(bundle, line, cands, *a, **k):
        if line != K.PSEUDO:
            return orig(bundle, line, cands, *a, **k)
        out = np.zeros(len(cands))
        for ln in K.PAR:
            ix = [i for i, c in enumerate(cands) if owner[c["shape"].id] == ln]
            if ix:
                out[ix] = orig(bundle, ln, [cands[i] for i in ix], *a, **k)
        return out
    PR.eta_on_shapes = eta
    instalar_compat_por_linea(b, owner)
    return b, stops, owner, {ln: set(b.lines[ln]) for ln in K.PAR}, propias


def instalar_compat_por_linea(b, owner):
    """La compatibilidad (perp <= minimo de la linea + margen) se calcula dentro de cada linea y se unen: un recorrido de 61 no deja
    de ser candidato porque uno de 62, paralelo, quede mas cerca (el servicio por linea no lo vería). Afecta a los candidatos del replay
    (G.compatible_shapes, G.direction_from_geometry) y a la verdad (core.compat_for)."""
    from prediccion.replay import core
    from red import geo_assign as G
    pseudo = b.lines[K.PSEUDO]
    por_linea = {ln: b.lines[ln] for ln in K.PAR}
    cs0, dg0 = G.compatible_shapes, G.direction_from_geometry

    def cs(lat, lon, shapes, *a, **k):
        if shapes is not pseudo:
            return cs0(lat, lon, shapes, *a, **k)
        out = [x for ln in K.PAR for x in cs0(lat, lon, por_linea[ln], *a, **k)]
        out.sort(key=lambda r: r[1])
        return out

    def dg(lat, lon, shapes, tol_m=G.TOL_M, margin_m=G.MARGIN_M, tol_deg=G.HEADING_TOL_DEG):
        if shapes is not pseudo:
            return dg0(lat, lon, shapes, tol_m, margin_m, tol_deg)
        hs = []
        for ln in K.PAR:
            sh = por_linea[ln]
            pr = G.project_all(lat, lon, sh)
            lim = float(G.compat_limit(min(p for _, p in pr.values()), tol_m, margin_m))
            for sid, (_, p) in pr.items():
                if p > lim:
                    continue
                h, two = G.shape_heading(sh[sid], lat, lon, lim, tol_deg)
                if two:
                    return False
                hs.append(h)
        return bool(hs) and all(G.angle_diff_deg(x, y) <= tol_deg for i, x in enumerate(hs) for y in hs[i + 1:])
    G.compatible_shapes, G.direction_from_geometry = cs, dg

    def compat_for(vehicles, shapes):
        cache = {}
        for v in vehicles:
            n = len(v.ts)
            for ln in K.PAR:
                ids = list(por_linea[ln])
                perp = np.empty((len(ids), n))
                dist = np.empty((len(ids), n))
                for k, sid in enumerate(ids):
                    sh = shapes[sid]
                    for i in range(n):
                        dist[k, i], perp[k, i] = sh.project(float(v.lat[i]), float(v.lon[i]))
                lim = G.compat_limit(perp.min(axis=0))
                for k, sid in enumerate(ids):
                    cache[(v.vid, sid)] = (dist[k], perp[k] <= lim)
        return cache
    core.compat_for = compat_for


def correr_dia(day, b, stops, owner, shp_linea, propias):
    from prediccion.replay import core
    from experiments.servicio_recorrido.metricas_v2 import replay_e1  # noqa: F401  (misma convencion de filas)
    vehs, lin = K.cargar_dia(day)
    vl = list(vehs.values())
    insts = core.instants_for_day(day, step_min=10)
    est = K.estados(vehs, lin, insts)
    verd, listas = [], []
    t0_, b0_ = core.truth_at, core.build_list

    def truth(*a, **k):
        r = t0_(*a, **k)
        verd.append(r)
        return r

    def build(p):
        r = b0_(p)
        listas.append((p, r))
        return r
    core.truth_at, core.build_list = truth, build
    try:
        with core.memoized():
            core.evaluate_line(b, K.PSEUDO, vl, stops, insts, ("base",), day)
            core.MEMO.clear()
    finally:
        core.truth_at, core.build_list = t0_, b0_
    shapes = b.lines[K.PSEUDO]
    stopl = {ln: set(propias[ln]) for ln in K.PAR}
    rows, i = [], 0
    for t in insts:
        ult = {}
        for pl, v in vehs.items():
            j = int(np.searchsorted(v.ts, t, side="right")) - 1
            if j >= 0 and t - v.ts[j] <= core.HISTORY_S:
                ult[pl] = j
        proj = {}
        for st in stops:
            (tp_by, tp2_by, unv_by, past_by), (preds, lst) = verd[i], listas[i]
            i += 1
            grp = {x[0] for x in lst["seguro"] + lst["otros"]}
            for pl in sorted(set(grp) | set(tp2_by)):
                row = {"day": day, "stop_id": st.id, "t": t, "plate": pl, "in_v": pl in grp, "tp": tp2_by.get(pl, np.nan),
                       "unv_s": unv_by.get(pl, np.nan), "past": pl in past_by, "eta0": np.nan, "age_s": np.nan, "linea": "",
                       "comp": "", "pasan": "", "near4": "", "pasan4": "", "pD": np.nan, "en_muestreo": ",".join(l for l in K.PAR if st.id in stopl[l])}
                if pl in ult:
                    j = ult[pl]
                    v = vehs[pl]
                    row["age_s"] = t - float(v.ts[j])
                    row["linea"] = str(lin[pl][j])
                if pl in grp:
                    r = preds[pl]
                    comp = r["compatible"] or r["provisional"]
                    row["eta0"] = lst["eta0"].get(pl, np.nan)
                    row["comp"] = ",".join(c["shape_id"] for c in comp)
                    row["pasan"] = ",".join(c["shape_id"] for c in comp if c["passes"])
                    v = vehs[pl]
                    j = ult[pl]
                    near, ahead = [], []
                    for q in K.RECORRIDOS:      # los 4 recorridos: cerca del ping (perp <= 150 m) y la parada adelante (sin pedir compatibilidad)
                        pr = proj.get((pl, "p", q))
                        if pr is None:
                            pr = proj[(pl, "p", q)] = shapes[q].project(float(v.lat[j]), float(v.lon[j]))
                        if pr[1] <= 150.0:
                            near.append(q)
                            if q in st.serving and st.serving[q] - pr[0] >= 0:
                                ahead.append(q)
                    row["near4"], row["pasan4"] = ",".join(near), ",".join(ahead)
                    sid = v.true_shape(float(v.ts[j]))
                    if sid is not None and sid in shapes:
                        if sid in st.serving:
                            d = proj.get((pl, sid))
                            if d is None:
                                d = proj[(pl, sid)] = shapes[sid].project(float(v.lat[j]), float(v.lon[j]))[0]
                            row["pD"] = float(st.serving[sid] - d >= 0)
                        else:
                            row["pD"] = 0.0
                rows.append(row)
    df = pd.DataFrame(rows)
    for c in ("eta0", "tp", "unv_s", "age_s", "pD"):
        df[c] = df[c].astype("float32")
    return df, est


def main():
    K.DATA.mkdir(parents=True, exist_ok=True)
    b, stops, owner, shp, propias = preparar()
    print(len(stops), "paradas", flush=True)
    for day in sys.argv[1:]:
        f = K.DATA / f"filas_{day}.parquet"
        if f.exists():
            continue
        t0 = time.time()
        df, est = correr_dia(day, b, stops, owner, shp, propias)
        est.to_parquet(K.DATA / f"estados_{day}.parquet")
        df.to_parquet(f)
        print(day, len(df), len(est), f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
