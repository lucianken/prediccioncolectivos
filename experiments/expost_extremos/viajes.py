"""Extrae los viajes (geo2) de los días con sus pings y route_id. Insumo de `evaluar.py`.
Recorridos: los de produccion (proyectoconsola/data/line_shapes, solo lectura) en la segmentación. `red` se importa del worktree
`bondi-expost-extremos` (rama expost-extremos), por sys.path; se registra la versión.
Misma receta que `prior_ramal_cabecera/verdad_39/acuerdo_12.py`: read_day con carry del día anterior, segment_vehicles geo2.
Salida: data/ml/expost_extremos/pings/{tag}/{dia}.pkl (fuera de git): lista de viajes {line, vehicle_id, t_ini, t_fin, ts, lats, lons, rid, rid_prev, gap_prev_s}.
  python -m experiments.expost_extremos.viajes --tag oct7 [--lines 39] [--workers 4] dia ...   (PYTHONPATH=.; Python313)
Reanudable por día."""
import argparse
import ctypes
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RED_WT = ROOT.parent / "bondi-expost-extremos" / "red" / "python"
sys.path.insert(0, str(RED_WT))
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import red  # noqa: E402
from red.label_map import load_label_line_data, resolve_label_line_index  # noqa: E402

from prediccion.v2.day import make_carry, read_day, segment_vehicles  # noqa: E402
from prediccion.v2.shapes import LineShapes  # noqa: E402

DATA = Path("Z:/grabaciones")
SHAPES_DIR = ROOT.parent / "proyectoconsola" / "data" / "line_shapes"
OUT = ROOT / "data/ml/expost_extremos/pings"


def red_version() -> str:
    assert Path(red.__file__).resolve().is_relative_to(RED_WT.parent), red.__file__
    return f"{red.__version__} (worktree bondi-expost-extremos, expost-extremos)"


def viajes(veh, li, shapes, lines):
    """Viajes geo2 de las líneas pedidas, con sus pings (para reevaluar el ex post sin releer el día)."""
    out = []
    trips = [t for t in segment_vehicles(veh, li, shapes, "geo2") if t.points and t.line_number in lines]
    trips.sort(key=lambda t: (t.vehicle_id, t.start_time))
    rid_by_veh = {}
    prev_end = {}
    for tr in trips:
        vid = tr.vehicle_id
        if vid not in rid_by_veh:
            rid_by_veh[vid] = {o[0]: o[10] for o in veh[vid]["obs"]}
        rids = rid_by_veh[vid]
        ts = np.array([int(p.ts) for p in tr.points], dtype=np.int64)
        pr = [rids.get(int(t), "") for t in ts]
        prev = prev_end.get(vid)
        out.append(dict(
            line=tr.line_number, vehicle_id=vid, t_ini=int(ts[0]), t_fin=int(ts[-1]), ts=ts,
            lats=np.fromiter((p.lat for p in tr.points), dtype=np.float64, count=len(ts)),
            lons=np.fromiter((p.lon for p in tr.points), dtype=np.float64, count=len(ts)),
            rid=pr, rid_prev=prev[0] if prev else "", gap_prev_s=(int(ts[0]) - prev[1]) if prev else -1))
        prev_end[vid] = (next((r for r in reversed(pr) if r), ""), int(ts[-1]))
    return out


def tramo(args):
    days, tag, only = args
    try:
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass
    out = OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    shapes = LineShapes(SHAPES_DIR)
    avail = set(shapes.available_lines())
    label_data = load_label_line_data(str(ROOT / "LABEL_LINE_MAP.json"))
    todos = sorted(f.name[:10] for f in DATA.glob("*.ndjson.gz"))
    carry, carry_day = None, None
    for day in days:
        f = out / f"{day}.pkl"
        if f.exists():
            carry = None
            continue
        t0 = time.time()
        li = resolve_label_line_index(label_data, on_date=day)
        lines = ({v["line"] for v in li.values()} & avail) if not only else set(only)
        lm = {s: v["line"] for s, v in li.items()}
        prev = str((pd.Timestamp(day) - pd.Timedelta(days=1)).date())
        if carry_day != prev and prev in todos:
            try:
                lp = resolve_label_line_index(label_data, on_date=prev)
                vp, _, _ = read_day(DATA / f"{prev}.ndjson.gz", {s: v["line"] for s, v in lp.items()}, lines, None, 30, False)
                carry, carry_day = make_carry(vp, prev, sorted(lines), None), prev
            except EOFError:
                carry = None
        try:
            veh, _, _ = read_day(DATA / f"{day}.ndjson.gz", lm, lines, carry if carry_day == prev else None, 30, False)
        except EOFError:
            print(day, "OMITIDO: gzip truncado", flush=True)
            carry = None
            continue
        v = viajes(veh, li, shapes, lines)
        with open(f, "wb") as fh:
            pickle.dump(v, fh, protocol=5)
        carry, carry_day = make_carry(veh, day, sorted(lines), None), day
        print(day, f"{len(v)} viajes {time.time() - t0:.0f}s", flush=True)
    return len(days)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--lines", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("days", nargs="+")
    a = ap.parse_args()
    print("red", red_version(), flush=True)
    k = max(1, min(a.workers, len(a.days)))
    n = -(-len(a.days) // k)
    tr = [(a.days[i:i + n], a.tag, a.lines) for i in range(0, len(a.days), n)]
    with ProcessPoolExecutor(len(tr)) as ex:
        for r in ex.map(tramo, tr):
            print("tramo hecho", r, flush=True)


if __name__ == "__main__":
    main()
