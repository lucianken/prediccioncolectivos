"""Peso de los ramales faltantes en la capa 1: cota de cuánto del bondi fantasma y del no anunciado de v0 (macro y micro,
2–15 min) está en coches que en ese momento hacen un viaje que no encaja, por clase del relevamiento.

Filas: `data/ml/replay/metricas_v2/e1_g1p_10d` (129 líneas × 10 días, G1 + 34A, v0 = pA). Cada fila (coche, parada, t) se
une al viaje ex post del coche en t (`data/ml/relevamiento/viajes_clase.parquet`, de `analizar.py`): el que contiene t o, si
el coche está entre viajes, el siguiente si arranca en <= 20 min. Masa de fantasma Σ pA (1 − y) y de no anunciado
Σ (1 − pA) y (dentro de V) + pasos fuera de V (no anunciado sobre todos los pasos), por categoría del viaje.
«Techo» = la tasa que quedaría si cargar los recorridos de la categoría llevara a cero su masa (fantasma: se saca su masa
del numerador; no anunciado: ídem), sin cambiar el resto. Es una cota superior: el efecto medido en las líneas de los
candidatos principales (`capa1_linea.py`) dice cuánto de esa cota se realiza.
Salida: salidas/peso.csv (por línea y categoría), salidas/peso_total.csv
Desde 2026-12-14 lee `viajes_clase_reclas.parquet` (de `reclasificar.py`) si existe: suma la categoría ramal_subcargada.
  python "prediccion colectivos/experiments/fraccionados/relevamiento/peso.py" [--workers 8]   (desde la raíz)
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

_PC = Path(__file__).resolve().parents[3]
if str(_PC) not in sys.path:
    sys.path.insert(0, str(_PC))

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
VC0 = ROOT / "data/ml/relevamiento/viajes_clase.parquet"
VC = ROOT / "data/ml/relevamiento/viajes_clase_reclas.parquet"   # de reclasificar.py (desde 2026-12-14)
if not VC.exists():
    VC = VC0
OUT = Path(__file__).resolve().parent / "salidas"
ESPERA_S = 1200.0
CAT = {"": "encaja", "subcargada_ramal": "ramal_subcargada", "subcargada_fraccionado": "ramal_subcargada",
       "candidato_giro": "fraccionado", "candidato_fuera_trazado": "ramal_efectivo",
       "candidato_fuera_variante_local": "variante_local", "correccion_trazado": "correccion_trazado",
       "cambio_set": "cambio_recorrido", "cambio_temporal": "cambio_recorrido", "desvio_obra": "desvio_feria",
       "feria_recurrente": "desvio_feria", "cabecera": "ruido_otros", "esporadico": "ruido_otros", "ruido": "ruido_otros"}


def categoria(clase: pd.Series, motivo: pd.Series) -> pd.Series:
    """Categoría del viaje (`subcargada_*` = ramal faltante en línea subcargada, de `reclasificar.py`)."""
    k = np.where(clase == "candidato", "candidato_" + motivo.replace({"giro": "giro"}), clase)
    return pd.Series(k, index=clase.index).map(CAT).fillna("ruido_otros")


def tarea(f: Path):
    day, ln = f.stem.split("_")
    df = pd.read_parquet(f)
    y = M.verdad(df, C.H40, "excluir", "error")
    inv = df.in_v.to_numpy(bool)
    conj = np.where(inv, C.asignar_conjunto(df.eta0.to_numpy(float)), "")
    tp = df.tp.to_numpy(float)
    cr = np.where(inv, conj, C.asignar_conjunto(tp))
    k = conj == "2-15"
    paso = (cr == "2-15") & (tp <= C.H40)
    pA = df.pA.to_numpy(float)
    ok = k & ~np.isnan(y) & ~np.isnan(pA)
    yy = np.where(ok, y, 0.0)
    p = np.where(ok, pA, 0.0)
    X = pd.DataFrame({"stop_id": df.stop_id.to_numpy(), "vehicle": df.vehicle.astype(str).to_numpy(),
                      "t": df.t.to_numpy(float), "fan_n": p * (1 - yy), "fan_d": p, "noan_n": (1 - p) * yy, "noan_d": yy,
                      "pas_n": np.where(paso, np.where(inv, 1 - np.nan_to_num(pA), 1.0), 0.0), "pas_d": paso.astype(float)})
    X = X[(X.fan_d > 0) | (X.noan_d > 0) | (X.pas_d > 0)]
    V = pd.read_parquet(VC, filters=[("dia", "=", day), ("line", "=", ln)])
    V["vehicle"] = V.vehicle.astype(str)
    V["cat"] = categoria(V.clase.fillna(""), V.motivo.fillna(""))
    X = X.sort_values("t").reset_index(drop=True)
    X["cat"] = "sin_viaje"
    if len(V) and len(X):
        V = V.sort_values("t0")
        a = pd.merge_asof(X[["t", "vehicle"]].reset_index(), V[["vehicle", "t0", "t1", "cat"]], left_on="t", right_on="t0",
                          by="vehicle", direction="backward").set_index("index")
        en = a.t <= a.t1
        X.loc[en[en].index, "cat"] = a.cat[en]
        b = pd.merge_asof(X[["t", "vehicle"]].reset_index(), V[["vehicle", "t0", "cat"]], left_on="t", right_on="t0",
                          by="vehicle", direction="forward").set_index("index")
        esp = (~en) & (b.t0 - b.t <= ESPERA_S)
        X.loc[esp[esp].index, "cat"] = b.cat[esp]
    S = X.groupby(["stop_id", "cat"])[["fan_n", "fan_d", "noan_n", "noan_d", "pas_n", "pas_d"]].sum().reset_index()
    S["line"], S["day"] = ln, day
    return S


def macro(S: pd.DataFrame, n: str, d: str, quitar=None) -> tuple[float, float]:
    """(macro: promedio entre líneas del promedio entre paradas, micro) de Σn/Σd; `quitar`: categorías cuya masa del
    numerador se saca."""
    s = S.copy()
    if quitar:
        s[n] = np.where(s.cat.isin(quitar), 0.0, s[n])
    g = s.groupby(["line", "stop_id"])[[n, d]].sum()
    g = g[g[d] > 0]
    r = (g[n] / g[d]).groupby(level=0).mean()
    return float(r.mean()), float(s[n].sum() / s[d].sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    fs = sorted(E1.glob("*.parquet"))
    with ProcessPoolExecutor(a.workers) as ex:
        S = pd.concat(ex.map(tarea, fs, chunksize=8), ignore_index=True)
    S.to_parquet(ROOT / "data/ml/relevamiento/peso_sumas.parquet", index=False)
    P = S.groupby(["line", "cat"])[["fan_n", "fan_d", "noan_n", "noan_d", "pas_n", "pas_d"]].sum()
    P.to_csv(OUT / "peso.csv")
    filas = []
    base = {m: macro(S, *m) for m in (("fan_n", "fan_d"), ("noan_n", "noan_d"), ("pas_n", "pas_d"))}
    grupos = {"fraccionado": ["fraccionado"], "ramal_efectivo": ["ramal_efectivo"],
              "fraccionado + ramal_efectivo (candidatos)": ["fraccionado", "ramal_efectivo"],
              "ramal_subcargada": ["ramal_subcargada"],
              "fraccionado + ramal_efectivo + ramal_subcargada (faltantes)": ["fraccionado", "ramal_efectivo", "ramal_subcargada"],
              "candidatos + variante_local": ["fraccionado", "ramal_efectivo", "variante_local"],
              "faltantes + variante_local": ["fraccionado", "ramal_efectivo", "ramal_subcargada", "variante_local"],
              "correccion_trazado": ["correccion_trazado"], "cambio_recorrido": ["cambio_recorrido"],
              "desvio_feria": ["desvio_feria"], "ruido_otros": ["ruido_otros"],
              "todo lo que no encaja": ["fraccionado", "ramal_efectivo", "variante_local", "ramal_subcargada",
                                        "correccion_trazado", "cambio_recorrido", "desvio_feria", "ruido_otros"]}
    tot = S.groupby("cat")[["fan_n", "noan_n", "pas_n"]].sum()
    for nombre, cats in grupos.items():
        fila = {"cargando": nombre}
        for (n, d), lab in ((("fan_n", "fan_d"), "fantasma"), (("noan_n", "noan_d"), "no_anunciado_V"),
                            (("pas_n", "pas_d"), "no_anunciado_pasos")):
            m0, u0 = base[(n, d)]
            m1, u1 = macro(S, n, d, cats)
            fila.update({f"{lab}_macro_base": round(100 * m0, 2), f"{lab}_macro_techo": round(100 * m1, 2),
                         f"{lab}_micro_base": round(100 * u0, 2), f"{lab}_micro_techo": round(100 * u1, 2),
                         f"{lab}_%_masa": round(100 * tot.reindex(cats)[n].sum() / tot[n].sum(), 2)})
        filas.append(fila)
    T = pd.DataFrame(filas)
    T.to_csv(OUT / "peso_total.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(T.T.to_string())


if __name__ == "__main__":
    sys.exit(main())
