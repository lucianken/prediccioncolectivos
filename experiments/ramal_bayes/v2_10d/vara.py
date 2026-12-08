"""Vara de la capa 1 (ARQUITECTURA §5) en 10 dias para A = v0, los F2 de `../v2` (sin re-ajustar) y D = oraculo.

Filas, conjuntos, verdad y terminos por fila: los de `../v2/vara.py` (`terminos_archivo`). Dos agregados:
- simple: el de `../v2/vara.py` (Boot de metricas_v2: linea -> dia -> parada, B = 1000; dentro de la linea cada parada pesa
  igual juntando sus dias);
- ponderado por tipo de dia: habil 5/7, sabado 1/7, domingo o feriado 1/7; dentro de cada tipo los dias pesan igual. Peso de las
  filas del dia d: w_d = W_tipo / (n_tipo(linea) * R_d), con R_d = filas verificables del dia (todas las lineas, en el conjunto)
  y n_tipo(linea) = dias de ese tipo con datos de la linea: cada tipo aporta su W a los numeradores y denominadores, sin
  importar cuantas filas tenga. Bootstrap: el mismo arbol, remuestreando los dias dentro de cada tipo (pesos x w_d).
Criterio (fijado en INFORME.md antes de los resultados): (1) Brier macro F - A < 0 con IC95 < 0; (2) fantasma y no anunciado,
macro y micro, con IC95 de F - A no entero por encima de 0; (3) ninguna linea con Brier F - A > 0,01, de dos formas: todas las
lineas, y sin las lineas donde el oraculo no mejora a v0 (Brier D - A con IC95 que no queda < 0).
Salidas en salidas/; sumas en data/ml/ramal_bayes/v2_10d/.
  python -m experiments.ramal_bayes.v2_10d.vara [--B 1000] [--reusar] [--workers 8]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2 import vara as V2
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
PF = ROOT / "data/ml/ramal_bayes/v2_10d/pF"
DATA = ROOT / "data/ml/ramal_bayes/v2_10d"
HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
ANTES = ROOT / "experiments/ramal_bayes/v2/salidas/por_linea.csv"
FS, SRC, MET = V2.FS, V2.SRC, V2.MET
UMBRAL_LINEA = 0.01
TIPO = {"2026-09-15": "habil", "2026-09-16": "habil", "2026-10-08": "habil", "2026-10-09": "habil", "2026-10-05": "habil",
        "2026-10-07": "habil", "2026-09-19": "sabado", "2026-10-10": "sabado", "2026-10-04": "domingo/feriado",
        "2026-10-12": "domingo/feriado"}
W_TIPO = {"habil": 5 / 7, "sabado": 1 / 7, "domingo/feriado": 1 / 7}


# ---------------------------------------------------------------- sumas
def _archivo(f):
    df = pd.read_parquet(f, columns=V2.COLS)
    g = pd.read_parquet(PF / f.name)
    assert len(g) == len(df) and (g.fila.to_numpy() == np.arange(len(df))).all(), f.name
    x, tp, cal = V2.terminos_archivo(df, g)
    num = [c for c in x.columns if "|" in c]
    return ({d: x.groupby(["conj", d, "line", "day", "stop_id"])[num].sum() for d in ("todo", "revelado")}, tp, cal)


def acumular(workers):
    archivos = sorted(E1.glob("*.parquet"))
    tablas = {d: [] for d in ("todo", "revelado")}
    tps, cals = [], []
    with ProcessPoolExecutor(workers) as ex:
        for i, (t, tp, cal) in enumerate(ex.map(_archivo, archivos, chunksize=4)):
            for d in tablas:
                tablas[d].append(t[d])
            tps.append(tp); cals.append(cal)
            if i % 200 == 0:
                print(f"{i}/{len(archivos)}", flush=True)
    S = {d: pd.concat(v) for d, v in tablas.items()}
    for d, s in S.items():
        s.to_parquet(DATA / f"sumas_{d}.parquet")
    tp = pd.concat(tps).groupby(level=[0, 1]).sum(); tp.to_parquet(DATA / "tipos.parquet")
    cal = pd.concat(cals).groupby(level=[0, 1, 2]).sum(); cal.to_parquet(DATA / "calibracion.parquet")
    return S, tp, cal


def cargar():
    return ({d: pd.read_parquet(DATA / f"sumas_{d}.parquet") for d in ("todo", "revelado")},
            pd.read_parquet(DATA / "tipos.parquet"), pd.read_parquet(DATA / "calibracion.parquet"))


# ---------------------------------------------------------------- bootstrap ponderado
class BootPond(M.Boot):
    """Boot de metricas_v2 con pesos por dia (w_d) y remuestreo de dias dentro de cada tipo. Los pesos por dia de una linea
    estan en self.pw[ln] (punto) y entran en self.wd[ln] (remuestreos), asi `macro` y `micro` quedan ponderados."""

    def __init__(self, claves: pd.MultiIndex, filas_dia: pd.Series, B: int = 1000, seed: int = 0):
        super().__init__(claves, B=B, seed=seed)
        rng = np.random.default_rng([seed, 11])
        self.pw = {}
        for ln in self.lineas:
            d = list(self.dias[ln])
            tipos = np.array([TIPO[x] for x in d])
            w = np.zeros(len(d))
            cnt = np.zeros((B, len(d)))
            for t in np.unique(tipos):
                ix = np.flatnonzero(tipos == t)
                w[ix] = W_TIPO[t] / len(ix) / filas_dia.loc[[d[i] for i in ix]].to_numpy(float)
                cnt[:, ix] = rng.multinomial(len(ix), np.full(len(ix), 1 / len(ix)), size=B)
            self.pw[ln] = w
            self.wd[ln] = cnt * w

    def lineas_valores(self, s, nombre):
        L = len(self.lineas)
        punto, draws = np.full(L, np.nan), np.full((self.B, L), np.nan)
        por_linea = dict(tuple(s[[nombre + "|n", nombre + "|d"]].groupby(level=0, sort=False)))
        for i, ln in enumerate(self.lineas):
            g = por_linea.get(ln)
            if g is None:
                continue
            N, D = _matrices(self, ln, g, nombre)
            n, dd = self.pw[ln] @ N, self.pw[ln] @ D
            ok = dd > 0
            if not ok.any():
                continue
            punto[i] = np.mean(n[ok] / dd[ok])
            bn, bd = self.wd[ln] @ N, self.wd[ln] @ D
            w = np.where(bd > 0, self.ws[ln], 0.0)
            r = bn / np.where(bd > 0, bd, 1.0)
            tot = w.sum(1)
            draws[:, i] = np.where(tot > 0, (w * r).sum(1) / np.where(tot > 0, tot, 1.0), np.nan)
        return punto, draws


def _matrices(boot, ln, g, nombre):
    d, st = boot.dias[ln], boot.paradas[ln]
    di = d.get_indexer(g.index.get_level_values(1))
    si = st.get_indexer(g.index.get_level_values(2))
    N, D = np.zeros((len(d), len(st))), np.zeros((len(d), len(st)))
    np.add.at(N, (di, si), g[nombre + "|n"].to_numpy(float))
    np.add.at(D, (di, si), g[nombre + "|d"].to_numpy(float))
    return N, D


def micro(boot, s, nombre, lineas=None):
    """Tasa micro con su bootstrap; con BootPond, ponderada (C.micro_boot para el simple)."""
    if not isinstance(boot, BootPond):
        return C.micro_boot(boot, s, nombre, lineas)
    L = len(boot.lineas)
    bn, bd = np.zeros((boot.B, L)), np.zeros((boot.B, L))
    pn, pdn = np.zeros(L), np.zeros(L)
    por_linea = dict(tuple(s[[nombre + "|n", nombre + "|d"]].groupby(level=0, sort=False)))
    for i, ln in enumerate(boot.lineas):
        g = por_linea.get(ln)
        if g is None or (lineas is not None and ln not in lineas):
            continue
        N, D = _matrices(boot, ln, g, nombre)
        pn[i], pdn[i] = (boot.pw[ln] @ N).sum(), (boot.pw[ln] @ D).sum()
        bn[:, i] = ((boot.wd[ln] @ N) * boot.ws[ln]).sum(1)
        bd[:, i] = ((boot.wd[ln] @ D) * boot.ws[ln]).sum(1)
    idx = np.flatnonzero(pdn > 0)
    if not len(idx):
        return np.nan, np.full(boot.B, np.nan)
    u = np.random.default_rng([boot.seed, 7, len(idx)]).integers(0, len(idx), (boot.B, len(idx)))
    num = bn[np.arange(boot.B)[:, None], idx[u]].sum(1)
    den = bd[np.arange(boot.B)[:, None], idx[u]].sum(1)
    return float(pn[idx].sum() / pdn[idx].sum()), num / np.where(den > 0, den, np.nan)


# ---------------------------------------------------------------- tablas
def fmt(p, dr, k=100.0, nd=1):
    lo, hi = M.ic(dr)
    return f"{k * p:.{nd}f} [{k * lo:.{nd}f}, {k * hi:.{nd}f}]"


def evaluar(boot, s, lineas):
    r = {}
    for m in MET:
        for src in SRC:
            r[(m, src, "macro")] = boot.macro(s, f"{src}_{m}", lineas)
            r[(m, src, "micro")] = micro(boot, s, f"{src}_{m}", lineas)
    return r


def por_linea(boot, s, multi):
    pl = pd.DataFrame({"line": boot.lineas})
    pl["multi"] = pl.line.isin(multi)
    pl["n"] = pl.line.map(s.groupby(level=0)["n|n"].sum()).fillna(0).astype(int)
    for m in MET:
        v = {src: boot.lineas_valores(s, f"{src}_{m}") for src in SRC}
        for src in SRC:
            pl[f"{m}_{src}"] = v[src][0]
        for f in FS + ("D",):
            d = v[f][1] - v["A"][1]
            pl[f"{m}_{f}-A"] = v[f][0] - v["A"][0]
            pl[f"{m}_{f}-A_lo"], pl[f"{m}_{f}-A_hi"] = np.nanpercentile(d, 2.5, axis=0), np.nanpercentile(d, 97.5, axis=0)
    return pl


def criterio(dif, pl):
    d = dif.set_index(["fuente", "metrica", "agregado"])
    oraculo_no_mejora = pl.loc[~(pl["brier_D-A_hi"] < 0), "line"].tolist()
    out = {"lineas_oraculo_no_mejora_a_v0": oraculo_no_mejora}
    for f in FS:
        c1 = bool(d.loc[(f, "brier", "macro"), "F-A"] < 0 and d.loc[(f, "brier", "macro"), "hi"] < 0)
        c2 = {f"{m} {ag}": bool(not (d.loc[(f, m, ag), "lo"] > 0)) for m in ("fantasma", "no_anunciado") for ag in ("macro", "micro")}
        col = f"brier_{f}-A"
        malas = pl.loc[pl[col] > UMBRAL_LINEA, ["line", col]].sort_values(col, ascending=False)
        malas_sin = malas[~malas.line.isin(oraculo_no_mejora)]
        c3, c3b = malas.empty, malas_sin.empty
        out[f] = {"1_brier_macro_F_menor_A_con_IC": c1, "brier_macro_F-A": [float(d.loc[(f, "brier", "macro"), x]) for x in ("F-A", "lo", "hi")],
                  "2_fantasma_no_anunciado_no_empeoran": c2,
                  "3_todas_las_lineas": c3, "3_lineas_que_empeoran_mas_de_0.01": dict(zip(malas.line, malas[col].round(4))),
                  "3_sin_lineas_oraculo_no_mejora": c3b,
                  "3b_lineas_que_empeoran_mas_de_0.01": dict(zip(malas_sin.line, malas_sin[col].round(4))),
                  "sigue_forma_todas": bool(c1 and all(c2.values()) and c3),
                  "sigue_forma_sin_oraculo_no_mejora": bool(c1 and all(c2.values()) and c3b)}
    return out


def una_vara(nombre, boot, todo, multi, unicas, conjs=("2-15", "15-40")):
    grupos = {"todas": None, "multi-ramal": multi, "un recorrido": unicas}
    tit, dif = [], []
    for conj in conjs:
        s = todo.xs((conj, "todo"), level=(0, 1))
        for g, ls in grupos.items():
            r = evaluar(boot, s, ls)
            fila = {"agregado_dias": nombre, "conjunto": conj, "lineas": g,
                    "n": int(s["n|n"].sum() if ls is None else s.loc[s.index.get_level_values(0).isin(ls), "n|n"].sum())}
            for m in MET:
                k, nd = (1.0, 3) if m == "brier" else (100.0, 1)
                for ag in ("macro", "micro"):
                    for src in SRC:
                        fila[f"{m} {src} {ag}"] = fmt(*r[(m, src, ag)], k=k, nd=nd)
                    for f in FS + ("D",):
                        p = r[(m, f, ag)][0] - r[(m, "A", ag)][0]
                        lo, hi = M.ic(r[(m, f, ag)][1] - r[(m, "A", ag)][1])
                        bp, bd = V2.brecha(r, m, ag, f) if f != "D" else (1.0, np.ones(boot.B))
                        blo, bhi = M.ic(bd)
                        dif.append({"agregado_dias": nombre, "conjunto": conj, "lineas": g, "fuente": f, "metrica": m,
                                    "agregado": ag, "F-A": p, "lo": lo, "hi": hi, "brecha_cerrada": bp, "brecha_lo": blo,
                                    "brecha_hi": bhi})
            tit.append(fila)
            print(nombre, conj, g, flush=True)
    return pd.DataFrame(tit), pd.DataFrame(dif)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    ap.add_argument("--reusar", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    S, TP, CAL = cargar() if a.reusar else acumular(a.workers)
    todo = S["todo"]
    e0 = pd.read_csv(V2.ETAPA0, dtype={"line": str})
    unicas = set(e0.line[e0.n_ramales == 1])
    claves = todo.index.droplevel([0, 1]).unique()
    multi = set(claves.get_level_values(0)) - unicas
    dias = sorted(set(claves.get_level_values(1)))
    assert set(dias) <= set(TIPO), dias
    boots = {"simple": M.Boot(claves, B=a.B)}
    tits, difs, pls, crit = [], [], {}, {}
    filas_dia = {c: todo.xs((c, "todo"), level=(0, 1))["n|n"].groupby(level=1).sum() for c in ("2-15", "15-40")}
    # el ponderado se arma por conjunto (R_d depende del conjunto); el simple es uno solo
    for nombre in ("simple", "ponderado"):
        if nombre == "simple":
            t, d = una_vara(nombre, boots["simple"], todo, multi, unicas)
            boot215 = boots["simple"]
        else:
            ts, ds = [], []
            for conj in ("2-15", "15-40"):
                b = BootPond(claves, filas_dia[conj], B=a.B)
                sub = todo[todo.index.get_level_values(0) == conj]
                t, d = una_vara(nombre, b, sub, multi, unicas, (conj,))
                ts.append(t); ds.append(d)
                if conj == "2-15":
                    boot215 = b
            t, d = pd.concat(ts), pd.concat(ds)
        tits.append(t); difs.append(d)
        s = todo.xs(("2-15", "todo"), level=(0, 1))
        pl = por_linea(boot215, s, multi)
        pl.round(5).to_csv(OUT / f"por_linea_{nombre}.csv", index=False)
        pls[nombre] = pl
        crit[nombre] = criterio(d[(d.conjunto == "2-15") & (d.lineas == "todas")], pl)
    tit, dif = pd.concat(tits), pd.concat(difs)
    tit.to_csv(OUT / "titular.csv", index=False)
    dif.round(5).to_csv(OUT / "diferencias.csv", index=False)
    (OUT / "criterio.json").write_text(json.dumps(crit, indent=1, ensure_ascii=False), encoding="utf-8")
    # tipos de fila y calibracion (simple)
    tp = TP.reset_index()
    tp["% filas del conjunto"] = 100 * tp.n / tp.groupby("conj").n.transform("sum")
    tp.round(2).to_csv(OUT / "tipos.csv", index=False)
    cal = CAL.reset_index()
    cal["P_media"], cal["y_media"] = cal.sP / cal.n, cal.sy / cal.n
    cal["P"] = cal.bin.map(lambda b: f"{b / 10:.1f}-{(b + 1) / 10:.1f}")
    cal[["fuente", "conj", "P", "n", "P_media", "y_media"]].round(4).to_csv(OUT / "calibracion.csv", index=False)
    # la 34: antes (G1 sin 34A, 4 dias, ../v2) y ahora
    antes = pd.read_csv(ANTES, dtype={"line": str}).set_index("line")
    filas = []
    for m in MET:
        fila = {"metrica": m, "corrida": "antes: G1 sin 34A, 4 dias (v2)"}
        for src in ("A", "F2-cal", "F2-mlb", "D"):
            fila[src] = antes.loc["34", f"{m}_{src}"]
        filas.append(fila)
        for nombre, pl in pls.items():
            r = pl.set_index("line").loc["34"]
            fila = {"metrica": m, "corrida": f"ahora: G1 + 34A, 10 dias, {nombre}"}
            for src in ("A", "F2-cal", "F2-mlb", "D"):
                fila[src] = r[f"{m}_{src}"]
            for f in ("F2-cal", "F2-mlb", "D"):
                fila[f"{f}-A [IC95]"] = f"{r[f'{m}_{f}-A']:+.4f} [{r[f'{m}_{f}-A_lo']:+.4f}, {r[f'{m}_{f}-A_hi']:+.4f}]"
            filas.append(fila)
    pd.DataFrame(filas).round(4).to_csv(OUT / "linea_34.csv", index=False)
    print(json.dumps(crit, indent=1, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.exit(main())
