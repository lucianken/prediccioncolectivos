"""Vara de la capa 1 en la linea 39 con dos verdades (ex post y CuandoSubo) sobre las mismas filas (salida de calcular.py).

Fuentes: A (v0, pA), F2-cal, D (oraculo ex post, pD; NaN -> pA como en v2_10d), D_cs (oraculo CuandoSubo; NaN -> pA).
Verdades: ex (la vigente), cs (cruces filtrados por el viaje de verdad_39), cs_r (cruce de la verdad ex post con el ramal de
verdad_39: solo puede quitar pasos). Filas comunes: las tres verdades verificables. Macro (cada parada pesa igual) y micro; bootstrap dia -> parada (metricas.Boot
con una sola linea), B = 1000, los mismos remuestreos para todas las fuentes, verdades y estratos (pareado).
Grupos de dias: foto (titular) e inferido, por separado. Escribe salidas/*.csv.
  python -m experiments.vara_capa1.verdad_cs_39.vara [--B 1000]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[3]
FILAS = ROOT / "data/ml/vara_capa1/verdad_cs_39/filas"
OUT = Path(__file__).resolve().parent / "salidas"
SRC = {"A": "pA", "F2-cal": "F2-cal", "D": "pD", "D_cs": "D_cs"}
VER = {"ex": "y", "cs": "y_cs", "cs_r": "y_cs_r"}
MET = ("fantasma", "no_anunciado", "brier")
CORTO = {"382202": "39A", "382203": "39A", "382208": "39B", "382209": "39B", "382210": "39C", "382211": "39C",
         "propio_39D_ida": "39D", "propio_39D_vuelta": "39D", "propio_39E_ida": "39E", "propio_39E_vuelta": "39E",
         "propio_39F_ida": "39F", "propio_39F_vuelta": "39F", "no_usable": "sin verdad CS", "": "sin verdad CS"}


def cargar():
    x = pd.concat([pd.read_parquet(f) for f in sorted(FILAS.glob("*.parquet"))], ignore_index=True)
    x["line"] = "39"
    x["comun"] = x.y.notna() & x.y_cs.notna() & x.y_cs_r.notna()
    x["D_cs_nan"] = x.D_cs.isna()
    x["D"] = np.where(x.pD.isna(), x.pA, x.pD)
    x["D_cs"] = np.where(x.D_cs.isna(), x.pA, x.D_cs)
    x["pD"] = x["D"]
    x["revelado"] = np.where(x.pA >= 1 - 1e-6, "revelado (pA=1)", "ambiguo (0<pA<1)")
    x["cabecera"] = np.where(x.cab_m > 2000, "> 2 km de cabecera",
                             np.where(x.sentido_parada == "ida", "<= 2 km, cabecera Barracas/Constitucion (ida)",
                                      "<= 2 km, cabecera Chacarita (vuelta)"))
    x["ramal_cs"] = x.r_cs_curso.map(CORTO).fillna("sin verdad CS")
    x["todo"] = "todo"
    return x


def sumas(x, por):
    cols = {}
    for s, cp in SRC.items():
        for v, cy in VER.items():
            for m, (n, d) in C.terminos(x[cp].to_numpy(float), x[cy].to_numpy(float)).items():
                cols[f"{s}@{v}_{m}|n"], cols[f"{s}@{v}_{m}|d"] = np.asarray(n, float), np.asarray(d, float)
    cols["n|n"] = np.ones(len(x))
    cols["n|d"] = np.ones(len(x))
    t = pd.DataFrame(cols, index=x.index)
    for c in ("line", "day", "stop_id", por):
        t[c] = x[c].to_numpy()
    return t.groupby([por, "line", "day", "stop_id"]).sum()


def evaluar(boot, s, ag="macro"):
    f = boot.macro if ag == "macro" else (lambda s_, n: C.micro_boot(boot, s_, n))
    return {(m, src, v): f(s, f"{src}@{v}_{m}") for m in MET for src in SRC for v in VER}


def fmt(p, dr, m):
    k, nd = (1.0, 3) if m == "brier" else (100.0, 1)
    lo, hi = M.ic(dr)
    return f"{k * p:.{nd}f} [{k * lo:.{nd}f}, {k * hi:.{nd}f}]"


def tablas(boot, s, etiqueta, ag="macro"):
    etiqueta = {**etiqueta, "agregado": ag}
    r = evaluar(boot, s, ag)
    tit, dif = [], []
    for v in VER:
        fila = {**etiqueta, "verdad": v, "n": int(s["n|n"].sum())}
        for m in MET:
            for src in SRC:
                fila[f"{m} {src}"] = fmt(*r[(m, src, v)], m)
        tit.append(fila)
    def d(a, b):
        return a[0] - b[0], a[1] - b[1]
    for m in MET:
        for v in VER:
            for f in ("F2-cal", "D", "D_cs"):
                dif.append({**etiqueta, "metrica": m, "comparacion": f"{f} - A, verdad {v}", **_ic(*d(r[(m, f, v)], r[(m, "A", v)]))})
        for f in ("F2-cal", "D"):
            for v in ("cs", "cs_r"):
                a = d(r[(m, f, v)], r[(m, "A", v)]); b = d(r[(m, f, "ex")], r[(m, "A", "ex")])
                dif.append({**etiqueta, "metrica": m, "comparacion": f"({f} - A)_{v} - ({f} - A)_ex", **_ic(*d(a, b))})
        for src in SRC:
            for v in ("cs", "cs_r"):
                dif.append({**etiqueta, "metrica": m, "comparacion": f"{src}: verdad {v} - verdad ex", **_ic(*d(r[(m, src, v)], r[(m, src, "ex")]))})
        rr = r[(m, "D", "cs")][0] / r[(m, "D", "ex")][0] if r[(m, "D", "ex")][0] else np.nan
        dr = r[(m, "D", "cs")][1] / np.where(r[(m, "D", "ex")][1] == 0, np.nan, r[(m, "D", "ex")][1])
        dif.append({**etiqueta, "metrica": m, "comparacion": "D: verdad cs / verdad ex (razon)", **_ic(rr, dr)})
        # brecha A -> oraculo cerrada por F2-cal, con cada oraculo y cada verdad
        for o, v in (("D", "ex"), ("D", "cs"), ("D_cs", "cs")):
            a, f_, o_ = r[(m, "A", v)], r[(m, "F2-cal", v)], r[(m, o, v)]
            den = a[1] - o_[1]
            dif.append({**etiqueta, "metrica": m, "comparacion": f"brecha A -> {o} cerrada por F2-cal, verdad {v}",
                        **_ic((a[0] - f_[0]) / (a[0] - o_[0]) if a[0] != o_[0] else np.nan,
                              np.where(np.abs(den) > 1e-12, (a[1] - f_[1]) / np.where(den == 0, 1, den), np.nan))})
    return tit, dif


def _ic(p, dr):
    lo, hi = M.ic(np.asarray(dr, float))
    return {"valor": p, "lo": lo, "hi": hi}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    x = cargar()
    tit, dif, cob = [], [], []
    for grupo in ("foto", "inferido"):
        g = x[x.mapa == grupo]
        for conj in ("2-15", "<2", "15-40"):
            gc = g[g.conj == conj]
            cob.append({"dias": grupo, "conjunto": conj, "filas": len(gc), "y ex verificable": int(gc.y.notna().sum()),
                        "y cs verificable": int(gc.y_cs.notna().sum()), "y cs_r verificable": int(gc.y_cs_r.notna().sum()),
                        "comunes": int(gc.comun.sum()), "D_cs sin viaje CS (-> pA)": int(gc[gc.comun].D_cs_nan.sum())})
            gc = gc[gc.comun]
            claves = pd.MultiIndex.from_frame(gc[["line", "day", "stop_id"]].drop_duplicates())
            boot = M.Boot(claves, B=a.B)
            estratos = [("todo", None), ("stop_class", None), ("revelado", None), ("cabecera", None),
                        ("sentido_parada", None), ("ramal_cs", None)] if conj == "2-15" else [("todo", None)]
            for por, _ in estratos:
                S = sumas(gc, por)
                for val in S.index.get_level_values(0).unique():
                    s = S.xs(val, level=0)
                    for ag in ("macro", "micro"):
                        t, d = tablas(boot, s, {"dias": grupo, "conjunto": conj, "estrato": por, "estrato_valor": val}, ag)
                        tit += t; dif += d
                print(grupo, conj, por, flush=True)
    pd.DataFrame(cob).to_csv(OUT / "cobertura.csv", index=False)
    pd.DataFrame(tit).to_csv(OUT / "titular.csv", index=False)
    pd.DataFrame(dif).round(5).to_csv(OUT / "diferencias.csv", index=False)
    # discrepancias de verdad (filas comunes 2-15): tipo, ramal ex post y CS del viaje del cruce, clase de parada
    c = x[x.comun & (x.conj == "2-15")].copy()
    c["tipo"] = np.select([(c.y == 1) & (c.y_cs == 0), (c.y == 0) & (c.y_cs == 1)],
                          ["ex 1, CS 0 (CS: el viaje no sirve la parada)", "ex 0, CS 1 (el ex post descarto un cruce que CS acepta)"], "igual")
    c["ramal ex (cruce)"] = c.r_ex_cruce.map(CORTO).fillna("?")
    c["ramal CS (cruce)"] = c.r_cs_cruce.map(CORTO).fillna("?")
    dd = c[c.tipo != "igual"].groupby(["mapa", "tipo", "ramal ex (cruce)", "ramal CS (cruce)", "stop_class"]).size().rename("filas")
    dd.reset_index().sort_values(["mapa", "filas"], ascending=[True, False]).to_csv(OUT / "discrepancias.csv", index=False)
    tot = c.groupby(["mapa", "tipo"]).size().rename("filas").reset_index()
    tot.to_csv(OUT / "discrepancias_tipo.csv", index=False)
    # oraculos: pD contra D_cs en filas con D_cs definido
    o = c[~c.D_cs_nan]
    od = o.groupby(["mapa", o.pD.rename("D ex post"), o.D_cs.rename("D_cs"), o.r_ex_curso.map(CORTO).rename("ramal ex (en curso)"),
                    o.ramal_cs]).size().rename("filas").reset_index()
    od[od["D ex post"] != od["D_cs"]].sort_values("filas", ascending=False).to_csv(OUT / "oraculos_discrepan.csv", index=False)
    print(pd.DataFrame(cob).to_string(), flush=True)


if __name__ == "__main__":
    sys.exit(main())
