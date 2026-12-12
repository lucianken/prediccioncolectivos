"""`replay_e1` (experiments/servicio_recorrido/metricas_v2) con las paradas fijadas a las de una corrida anterior.

`core.prepare_stops` muestrea 40 paradas por línea estratificando compartidas / exclusivas; agregar recorridos propios cambia
esa clasificación y con ella la muestra. Para comparar antes / después en las mismas paradas, acá se toman todas las paradas de
la línea con los recorridos nuevos y se dejan solo las que usó la corrida de referencia (`--ref`, mismas filas por día y línea).
Corre en un solo proceso (el parche no pasa a procesos hijos): lanzar varios procesos en paralelo, uno por línea.
  python -m experiments.fraccionados.relevamiento.replay_fijo --ref data/ml/replay/metricas_v2/e1_g1p_10d -- <args de replay_e1>
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from prediccion.replay import core


def main():
    i = sys.argv.index("--")
    ref = Path(sys.argv[sys.argv.index("--ref") + 1])
    args = sys.argv[i + 1:]
    original = core.prepare_stops

    def fijas(bundle, line, shapes_dir, per_line=40, seed=0):
        fs = sorted(ref.glob(f"*_{line}.parquet"))
        ids = set()
        for f in fs:
            ids |= set(pd.read_parquet(f, columns=["stop_id"]).stop_id.unique())
        todas = original(bundle, line, shapes_dir, per_line=100000, seed=seed)
        out = [s for s in todas if s.id in ids]
        faltan = ids - {s.id for s in out}
        if faltan:
            print(f"{line}: {len(faltan)} paradas de la referencia no están: {sorted(faltan)[:5]}", flush=True)
        return out

    core.prepare_stops = fijas
    from experiments.servicio_recorrido.metricas_v2 import replay_e1
    sys.argv = [sys.argv[0], *args, "--workers", "1"]
    return replay_e1.main()


if __name__ == "__main__":
    sys.exit(main())
