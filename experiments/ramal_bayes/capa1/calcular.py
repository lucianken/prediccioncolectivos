"""P de la fuente F (fuente_f.py) para cada fila de V de `data/ml/replay/metricas_v2/e1_g1/` sin re-correr el replay.

Candidatos de cada (coche, t): los de v0 escritos por `red.grabacion` (`data/ml/replay/recorrido_g1/{dia}_v0.parquet`, 78
lineas; las 9 multi-ramal restantes en `data/ml/ramal_bayes/capa1/grab9/`, mismo comando), lote = el ultimo <= t a <= 90 s
(como replay_e1). Se usan solo si son consistentes con la fila (mismo numero de candidatos que `n_comp` y contienen a los que
pasan, `sirven`); si no, F = pA (contado en `tipo` = 'sin_cand'). Las 42 lineas de un recorrido: F = pA (regla dura).
Pings: `prediccion.v2.day.read_day` (la misma lectura que el replay). Salidas de cabecera, P_token y ramal revelado: etapa 1
(`data/ml/replay/prior/etapa1/`). freq: viajes ex post de `data/ml/v4/daily/*.trips.parquet`, 2026-07-20 a 09-14.
Salida: {OUT}/{dia}_{linea}.parquet con fila (indice en el archivo de e1), pF, tipo.
  python -m experiments.ramal_bayes.capa1.calcular [--days ...] [--workers 2]
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.ramal_bayes.capa1 import fuente_f as F

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
GRABS = [ROOT / "data/ml/replay/recorrido_g1", ROOT / "data/ml/ramal_bayes/capa1/grab9"]
ETAPA1 = ROOT / "data/ml/replay/prior/etapa1"
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1/lines"
TRIPS = ROOT / "data/ml/v4/daily"
OUT = ROOT / "data/ml/ramal_bayes/capa1/pF"
FREQ = ROOT / "data/ml/ramal_bayes/capa1/freq_fit.json"
FIT = ("2026-07-20", "2026-09-14")
DAYS = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04"]
MAX_LOTE_AGE_S = 90.0
HISTORY_S = 600.0


def freq_fit():
    if FREQ.exists():
        return json.load(open(FREQ))
    c = {}
    for f in sorted(glob.glob(str(TRIPS / "*.trips.parquet"))):
        d = Path(f).name[:10]
        if not (FIT[0] <= d <= FIT[1]):
            continue
        t = pd.read_parquet(f, columns=["line", "shape_id"])
        t = t[t.shape_id.notna() & (t.shape_id != "")]
        for (ln, s), n in t.groupby(["line", "shape_id"]).size().items():
            c.setdefault(str(ln), {}).setdefault(str(s), 0)
            c[str(ln)][str(s)] += int(n)
    FREQ.parent.mkdir(parents=True, exist_ok=True)
    json.dump(c, open(FREQ, "w"))
    return c


def eventos_dia(day):
    """{(line, vid): [evento ordenado por det_ts]} con P_token por D y ramal revelado (etapa 1)."""
    meta = json.load(open(ETAPA1 / "meta.json"))
    e = pd.read_parquet(ETAPA1 / "eventos" / f"{day}.eventos.parquet")
    e["vid"] = e.vid.astype(str)
    e["gkey"] = e.line + "|" + e.cab
    e = e[e.gkey.isin(meta)]
    P = pd.read_parquet(ETAPA1 / "P_eventos.parquet", filters=[("day", "=", day)])
    P["vid"] = P.vid.astype(str)
    cols = [f"P_token_{d}" for d in F.D_TOKEN]
    e = e.merge(P[["gkey", "vid", "det_ts"] + cols].drop_duplicates(["gkey", "vid", "det_ts"]), on=["gkey", "vid", "det_ts"],
                how="left")
    out = {}
    for r in e.sort_values("det_ts").itertuples(index=False):
        tok = {}
        for d in F.D_TOKEN:
            v = getattr(r, f"P_token_{d}")
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                tok[d] = np.asarray(v, float)
        out.setdefault((r.line, r.vid), []).append(dict(cab=r.cab, det_ts=float(r.det_ts), ramales=meta[r.gkey]["ramales"],
                                                         token=tok, reveal_ts=float(r.reveal_ts), reveal_ramal=r.reveal_ramal))
    return out


def candidatos_dia(day, lines, grabs=None):
    """{line: ({(lote, vid): [shape_id]}, lotes ordenados)} de red.grabacion v0 (en GRABS o en las carpetas `grabs`)."""
    fs = [Path(g) / f"{day}_v0.parquet" for g in (grabs or GRABS) if (Path(g) / f"{day}_v0.parquet").exists()]
    g = pd.concat([pd.read_parquet(f, columns=["lote_ts", "id", "line", "shape_id"]) for f in fs])
    g = g[g.shape_id.notna() & g.line.isin(lines)]
    out = {}
    for ln, x in g.groupby("line"):
        d = {(int(ts), str(v)): list(y.shape_id.astype(str)) for (ts, v), y in x.groupby(["lote_ts", "id"])}
        out[ln] = (d, np.array(sorted({k[0] for k in d})))
    return out


def evento_en(evs, t_ping):
    """Ultima salida del coche con det_ts <= t_ping (o None)."""
    if not evs:
        return None
    k = np.searchsorted([e["det_ts"] for e in evs], t_ping, side="right") - 1
    return evs[k] if k >= 0 else None


def calcular_linea(df, geo, veh, cands, evs, freq, ruido, tau, unico):
    """pF y tipo por fila de df (filas fuera de V: NaN / '')."""
    n = len(df)
    pF = df.pA.to_numpy(float).copy()
    pF[~df.in_v.to_numpy(bool)] = np.nan
    tipo = np.where(df.in_v.to_numpy(bool), "v0", "").astype(object)
    if unico:
        return pF, tipo
    cd, lotes = cands if cands is not None else ({}, np.array([], int))
    v_in = df.in_v.to_numpy(bool) & (df.n_comp.to_numpy() > 1)
    cache = {}
    for (vid, t), ix in df[v_in].groupby(["vehicle", "t"]).indices.items():
        ix = np.flatnonzero(v_in)[ix]
        vid = str(vid)
        k = np.searchsorted(lotes, t, side="right") - 1
        comp = cd.get((int(lotes[k]), vid)) if k >= 0 and t - lotes[k] <= MAX_LOTE_AGE_S else None
        sirven = [s.split(",") if s else [] for s in df.sirven.to_numpy()[ix]]
        if comp is None or len(comp) != int(df.n_comp.to_numpy()[ix[0]]) or any(not set(s) <= set(comp) for s in sirven) \
                or any(c not in geo.col for c in comp):
            tipo[ix] = "sin_cand"
            continue
        if F.un_solo_ramal(comp, geo.ramal):
            continue
        rec = veh.get(vid)
        if rec is None:
            tipo[ix] = "sin_cand"
            continue
        if vid not in cache:
            a = np.array([(o[0], o[1], o[2]) for o in rec["obs"]], float)
            cache[vid] = (a[:, 0], geo.logl_acumulada(a[:, 0], a[:, 1], a[:, 2], ruido))
        ts, cum = cache[vid]
        j = int(np.searchsorted(ts, t, side="right")) - 1
        if j < 0 or t - ts[j] > HISTORY_S:
            tipo[ix] = "sin_cand"
            continue
        ev = evento_en(evs.get(vid), ts[j])
        lp, tp, w0 = F.prior_candidatos(comp, geo.ramal, geo.origen, freq, ev, float(t))
        w = float(t) - F.VENTANA_S if w0 is None else max(w0, float(t) - F.VENTANA_S)
        i0 = int(np.searchsorted(ts, w, side="left"))
        cols = [geo.col[c] for c in comp]
        S = cum[j + 1, cols] - cum[min(i0, j + 1), cols]
        p = F.posterior_candidatos(lp, S, tau)
        for r, s in zip(ix, sirven):
            pF[r] = F.p_parada(comp, p, s)
        tipo[ix] = tp
    return pF, tipo


def tarea(a):
    day, lines, out = a
    out = Path(out)
    todo = [ln for ln in lines if not (out / f"{day}_{ln}.parquet").exists()]
    if not todo:
        return day, 0, 0.0
    t0 = time.time()
    from red.label_map import load_label_line_data, resolve_label_line_index
    from prediccion.v2.day import read_day
    li = resolve_label_line_index(load_label_line_data(str(ROOT / "LABEL_LINE_MAP.json")), on_date=day)
    lm = {s: v["line"] for s, v in li.items()}
    vehicles, _, _ = read_day(Path("Z:/grabaciones") / f"{day}.ndjson.gz", lm, set(todo), None, 30, False)
    por_linea = {}
    for vid, rec in vehicles.items():
        ln = lm.get(rec["label"].split("-")[-1]) if rec["label"] else None
        if ln in todo and rec["obs"]:
            por_linea.setdefault(ln, {})[str(vid)] = rec
    ruido, tau = F.cargar_ajuste()
    freq = freq_fit()
    e0 = pd.read_csv(ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv", dtype={"line": str})
    unicas = set(e0.line[e0.n_ramales == 1])
    evs_all = eventos_dia(day)
    cands = candidatos_dia(day, todo)
    print(f"{day}: lectura {time.time() - t0:.0f}s", flush=True)
    for ln in todo:
        df = pd.read_parquet(E1 / f"{day}_{ln}.parquet", columns=["vehicle", "t", "in_v", "pA", "n_comp", "sirven"])
        geo = F.GeoLinea(json.load(open(EXPORT / f"{ln}.json", encoding="utf8")))
        evs = {vid: v for (L, vid), v in evs_all.items() if L == ln}
        pF, tipo = calcular_linea(df, geo, por_linea.get(ln, {}), cands.get(ln), evs, freq.get(ln, {}), ruido, tau, ln in unicas)
        r = pd.DataFrame({"fila": np.arange(len(df), dtype=np.int32), "pF": pF.astype(np.float32), "tipo": tipo})
        r.to_parquet(out / f"{day}_{ln}.tmp")
        (out / f"{day}_{ln}.tmp").replace(out / f"{day}_{ln}.parquet")
    return day, len(todo), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default=",".join(DAYS))
    ap.add_argument("--lines", default="")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    freq_fit()
    tareas = []
    for d in a.days.split(","):
        ls = a.lines.split(",") if a.lines else sorted({Path(f).stem.split("_", 1)[1] for f in glob.glob(str(E1 / f"{d}_*.parquet"))})
        tareas.append((d, ls, a.out))
    with ProcessPoolExecutor(a.workers) as ex:
        for day, n, el in ex.map(tarea, tareas):
            print("hecho", day, n, f"{el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
