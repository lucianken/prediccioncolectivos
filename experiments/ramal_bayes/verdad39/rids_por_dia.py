"""Paso 1 del chequeo: route_id de la 39 que aparecen cada dia en el cache de pings de verdad_39 (extraer.py).
Por dia: rango de route_id (sin outliers), el bloque de 12 consecutivos que mas pings cubre, los bloques del CALENDARIO de
construir.py para ese dia y cuantos pings caen en cada uno. Correr desde 'prediccion colectivos':
  python experiments/ramal_bayes/verdad39/rids_por_dia.py <cache>  -> rids_por_dia.csv y rids_por_dia.txt aca."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from experiments.prior_ramal_cabecera.verdad_39.construir import CALENDARIO

BASES = sorted(set(b for _, _, b in CALENDARIO))


def main(cache):
    rows, txt = [], []
    for f in sorted(Path(cache).glob('*.pings.parquet')):
        day = f.name[:10]
        x = pd.read_parquet(f, columns=['ts', 'route_id', 'trip_k'])
        rid = pd.to_numeric(x.route_id, errors='coerce').fillna(0).astype(int)
        vc = rid[rid > 0].value_counts().sort_index()
        n = int(vc.sum())
        cal = [b for a, z, b in CALENDARIO if a <= day <= z]
        # mejor ventana de 12 consecutivos
        best, bb = -1, None
        for b0 in vc.index:
            c = int(vc[(vc.index >= b0) & (vc.index <= b0 + 11)].sum())
            if c > best:
                best, bb = c, b0
        # minimo id "fuerte" (>= 0.2% de los pings) para ubicar el bloque por su offset 0
        fuerte = vc[vc >= max(5, 0.002 * n)]
        por_base = {b: int(vc[(vc.index >= b) & (vc.index <= b + 11)].sum()) for b in BASES}
        en = {b: c for b, c in por_base.items() if c > 0}
        cubre_cal = int(sum(vc[(vc.index >= b) & (vc.index <= b + 11)].sum() for b in set(cal))) if cal else 0
        # union de los bloques del calendario (sin doble conteo)
        mask = np.zeros(len(vc), bool)
        for b in cal:
            mask |= (vc.index >= b) & (vc.index <= b + 11)
        cubre_cal = int(vc[mask].sum())
        rows.append(dict(day=day, n_rid=n, cal='+'.join(map(str, cal)), min_fuerte=int(fuerte.index.min()) if len(fuerte) else -1,
                         max_fuerte=int(fuerte.index.max()) if len(fuerte) else -1, mejor12=bb, frac_mejor12=best / n if n else np.nan,
                         frac_cal=cubre_cal / n if n else np.nan, fuera_cal=n - cubre_cal,
                         ids_fuertes=' '.join(map(str, fuerte.index.tolist()))))
        txt.append(f"{day} n={n} cal={cal} mejor12={bb} ({best / max(n, 1):.4f}) fuera_cal={n - cubre_cal} | "
                   + ' '.join(f'{i}:{c}' for i, c in vc.items()))
    d = pd.DataFrame(rows)
    d.to_csv(HERE / 'rids_por_dia.csv', index=False)
    open(HERE / 'rids_por_dia.txt', 'w', encoding='utf8').write('\n'.join(txt) + '\n')
    print(d.to_string())


if __name__ == '__main__':
    main(sys.argv[1])
