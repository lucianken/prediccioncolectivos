"""(Tambien para los dias de medicion: pasar los dias como argumentos.) Estados (linea, zona, viaje anterior, hora -> recorrido ex post) por patente en los dias fit, cada 10 min.
  python -m experiments.ramal_bayes.v2.unidad_61_62.estados_fit"""
from __future__ import annotations
import sys
from experiments.ramal_bayes.v2.unidad_61_62 import comun as K


def main():
    from prediccion.replay import core
    K.DATA.mkdir(parents=True, exist_ok=True)
    for day in (sys.argv[1:] or K.FIT):
        f = K.DATA / f"estados_{day}.parquet"
        if f.exists():
            continue
        vehs, lin = K.cargar_dia(day)
        e = K.estados(vehs, lin, core.instants_for_day(day, step_min=10))
        e.to_parquet(f)
        print(day, len(vehs), len(e), flush=True)


if __name__ == "__main__":
    sys.exit(main())
