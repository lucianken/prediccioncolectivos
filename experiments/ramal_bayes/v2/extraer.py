"""Features en vivo (vivo.py) por consulta (coche, t) y candidato, para dias fit y para los 4 dias de medicion.

Consultas:
- fit: lotes de `red.grabacion --identificador v0 --cada 1200` (`data/ml/ramal_bayes/v2/grab_fit/`), t = lote_ts.
- medicion: (coche, t) de las filas de V de `data/ml/replay/metricas_v2/e1_g1/` con n_comp > 1; candidatos del lote <= t a <= 90 s
  de las grabaciones v0 de la capa 1 (igual que `../capa1/calcular.py`).
Solo candidatos de >= 2 ramales (si son de un ramal manda v0). Ventanas: desde la salida y t - H para H en HS.
Etiqueta (solo fit): recorrido ex post del viaje en curso del coche al ping (segmentador geo2 + geo3, G1; `Veh.true_shape`, el mismo
del oraculo pD): indice entre los candidatos, -1 si no esta entre ellos, -2 sin viaje ex post. En medicion, -3 (no se calcula).
Salidas en data/ml/ramal_bayes/v2/feat/: {dia}.q.parquet (consultas), {dia}.c.parquet (candidatos), {dia}.sal.parquet (salidas
de cabeceras multi-ramal con viaje anterior en vivo y ex post, solo fit: insumo de la tabla de memoria).
  python -m experiments.ramal_bayes.v2.extraer --days ... [--workers 4]
Opciones para otra geometria / otros dias de medicion (por defecto, lo de arriba: G1, e1_g1, grabaciones v0 de la capa 1):
  --medicion (los dias dados son de medicion), --e1, --grabs (carpetas de red.grabacion v0, separadas por coma), --export,
  --shapes-dir, --cache/--geom (dias ya parseados por `ramal_bayes/v2_10d/cache_dias.py`, en lugar de leer Z:).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.ramal_bayes.capa1 import calcular as CA
from experiments.ramal_bayes.capa1 import fuente_f as F
from experiments.ramal_bayes.v2 import vivo as V

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/ml/ramal_bayes/v2"
GRAB_FIT = DATA / "grab_fit"
OUT = DATA / "feat"
HS = (1800, 3600, 7200, 14400)
MEDICION = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04"]
MAX_EDAD_S = 600.0


def lineas_multi():
    e0 = pd.read_csv(ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv", dtype={"line": str})
    return sorted(e0.line[e0.n_ramales > 1])


def leer(day, lines, con_viajes, cfg=None):
    """{line: {vid: Veh}} con pings y (si con_viajes) viajes ex post, como prediccion.replay.run.load_day (una sola lectura).
    Con cfg["cache"]: los Veh de la cache (ya traen los viajes ex post de load_day con esos recorridos)."""
    from red.label_map import load_label_line_data, resolve_label_line_index
    from prediccion.replay import core, geometria
    from prediccion.v2.day import geometry_for_trip, read_day, segment_vehicles
    from prediccion.v2.shapes import LineShapes
    cfg = cfg or {}
    if cfg.get("cache"):
        from experiments.ramal_bayes.v2_10d import cache_dias
        return cache_dias.cargar(day, sorted(lines), cfg["geom"], cfg["cache"]), LineShapes(cfg["shapes_dir"])
    li = resolve_label_line_index(load_label_line_data(str(ROOT / "LABEL_LINE_MAP.json")), on_date=day)
    lm = {s: v["line"] for s, v in li.items()}
    vehicles, _, _ = read_day(Path("Z:/grabaciones") / f"{day}.ndjson.gz", lm, set(lines), None, 30, False)
    shapes = LineShapes(geometria.G1_DIR)
    per = {}
    for vid, rec in vehicles.items():
        ln = lm.get(rec["label"].split("-")[-1]) if rec["label"] else None
        if ln in lines and rec["obs"]:
            per.setdefault(ln, {})[str(vid)] = core._veh_arrays(str(vid), rec["obs"])
    if con_viajes:
        for tr in segment_vehicles(vehicles, li, shapes, "geo2"):
            ln = tr.line_number
            v = per.get(ln, {}).get(str(tr.vehicle_id))
            if v is None:
                continue
            idx = shapes.indices(ln)
            g = geometry_for_trip(tr, idx, assign="geo3") if idx else None
            v.trips.append((float(tr.points[0].ts), float(tr.points[-1].ts), g["shape_id"] if g else ""))
        for d in per.values():
            for v in d.values():
                v.trips.sort()
    return per, shapes


def consultas_fit(day, lines):
    g = pd.read_parquet(GRAB_FIT / f"{day}_v0.parquet", columns=["lote_ts", "id", "line", "shape_id"])
    g = g[g.shape_id.notna() & g.line.isin(lines)]
    out = {}
    for (ln, ts, vid), x in g.groupby(["line", "lote_ts", "id"]):
        out.setdefault(ln, []).append((str(vid), int(ts), list(x.shape_id.astype(str))))
    return out


def consultas_medicion(day, lines, cfg=None):
    cfg = cfg or {}
    cands = CA.candidatos_dia(day, lines, cfg.get("grabs"))
    e1 = Path(cfg.get("e1") or CA.E1)
    out = {}
    for ln in lines:
        f = e1 / f"{day}_{ln}.parquet"
        if not f.exists() or ln not in cands:
            continue
        df = pd.read_parquet(f, columns=["vehicle", "t", "in_v", "n_comp"])
        df = df[df.in_v & (df.n_comp > 1)].drop_duplicates(["vehicle", "t"])
        cd, lotes = cands[ln]
        for vid, t in zip(df.vehicle.astype(str), df.t.astype(int)):
            k = np.searchsorted(lotes, t, side="right") - 1
            if k < 0 or t - lotes[k] > CA.MAX_LOTE_AGE_S:
                continue
            comp = cd.get((int(lotes[k]), vid))
            if comp:
                out.setdefault(ln, []).append((vid, t, comp))
    return out


def anterior_expost(v, ts):
    """(ramal sid, fin) del viaje ex post anterior al viaje en curso (o proximo <= 1200 s) del coche a la hora ts."""
    tr = v.trips
    for n, (a, b, sid) in enumerate(tr):
        if a <= ts <= b or (ts < a and a - ts <= 1200.0):
            return (tr[n - 1][2], tr[n - 1][1]) if n >= 1 else (None, np.nan)
        if ts < a:
            break
    # sin viaje en curso: el ultimo terminado antes de ts
    prev = [x for x in tr if x[1] < ts]
    return (prev[-1][2], prev[-1][1]) if prev else (None, np.nan)


def procesar_linea(day, ln, vehs, qs, evs, freq, ruido, fit, idx, export=None):
    geo = V.Linea(json.load(open(Path(export or CA.EXPORT) / f"{ln}.json", encoding="utf8")), idx)
    coches = {}
    Q, C, S = [], [], []
    for vid, t, comp in qs:
        v = vehs.get(vid)
        if v is None or any(c not in geo.col for c in comp) or F.un_solo_ramal(comp, geo.ramal):
            continue
        if vid not in coches:
            coches[vid] = V.Coche(geo, v.ts, v.lat, v.lon, ruido)
        co = coches[vid]
        e = co.estado(t)
        j = e["j"]
        if j < 0 or t - e["ts_j"] > MAX_EDAD_S:
            continue
        cols = [geo.col[c] for c in comp]
        rams = [geo.ramal[c] for c in comp]
        q = dict(day=day, line=ln, vid=vid, t=t, ts_j=e["ts_j"], ncand=len(comp),
                 todos_origen=geo.origen[comp[0]] if len({geo.origen[c] for c in comp}) == 1 else "",
                 **{k: e[k] for k in ("sal_cab", "sal_ts", "sal_cerca_ts", "esp_cab", "cab", "ant_ramal", "ant_origen", "ant_fin",
                                      "ant_cerca_ts")})
        # prior causal token de la salida (etapa 1) y su ramal revelado
        tok = np.full(len(comp), np.nan)
        q.update(tok_D=-1, rev1_ramal="")
        if e["sal_cab"] in geo.multi:
            ev = next((x for x in evs.get(vid, []) if x["cab"] == e["sal_cab"] and abs(x["det_ts"] - e["sal_ts"]) < 1), None)
            if ev is not None:
                D = max(d for d in F.D_TOKEN if ev["det_ts"] + d <= t)
                p = ev["token"].get(D)
                if p is not None:
                    pr = dict(zip(ev["ramales"], np.asarray(p, float)))
                    cnt = {r: rams.count(r) for r in rams}
                    tok = np.array([pr.get(r, np.nan) / cnt[r] for r in rams])
                    q["tok_D"] = D
                if ev["reveal_ramal"] and np.isfinite(ev["reveal_ts"]) and ev["reveal_ts"] <= t:
                    q["rev1_ramal"] = ev["reveal_ramal"]
        Sd = np.full(len(comp), np.nan)
        if np.isfinite(e["sal_ts"]):
            Sd, n, r = co.evidencia(j, e["sal_ts"], cols)
            q.update(n_dep=n, rev_dep=r)
        else:
            q.update(n_dep=0, rev_dep="")
        SH = {}
        for H in HS:
            SH[H], n, r = co.evidencia(j, t - H, cols)
            q[f"n_{H}"] = n
            q[f"rev_{H}"] = r
        lab = -3
        if fit:
            sid = v.true_shape(e["ts_j"])
            lab = -2 if sid is None else (comp.index(sid) if sid in comp else -1)
        q["label"] = lab
        qid = len(Q)
        Q.append(q)
        for n_, c in enumerate(comp):
            C.append(dict(qid=qid, k=n_, sid=c, ramal=rams[n_], origen=geo.origen[c], freq=float(freq.get(c, 0)), tok_p=tok[n_],
                          S_dep=Sd[n_], **{f"S_{H}": SH[H][n_] for H in HS}))
    if fit:
        # salidas de cabeceras multi-ramal: viaje anterior en vivo (estado a det_ts) y ex post; etiqueta ex post de la salida
        for vid, v in vehs.items():
            if len(v.ts) < 2:
                continue
            co = coches.get(vid) or V.Coche(geo, v.ts, v.lat, v.lon, ruido)
            for (kc, i, jn) in co.sal:
                cab = geo.cabs[kc]
                if cab not in geo.multi:
                    continue
                det = float(co.ts[i])
                sid = v.true_shape(det)
                if sid is None or sid not in geo.ramal or geo.origen[sid] != cab:
                    continue
                e = co.estado(det)
                ps, pfin = anterior_expost(v, det)
                S.append(dict(day=day, line=ln, vid=vid, cab=cab, det_ts=det, cerca_ts=float(co.ts[jn]), label=geo.ramal[sid],
                              ant_ramal=e["ant_ramal"], ant_origen=e["ant_origen"], ant_fin=e["ant_fin"],
                              ant_cerca_ts=e["ant_cerca_ts"],
                              xp_ramal=geo.ramal.get(ps) if ps else None, xp_origen=geo.origen.get(ps) if ps else None,
                              xp_fin=pfin))
    return Q, C, S


def grab_terminada(day):
    f = GRAB_FIT / f"{day}_v0.log"
    return f.exists() and "identificador" in f.read_text(encoding="utf-8", errors="ignore")


def tarea(a):
    day, out, esperar = a[:3]
    cfg = a[3] if len(a) > 3 else {}
    out = Path(out)
    if (out / f"{day}.q.parquet").exists():
        return day, 0, 0.0
    while esperar and day not in MEDICION and not grab_terminada(day):
        time.sleep(30)
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass
    t0 = time.time()
    fit = day not in MEDICION and not cfg.get("medicion")
    lines = lineas_multi()
    qs = consultas_fit(day, lines) if fit else consultas_medicion(day, lines, cfg)
    per, shapes = leer(day, set(qs), fit, cfg)
    print(f"{day}: lectura {time.time() - t0:.0f}s", flush=True)
    ruido, _ = F.cargar_ajuste()
    freq = CA.freq_fit()
    evs_all = CA.eventos_dia(day)
    Q, C, S = [], [], []
    for ln in sorted(qs):
        evs = {vid: x for (L, vid), x in evs_all.items() if L == ln}
        q, c, s = procesar_linea(day, ln, per.get(ln, {}), qs[ln], evs, freq.get(ln, {}), ruido, fit, shapes.indices(ln),
                                 cfg.get("export"))
        base = sum(1 for _ in Q)
        for x in c:
            x["qid"] += base
        Q += q; C += c; S += s
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(C).to_parquet(out / f"{day}.c.parquet")
    if fit:
        pd.DataFrame(S).to_parquet(out / f"{day}.sal.parquet")
    pd.DataFrame(Q).to_parquet(out / f"{day}.q.tmp")
    (out / f"{day}.q.tmp").replace(out / f"{day}.q.parquet")
    return day, len(Q), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--esperar", action="store_true", help="dias fit: esperar a que termine su red.grabacion")
    ap.add_argument("--medicion", action="store_true", help="los dias dados son de medicion (aunque no esten en MEDICION)")
    ap.add_argument("--e1", default="", help="filas de la capa 1 (replay_e1); por defecto CA.E1 (G1)")
    ap.add_argument("--grabs", default="", help="carpetas con {dia}_v0.parquet de red.grabacion, separadas por coma")
    ap.add_argument("--export", default="", help="lines/ del export; por defecto G1")
    ap.add_argument("--shapes-dir", default="", help="line_shapes para la etiqueta geo3 (con --cache)")
    ap.add_argument("--cache", default="", help="cache de dias parseados (v2_10d/cache_dias.py)")
    ap.add_argument("--geom", default="", help="con --cache: subcarpeta de la cache")
    a = ap.parse_args()
    cfg = {k: v for k, v in dict(medicion=a.medicion, e1=a.e1, grabs=a.grabs.split(",") if a.grabs else None, export=a.export,
                                 shapes_dir=a.shapes_dir, cache=a.cache, geom=a.geom).items() if v}
    if a.cache and not a.shapes_dir:
        ap.error("--cache requiere --shapes-dir (los mismos recorridos con que se parseo)")
    with ProcessPoolExecutor(a.workers) as ex:
        for day, n, el in ex.map(tarea, [(d, a.out, a.esperar, cfg) for d in a.days.split(",")]):
            print("hecho", day, n, f"{el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
