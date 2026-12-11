"""Etiqueta ex post (geo2 + geo3) de la linea 39 con 6 y con 12 recorridos, para medir su acuerdo con verdad_39.

6  = 39A/B/C ida y vuelta de la rama `recorridos-39DEF` de proyectoconsola (worktree proyectoconsola-39def, 632dee3) sin los
     fraccionados (misma geometria A/B/C que usa la etiqueta de verdad_39.parquet).
12 = los 12 de esa rama: A/B/C + propio_39D/E/F ida y vuelta (Plaza Constitucion - Chacarita).
Misma receta que extraer.py (read_day con carry del dia anterior, segment_vehicles geo2, geometry_for_trip geo3); la
segmentacion se corre con cada juego de recorridos. Escribe un viaje por fila en
data/ml/verdad_39_12/{6,12}/{dia}.parquet: vehicle_id, t_ini, t_fin, n_pings, shape_id ('' sin recorrido). Reanudable.
  python experiments/prior_ramal_cabecera/verdad_39/acuerdo_12.py [--workers 4] [dia ...]
  python experiments/prior_ramal_cabecera/verdad_39/acuerdo_12.py --tabla   (acuerdo con verdad_39 -> acuerdo_12_out.txt)
Emparejamiento con verdad_39: mismo coche, mismo t_ini y t_fin (viajes del mismo segmentador geo2); los que no empatan se cuentan.
Solo dias de verdad_39 (<= 2026-11-10)."""
import argparse
import ctypes
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from prediccion.v2.day import geometry_for_trip, make_carry, read_day, segment_vehicles  # noqa: E402
from prediccion.v2.shapes import LineShapes  # noqa: E402
from red.label_map import load_label_line_data, resolve_label_line_index  # noqa: E402

DATA = Path('Z:/grabaciones')
WT = ROOT.parent / 'proyectoconsola-39def/data/line_shapes'
OUT = ROOT / 'data/ml/verdad_39_12'
FRAC = ('propio_39D', 'propio_39E', 'propio_39F')


def shapes_dirs():
    d6 = OUT / 'shapes6'
    d6.mkdir(parents=True, exist_ok=True)
    j = json.loads((WT / '39.json').read_text(encoding='utf-8'))
    j['ramales'] = [r for r in j['ramales'] if not str(r['shapeId']).startswith(FRAC)]
    assert len(j['ramales']) == 6
    (d6 / '39.json').write_text(json.dumps(j, ensure_ascii=False), encoding='utf-8')
    return {'6': d6, '12': WT}


def leer(day, lm, carry):
    veh, _, _ = read_day(DATA / f'{day}.ndjson.gz', lm, {'39'}, carry, 30, False)
    return veh


def viajes(veh, li, shapes):
    idx = shapes.indices('39')
    rows = []
    for tr in sorted(segment_vehicles(veh, li, shapes, 'geo2'), key=lambda t: (t.vehicle_id, t.start_time)):
        if tr.line_number != '39' or not tr.points:
            continue
        g = geometry_for_trip(tr, idx, assign='geo3')
        ok = bool(g) and int(g['valid'].sum()) >= 2
        rows.append((tr.vehicle_id, int(tr.points[0].ts), int(tr.points[-1].ts), len(tr.points), str(g['shape_id']) if ok else ''))
    return pd.DataFrame(rows, columns=['vehicle_id', 't_ini', 't_fin', 'n_pings', 'shape_id'])


def tramo(days):
    try:
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass
    dirs = shapes_dirs()
    shapes = {k: LineShapes(v) for k, v in dirs.items()}
    label_data = load_label_line_data(str(ROOT / 'LABEL_LINE_MAP.json'))
    todos = sorted(f.name[:10] for f in DATA.glob('*.ndjson.gz'))
    carry, carry_day = None, None
    for day in days:
        if all((OUT / k / f'{day}.parquet').exists() for k in shapes):
            carry = None
            continue
        t0 = time.time()
        li = resolve_label_line_index(label_data, on_date=day)
        lm = {s: v['line'] for s, v in li.items()}
        prev = str((pd.Timestamp(day) - pd.Timedelta(days=1)).date())
        if carry_day != prev and prev in todos:   # primer dia del tramo: carry del dia anterior, como en la corrida secuencial
            try:
                lp = resolve_label_line_index(label_data, on_date=prev)
                vp = leer(prev, {s: v['line'] for s, v in lp.items()}, None)
                carry, carry_day = make_carry(vp, prev, ['39'], None), prev
            except EOFError:
                carry = None
        try:
            veh = leer(day, lm, carry if carry_day == prev else None)
        except EOFError:
            print(day, 'OMITIDO: gzip truncado', flush=True)
            carry = None
            continue
        for k, sh in shapes.items():
            (OUT / k).mkdir(parents=True, exist_ok=True)
            v = viajes(veh, li, sh)
            v.to_parquet(OUT / k / f'{day}.parquet', index=False)
        carry, carry_day = make_carry(veh, day, ['39'], None), day
        print(day, f'{time.time() - t0:.0f}s', flush=True)
    return len(days)


CORTO = {'382202': '39A', '382203': '39A', '382208': '39B', '382209': '39B', '382210': '39C', '382211': '39C'}
CORTO.update({f'propio_39{r}_{s}': f'39{r}' for r in 'DEF' for s in ('ida', 'vuelta')})
BASE = {'39A': 'A', '39B': 'B', '39C': 'C', '39D': 'A', '39E': 'B', '39F': 'C'}


def tabla():
    v = pd.read_parquet(HERE / 'verdad_39.parquet')
    out = []

    def P(*a):
        out.append(' '.join(str(x) for x in a)); print(*a, flush=True)
    for k in ('6', '12'):
        n = pd.concat([pd.read_parquet(f).assign(day=f.stem) for f in sorted((OUT / k).glob('*.parquet'))])
        j = v.merge(n.rename(columns={'shape_id': f'sh{k}', 'n_pings': f'np{k}'}), on=['day', 'vehicle_id', 't_ini', 't_fin'], how='left')
        v[f'sh{k}'] = j[f'sh{k}'].to_numpy()
        P(f'recorridos {k}: viajes nuevos {len(n)}; viajes de verdad_39 sin par (coche, t_ini, t_fin) {int(j[f"sh{k}"].isna().sum())} de {len(v)}')
    m = v.sh6.notna() & (v.sh6 != '')
    P('6 recorridos contra pipe_shape_id de verdad_39 (misma receta, geometria A/B/C de la rama):',
      f'{(v.sh6[m] == v.pipe_shape_id[m]).mean():.4f} iguales de {int(m.sum())}')
    u = v[v.usable & v.sh6.notna() & v.sh12.notna()].copy()
    u['r6'] = u.sh6.map(CORTO).map(BASE)
    u['c12'] = u.sh12.map(CORTO)
    u['r12'] = u.c12.map(BASE)
    for nombre, w in (('todos', u), ('mapa de foto', u[u.mapa_fuente == 'foto']), ('mapa inferido', u[u.mapa_fuente == 'inferido'])):
        P(f'\n## {nombre}: n {len(w)}')
        P(f'ramal base (D/E/F como A/B/C): acuerdo 6 rec {(w.r6 == w.ramal).mean():.4f} | 12 rec {(w.r12 == w.ramal).mean():.4f}')
        for R in 'ABC':
            a = w[w.ramal == R]
            P(f'  CS={R} (n {len(a)}): 6 rec {(a.r6 == R).mean():.4f} | 12 rec {(a.r12 == R).mean():.4f};'
              f' de los ex post={R}, CS coincide: 6 rec {(w[w.r6 == R].ramal == R).mean():.4f} | 12 rec {(w[w.r12 == R].ramal == R).mean():.4f}')
        P(f'ramal con fraccionados (39A-39F, solo 12 rec): acuerdo {(w.c12 == w.ramal_cs).mean():.4f}')
        for R in ('39A', '39B', '39C', '39D', '39E', '39F'):
            a = w[w.ramal_cs == R]
            P(f'  CS={R} (n {len(a)}): 12 rec acierta {(a.c12 == R).mean():.4f}; ex post={R}: n {int((w.c12 == R).sum())}, CS coincide '
              f'{(w[w.c12 == R].ramal_cs == R).mean() if (w.c12 == R).any() else float("nan"):.4f}')
        P('matriz 12 rec (filas CS, columnas ex post):')
        P(pd.crosstab(w.ramal_cs, w.c12).to_string())
    (HERE / 'acuerdo_12_out.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--tabla', action='store_true')
    ap.add_argument('days', nargs='*')
    a = ap.parse_args()
    if a.tabla:
        return tabla()
    v39 = pd.read_parquet(HERE / 'verdad_39.parquet', columns=['day'])
    days = a.days or sorted(v39.day.unique())
    days = [d for d in days if d <= '2026-11-10']
    k = max(1, min(a.workers, len(days)))
    n = -(-len(days) // k)
    tramos = [days[i:i + n] for i in range(0, len(days), n)]
    with ProcessPoolExecutor(len(tramos)) as ex:
        for r in ex.map(tramo, tramos):
            print('tramo hecho', r, flush=True)


if __name__ == '__main__':
    main()
