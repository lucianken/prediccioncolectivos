"""E1 de PLAN_METRICAS.md: replay `base` que guarda, por (parada, t), TODOS los coches de V con la p de cada fuente.

No modifica `prediccion.replay.core`: corre `core.evaluate_line(variants=("base",))` envolviendo `core.truth_at` y
`core.build_list` para quedarse con la verdad y las predicciones que la propia corrida calcula (misma logica, bit a bit).
V = coches con ping vigente que la app mostraria para la parada (status ok / llegando / provisional: algun candidato la
tiene por delante). Ademas se guardan los coches que pasan por la parada en 40 min y no estan en V.

Fuentes de p (P de pasar por la parada) persistidas:
  pA  ReglaV0: fraccion de los recorridos candidatos del coche que pasan por la parada (1/n).
  pC  prior causal de cabecera: p por candidato de `red.grabacion` con PriorCabecera (data/ml/replay/recorrido/*_prior*),
      renormalizada sobre los candidatos; sin dato = pA.
  pD  oraculo de ramal: 1 si el recorrido ex post del viaje en curso sirve la parada y la tiene por delante, 0 si no;
      NaN sin viaje ex post.
Geometria: por defecto G1 (`prediccion/replay/geometria.py`: recorridos de proyectoconsola 89bdc9c y export
`path_v4_l1_s1`), la vigente para dias <= 2026-11-24; `--model`, `--shapes-dir` y `--grab` (salidas de red.grabacion para pC)
la cambian. El meta.json de la salida registra recorridos (ruta, commit, sha256) y export.
Uso (desde `prediccion colectivos`, PYTHONPATH=.):
  python -m experiments.servicio_recorrido.metricas_v2.replay_e1 --days 2026-09-15 --lines 39 --workers 1
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido import replay_recorrido as R
from prediccion.replay import core, geometria, prior_ramal, run
from red import path_reference as PR

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/ml/replay/metricas_v2/e1_g1"
MODEL = geometria.G1_EXPORT
SHAPES = geometria.G1_DIR
GRAB = ROOT / "data/ml/replay/recorrido_g1"
PRIOR_DIR = ROOT / "data/ml/replay/prior/etapa1"
DIV_STEP_M, DIV_PERP_M, DIV_RUN_M = 50.0, 45.0, 100.0
HOLDOUT_DESDE = "2026-11-10"


class Divergencia:
    """Distancia desde la posicion del coche (sobre el recorrido a) hasta donde a se separa de b: primer tramo de
    >= DIV_RUN_M a mas de DIV_PERP_M de b (misma definicion que la etapa 0)."""

    def __init__(self, shapes):
        self.shapes = shapes
        self.cache: dict = {}

    def _inicios(self, a: str, b: str) -> np.ndarray:
        r = self.cache.get((a, b))
        if r is None:
            sa, sb = self.shapes[a], self.shapes[b]
            ds = np.arange(0.0, float(sa.cum[-1]), DIV_STEP_M)
            lejos = np.array([sb.project(*sa.latlon_at(d))[1] > DIV_PERP_M for d in ds])
            n = int(DIV_RUN_M / DIV_STEP_M) + 1
            corrida = np.zeros(len(ds), bool)
            for i in range(len(ds) - n + 1):
                corrida[i] = lejos[i:i + n].all()
            r = self.cache[(a, b)] = ds[corrida]
        return r

    def metros(self, pasan: list, no_pasan: list, d0: dict) -> float:
        """Metros por delante del coche hasta que quedan separados los candidatos que pasan de los que no (el ultimo en
        separarse, desde el primer candidato que pasa). inf: no se separan mas adelante; NaN: no hay ambiguedad."""
        if not pasan or not no_pasan:
            return np.nan
        a = pasan[0]
        if a not in d0:
            d0[a] = None
        peor = 0.0
        for b in no_pasan:
            x = self._inicios(a, b)
            k = np.searchsorted(x, d0[a], side="left")
            peor = max(peor, float(x[k] - d0[a]) if k < len(x) else np.inf)
        return peor


def correr_linea(bundle, line, vehicles, stops, instants, day, prior_p=None, pctx=None):
    """Filas V + pasos para una linea-dia. prior_p: {(lote_ts, vid): {shape_id: p}} del identificador con prior (o None);
    pctx: PriorCtx del dia-linea para marcar si el ramal propio ya se habia revelado."""
    shapes = bundle.lines[line]
    by_id = {v.vid: v for v in vehicles}
    verdades, listas = [], []
    truth0, build0 = core.truth_at, core.build_list

    def truth(*a, **k):
        r = truth0(*a, **k)
        verdades.append(r)
        return r

    def build(preds):
        r = build0(preds)
        listas.append((preds, r))
        return r

    core.truth_at, core.build_list = truth, build
    try:
        core.evaluate_line(bundle, line, vehicles, stops, instants, ("base",), day)
    finally:
        core.truth_at, core.build_list = truth0, build0
    assert len(verdades) == len(listas) == len(instants) * len(stops)
    lotes = sorted({k[0] for k in prior_p}) if prior_p else []
    div = Divergencia(shapes)
    n_shapes = len(shapes)
    cab_m = {s.id: min(s.serving.values()) for s in stops}
    rows = []
    i = 0
    for t in instants:
        ult = {}   # vid -> (indice, ts, lat, lon) del ultimo ping <= t
        for v in vehicles:
            j = int(np.searchsorted(v.ts, t, side="right")) - 1
            if j >= 0 and t - v.ts[j] <= core.HISTORY_S:
                ult[v.vid] = (j, float(v.ts[j]), float(v.lat[j]), float(v.lon[j]))
        lote = None
        if lotes:
            k = np.searchsorted(lotes, t, side="right") - 1
            if k >= 0 and t - lotes[k] <= R.MAX_LOTE_AGE_S:
                lote = lotes[k]
        proj = {}
        for st in stops:
            (tp_by, tp2_by, unv_by, past_by), (preds, lst) = verdades[i], listas[i]
            i += 1
            shown = {x[0] for x in lst["shown"]}
            grp = {x[0]: x[1] for x in lst["seguro"] + lst["otros"]}
            for vid in sorted(set(grp) | set(tp2_by)):
                row = {"line": line, "day": day, "stop_id": st.id, "stop_class": st.cls, "t": t, "vehicle": vid,
                       "in_v": vid in grp, "visible": vid in preds, "listed": vid in shown, "group": grp.get(vid, ""),
                       "eta0": np.nan, "eta": np.nan, "tp": tp2_by.get(vid, np.nan), "unv_s": unv_by.get(vid, np.nan),
                       "past": vid in past_by, "age_s": np.nan, "pA": np.nan, "pC": np.nan, "pD": np.nan, "n_comp": 0,
                       "n_pasa": 0, "con_prior": False, "div_m": np.nan, "revelado": False, "sirven": "",
                       "n_shapes": n_shapes, "cab_m": cab_m[st.id]}
                if vid in ult:
                    row["age_s"] = t - ult[vid][1]
                if vid in grp:
                    r = preds[vid]
                    comp = r["compatible"] or r["provisional"]
                    pasan = [c["shape_id"] for c in comp if c["passes"]]
                    no = [c["shape_id"] for c in comp if not c["passes"]]
                    pa = len(pasan) / len(comp)
                    pc = pa
                    if lote is not None:
                        pm = prior_p.get((lote, str(vid)))
                        if pm is not None:
                            tot = sum(pm.get(c["shape_id"], 0.0) for c in comp)
                            if tot > 0:
                                pc = sum(pm.get(s, 0.0) for s in pasan) / tot
                    row.update(eta0=lst["eta0"].get(vid, np.nan), eta=r["eta_s"], pA=pa, pC=pc, n_comp=len(comp),
                               n_pasa=len(pasan), con_prior=abs(pc - pa) > 2e-3, sirven=",".join(pasan))
                    v = by_id[vid]
                    _, ts, lat, lon = ult[vid]
                    sid = v.true_shape(ts)
                    if sid is not None and sid in shapes:
                        if sid in st.serving:
                            d = proj.get((vid, sid))
                            if d is None:
                                d = proj[(vid, sid)] = shapes[sid].project(lat, lon)[0]
                            row["pD"] = float(st.serving[sid] - d >= 0)
                        else:
                            row["pD"] = 0.0
                    if pasan and no:
                        a = pasan[0]
                        d = proj.get((vid, a))
                        if d is None:
                            d = proj[(vid, a)] = shapes[a].project(lat, lon)[0]
                        row["div_m"] = div.metros(pasan, no, {a: d})
                    if pctx is not None:
                        e = pctx.event(vid, float(t))
                        row["revelado"] = bool(e is not None and e.reveal_ramal and e.reveal_ts <= t)
                rows.append(row)
    df = pd.DataFrame(rows)
    for c in ("eta0", "eta", "tp", "unv_s", "age_s", "pA", "pC", "pD", "div_m", "cab_m"):
        df[c] = df[c].astype("float32")
    return df


def cargar_prior(day: str, line: str, grab=GRAB) -> dict | None:
    """p por candidato escrita por red.grabacion con PriorCabecera en `grab`; None si la linea no se grabo."""
    fs = sorted(Path(grab).glob(f"{day}_prior*.parquet"))
    if not fs:
        return None
    f = pd.concat([pd.read_parquet(x, columns=["lote_ts", "id", "line", "shape_id", "p"], filters=[("line", "=", line)])
                   for x in fs])
    f = f[f.shape_id.notna()]
    if not len(f):
        return None
    return {(int(ts), str(v)): dict(zip(g.shape_id, g.p)) for (ts, v), g in f.groupby(["lote_ts", "id"])}


def tarea(a):
    day, lines, out, model, shapes, grab = a[:6]
    cache, geom = a[6:8] if len(a) > 6 else (None, None)
    out = Path(out)
    todo = [ln for ln in lines if not (out / f"{day}_{ln}.parquet").exists()]
    if not todo:
        return day, lines, 0.0
    t0 = time.time()
    bundle = PR.load_bundle(str(model))
    if cache:
        from experiments.ramal_bayes.v2_10d import cache_dias
        per_line = cache_dias.cargar(day, todo, geom, cache)
    else:
        per_line = run.load_day(day, set(todo), "Z:/grabaciones", str(ROOT / "LABEL_LINE_MAP.json"), str(shapes))
    print(f"{day}: lectura {time.time()-t0:.0f}s ({len(todo)} lineas)", flush=True)
    insts = core.instants_for_day(day, step_min=10)
    for ln in todo:
        t1 = time.time()
        vs = list(per_line.get(ln, {}).values())
        if not vs:
            continue
        stops = core.prepare_stops(bundle, ln, str(shapes), 40)
        prior_p = cargar_prior(day, ln, grab)
        pctx = prior_ramal.PriorCtx.load(day, ln, bundle.lines[ln], PRIOR_DIR) if prior_p else None
        with core.memoized():
            df = correr_linea(bundle, ln, vs, stops, insts, day, prior_p, pctx)
            core.MEMO.clear()
        tmp = out / f"{day}_{ln}.tmp"
        df.to_parquet(tmp, index=False)
        tmp.replace(out / f"{day}_{ln}.parquet")
        print(f"{day} {ln}: {len(stops)} paradas, {len(vs)} coches, {len(df)} filas, prior={'si' if prior_p else 'no'}, "
              f"{time.time()-t1:.0f}s", flush=True)
    return day, todo, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--lines", required=True, help="lista separada por comas")
    ap.add_argument("--chunks", type=int, default=6)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--model", default=str(MODEL), help="export (paquete) del modelo; por defecto G1")
    ap.add_argument("--shapes-dir", default="", help="line_shapes; por defecto G1 (se extrae del commit si falta)")
    ap.add_argument("--grab", default=str(GRAB), help="salidas de red.grabacion con PriorCabecera (pC)")
    ap.add_argument("--cache", default="", help="cache de dias ya parseados (ramal_bayes/v2_10d/cache_dias.py); por defecto se lee "
                                                "Z:/grabaciones. Tiene que estar parseada con los mismos recorridos que --shapes-dir")
    ap.add_argument("--geom", default="", help="con --cache: subcarpeta de la cache (recorridos con que se parseo)")
    a = ap.parse_args()
    days = a.days.split(",")
    assert all(d <= HOLDOUT_DESDE for d in days), "dias posteriores a 2026-11-10 reservados (hold-out)"
    shapes = a.shapes_dir or str(geometria.g1_dir())
    Path(a.out).mkdir(parents=True, exist_ok=True)
    run.write_run_meta(a.out, {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": a.model, "days": days,
                               "lines": a.lines, "shapes_dir": shapes, "grab": a.grab, "etapa": "E1",
                               **({"cache": a.cache, "geom": a.geom} if a.cache else {}),
                               "geometria": geometria.meta(a.model, shapes)})
    lines = a.lines.split(",")
    k = min(a.chunks, len(lines))
    tareas = [(d, lines[i::k], a.out, a.model, shapes, a.grab, a.cache or None, a.geom) for d in days for i in range(k)]
    t0 = time.time()
    if a.workers == 1:
        for x in tareas:
            tarea(x)
    else:
        with ProcessPoolExecutor(a.workers) as ex:
            for day, ls, el in ex.map(tarea, tareas):
                print("hecho", day, ls, f"{el:.0f}s", flush=True)
    print(f"total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
