"""Parte 2: replay de la capa 1 (`replay_e1.correr_linea`) con otra ventana de historial y su efecto sobre V y la v0.

La ventana la fijan DOS constantes que se cambian juntas, en tiempo de ejecucion (sin editar los archivos):
  `prediccion.replay.core.HISTORY_S`      pings que recibe el coche (y los otros coches, para «coche de adelante»);
  `red.geo_assign.HISTORY_WINDOW_S`       `direction_from_history` descarta los pings mas viejos que esto.
Con una sola de las dos no cambia nada. 900 s = linea de base (`e1`). El parche se aplica despues de `load_bundle` (que exige
que el manifest declare la ventana de `geo_assign`).
Salida: data/ml/vara_capa1/historial/{W}/{dia}_{linea}.parquet (mismas columnas que e1) y costo.csv (segundos por linea-dia).
  python -m experiments.vara_capa1.fuera_de_v.historial --days 2026-09-15 --lines 39 --ventanas 900,1200 --workers 1
  python -m experiments.vara_capa1.fuera_de_v.historial --tablas --days 2026-09-15 --lines 39,28 --ventanas 900,1200
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.servicio_recorrido.metricas_v2 import replay_e1 as E
from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1.fuera_de_v.diagnostico import OUT as FDV
from prediccion.replay import core, run
from red import geo_assign as G
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/ml/vara_capa1/historial"
SALIDAS = Path(__file__).resolve().parent / "salidas"
DIAS_OK_HASTA = "2026-11-10"
H15 = 900.0
CLAVE = ["stop_id", "t", "vehicle"]


@contextmanager
def ventana(w_s: float):
    """Ventana de historial w_s para el replay y para la regla de sentido; restaura los valores al salir."""
    h0, g0 = core.HISTORY_S, G.HISTORY_WINDOW_S
    core.HISTORY_S, G.HISTORY_WINDOW_S = w_s, w_s
    try:
        yield
    finally:
        core.HISTORY_S, G.HISTORY_WINDOW_S = h0, g0


def tarea(a):
    day, lines, ventanas = a
    t0 = time.time()
    bundle = PR.load_bundle(E.MODEL)
    per_line = run.load_day(day, set(lines), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(E.SHAPES))
    lect = time.time() - t0
    insts = core.instants_for_day(day, step_min=10)
    costo = []
    for ln in lines:
        vs = list(per_line.get(ln, {}).values())
        if not vs:
            continue
        stops = core.prepare_stops(bundle, ln, str(E.SHAPES), 40)
        for w in ventanas:
            f = OUT / str(w) / f"{day}_{ln}.parquet"
            if f.exists():
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            t1 = time.time()
            with ventana(float(w)), core.memoized():
                df = E.correr_linea(bundle, ln, vs, stops, insts, day)
                core.MEMO.clear()
            el = time.time() - t1
            df.to_parquet(f, index=False)
            costo.append({"day": day, "line": ln, "ventana_s": w, "seg": el, "filas": len(df), "coches": len(vs)})
            print(f"{day} {ln} W={w}: {len(df)} filas, {el:.0f}s", flush=True)
    return costo, lect


def tarea_perdidos(a):
    """Causa (parte 1, con la ventana W puesta) de los pasos <= 15 min que estan en V en control y salen de V con W."""
    from experiments.vara_capa1.fuera_de_v.diagnostico import COLS, diagnosticar_linea
    day, lines, ventanas = a
    bundle = PR.load_bundle(E.MODEL)
    per_line = run.load_day(day, set(lines), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(E.SHAPES))
    for ln in lines:
        f0 = OUT / str(ventanas[0]) / f"{day}_{ln}.parquet"
        if not f0.exists():
            continue
        ctrl = pd.read_parquet(f0, columns=CLAVE + ["in_v", "tp"])
        en_v = ctrl[ctrl.in_v & (ctrl.tp <= H15)][CLAVE]
        stops = {s.id: s for s in core.prepare_stops(bundle, ln, str(E.SHAPES), 40)}
        for w in ventanas[1:]:
            fo = OUT / "perdidos" / str(w) / f"{day}_{ln}.parquet"
            if fo.exists():
                continue
            fo.parent.mkdir(parents=True, exist_ok=True)
            df = pd.read_parquet(OUT / str(w) / f"{day}_{ln}.parquet", columns=COLS)
            df = df[~df.in_v & df.visible].merge(en_v, on=CLAVE)
            with ventana(float(w)), core.memoized():
                e = diagnosticar_linea(df, list(per_line.get(ln, {}).values()), bundle, ln, stops)
                core.MEMO.clear()
            e.to_parquet(fo, index=False)
            print(f"{day} {ln} W={w}: {len(e)} perdidos", flush=True)
    return day, lines


def costo_identificacion(day: str, lines: list, ventanas: list, n: int = 400, seed: int = 0) -> pd.DataFrame:
    """Costo de la identificacion sola (`red.recorrido.recorrido_coche`, sin memoizacion, como el servicio por lote) por
    coche, para n (coche, t) al azar por linea: ms por coche y pings de historial que recibe, por ventana."""
    from experiments.vara_capa1.fuera_de_v.diagnostico import estado_servicio
    bundle = PR.load_bundle(E.MODEL)
    per_line = run.load_day(day, set(lines), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(E.SHAPES))
    insts = core.instants_for_day(day, step_min=10)
    rng = np.random.default_rng(seed)
    rows = []
    for ln in lines:
        vs = list(per_line.get(ln, {}).values())
        casos = []
        while len(casos) < n:
            v, t = vs[rng.integers(len(vs))], float(insts[rng.integers(len(insts))])
            j = int(np.searchsorted(v.ts, t, side="right")) - 1
            if j >= 0 and t - v.ts[j] <= core.MAX_PING_AGE_S:
                casos.append((v, t))
        for w in ventanas:
            with ventana(float(w)):
                t0 = time.perf_counter()
                npings = [estado_servicio(bundle, ln, v, t)[0].n_pings for v, t in casos]
                el = time.perf_counter() - t0
            rows.append({"line": ln, "ventana_s": w, "ms_por_coche": 1000 * el / n, "pings_hist_media": np.mean(npings)})
            print(rows[-1], flush=True)
    return pd.DataFrame(rows)


def resumen(df: pd.DataFrame) -> dict:
    """Sumas de una corrida (linea-dia): pasos reales <= 15 min por estado y terminos de la v0 en V <= 15 min (eta0)."""
    tp = df.tp.to_numpy(float)
    paso = tp <= H15
    inv, vis = df.in_v.to_numpy(bool), df.visible.to_numpy(bool)
    pA = df.pA.to_numpy(float)
    y = M.verdad(df, C.H40, "excluir", "error")
    eta = df.eta0.to_numpy(float)
    k = inv & (eta >= 0) & (eta <= H15)
    t = C.terminos(pA, y, k)
    r = {"pasos": paso.sum(), "pasos_en_V": (paso & inv).sum(), "pasos_fuera_ping": (paso & ~inv & vis).sum(),
         "pasos_sin_ping": (paso & ~vis).sum(),
         "noan_todos": np.where(paso, np.where(inv, 1 - np.nan_to_num(pA), 1.0), 0.0).sum(), "filas_V15": k.sum()}
    for m, (n, d) in t.items():
        r[m + "|n"], r[m + "|d"] = float(np.sum(n)), float(np.sum(d))
    return r


def transiciones(ctrl: pd.DataFrame, otra: pd.DataFrame, cat: pd.DataFrame | None) -> pd.DataFrame:
    """Pasos reales <= 15 min de la corrida de control, con su estado en la otra corrida (en V o no) y su causa de la parte 1.
    Columnas: estado_ctrl, en_V_otra, cat."""
    a = ctrl[ctrl.tp.to_numpy(float) <= H15]
    a = a.assign(estado_ctrl=np.where(a.in_v, "en_V", np.where(a.visible, "fuera", "sin_ping")))[CLAVE + ["estado_ctrl"]]
    b = otra[otra.tp.to_numpy(float) <= H15][CLAVE + ["in_v"]].rename(columns={"in_v": "en_V_otra"})
    x = a.merge(b, on=CLAVE, how="left")
    x["en_V_otra"] = x.en_V_otra.fillna(False).astype(bool)
    if cat is not None:
        x = x.merge(cat[CLAVE + ["cat"]], on=CLAVE, how="left")
    x["cat"] = x.get("cat", pd.Series("", index=x.index)).fillna("")
    return x


def tablas(days, lines, ventanas, B=1000):
    SALIDAS.mkdir(exist_ok=True)
    filas, trans = [], []
    for day in days:
        for ln in lines:
            ctrl_f = OUT / str(ventanas[0]) / f"{day}_{ln}.parquet"
            if not ctrl_f.exists():
                continue
            ctrl = pd.read_parquet(ctrl_f)
            catf = FDV / f"{day}_{ln}.parquet"
            cat = pd.read_parquet(catf) if catf.exists() else None
            for w in ventanas:
                f = OUT / str(w) / f"{day}_{ln}.parquet"
                if not f.exists():
                    continue
                df = ctrl if w == ventanas[0] else pd.read_parquet(f)
                for sid, g in df.groupby("stop_id"):
                    filas.append({"ventana_s": w, "day": day, "line": ln, "stop_id": sid, **resumen(g)})
                x = transiciones(ctrl, df, cat)
                x["ventana_s"], x["line"], x["day"] = w, ln, day
                trans.append(x)
    S = pd.DataFrame(filas)
    T = pd.concat(trans)
    # bootstrap por cluster (linea, dia, parada), pareado entre ventanas
    S["cl"] = S.line + "|" + S.day + "|" + S.stop_id.astype(str)
    cls = np.sort(S.cl.unique())
    rng = np.random.default_rng(0)
    W = np.stack([np.bincount(rng.integers(0, len(cls), len(cls)), minlength=len(cls)) for _ in range(B)])

    def tasa_ic(w, num, den, k=100.0):
        s = S[S.ventana_s == w].set_index("cl").reindex(cls).fillna(0.0)
        n, d = s[num].to_numpy(float), s[den].to_numpy(float)
        return k * n.sum() / d.sum(), k * (W @ n) / (W @ d)

    rows = []
    for w in ventanas:
        s = S[S.ventana_s == w]
        r = {"ventana (min)": w / 60, "pasos <= 15": int(s.pasos.sum())}
        for c, nom in (("pasos_en_V", "en V %"), ("pasos_fuera_ping", "fuera con ping %"),
                       ("pasos_sin_ping", "fuera sin ping %"), ("noan_todos", "no anunciado v0 sobre todos los pasos %")):
            r[nom] = round(100 * s[c].sum() / s.pasos.sum(), 2)
        r["filas V <= 15"] = int(s["filas_V15"].sum())
        for m, nom in (("fantasma", "fantasma v0 micro %"), ("no_anunciado", "no anunciado v0 micro %"),
                       ("brier", "brier v0")):
            k = 1.0 if m == "brier" else 100.0
            p, d = tasa_ic(w, m + "|n", m + "|d", k)
            p0, d0 = tasa_ic(ventanas[0], m + "|n", m + "|d", k)
            nd = 3 if m == "brier" else 2
            r[nom] = f"{p:.{nd}f}"
            r[nom.replace(" %", "") + " dif. vs control"] = M.con_ic(p - p0, d - d0, nd=nd + 1 if m == "brier" else 2,
                                                                    signo=True)
        rows.append(r)
    tit = pd.DataFrame(rows)
    # transiciones de los pasos fuera con ping en control, por causa (parte 1)
    tr = []
    for w in ventanas[1:]:
        x = T[T.ventana_s == w]
        f = x[x.estado_ctrl == "fuera"]
        r = {"ventana (min)": w / 60, "fuera con ping (control)": len(f), "pasan a V": int(f.en_V_otra.sum()),
             "pasan a V %": round(100 * f.en_V_otra.mean(), 1)}
        for c in ("sentido", "sin_cand", "real_fuera", "atras", "cabecera", "otro"):
            g = f[f.cat == c]
            r[f"{c}: n / pasan %"] = f"{len(g)} / {100 * g.en_V_otra.mean():.1f}" if len(g) else "0 / -"
        e = x[x.estado_ctrl == "en_V"]
        r["en V (control) que salen de V"] = int((~e.en_V_otra).sum())
        r["neto pasos en V"] = int(f.en_V_otra.sum() + x[x.estado_ctrl == "sin_ping"].en_V_otra.sum()
                                  - (~e.en_V_otra).sum())
        tr.append(r)
    trt = pd.DataFrame(tr)
    perd = []
    for w in ventanas[1:]:
        fs = [OUT / "perdidos" / str(w) / f"{d}_{ln}.parquet" for d in days for ln in lines]
        fs = [f for f in fs if f.exists()]
        if fs:
            p = pd.concat([pd.read_parquet(f) for f in fs])
            g = p.groupby(["cat", "sub"]).size().rename("n").reset_index()
            g.insert(0, "ventana (min)", w / 60)
            g["% de los que salen"] = (100 * g.n / g.n.sum()).round(1)
            g["detenido %"] = [round(100 * np.nanmean(p.detenido[(p.cat == c) & (p["sub"] == s_)]), 1)
                               for c, s_ in zip(g.cat, g["sub"])]
            perd.append(g)
    costo = pd.read_csv(OUT / "costo.csv", dtype={"line": str}) if (OUT / "costo.csv").exists() else pd.DataFrame()
    md = ["## Ventana de historial: pasos reales <= 15 min y v0 en V <= 15 min (IC95 bootstrap por parada, pareado)",
          M.md(tit.astype(str)),
          "## Pasos fuera de V con ping en control: cuantos entran a V con la ventana larga, por causa (parte 1)",
          M.md(trt.astype(str))]
    if perd:
        md += ["## Pasos en V en control que salen de V con la ventana larga: causa con esa ventana (parte 1)",
               M.md(pd.concat(perd).astype(str))]
    ci = OUT / "costo_identificacion.csv"
    if ci.exists():
        c = pd.read_csv(ci, dtype={"line": str}).groupby("ventana_s")[["ms_por_coche", "pings_hist_media"]].mean()
        c["relativo al control"] = (c.ms_por_coche / c.ms_por_coche.iloc[0]).round(2)
        md += ["## Costo de la identificacion sola (red.recorrido.recorrido_coche sin memoizar; media de las lineas)",
               M.md(c.reset_index().round(2).astype(str))]
    if len(costo):
        cs = costo[costo.day.isin(days) & costo.line.isin(lines)].groupby("ventana_s").agg(
            lineas_dia=("seg", "size"), seg_total=("seg", "sum"), seg_mediana=("seg", "median"), seg_max=("seg", "max"))
        cs["relativo al control"] = (cs.seg_total / cs.seg_total.iloc[0]).round(2)
        md += ["## Costo de computo (replay completo de la linea-dia, un proceso)", M.md(cs.reset_index().round(1).astype(str))]
    (SALIDAS / "historial.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    tit.to_csv(SALIDAS / "historial_titular.csv", index=False)
    trt.to_csv(SALIDAS / "historial_transiciones.csv", index=False)
    print("\n\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="2026-09-15")
    ap.add_argument("--lines", required=True)
    ap.add_argument("--ventanas", default="900,1200,2400,3600,7200", help="segundos; la primera es el control")
    ap.add_argument("--chunks", type=int, default=6)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tablas", action="store_true")
    ap.add_argument("--costo-id", action="store_true", help="ms por coche de la identificacion sola, por ventana")
    ap.add_argument("--perdidos", action="store_true", help="causa de los pasos que salen de V con la ventana larga")
    a = ap.parse_args()
    days, lines = a.days.split(","), a.lines.split(",")
    ventanas = [int(x) for x in a.ventanas.split(",")]
    assert all(d <= DIAS_OK_HASTA for d in days), "dias posteriores a 2026-11-10 reservados (hold-out)"
    if a.tablas:
        return tablas(days, lines, ventanas)
    if a.costo_id:
        c = costo_identificacion(days[0], lines, ventanas)
        c.to_csv(OUT / "costo_identificacion.csv", index=False)
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    k = min(a.chunks, len(lines))
    tareas = [(d, lines[i::k], ventanas) for d in days for i in range(k)]
    if a.perdidos:
        with ProcessPoolExecutor(a.workers) as ex:
            for day, ls in ex.map(tarea_perdidos, tareas):
                print("hecho", day, ls, flush=True)
        return 0
    costo = []
    if a.workers == 1:
        res = map(tarea, tareas)
    else:
        ex = ProcessPoolExecutor(a.workers)
        res = ex.map(tarea, tareas)
    for c, lect in res:
        costo += c
        print(f"lectura {lect:.0f}s", flush=True)
    if costo:
        f = OUT / "costo.csv"
        c = pd.DataFrame(costo)
        if f.exists():
            c = pd.concat([pd.read_csv(f, dtype={"line": str}), c])
        c.to_csv(f, index=False)


if __name__ == "__main__":
    sys.exit(main())
