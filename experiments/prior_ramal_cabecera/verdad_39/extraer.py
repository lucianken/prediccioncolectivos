"""Paso 1: pings de la linea 39 por dia, con route_id por ping y el viaje/shape del pipeline (geo2 + geo3, como v4).
Linea: solo por sufijo del label (LABEL_LINE_MAP a la fecha). Solo dias <= 2026-11-10 (los posteriores son hold-out).
Correr desde 'prediccion colectivos', un solo proceso: python experiments/prior_ramal_cabecera/verdad_39/extraer.py <cache> [dia ...]
Escribe <cache>/<dia>.pings.parquet; reanudable (saltea los dias ya hechos)."""
import sys, time, ctypes
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from prediccion.v2.day import geometry_for_trip, make_carry, read_day, segment_vehicles
from prediccion.v2.shapes import LineShapes
from red.label_map import load_label_line_data, resolve_label_line_index

DATA = Path('//192.168.0.18/buffer/grabaciones')
LAST_DAY = '2026-11-10'


def main(cache, days):
    try:
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass
    cache.mkdir(parents=True, exist_ok=True)
    if not days:
        days = sorted(f.name[:10] for f in DATA.glob('*.ndjson.gz'))
    days = [d for d in days if d <= LAST_DAY]
    shapes = LineShapes(ROOT.parent / 'proyectoconsola/data/line_shapes')
    idx = shapes.indices('39')
    label_data = load_label_line_data(str(ROOT / 'LABEL_LINE_MAP.json'))
    carry, carry_day = None, None
    for day in days:
        out = cache / f'{day}.pings.parquet'
        if out.exists():
            carry = None
            continue
        t0 = time.time()
        li = resolve_label_line_index(label_data, on_date=day)
        lm = {s: v['line'] for s, v in li.items()}
        prev = str((pd.Timestamp(day) - pd.Timedelta(days=1)).date())
        try:
            veh, _, _ = read_day(DATA / f'{day}.ndjson.gz', lm, {'39'}, carry if carry_day == prev else None, 30, False)
        except EOFError:
            print(day, 'OMITIDO: archivo gzip truncado', flush=True)
            carry = None
            continue
        trips = segment_vehicles(veh, li, shapes, 'geo2')
        rows = []
        in_trip = {}
        k = 0
        for tr in sorted(trips, key=lambda t: (t.vehicle_id, t.start_time)):
            if tr.line_number != '39' or not tr.points:
                continue
            g = geometry_for_trip(tr, idx, assign='geo3')
            sid = str(g['shape_id']) if g else ''
            ok = bool(g) and int(g['valid'].sum()) >= 2
            for i, p in enumerate(tr.points):
                in_trip[(tr.vehicle_id, p.ts)] = (k, sid if ok else '', bool(ok and g['valid'][i]),
                                                  float(g['dist'][i]) if ok else np.nan)
            k += 1
        for vid, rec in veh.items():
            carry_ts = rec.get('carry_ts', 0)
            for o in rec['obs']:
                t = in_trip.get((vid, o[0]))
                if t is None and o[0] <= carry_ts:
                    continue
                k_, sid, valid, dist = t if t else (-1, '', False, np.nan)
                rows.append((vid, rec['label'], o[0], o[1], o[2], int(o[5] or 0), o[10], k_, sid, valid, dist))
        x = pd.DataFrame(rows, columns=['vehicle_id', 'label', 'ts', 'lat', 'lon', 'direction_id', 'route_id',
                                        'trip_k', 'pipe_shape_id', 'valid', 'dist_m'])
        tmp = out.with_suffix('.tmp')
        x.to_parquet(tmp, index=False)
        tmp.replace(out)
        carry, carry_day = make_carry(veh, day, ['39'], None), day
        print(day, 'pings', len(x), 'viajes', k, 'rids', x.route_id.nunique(), f'{time.time()-t0:.0f}s', flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2:])
