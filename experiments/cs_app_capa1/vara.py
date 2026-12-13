"""Vara de la capa 1 (ARQUITECTURA §5) para A (v0), F2-cal, CS-app (parche de ramal CuandoSubo replicado) y D (oráculo ex post),
12 líneas × 7 días de octubre; en la 39, además con la verdad de CuandoSubo (`vara_capa1/verdad_cs_39`).

Filas, conjuntos (eta0 de v0), verdad y agregado: los de `ramal_bayes/v2_10d` (simple: Boot línea -> día -> parada, B = 1000, los
mismos remuestreos para todas las fuentes). D = pD con NaN -> pA; F2-cal NaN -> pA. P de CS-app: `calcular.py`.
Escribe salidas/*.csv y salidas/criterio.json.
  python -m experiments.cs_app_capa1.vara [--B 1000]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.cs_app_capa1 import calcular as K
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[2]
PF = ROOT / "data/ml/ramal_bayes/v2_10d/pF"
FILAS_CS39 = ROOT / "data/ml/vara_capa1/verdad_cs_39/filas"
OUT = Path(__file__).resolve().parent / "salidas"
SRC = ("A", "F2-cal", "CS", "D")
MET = ("fantasma", "no_anunciado", "brier")
UMBRAL = 0.01
COLS = ["line", "day", "stop_id", "stop_class", "t", "vehicle", "in_v", "eta0", "tp", "unv_s", "past", "pA", "pD", "cab_m"]


def cargar():
    xs = []
    for f in sorted(K.OUT.glob("2026-*.parquet")):
        day, line = f.stem.split("_")
        e = pd.read_parquet(K.E1 / f.name, columns=COLS)
        c = pd.read_parquet(f)
        g = pd.read_parquet(PF / f.name, columns=["fila", "F2-cal"])
        assert len(c) == len(e) == len(g) and (c.fila.to_numpy() == np.arange(len(e))).all()
        e["y"] = M.verdad(e, C.H40, "excluir", "error")
        e["conj"] = np.where(e.in_v.to_numpy(bool), C.asignar_conjunto(e.eta0.to_numpy(float)), "")
        for col in c.columns:
            if col != "fila":
                e[col] = c[col].to_numpy()
        e["F2-cal"] = g["F2-cal"].to_numpy(float)
        e = e[(e.conj != "") & e.y.notna()].copy()
        xs.append(e)
    x = pd.concat(xs, ignore_index=True)
    x["A"] = x.pA.astype(float)
    x["D"] = np.where(x.pD.isna(), x.A, x.pD)
    x["F2-cal"] = np.where(np.isnan(x["F2-cal"]), x.A, x["F2-cal"])
    x["CS"] = x.pCS.astype(float)
    x["vehicle"] = x.vehicle.astype(str)
    return x


def estratos(x):
    x["todo"] = "todo"
    x["e_clase"] = np.where(x.stop_class == "exclusivo", "tramo exclusivo", "tronco compartido")
    x["e_revelado"] = np.where(x.A >= 1 - 1e-6, "no ambiguo (pA=1)", "ambiguo (0<pA<1)")
    x["e_revelado_ev"] = np.where(~x.con_ev, "sin salida detectada", np.where(x.revelado_ev, "ramal revelado por pings",
                                                                                 "ramal no revelado"))
    x["e_cab"] = np.where(x.cab_m <= 2000, "<= 2 km de cabecera", "> 2 km de cabecera")
    x["e_dato"] = np.where(x.aplica, "con dato CS que restringe", np.where(x.en_tabla, "terna en tabla, interseccion vacia",
                                                                            np.where(x.terna != "", "terna fuera de la tabla",
                                                                                     "sin terna (sin rid o rid de otra linea)")))
    x["e_salida"] = np.where(~x.salida5, np.where(x.con_ev, "salida hace > 5 min", "sin salida detectada"),
                             np.where(x.rid_anterior, "salida <= 5 min, rid del viaje anterior", "salida <= 5 min, otro rid"))
    x["e_error"] = np.where(~x.aplica, "no restringe", np.where(x.error == "", "restringe, sin ex post", x.error))
    x["e_forzado"] = np.where(~x.aplica, "no restringe", np.where(x.forzado, "restringe, sentido forzado", "restringe, sin forzar"))
    return ["todo", "e_clase", "e_revelado", "e_revelado_ev", "e_cab", "e_dato", "e_salida", "e_error", "e_forzado"]


def sumas(x, por, src=SRC, ycol="y"):
    cols = {}
    y = x[ycol].to_numpy(float)
    for s in src:
        for m, (n, d) in C.terminos(x[s].to_numpy(float), y).items():
            cols[f"{s}_{m}|n"], cols[f"{s}_{m}|d"] = np.asarray(n, float), np.asarray(d, float)
    cols["n|n"] = np.ones(len(x)); cols["n|d"] = np.ones(len(x))
    t = pd.DataFrame(cols)
    for c in ("conj", por, "line", "day", "stop_id"):
        t[c] = x[c].to_numpy()
    return t.groupby(["conj", por, "line", "day", "stop_id"]).sum()


def f(p, dr, k, nd):
    lo, hi = M.ic(dr)
    return f"{k * p:.{nd}f} [{k * lo:.{nd}f}, {k * hi:.{nd}f}]"


KN = {"brier": (1.0, 3), "fantasma": (100.0, 1), "no_anunciado": (100.0, 1)}


def titular(boot, s, lineas, src=SRC, base="A", oraculo="D"):
    tit, dif = {}, []
    r = {(m, x, ag): (boot.macro(s, f"{x}_{m}", lineas) if ag == "macro" else C.micro_boot(boot, s, f"{x}_{m}", lineas))
         for m in MET for x in src for ag in ("macro", "micro")}
    for m in MET:
        k, nd = KN[m]
        for ag in ("macro", "micro"):
            for x in src:
                tit[(m, ag, x)] = f(*r[(m, x, ag)], k, nd)
            a, da = r[(m, base, ag)]
            o, do = r[(m, oraculo, ag)]
            for x in src:
                if x == base:
                    continue
                p, dp = r[(m, x, ag)]
                lo, hi = M.ic(dp - da)
                den = da - do
                bp = (a - p) / (a - o) if a != o else np.nan
                bd = np.where(np.abs(den) > 1e-12, (da - dp) / np.where(den == 0, 1, den), np.nan)
                blo, bhi = M.ic(bd)
                dif.append({"fuente": x, "metrica": m, "agregado": ag, "F-A": p - a, "lo": lo, "hi": hi,
                            "brecha_cerrada": bp, "brecha_lo": blo, "brecha_hi": bhi})
    return tit, pd.DataFrame(dif)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    x = cargar()
    dims = estratos(x)
    S = {d: sumas(x, d) for d in dims}
    todo = S["todo"]
    boot = M.Boot(todo.index.droplevel([0, 1]).unique(), B=a.B)
    cubiertas = sorted(x.loc[x.aplica, "line"].unique(), key=int)
    multi = {"39", "42", "50", "92", "106", "107", "132", "151", "168"}
    grupos = {"12 lineas": None, "lineas con dato CS": set(cubiertas)}
    tits, difs = [], []
    for conj in ("2-15", "15-40", "<2"):
        s = todo.xs((conj, "todo"), level=(0, 1))
        for g, ls in grupos.items():
            t, d = titular(boot, s, ls)
            n = int(s["n|n"].sum() if ls is None else s.loc[s.index.get_level_values(0).isin(ls), "n|n"].sum())
            tits.append({"conjunto": conj, "lineas": g, "n": n, **{f"{m} {ag} {k}": v for (m, ag, k), v in t.items()}})
            d.insert(0, "lineas", g); d.insert(0, "conjunto", conj)
            difs.append(d)
    tit, dif = pd.DataFrame(tits), pd.concat(difs)
    tit.to_csv(OUT / "titular.csv", index=False)
    dif.round(5).to_csv(OUT / "diferencias.csv", index=False)
    # por linea
    s = todo.xs(("2-15", "todo"), level=(0, 1))
    pl = pd.DataFrame({"line": boot.lineas})
    pl["n"] = pl.line.map(s.groupby(level=0)["n|n"].sum()).fillna(0).astype(int)
    q = x[x.conj == "2-15"]
    pl["% filas con dato CS que restringe"] = pl.line.map(100 * q.groupby("line").aplica.mean()).round(1)
    pl["% filas con P cambiada"] = pl.line.map(100 * q.assign(c=(q.CS - q.A).abs() > 1e-6).groupby("line").c.mean()).round(1)
    for m in MET:
        v = {k: boot.lineas_valores(s, f"{k}_{m}") for k in SRC}
        for k in SRC:
            pl[f"{m}_{k}"] = v[k][0]
        for k in ("F2-cal", "CS", "D"):
            dd = v[k][1] - v["A"][1]
            pl[f"{m}_{k}-A"] = v[k][0] - v["A"][0]
            pl[f"{m}_{k}-A_lo"], pl[f"{m}_{k}-A_hi"] = np.nanpercentile(dd, 2.5, axis=0), np.nanpercentile(dd, 97.5, axis=0)
        gap = v["A"][0] - v["D"][0]
        pl[f"{m}_CS_brecha_cerrada"] = np.where(np.abs(gap) > 1e-4, (v["A"][0] - v["CS"][0]) / np.where(gap == 0, 1, gap), np.nan)
    pl.round(5).to_csv(OUT / "por_linea.csv", index=False)
    # criterio
    d = dif[(dif.conjunto == "2-15") & (dif.lineas == "12 lineas")].set_index(["fuente", "metrica", "agregado"])
    no_mejora = pl.loc[~(pl["brier_D-A_hi"] < 0), "line"].tolist()
    crit = {"lineas_oraculo_no_mejora_a_v0": no_mejora}
    for k in ("CS", "F2-cal"):
        c1 = bool(d.loc[(k, "brier", "macro"), "F-A"] < 0 and d.loc[(k, "brier", "macro"), "hi"] < 0)
        c2 = {f"{m} {ag}": bool(not (d.loc[(k, m, ag), "lo"] > 0)) for m in ("fantasma", "no_anunciado") for ag in ("macro", "micro")}
        col = f"brier_{k}-A"
        malas = pl.loc[pl[col] > UMBRAL, ["line", col]]
        malas_sin = malas[~malas.line.isin(no_mejora)]
        crit[k] = {"1": c1, "brier_macro_F-A": [float(d.loc[(k, "brier", "macro"), z]) for z in ("F-A", "lo", "hi")], "2": c2,
                   "3_todas": malas.round(4).values.tolist(), "3_sin_oraculo_no_mejora": malas_sin.round(4).values.tolist(),
                   "pasa_3b": bool(c1 and all(c2.values()) and malas_sin.empty), "pasa_3a": bool(c1 and all(c2.values()) and malas.empty)}
    (OUT / "criterio.json").write_text(json.dumps(crit, indent=1, ensure_ascii=False), encoding="utf-8")
    # estratos (micro, 2-15 y con IC)
    est = []
    for dname in dims[1:]:
        sd = S[dname]
        for val in sorted(set(sd.index.get_level_values(1))):
            try:
                ss = sd.xs(("2-15", val), level=(0, 1))
            except KeyError:
                continue
            fila = {"estrato": dname, "valor": val, "n": int(ss["n|n"].sum())}
            for m in MET:
                k_, nd = KN[m]
                r = {k: C.micro_boot(boot, ss, f"{k}_{m}") for k in SRC}
                for k in SRC:
                    fila[f"{m} {k}"] = round(k_ * r[k][0], nd + (1 if m == "brier" else 0))
                fila[f"{m} CS-A"] = f(r["CS"][0] - r["A"][0], r["CS"][1] - r["A"][1], k_, nd + (1 if m == "brier" else 0))
            est.append(fila)
    pd.DataFrame(est).to_csv(OUT / "estratos.csv", index=False)
    # errores del parche (2-15): por tipo y linea
    q = x[(x.conj == "2-15") & x.aplica]
    err = q.groupby(["line", "e_error"]).size().unstack(fill_value=0)
    err.loc["total"] = err.sum()
    err.to_csv(OUT / "errores_por_linea.csv")
    ev = q.drop_duplicates(["day", "line", "t", "vehicle"]).groupby(["e_error"]).size()
    ev.to_csv(OUT / "errores_coche_t.csv")
    # cobertura por linea y dia (filas 2-15)
    q = x[x.conj == "2-15"]
    cob = q.groupby(["line", "day"]).aplica.mean().unstack().mul(100).round(1)
    cob.to_csv(OUT / "cobertura_linea_dia.csv")
    dat = q.groupby(["line", "e_dato"]).size().unstack(fill_value=0)
    dat.to_csv(OUT / "dato_por_linea.csv")
    # filas que CS-app agregaria a V
    nv = []
    for fpath in sorted(K.OUT.glob("nuevas_*.parquet")):
        _, day, line = fpath.stem.split("_")
        z = pd.read_parquet(fpath)
        nv.append({"day": day, "line": line, "nuevas": len(z), "nuevas_y40": int(z.y40.sum()) if len(z) else 0,
                   "filas_V_todas": int(((x.day == day) & (x.line == line)).sum())})
    pd.DataFrame(nv).groupby("line")[["nuevas", "nuevas_y40", "filas_V_todas"]].sum().to_csv(OUT / "filas_nuevas.csv")
    # linea 39 con verdad CS
    cs39(x, a.B)
    print(json.dumps(crit, indent=1, ensure_ascii=False))
    print(tit.T.to_string())


def cs39(x, B):
    v = pd.concat([pd.read_parquet(p) for p in sorted(FILAS_CS39.glob("*.parquet"))], ignore_index=True)
    v = v[(v.mapa == "foto") & v.y.notna() & v.y_cs.notna() & v.y_cs_r.notna()].copy()
    v["vehicle"] = v.vehicle.astype(str)
    z = x[x.line == "39"][["day", "stop_id", "t", "vehicle", "CS", "aplica", "only", "error", "e_clase", "e_revelado"]]
    m = v.merge(z, on=["day", "stop_id", "t", "vehicle"], how="left")
    falta = int(m.CS.isna().sum())
    m = m[m.CS.notna()].copy()
    m["line"] = "39"
    m["A"] = m.pA
    m["D"] = np.where(m.pD.isna(), m.pA, m.pD)
    m["D_cs"] = np.where(m.D_cs.isna(), m.pA, m.D_cs)
    src = ("A", "F2-cal", "CS", "D", "D_cs")
    m["todo"] = "todo"
    filas = []
    difs = []
    for conj in ("2-15", "<2", "15-40"):
        mm = m[m.conj == conj]
        if not len(mm):
            continue
        for ver, yc in (("ex post", "y"), ("CS", "y_cs")):
            for dname in ("todo", "e_clase", "e_revelado"):
                s = sumas(mm, dname, src, yc)
                boot = M.Boot(s.index.droplevel([0, 1]).unique(), B=B)
                for val in sorted(set(s.index.get_level_values(1))):
                    ss = s.xs((conj, val), level=(0, 1))
                    fila = {"conjunto": conj, "verdad": ver, "estrato": val, "n": int(ss["n|n"].sum())}
                    for met in MET:
                        k_, nd = KN[met]
                        r = {k: boot.macro(ss, f"{k}_{met}") for k in src}
                        for k in src:
                            fila[f"{met} {k}"] = f(*r[k], k_, nd)
                        fila[f"{met} CS-A"] = f(r["CS"][0] - r["A"][0], r["CS"][1] - r["A"][1], k_, nd + 1)
                        for o in ("D", "D_cs"):
                            gap = r["A"][0] - r[o][0]
                            bd = (r["A"][1] - r["CS"][1]) / np.where(np.abs(r["A"][1] - r[o][1]) > 1e-12, r["A"][1] - r[o][1], np.nan)
                            lo, hi = M.ic(bd)
                            fila[f"{met} brecha A->{o} cerrada %"] = (f"{100 * (r['A'][0] - r['CS'][0]) / gap:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"
                                                                      if abs(gap) > 1e-9 else "")
                    filas.append(fila)
    pd.DataFrame(filas).to_csv(OUT / "linea39_verdad_cs.csv", index=False)
    q = m[(m.conj == "2-15") & m.aplica]
    q = q.assign(err_cs=[("sin viaje CS" if (r == "" or r == "no_usable") else ("ok" if r in o.split(",") else "error"))
                         for r, o in zip(q.r_cs_curso.fillna(""), q.only)])
    pd.crosstab(q.err_cs, q.error).to_csv(OUT / "linea39_errores_ex_vs_cs.csv")
    (OUT / "linea39_meta.json").write_text(json.dumps({"filas_cs39_sin_pCS": falta, "filas": int(len(m))}), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
