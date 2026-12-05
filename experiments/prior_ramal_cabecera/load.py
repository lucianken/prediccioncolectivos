"""Carga de viajes ex post (v4 trips) de las 8 lineas multi-ramal -> parquet con ramal/sentido/origen.
Ramal y origen salen de los recorridos G1 (o `--shapes-dir`)."""
import json, glob, re, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
LINES = ['39', '42', '50', '106', '107', '132', '151', '168']

def _shapes_dir():
    """Recorridos para nombrar ramal y cabecera de los viajes de data/ml/v4/daily: `--shapes-dir <carpeta>`; por defecto G1
    (proyectoconsola 89bdc9c, la geometria con que se segmentaron esos dias; prediccion/replay/geometria.py)."""
    if '--shapes-dir' in sys.argv:
        return Path(sys.argv[sys.argv.index('--shapes-dir') + 1])
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from prediccion.replay import geometria
    return geometria.g1_dir()


def shape_table():
    rows = []; sh = _shapes_dir()
    for l in LINES:
        d = json.load(open(sh / f'{l}.json', encoding='utf8'))
        for x in d['ramales']:
            nm = x['name']; tail = nm.split(':', 1)[1].strip()
            origin = re.split(r'\s*→', tail)[0].strip()
            rows.append(dict(line=l, shape_id=str(x['shapeId']), ramal=x['shortName'].replace(' ', ''), origin=origin))
    return pd.DataFrame(rows)
if __name__ == '__main__':
    st = shape_table(); fr = []
    for f in sorted(glob.glob(str(ROOT / 'data/ml/v4/daily/*.trips.parquet'))):
        d = Path(f).name[:10]
        x = pd.read_parquet(f); x = x[x.line.isin(LINES)].copy(); x['day'] = d; fr.append(x)
    x = pd.concat(fr); x['shape_id'] = x.shape_id.astype(str)
    x = x.merge(st, on=['line', 'shape_id'], how='inner')
    x.to_parquet(Path(__file__).parent / 'trips8.parquet')
    print(len(x), x.day.min(), x.day.max())
    print(st.to_string())
    print(x.groupby(['line', 'ramal', 'direction_id', 'origin']).size().to_string())
    print(x.groupby('line').start_unknown.mean())
