"""Distancia de cada ping de cada salida a cada ramal de su cabecera (insumo del posterior blando).

Para cada salida de la etapa 1 (`data/ml/replay/prior/etapa1/eventos/{dia}.eventos.parquet`, detector y etiqueta de
`experiments/prior_ramal_cabecera/causal/eventos.py`) toma los pings del propio coche desde det_ts (ping de deteccion incluido)
hasta det_ts + TMAX o la siguiente salida del coche (igual que la revelacion dura) y, por ramal r de la cabecera, guarda
  d_dir = min sobre los shapes de r con origen en la cabecera de `bayes.dist_shape` (con sentido de marcha; inf = contramano)
  d_pl  = lo mismo sin sentido.
Geometria G1: export `data/ml/export/path_v4_l1_s1` (la misma de la etapa 1, `eventos.LineGeo`).
Salida: {OUT}/{dia}.parquet con columnas ev (fila del eventos del dia), k, t (s desde det_ts), r (indice en `ramales` de la cabecera,
orden de meta.json), d_dir, d_pl. Correr desde 'prediccion colectivos' (Python313, PYTHONPATH=.):
  python experiments/ramal_bayes/pings.py --workers 4
"""
from __future__ import annotations
import argparse, glob, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "experiments/prior_ramal_cabecera/causal"))
import eventos as EV                                    # noqa: E402
from experiments.ramal_bayes import bayes as B          # noqa: E402

ETAPA1 = ROOT / "data/ml/replay/prior/etapa1"
OUT = ROOT / "data/ml/ramal_bayes/pings"
TMAX = 2400.0
GEO = {}


class CabGeo:
    """Shapes de cada cabecera multi-ramal de la linea, con rumbo (bayes.ShapeDir), en el mismo xy que eventos.LineGeo."""

    def __init__(self, line):
        g = EV.LineGeo(line)
        g.trees = None
        d = json.load(open(EV.EXPORT / f"{line}.json", encoding="utf8"))
        self.g = g
        self.cab = {}
        for o, c in g.cab.items():
            shp = {}
            for i in c["shapes"]:
                p = np.asarray(d["shapes"][i]["points"], float).reshape(-1, 2)
                shp.setdefault(g.ramal[i], []).append(B.ShapeDir(g.xy(p[:, 0], p[:, 1])))
            self.cab[o] = [shp[r] for r in c["ramales"]]


def day_pings(day, ev, data_dir):
    from red.label_map import load_label_line_data, resolve_label_line_index
    from prediccion.v2.day import read_day
    lines = sorted(ev.line.unique())
    li = resolve_label_line_index(load_label_line_data(str(ROOT / "LABEL_LINE_MAP.json")), on_date=day)
    lm = {s: v["line"] for s, v in li.items()}
    vehicles, _, _ = read_day(Path(data_dir) / f"{day}.ndjson.gz", lm, set(lines), None, 30, False)
    ev = ev.copy()
    ev["vid"] = ev.vid.astype(str)
    out = []
    vmap = {str(k): v for k, v in vehicles.items()}
    for (L, vid), e in ev.groupby(["line", "vid"]):
        rec = vmap.get(vid)
        if rec is None or len(rec["obs"]) < 2:
            continue
        if L not in GEO:
            GEO[L] = CabGeo(L)
        G = GEO[L]
        a = np.array([(o[0], o[1], o[2]) for o in rec["obs"]], float)
        ts = a[:, 0]; xy = G.g.xy(a[:, 1], a[:, 2]); rb = B.rumbos(ts, xy)
        e = e.sort_values("det_ts")
        starts = np.searchsorted(ts, e.det_ts.values)
        for n, (evi, row) in enumerate(e.iterrows()):
            i = int(starts[n])
            if not row.keep or i >= len(ts) or ts[i] != row.det_ts:
                continue
            end = int(starts[n + 1]) if n + 1 < len(e) else len(ts)
            hi = min(int(np.searchsorted(ts, row.det_ts + TMAX, side="right")), end)
            if hi <= i:
                continue
            sl = slice(i, hi)
            for r, shapes in enumerate(G.cab[row.cab]):
                dd = np.min([B.dist_shape(s, xy[sl], rb[sl]) for s in shapes], axis=0)
                dp = np.min([s.tree.query(xy[sl])[0] for s in shapes], axis=0)
                k = np.arange(hi - i)
                out.append(pd.DataFrame(dict(ev=np.full(len(k), evi, np.int32), k=k.astype(np.int16), t=(ts[sl] - row.det_ts).astype(np.float32),
                                             r=np.full(len(k), r, np.int8), d_dir=dd.astype(np.float32), d_pl=dp.astype(np.float32))))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["ev", "k", "t", "r", "d_dir", "d_pl"])


def work(a):
    day, data_dir, out, groups = a
    f = Path(out) / f"{day}.parquet"
    if f.exists():
        return day, 0, 0.0
    if not (Path(data_dir) / f"{day}.ndjson.gz").exists():
        return day, -1, 0.0
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)  # BELOW_NORMAL
    except Exception:
        pass
    t0 = time.time()
    ev = pd.read_parquet(ETAPA1 / "eventos" / f"{day}.eventos.parquet")
    ev["keep"] = (ev.line + "|" + ev.cab).isin(groups)
    df = day_pings(day, ev, data_dir)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_parquet(f.with_suffix(".tmp"))
    f.with_suffix(".tmp").replace(f)
    return day, len(df), time.time() - t0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--data-dir", default="//192.168.0.18/buffer/grabaciones")
    a = ap.parse_args()
    groups = set(json.load(open(ETAPA1 / "meta.json")))
    days = a.days.split(",") if a.days else sorted(Path(p).name[:10] for p in glob.glob(str(ETAPA1 / "eventos/*.eventos.parquet")))
    with ProcessPoolExecutor(a.workers) as ex:
        for day, n, el in ex.map(work, [(d, a.data_dir, a.out, groups) for d in days]):
            print(day, "sin grabacion" if n < 0 else n, f"{el:.0f}s", flush=True)
    print("FIN", flush=True)
