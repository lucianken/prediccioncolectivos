"""Constantes y rutas del par declarado. La lista de pares es un dato (hoy uno solo); el codigo no tiene nada propio de 61/62
salvo esta lista y los dias."""
from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
DATA = ROOT / "data/ml/ramal_bayes/v2/par_61_62"
DATA_UNIDAD = ROOT / "data/ml/ramal_bayes/v2/unidad_61_62"
PARES = [("61", "62")]                     # pares declarados: el coche (patente) se une entre las lineas del par
PAR = PARES[0]
FIT = ("2026-07-20", "2026-07-23", "2026-07-28", "2026-07-31", "2026-08-03", "2026-08-06", "2026-08-09", "2026-08-12",
       "2026-08-30", "2026-09-01", "2026-09-02", "2026-09-12", "2026-09-13", "2026-09-14")
MEDICION_10D = ("2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-09",
                "2026-10-10", "2026-10-12")   # los 10 dias de ../../v2_10d


def archivo(nombre: str, day: str) -> Path:
    """filas_/estados_ del dia: los de ../unidad_61_62 si existen, si no los de este modulo."""
    f = DATA_UNIDAD / f"{nombre}_{day}.parquet"
    return f if f.exists() else DATA / f"{nombre}_{day}.parquet"
