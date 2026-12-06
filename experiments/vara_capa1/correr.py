"""Linea de base de la capa 1 (ARQUITECTURA §5): v0 (pA) contra el oraculo de ramal (pD) sobre las filas de `replay_e1.py`.

Entrada (por defecto G1): data/ml/replay/metricas_v2/e1_g1/{dia}_{linea}.parquet (`--e1`) y data/ml/vara_capa1_g1/enr/
(`--enr`, de `enriquecer.py`).
Salida: experiments/vara_capa1/salidas/ (`--out`: tablas.md, por_linea.csv, ...; meta.json copia la geometria del meta de
`--e1`) y sumas por cluster en data/ml/vara_capa1_g1/ (`--data`).
  python -m experiments.vara_capa1.correr [--B 1000]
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

ROOT = Path(__file__).resolve().parents[2]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
DATA = ROOT / "data/ml/vara_capa1_g1"
ENR = DATA / "enr"
OUT = Path(__file__).resolve().parent / "salidas"
ETAPA0 = ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv"
CAB_M = 2000.0
AVISO_BAJA = ["8", "21", "28", "29", "45", "55", "80", "95", "96", "98", "100", "118", "136", "145", "159", "160", "166",
              "180", "182", "188", "194", "197"]
PEORES = AVISO_BAJA + ["164", "61", "88"]
COLS = ["line", "day", "stop_id", "stop_class", "t", "vehicle", "in_v", "visible", "eta0", "tp", "unv_s", "past", "age_s", "pA",
        "pD", "cab_m"]
DIMS = ("todo", "banda", "parada", "cabecera", "revelado")
FC = [c[0] for c in C.CAUSAS_FANTASMA]
NC = [c[0] for c in C.CAUSAS_NO_ANUNCIADO]


def filas(archivo: Path) -> pd.DataFrame:
    df = pd.read_parquet(archivo, columns=COLS)
    df["sid_real"], df["espera"] = "", False
    for c in ("detenido", "sentido_ok", "alcanza_s"):
        df[c] = np.nan
    e = ENR / archivo.name
    if e.exists():
        e = pd.read_parquet(e).set_index("fila")
        for c in e.columns:
            df.loc[e.index, c] = e[c].to_numpy()
    return df


def terminos_archivo(df: pd.DataFrame):
    """(tabla por fila de V con conjunto, estratos y terminos; tabla de pasos reales por conjunto de tiempo real; calibracion)."""
    y = M.verdad(df, C.H40, "excluir", "error")
    eta = df.eta0.to_numpy(float)
    inv = df.in_v.to_numpy(bool)
    conj = np.where(inv, C.asignar_conjunto(eta), "").astype(object)
    pA = df.pA.to_numpy(float)
    pDr = df.pD.to_numpy(float)
    pD = np.where(np.isnan(pDr), pA, pDr)
    k = conj != ""
    t = {}
    for s, P in (("A", pA), ("D", pD)):
        for m, v in C.terminos(P, y, k).items():
            t[f"{s}_{m}"] = v
    conoc = k & ~np.isnan(pDr)
    for s, P in (("Ak", pA), ("Dk", pDr)):
        for m, v in C.terminos(P, y, conoc).items():
            t[f"{s}_{m}"] = v
    ok = k & ~np.isnan(y)
    yy = np.where(ok, y, 0.0)
    pa0 = np.where(ok, pA, 0.0)
    cf = C.causa_fantasma(pDr, df.past.to_numpy(bool), df.espera.to_numpy(bool), df.alcanza_s.to_numpy(float),
                          df.sentido_ok.to_numpy(float))
    cn = C.causa_no_anunciado(pDr)
    for c in FC:
        t[f"fc_{c}"] = (pa0 * (1 - yy) * (cf == c), pa0)
    for c in NC:
        t[f"nc_{c}"] = ((1 - pa0) * yy * (cn == c), yy)
    det = df.detenido.to_numpy(float) == 1
    t["fc_detenido"] = (pa0 * (1 - yy) * det, pa0)
    t["nv"] = ((k & np.isnan(y)).astype(float), k.astype(float))
    t["n"] = (ok.astype(float), np.ones(len(df)))
    cols = {}
    for nm, (n, d) in t.items():
        cols[nm + "|n"], cols[nm + "|d"] = np.asarray(n, float), np.asarray(d, float)
    x = pd.DataFrame(cols)
    for c in ("line", "day", "stop_id"):
        x[c] = df[c].to_numpy()
    x["conj"] = conj
    banda = np.full(len(df), "", dtype=object)
    for nombre, lo, hi in C.BANDAS:
        banda[(eta >= lo) & (eta < hi)] = nombre
    x["banda"] = banda
    x["parada"] = df.stop_class.to_numpy()
    x["cabecera"] = np.where(df.cab_m.to_numpy(float) <= CAB_M, "<=2km", ">2km")
    x["revelado"] = np.where(pA >= 1 - 1e-6, "revelado (pA=1)", "ambiguo (0<pA<1)")
    x["todo"] = "todo"
    x = x[k]
    # pasos reales: todos los coches que cruzan firme en (t, t+40], esten o no en V. En V se asignan al conjunto por la ETA del
    # coche en t; fuera de V (sin ETA) por el tiempo real de paso `tp`.
    tp = df.tp.to_numpy(float)
    cr = np.where(inv, conj, C.asignar_conjunto(tp))
    cr = np.where(tp <= C.H40, cr, "").astype(object)
    pr = pd.DataFrame({"line": df.line.to_numpy(), "day": df.day.to_numpy(), "stop_id": df.stop_id.to_numpy(), "conj": cr,
                       "pasos": 1.0, "en_V": inv.astype(float),
                       "fuera_sin_ping": (~inv & ~df.visible.to_numpy(bool)).astype(float),
                       "fuera_sin_parada": (~inv & df.visible.to_numpy(bool)).astype(float),
                       "noan_A": np.where(inv, 1 - np.nan_to_num(pA), 1.0),
                       "noan_D": np.where(inv, 1 - np.nan_to_num(pD), 1.0)})
    pr = pr[cr != ""].groupby(["conj", "line", "day", "stop_id"]).sum()
    # «ya paso»: masa pA * (1 - y) de los coches que ya cruzaron, por antiguedad del ping y por ETA del modelo
    ya = pa0 * (1 - yy) * df.past.to_numpy(bool)
    age = df.age_s.to_numpy(float)
    ab = pd.cut(age, [-1, 60, 120, 180, 300, 450, 600, 1e9], labels=["0-1", "1-2", "2-3", "3-5", "5-7,5", "7,5-10", ">10"])
    eb = np.select([eta <= 0, eta <= 120, eta <= 300, eta <= 900], ["0", "0-2", "2-5", "5-15"], "15-40")
    yp = pd.concat([pd.DataFrame({"conj": conj, "dim": "antiguedad ping (min)", "bin": ab.astype(object), "masa": ya}),
                    pd.DataFrame({"conj": conj, "dim": "ETA (min)", "bin": eb, "masa": ya})])
    yp = yp[yp.conj != ""].groupby(["conj", "dim", "bin"]).masa.sum()
    cal = []
    for s, P in (("A", pA), ("D", pD)):
        for nombre, _, _ in C.CONJUNTOS:
            m = (conj == nombre) & ~np.isnan(y)
            b = np.minimum((P[m] * 10).astype(int), 9)
            cal.append(pd.DataFrame({"fuente": s, "conj": nombre, "bin": b, "n": 1.0, "sP": P[m], "sy": y[m]})
                       .groupby(["fuente", "conj", "bin"]).sum())
    return x, pr, pd.concat(cal), yp


def acumular():
    archivos = sorted(E1.glob("*.parquet"))
    tablas = {d: [] for d in DIMS}
    pasos, cal, yps = [], [], []
    for i, f in enumerate(archivos):
        x, pr, c, yp = terminos_archivo(filas(f))
        yps.append(yp)
        num = [c_ for c_ in x.columns if "|" in c_]
        for d in DIMS:
            tablas[d].append(x.groupby(["conj", d, "line", "day", "stop_id"])[num].sum())
        pasos.append(pr)
        cal.append(c)
        if i % 50 == 0:
            print(f"{i}/{len(archivos)}", flush=True)
    DATA.mkdir(parents=True, exist_ok=True)
    out = {}
    for d in DIMS:
        out[d] = pd.concat(tablas[d])
        out[d].to_parquet(DATA / f"sumas_{d}.parquet")
    pasos = pd.concat(pasos)
    pasos.to_parquet(DATA / "pasos.parquet")
    cal = pd.concat(cal).groupby(level=[0, 1, 2]).sum()
    cal.to_parquet(DATA / "calibracion.parquet")
    pd.concat(yps).groupby(level=[0, 1, 2]).sum().to_frame().to_parquet(DATA / "ya_paso.parquet")
    return out, pasos, cal


def cargar():
    return ({d: pd.read_parquet(DATA / f"sumas_{d}.parquet") for d in DIMS}, pd.read_parquet(DATA / "pasos.parquet"),
            pd.read_parquet(DATA / "calibracion.parquet"))


def tabla_ya_paso(todo: pd.DataFrame) -> list[str]:
    """«Ya paso» de la linea de base (<= 15 min) repartido entre la franja <2 y el conjunto 2-15, en puntos del fantasma
    sobre la misma base (sum pA de las dos), y distribucion de la antiguedad del ping / del ETA de los que quedan."""
    yp = pd.read_parquet(DATA / "ya_paso.parquet").masa
    d = {c: float(todo.xs(c, level=0)["A_fantasma|d"].sum()) for c in ("<2", "2-15")}
    base = sum(d.values())
    ms = {c: float(todo.xs(c, level=0)["fc_ya_paso|n"].sum()) for c in d}
    md = ["## «Ya paso» de la linea de base entre la franja <2 y el conjunto 2-15",
          M.md(pd.DataFrame([{"conjunto": c, "sum pA (filas)": int(d[c]), "ya paso (masa)": int(ms[c]),
                              "puntos sobre sum pA de <2 + 2-15": round(100 * ms[c] / base, 2),
                              "% del ya paso": round(100 * ms[c] / sum(ms.values()), 1),
                              "ya paso / sum pA del conjunto (%)": round(100 * ms[c] / d[c], 2)} for c in d]
                           + [{"conjunto": "<2 + 2-15", "sum pA (filas)": int(base), "ya paso (masa)": int(sum(ms.values())),
                               "puntos sobre sum pA de <2 + 2-15": round(100 * sum(ms.values()) / base, 2),
                               "% del ya paso": 100.0, "ya paso / sum pA del conjunto (%)":
                               round(100 * sum(ms.values()) / base, 2)}]).astype(str))]
    for dim in ("antiguedad ping (min)", "ETA (min)"):
        t = yp.xs(dim, level=1).unstack(0).fillna(0)
        t = t[[c for c in ("<2", "2-15") if c in t.columns]]
        t = (100 * t / t.sum()).round(1)
        t.index.name = dim
        md += [f"Distribucion del ya paso por {dim} (% de la masa de cada conjunto)", M.md(t.reset_index().astype(str))]
    return md


def sub(s: pd.DataFrame, conj: str, valor: str) -> pd.DataFrame:
    return s.xs((conj, valor), level=(0, 1))


def pct(punto, draws, nd=1):
    return M.con_ic(punto, draws, k=100.0, nd=nd)


def num(punto, draws):
    return M.con_ic(punto, draws, nd=3)


def main():
    global E1, ENR, DATA, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    ap.add_argument("--reusar", action="store_true", help="no recalcular las sumas (<data>/sumas_*.parquet)")
    ap.add_argument("--e1", default=str(E1))
    ap.add_argument("--enr", default=str(ENR))
    ap.add_argument("--data", default=str(DATA))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    E1, ENR, DATA, OUT = Path(a.e1), Path(a.enr), Path(a.data), Path(a.out)
    S, P, CAL = cargar() if a.reusar else acumular()
    OUT.mkdir(exist_ok=True)
    todo = S["todo"]
    claves = todo.index.droplevel([0, 1]).unique()
    boot = M.Boot(claves, B=a.B)
    e0 = pd.read_csv(ETAPA0, dtype={"line": str})
    unicas = set(e0.line[e0.n_ramales == 1])   # un solo recorrido por sentido
    multi = set(boot.lineas) - unicas
    grupos = {"todas": None, "multi-ramal": multi, "un recorrido": unicas}
    md = []

    def fila(s, lineas, etiqueta):
        r = {"conjunto": etiqueta}
        n = s["n|n"].sum() if lineas is None else s.loc[s.index.get_level_values(0).isin(lineas), "n|n"].sum()
        r["n"] = int(n)
        for m, f in (("fantasma", pct), ("no_anunciado", pct), ("brier", num)):
            for src in ("A", "D"):
                pm, dm = boot.macro(s, f"{src}_{m}", lineas)
                pu, du = C.micro_boot(boot, s, f"{src}_{m}", lineas)
                r[f"{m} {src} macro"] = f(pm, dm)
                r[f"{m} {src} micro"] = f(pu, du)
        return r

    # titular
    rows = []
    for conj, _, _ in C.CONJUNTOS:
        s = sub(todo, conj, "todo")
        for g, ls in grupos.items():
            rows.append(fila(s, ls, f"{conj} / {g}"))
    tit = pd.DataFrame(rows)
    tit.to_csv(OUT / "titular.csv", index=False)
    md += ["## Titular (A = v0 = pA; D = oraculo, pD; sin ex post usa pA)", M.md(tit.astype(str))]
    # no verificables
    nv = []
    for conj, _, _ in C.CONJUNTOS:
        s = sub(todo, conj, "todo")
        nv.append({"conj": conj, "filas V": int(s["nv|d"].sum()), "no verificables": int(s["nv|n"].sum()),
                   "%": round(100 * s["nv|n"].sum() / s["nv|d"].sum(), 2),
                   "evaluadas": int(s["n|n"].sum()),
                   "evaluadas sin ex post (pD NaN)": int(s["n|n"].sum() - s["Dk_brier|d"].sum())})
    md += ["## No verificables y sin ex post", M.md(pd.DataFrame(nv).astype(str))]
    # mismo subconjunto con pD conocido
    rows = []
    for conj, _, _ in C.CONJUNTOS:
        s = sub(todo, conj, "todo")
        r = {"conj": conj, "n": int(s["Ak_brier|d"].sum())}
        for m, f in (("fantasma", pct), ("no_anunciado", pct), ("brier", num)):
            for src in ("Ak", "Dk"):
                r[f"{m} {src} micro"] = f(*C.micro_boot(boot, s, f"{src}_{m}"))
        rows.append(r)
    md += ["## Solo filas con recorrido ex post (Ak = v0, Dk = oraculo)", M.md(pd.DataFrame(rows).astype(str))]
    md += tabla_ya_paso(todo)
    # estratos (2-15 y 15-40)
    rows = []
    for conj, _, _ in C.CONJUNTOS[:2]:
        for d in ("banda", "parada", "cabecera", "revelado"):
            s0 = S[d]
            for v in sorted(s0.loc[conj].index.get_level_values(0).unique()):
                if v == "":
                    continue
                s = sub(s0, conj, v)
                r = {"conj": conj, "estrato": d, "valor": v, "n": int(s["n|n"].sum())}
                for m, f in (("fantasma", pct), ("no_anunciado", pct), ("brier", num)):
                    for src in ("A", "D"):
                        r[f"{m} {src} micro"] = f(*C.micro_boot(boot, s, f"{src}_{m}"))
                    r[f"{m} A macro"] = f(*boot.macro(s, f"A_{m}"))
                rows.append(r)
    est = pd.DataFrame(rows)
    est.to_csv(OUT / "estratos.csv", index=False)
    md += ["## Estratos", M.md(est.astype(str))]
    # descomposicion del fantasma y del no anunciado
    rows = []
    for conj, _, _ in C.CONJUNTOS:
        s = sub(todo, conj, "todo")
        for g, ls in grupos.items():
            fA = C.micro_boot(boot, s, "A_fantasma", ls)[0]
            fAm = boot.macro(s, "A_fantasma", ls)[0]
            for c, grupo, desc in C.CAUSAS_FANTASMA + (("detenido", "(cruce)", "coche detenido (< 50 m en 4-10 min)"),):
                pu, du = C.micro_boot(boot, s, f"fc_{c}", ls)
                pm, dm = boot.macro(s, f"fc_{c}", ls)
                rows.append({"conj": conj, "lineas": g, "causa": c, "grupo": grupo, "descripcion": desc,
                             "aporte micro (pp)": pct(pu, du), "% del fantasma micro": round(100 * pu / fA, 1),
                             "aporte macro (pp)": pct(pm, dm), "% del fantasma macro": round(100 * pm / fAm, 1)})
    dfan = pd.DataFrame(rows)
    dfan.to_csv(OUT / "causas_fantasma.csv", index=False)
    md += ["## Descomposicion del bondi fantasma de v0", M.md(dfan.astype(str))]
    rows = []
    for conj, _, _ in C.CONJUNTOS:
        s = sub(todo, conj, "todo")
        for g, ls in grupos.items():
            nA = C.micro_boot(boot, s, "A_no_anunciado", ls)[0]
            for c, grupo, desc in C.CAUSAS_NO_ANUNCIADO:
                pu, du = C.micro_boot(boot, s, f"nc_{c}", ls)
                rows.append({"conj": conj, "lineas": g, "causa": c, "grupo": grupo, "descripcion": desc,
                             "aporte micro (pp)": pct(pu, du), "% del no anunciado micro": round(100 * pu / nA, 1)})
    dno = pd.DataFrame(rows)
    dno.to_csv(OUT / "causas_no_anunciado.csv", index=False)
    md += ["## Descomposicion del bondi no anunciado de v0 (dentro de V)", M.md(dno.astype(str))]
    # pasos reales fuera de V
    pq = P.groupby(level=0).sum()
    pq["% en V"] = 100 * pq.en_V / pq.pasos
    pq["% fuera: sin ping vigente"] = 100 * pq.fuera_sin_ping / pq.pasos
    pq["% fuera: ping sin la parada adelante"] = 100 * pq.fuera_sin_parada / pq.pasos
    pq["no anunciado v0 sobre todos los pasos %"] = 100 * pq.noan_A / pq.pasos
    pq["no anunciado oraculo sobre todos los pasos %"] = 100 * pq.noan_D / pq.pasos
    md += ["## Pasos reales por tiempo real de paso (todos los coches, en V o no)",
           M.md(pq.reset_index().round(2).astype(str))]
    # calibracion
    cal = CAL.reset_index()
    cal["P_media"], cal["y_media"] = cal.sP / cal.n, cal.sy / cal.n
    cal["P"] = cal.bin.map(lambda b: f"{b / 10:.1f}-{(b + 1) / 10:.1f}")
    cal = cal[["fuente", "conj", "P", "n", "P_media", "y_media"]]
    cal.to_csv(OUT / "calibracion.csv", index=False)
    md += ["## Calibracion por deciles", M.md(cal.round(4).astype(str))]
    # por linea (2-15)
    s = sub(todo, "2-15", "todo")
    pl = pd.DataFrame({"line": boot.lineas})
    pl["multi"] = pl.line.isin(multi)
    pl["aviso_baja"] = pl.line.isin(AVISO_BAJA)
    pl["n"] = pl.line.map(s.groupby(level=0)["n|n"].sum()).fillna(0).astype(int)
    for m in ("fantasma", "no_anunciado", "brier"):
        for src in ("A", "D"):
            pt, dr = boot.lineas_valores(s, f"{src}_{m}")
            pl[f"{m}_{src}"] = pt
            lo, hi = np.nanpercentile(dr, 2.5, axis=0), np.nanpercentile(dr, 97.5, axis=0)
            pl[f"{m}_{src}_lo"], pl[f"{m}_{src}_hi"] = lo, hi
    for c in FC + ["detenido"]:
        pl[f"fc_{c}"] = boot.lineas_valores(s, f"fc_{c}")[0]
    for c in NC:
        pl[f"nc_{c}"] = boot.lineas_valores(s, f"nc_{c}")[0]
    gr = {c[0]: c[1] for c in C.CAUSAS_FANTASMA}
    for g in ("ramal", "no-ramal", "sin ex post"):
        pl[f"fantasma_{g}"] = pl[[f"fc_{c}" for c in FC if gr[c] == g]].sum(1)
    pl.round(4).to_csv(OUT / "por_linea.csv", index=False)
    pe = pl[pl.line.isin(PEORES)].sort_values("fantasma_A", ascending=False)
    cols = ["line", "n", "fantasma_A", "fantasma_D", "no_anunciado_A", "no_anunciado_D", "brier_A", "brier_D",
            "fantasma_ramal", "fantasma_no-ramal", "fantasma_sin ex post", "fc_ya_paso", "fc_espera", "fc_se_corta",
            "fc_despues_40", "fc_sin_cruce_firme"]
    md += ["## Lineas con aviso de calidad baja + 164, 61, 88 (2-15 min, macro por parada dentro de la linea)",
           M.md(pe[cols].round(3).astype(str))]
    md += ["## 10 peores lineas por fantasma v0 (2-15 min)",
           M.md(pl.sort_values("fantasma_A", ascending=False)[cols].head(10).round(3).astype(str))]
    (OUT / "tablas.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    me1 = E1 / "meta.json"
    geo = json.loads(me1.read_text(encoding="utf-8")).get("invocaciones", [{}])[-1].get("geometria") if me1.exists() else None
    (OUT / "meta.json").write_text(json.dumps({"B": a.B, "lineas": len(boot.lineas), "multi": len(multi),
                                               "unicas": len(set(boot.lineas) & unicas), "e1": str(E1), "enr": str(ENR),
                                               "geometria": geo}, indent=1, ensure_ascii=False), encoding="utf-8")
    print("listo", flush=True)


if __name__ == "__main__":
    sys.exit(main())
