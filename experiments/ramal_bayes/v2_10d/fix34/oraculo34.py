"""Por que el oraculo (D) no mejora a v0 (A) en la 34 (2-15 min, 10 dias de v2_10d, g1p). Ver INFORME.md.

Por fila de V del conjunto 2-15 con verdad: exceso de Brier del oraculo e = (pD - y)^2 - (pA - y)^2 (suma micro; positivo = D
peor que A). Se reparte por:
- ramal ex post del viaje en curso al ultimo ping (`Veh.true_shape`, g1p, el mismo del oraculo) y por si ese viaje revelo el 34A
  con la regla dura de la etapa 1 (algun ping donde, entre los recorridos de Liniers, solo el 34A es compatible);
- (pD, y): fantasma del oraculo (pD = 1, y = 0) y no anunciado (pD = 0, y = 1);
- tramo de la parada (km desde Liniers del recorrido que la sirve: < 13,8 / >= 13,8) y posicion del coche (en la cabecera de
  Liniers: a <= 600 m de su centro; en el lazo de CU: a <= 1500 m del final del 34B ida).
Ademas, la fidelidad del recorrido 34A (35 puntos) contra el 34B denso en el tronco comun, y el ramal ex post (geo3) de los viajes
que revelaron el 34A. Escribe salidas/oraculo_*.csv.
  python -m experiments.ramal_bayes.v2_10d.fix34.oraculo34
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2_10d.fix34 import fix34 as X
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

M_GRADO = 111_320.0


def geo():
    d = json.load(open(X.EXPORT / f"{X.LN}.json", encoding="utf8"))
    sh = {str(s["id"]): s for s in d["shapes"]}
    pts = {k: np.asarray(s["points"], float).reshape(-1, 2) for k, s in sh.items()}
    lat0 = np.mean([p[:, 0].mean() for p in pts.values()])

    def xy(lat, lon):
        return np.column_stack([np.asarray(lon) * M_GRADO * np.cos(np.radians(lat0)), np.asarray(lat) * M_GRADO])
    return sh, {k: xy(p[:, 0], p[:, 1]) for k, p in pts.items()}, xy


def dist_polilinea(P, L):
    """distancia de cada punto de P (n,2) a la polilinea L (m,2)."""
    a, b = L[:-1], L[1:]
    ab = b - a
    t = np.clip(((P[:, None, :] - a[None]) * ab[None]).sum(-1) / np.maximum((ab ** 2).sum(-1), 1e-9)[None], 0, 1)
    q = a[None] + t[..., None] * ab[None]
    return np.sqrt(((P[:, None, :] - q) ** 2).sum(-1)).min(1)


def fidelidad(sh, XY):
    """34B ida (denso) contra 34A ida (35 puntos) en el tramo del 34B que el 34A recorre."""
    rows = []
    for a, b in (("propio_34A_ida", "3877980"), ("propio_34A_vuelta", "3877981")):
        A, B = XY[a], XY[b]
        seg = np.hypot(*np.diff(B, axis=0).T)
        n = np.maximum(np.ceil(seg / 10).astype(int), 1)
        Bd = np.vstack([B[:1]] + [B[i] + (B[i + 1] - B[i]) * (np.arange(1, k + 1) / k)[:, None] for i, k in enumerate(n)])
        dB = dist_polilinea(Bd, A)           # 34B -> 34A
        Ad = np.vstack([A[:1]] + [A[i] + (A[i + 1] - A[i]) * (np.arange(1, k + 1) / k)[:, None]
                                  for i, k in enumerate(np.maximum(np.ceil(np.hypot(*np.diff(A, axis=0).T) / 10).astype(int), 1))])
        dA = dist_polilinea(Ad, B)           # 34A -> 34B
        com = dB <= 150                      # tronco comun (con margen para la poligonal gruesa)
        rows.append(dict(par=f"{a} vs {b}", largo_34A_km=round(len(Ad) * 10 / 1000, 1),
                         tronco_comun_km=round(com.sum() * 10 / 1000, 1),
                         d34B_a_34A_p50=round(float(np.median(dB[com])), 1), p90=round(float(np.percentile(dB[com], 90)), 1),
                         frac_tronco_mas_de_25m=round(float((dB[com] > 25).mean()), 3),
                         frac_tronco_mas_de_45m=round(float((dB[com] > 45).mean()), 3),
                         km_34A_a_mas_de_45m_del_34B=round(float((dA > 45).sum() * 10 / 1000), 2)))
    return pd.DataFrame(rows)


def largo_viajes():
    """Viajes ex post (g1p) de Liniers hacia el norte en los 10 dias: hasta donde llegan sobre el 34B ida (km maximo proyectado)
    segun el ramal que les puso geo3. Un viaje etiquetado 34-B que no pasa del km 13,5 es un corto (34A) mal etiquetado."""
    from prediccion.v2.shapes import LineShapes
    idx = LineShapes(str(X.SHAPES)).indices(X.LN)
    ida = {"3877980": "34-B", "propio_34A_ida": "34A", "16774109": "34TB-C"}
    rows = []
    for d in X.MED:
        for v in X.vehs(d).values():
            for a, b, sid in v.trips:
                if sid not in ida:
                    continue
                m = (v.ts >= a) & (v.ts <= b)
                if m.sum() < 5:
                    continue
                dist, perp = idx["3877980"].project_many(v.lat[m], v.lon[m])
                ok = perp <= 45
                kmax = float(dist[ok].max() / 1000) if ok.any() else np.nan
                rows.append(dict(day=d, ramal=ida[sid], km_max_34B=kmax, dur_min=(b - a) / 60))
    R = pd.DataFrame(rows)
    R["llega"] = pd.cut(R.km_max_34B, [-1, 13.5, 15.5, 99], labels=["<= 13,5 km (corto)", "13,5-15,5", "> 15,5 km"])
    t = pd.crosstab(R.ramal, R.llega, margins=True)
    t.to_csv(X.OUT / "oraculo_largo_viajes.csv")
    print(t, flush=True)


def main():
    X.OUT.mkdir(exist_ok=True)
    largo_viajes()
    sh, XY, xy = geo()
    fid = fidelidad(sh, XY)
    fid.to_csv(X.OUT / "oraculo_fidelidad_34A.csv", index=False)
    print(fid.to_string(), flush=True)
    ramal = {k: s["short_name"].replace(" ", "") for k, s in sh.items()}
    lin = np.mean([XY[k][0] for k, s in sh.items() if "Liniers →" in s["name"].split(":", 1)[1]], axis=0)
    cu = XY["3877980"][-1]
    # viajes que revelaron el 34A: ramal ex post de su viaje (etapa 1 g1p)
    ev = pd.concat([pd.read_parquet(X.ETAPA1 / "eventos" / f"{d}.eventos.parquet") for d in X.FIT + X.MED], ignore_index=True)
    ev["label"] = ev.label.replace("", "(sin viaje ex post desde Liniers)")
    ev["reveal_ramal"] = ev.reveal_ramal.replace("", "(no revela)")
    ct = pd.crosstab(ev.reveal_ramal, ev.label, margins=True)
    ct.to_csv(X.OUT / "oraculo_revelado_vs_expost.csv")
    print(ct, flush=True)
    filas = []
    for d in X.MED:
        df = pd.read_parquet(X.E1 / f"{d}_{X.LN}.parquet")
        y = M.verdad(df, C.H40, "excluir", "error")
        conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "")
        k = (conj == "2-15") & ~np.isnan(y)
        df, y = df[k].reset_index(drop=True), y[k]
        V = X.vehs(d)
        evd = ev[ev.day == d]
        evby = {v: g.sort_values("det_ts") for v, g in evd.groupby("vid")}
        sid, rev, pos = [], [], []
        for vid, t, age in zip(df.vehicle.astype(str), df.t.to_numpy(float), df.age_s.to_numpy(float)):
            v = V.get(vid)
            ts = t - (age if np.isfinite(age) else 0.0)
            s = v.true_shape(ts) if v is not None else None
            sid.append(s or "")
            g = evby.get(vid)
            r = ""
            if g is not None:
                j = np.searchsorted(g.det_ts.to_numpy(), ts, side="right") - 1
                if j >= 0 and ts - g.det_ts.iloc[j] <= 4 * 3600:
                    r = g.reveal_ramal.iloc[j]
            rev.append(r)
            p = "en ruta"
            if v is not None:
                i = max(int(np.searchsorted(v.ts, ts, side="right")) - 1, 0)
                q = xy(v.lat[i], v.lon[i])[0]
                if np.hypot(*(q - lin)) <= 600:
                    p = "cabecera Liniers (<= 600 m)"
                elif np.hypot(*(q - cu)) <= 1500:
                    p = "lazo CU (<= 1,5 km del final del 34B)"
            pos.append(p)
        pA, pDr = df.pA.to_numpy(float), df.pD.to_numpy(float)
        pD = np.where(np.isnan(pDr), pA, pDr)
        filas.append(pd.DataFrame({
            "day": d, "stop_id": df.stop_id.to_numpy(), "vehicle": df.vehicle.astype(str).to_numpy(), "y": y, "pA": pA,
            "pD": pD, "pD_nan": np.isnan(pDr), "ramal_expost": [ramal.get(s, "(sin ex post)") for s in sid],
            "revela_34A": np.array(rev) == "34A", "posicion": pos,
            "tramo": np.where(df.cab_m.to_numpy(float) < 13_800, "parada < 13,8 km", "parada >= 13,8 km"),
            "sirven": df.sirven.to_numpy(), "n_comp": df.n_comp.to_numpy()}))
    R = pd.concat(filas, ignore_index=True)
    R["exc"] = (R.pD - R.y) ** 2 - (R.pA - R.y) ** 2
    R["caso"] = np.select([R.pD_nan, (R.pD == 1) & (R.y == 0), (R.pD == 0) & (R.y == 1), R.pD == R.y],
                          ["pD NaN (= pA)", "fantasma del oraculo (pD 1, y 0)", "no anunciado del oraculo (pD 0, y 1)",
                           "oraculo acierta"], "otro")
    tot = R.exc.sum()
    out = []
    for por in (["caso"], ["ramal_expost"], ["ramal_expost", "revela_34A"], ["revela_34A", "caso"], ["posicion"], ["tramo"],
                ["posicion", "caso"], ["tramo", "caso"], ["ramal_expost", "revela_34A", "tramo", "caso"]):
        g = R.groupby(por).agg(filas=("exc", "size"), exceso=("exc", "sum"), brier_A=("pA", lambda s: 0),
                               brier_D=("pD", lambda s: 0))
        g["brier_A"] = R.assign(b=(R.pA - R.y) ** 2).groupby(por).b.mean()
        g["brier_D"] = R.assign(b=(R.pD - R.y) ** 2).groupby(por).b.mean()
        g["% filas"] = 100 * g.filas / len(R)
        g["% del exceso neto"] = 100 * g.exceso / tot
        g = g.reset_index()
        g.insert(0, "por", " x ".join(por))
        out.append(g)
    T = pd.concat(out, ignore_index=True)
    T.round(4).to_csv(X.OUT / "oraculo_exceso.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"filas {len(R)}, Brier micro A {((R.pA - R.y) ** 2).mean():.4f} D {((R.pD - R.y) ** 2).mean():.4f}, exceso {tot:.1f}")
    print(T.round(3).to_string(), flush=True)


if __name__ == "__main__":
    main()
