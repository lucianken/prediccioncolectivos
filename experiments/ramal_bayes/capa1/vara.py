"""Vara de la capa 1 (ARQUITECTURA §5) para A = v0 (pA), F = filtro de ramal (pF, calcular.py) y D = oraculo (pD; sin ex post, pA).

Mismas filas, conjuntos, verdad y bootstrap que `experiments/vara_capa1/correr.py` (line -> dia -> parada, B = 1000, mismos
remuestreos para las tres fuentes: diferencias pareadas). Escribe en experiments/ramal_bayes/capa1/salidas/: titular.csv,
diferencias.csv, por_linea.csv, tipos.csv, calibracion.csv, criterio.json, tablas.md; sumas por cluster en data/ml/ramal_bayes/capa1/.
  python -m experiments.ramal_bayes.capa1.vara [--B 1000] [--reusar]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
PF = ROOT / "data/ml/ramal_bayes/capa1/pF"
DATA = ROOT / "data/ml/ramal_bayes/capa1"
OUT = Path(__file__).resolve().parent / "salidas"
ETAPA0 = ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv"
COLS = ["line", "day", "stop_id", "t", "vehicle", "in_v", "eta0", "tp", "unv_s", "past", "pA", "pD"]
SRC = ("A", "F", "D")
MET = ("fantasma", "no_anunciado", "brier")
UMBRAL_LINEA = 0.01


def terminos_archivo(df: pd.DataFrame, pF: np.ndarray, tipo: np.ndarray):
    y = M.verdad(df, C.H40, "excluir", "error")
    eta = df.eta0.to_numpy(float)
    conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(eta), "").astype(object)
    pA = df.pA.to_numpy(float)
    pDr = df.pD.to_numpy(float)
    P = {"A": pA, "F": np.where(np.isnan(pF), pA, pF), "D": np.where(np.isnan(pDr), pA, pDr)}
    k = conj != ""
    cols = {}
    for s, p in P.items():
        for m, (n, d) in C.terminos(p, y, k).items():
            cols[f"{s}_{m}|n"], cols[f"{s}_{m}|d"] = np.asarray(n, float), np.asarray(d, float)
    ok = k & ~np.isnan(y)
    cols["n|n"], cols["n|d"] = ok.astype(float), np.ones(len(df))
    x = pd.DataFrame(cols)
    for c in ("line", "day", "stop_id"):
        x[c] = df[c].to_numpy()
    x["conj"] = conj
    x["revelado"] = np.where(pA >= 1 - 1e-6, "revelado (pA=1)", "ambiguo (0<pA<1)")
    x["todo"] = "todo"
    x = x[k]
    tp = pd.DataFrame({"conj": conj[ok], "tipo": tipo[ok], "n": 1.0, "cambia": (np.abs(P["F"] - pA) > 1e-3)[ok].astype(float)})
    tp = tp.groupby(["conj", "tipo"]).sum()
    cal = []
    for s in SRC:
        for nombre, _, _ in C.CONJUNTOS:
            m = (conj == nombre) & ~np.isnan(y)
            b = np.minimum((P[s][m] * 10).astype(int), 9)
            cal.append(pd.DataFrame({"fuente": s, "conj": nombre, "bin": b, "n": 1.0, "sP": P[s][m], "sy": y[m]})
                       .groupby(["fuente", "conj", "bin"]).sum())
    return x, tp, pd.concat(cal)


def acumular():
    tablas = {d: [] for d in ("todo", "revelado")}
    tps, cals = [], []
    archivos = sorted(E1.glob("*.parquet"))
    for i, f in enumerate(archivos):
        df = pd.read_parquet(f, columns=COLS)
        g = pd.read_parquet(PF / f.name)
        assert len(g) == len(df) and (g.fila.to_numpy() == np.arange(len(df))).all(), f.name
        x, tp, cal = terminos_archivo(df, g.pF.to_numpy(float), g.tipo.to_numpy(object))
        num = [c for c in x.columns if "|" in c]
        for d in tablas:
            tablas[d].append(x.groupby(["conj", d, "line", "day", "stop_id"])[num].sum())
        tps.append(tp)
        cals.append(cal)
        if i % 100 == 0:
            print(f"{i}/{len(archivos)}", flush=True)
    S = {d: pd.concat(v) for d, v in tablas.items()}
    for d, s in S.items():
        s.to_parquet(DATA / f"sumas_{d}.parquet")
    tp = pd.concat(tps).groupby(level=[0, 1]).sum()
    tp.to_parquet(DATA / "tipos.parquet")
    cal = pd.concat(cals).groupby(level=[0, 1, 2]).sum()
    cal.to_parquet(DATA / "calibracion.parquet")
    return S, tp, cal


def cargar():
    return ({d: pd.read_parquet(DATA / f"sumas_{d}.parquet") for d in ("todo", "revelado")},
            pd.read_parquet(DATA / "tipos.parquet"), pd.read_parquet(DATA / "calibracion.parquet"))


def ic(draws):
    return M.ic(draws)


def fmt(p, dr, k=100.0, nd=1):
    lo, hi = ic(dr)
    return f"{k * p:.{nd}f} [{k * lo:.{nd}f}, {k * hi:.{nd}f}]"


def evaluar(boot, s, lineas):
    """{(metrica, fuente, 'macro'|'micro'): (punto, draws)}."""
    r = {}
    for m in MET:
        for src in SRC:
            r[(m, src, "macro")] = boot.macro(s, f"{src}_{m}", lineas)
            r[(m, src, "micro")] = C.micro_boot(boot, s, f"{src}_{m}", lineas)
    return r


def brecha(r, m, ag):
    """Fraccion de la brecha A -> D que cierra F: (A - F) / (A - D), con remuestreos."""
    (a, da), (f, df), (d, dd) = (r[(m, s, ag)] for s in SRC)
    den = da - dd
    return (a - f) / (a - d) if a != d else np.nan, np.where(np.abs(den) > 1e-12, (da - df) / np.where(den == 0, 1, den), np.nan)


def main():
    global E1, PF, DATA, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    ap.add_argument("--reusar", action="store_true")
    a = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    S, TP, CAL = cargar() if a.reusar else acumular()
    todo = S["todo"]
    boot = M.Boot(todo.index.droplevel([0, 1]).unique(), B=a.B)
    e0 = pd.read_csv(ETAPA0, dtype={"line": str})
    unicas = set(e0.line[e0.n_ramales == 1])
    multi = set(boot.lineas) - unicas
    grupos = {"todas": None, "multi-ramal": multi, "un recorrido": unicas}
    tit, dif = [], []
    res = {}
    for conj, _, _ in C.CONJUNTOS:
        s = todo.xs((conj, "todo"), level=(0, 1))
        for g, ls in grupos.items():
            r = evaluar(boot, s, ls)
            res[(conj, g)] = r
            fila = {"conjunto": conj, "lineas": g, "n": int(s["n|n"].sum() if ls is None else
                                                            s.loc[s.index.get_level_values(0).isin(ls), "n|n"].sum())}
            for m in MET:
                k, nd = (1.0, 3) if m == "brier" else (100.0, 1)
                for ag in ("macro", "micro"):
                    for src in SRC:
                        fila[f"{m} {src} {ag}"] = fmt(*r[(m, src, ag)], k=k, nd=nd)
                    p = r[(m, "F", ag)][0] - r[(m, "A", ag)][0]
                    dr = r[(m, "F", ag)][1] - r[(m, "A", ag)][1]
                    lo, hi = ic(dr)
                    bp, bd = brecha(r, m, ag)
                    blo, bhi = ic(bd)
                    dif.append({"conjunto": conj, "lineas": g, "metrica": m, "agregado": ag, "F-A": p, "lo": lo, "hi": hi,
                                "brecha_cerrada": bp, "brecha_lo": blo, "brecha_hi": bhi})
            tit.append(fila)
    tit, dif = pd.DataFrame(tit), pd.DataFrame(dif)
    tit.to_csv(OUT / "titular.csv", index=False)
    dif.round(5).to_csv(OUT / "diferencias.csv", index=False)
    # estrato del coche (2-15 y 15-40)
    est = []
    for conj in ("2-15", "15-40"):
        for v in ("revelado (pA=1)", "ambiguo (0<pA<1)"):
            s = S["revelado"].xs((conj, v), level=(0, 1))
            fila = {"conjunto": conj, "coche": v, "n": int(s["n|n"].sum())}
            for m in MET:
                k, nd = (1.0, 3) if m == "brier" else (100.0, 1)
                for src in SRC:
                    fila[f"{m} {src} micro"] = fmt(*C.micro_boot(boot, s, f"{src}_{m}"), k=k, nd=nd)
            est.append(fila)
    est = pd.DataFrame(est)
    est.to_csv(OUT / "estratos.csv", index=False)
    # por linea (2-15)
    s = todo.xs(("2-15", "todo"), level=(0, 1))
    pl = pd.DataFrame({"line": boot.lineas})
    pl["multi"] = pl.line.isin(multi)
    pl["n"] = pl.line.map(s.groupby(level=0)["n|n"].sum()).fillna(0).astype(int)
    for m in MET:
        v = {src: boot.lineas_valores(s, f"{src}_{m}") for src in SRC}
        for src in SRC:
            pl[f"{m}_{src}"] = v[src][0]
        d = v["F"][1] - v["A"][1]
        pl[f"{m}_F-A"] = v["F"][0] - v["A"][0]
        pl[f"{m}_F-A_lo"], pl[f"{m}_F-A_hi"] = np.nanpercentile(d, 2.5, axis=0), np.nanpercentile(d, 97.5, axis=0)
        gap = v["A"][0] - v["D"][0]
        pl[f"{m}_brecha_cerrada"] = np.where(np.abs(gap) > 1e-4, (v["A"][0] - v["F"][0]) / np.where(gap == 0, 1, gap), np.nan)
    pl.round(5).to_csv(OUT / "por_linea.csv", index=False)
    # tipos de prior y calibracion
    tp = TP.reset_index()
    tp["% filas del conjunto"] = 100 * tp.n / tp.groupby("conj").n.transform("sum")
    tp["% filas con F != A"] = 100 * tp.cambia / tp.n
    tp.round(2).to_csv(OUT / "tipos.csv", index=False)
    cal = CAL.reset_index()
    cal["P_media"], cal["y_media"] = cal.sP / cal.n, cal.sy / cal.n
    cal["P"] = cal.bin.map(lambda b: f"{b / 10:.1f}-{(b + 1) / 10:.1f}")
    cal = cal[["fuente", "conj", "P", "n", "P_media", "y_media"]]
    cal.round(4).to_csv(OUT / "calibracion.csv", index=False)
    # criterio (fijado antes de mirar; INFORME.md)
    d = dif[(dif.conjunto == "2-15") & (dif.lineas == "todas")].set_index(["metrica", "agregado"])
    c1 = bool(d.loc[("brier", "macro"), "F-A"] < 0 and d.loc[("brier", "macro"), "hi"] < 0)
    c2 = {f"{m} {ag}": bool(not (d.loc[(m, ag), "lo"] > 0)) for m in ("fantasma", "no_anunciado") for ag in ("macro", "micro")}
    peor = pl.loc[pl["brier_F-A"].idxmax()]
    c3 = bool((pl["brier_F-A"].dropna() <= UMBRAL_LINEA).all())
    crit = {"brier_macro_F_menor_A_con_IC": c1, "fantasma_no_anunciado_no_empeoran": c2,
            "ninguna_linea_empeora_brier_mas_de_0.01": c3, "peor_linea": str(peor.line), "peor_linea_brier_F-A": float(peor["brier_F-A"]),
            "lineas_que_empeoran_mas_de_0.01": pl.loc[pl["brier_F-A"] > UMBRAL_LINEA, "line"].tolist(),
            "sigue": bool(c1 and all(c2.values()) and c3)}
    (OUT / "criterio.json").write_text(json.dumps(crit, indent=1, ensure_ascii=False), encoding="utf-8")
    md = ["## Titular (A = v0, F = filtro de ramal, D = oraculo)", M.md(tit.astype(str)),
          "## F - A y brecha A -> D cerrada por F", M.md(dif.round(4).astype(str)),
          "## Estrato del coche", M.md(est.astype(str)),
          "## Tipos de prior (filas evaluadas)", M.md(tp.round(2).astype(str)),
          "## Criterio", "```\n" + json.dumps(crit, indent=1, ensure_ascii=False) + "\n```",
          "## Lineas: mas ganan (Brier F - A, 2-15)", M.md(pl.sort_values("brier_F-A").head(10).round(4).astype(str)),
          "## Lineas: mas pierden", M.md(pl.sort_values("brier_F-A", ascending=False).head(10).round(4).astype(str))]
    (OUT / "tablas.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    (OUT / "meta.json").write_text(json.dumps({"B": a.B, "lineas": len(boot.lineas), "multi": len(multi),
                                               "unicas": len(set(boot.lineas) & unicas), "e1": str(E1), "pF": str(PF)},
                                              indent=1), encoding="utf-8")
    print(json.dumps(crit, indent=1, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.exit(main())
