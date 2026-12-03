"""E2, variante de verdad para la linea 39: el recorrido ex post de cada viaje se reemplaza por el ramal de la numeracion
CuandoSubo (`experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet`, viajes `usable`; los demas quedan como estaban).
Los fraccionados D/E/F usan el recorrido de A/B/C del mismo sentido. Cambia la verdad de los cruces y el oraculo de ramal.

  python -m experiments.servicio_recorrido.metricas_v2.verdad39 replay     (un proceso, 4 dias)
  python -m experiments.servicio_recorrido.metricas_v2.verdad39 analisis
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import e1_analisis as AN
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.servicio_recorrido.metricas_v2 import replay_e1 as R
from prediccion.replay import run

ROOT = R.ROOT
VERDAD = ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet"
OUT = ROOT / "data/ml/replay/metricas_v2/e1_v39"
DIAS = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04"]


def recorrido_por_ramal(v: pd.DataFrame) -> dict:
    """{(ramal A/B/C, sentido): shape_id} segun las filas que ya traen shape_id."""
    c = v[v.shape_id != ""].groupby(["ramal", "sentido_cs", "shape_id"]).size().sort_values(ascending=False)
    out = {}
    for (r, s, sid), _ in c.items():
        out.setdefault((r, s), sid)
    return out


def reemplazar(trips: list, filas: pd.DataFrame, mapa: dict):
    """trips [(t0, t1, shape_id)] de un coche; filas de la verdad de ese coche y dia. Devuelve (trips nuevos, reemplazados,
    cambiados)."""
    out, n, dif = [], 0, 0
    for a, b, sid in trips:
        ov = np.minimum(filas.t_fin.to_numpy(float), b) - np.maximum(filas.t_ini.to_numpy(float), a)
        if len(ov) and ov.max() > 0 and ov.max() >= 0.5 * (b - a):
            f = filas.iloc[int(ov.argmax())]
            nuevo = f.shape_id or mapa.get((f.ramal, f.sentido_cs))
            if bool(f.usable) and nuevo:
                n += 1
                dif += nuevo != sid
                sid = nuevo
        out.append((a, b, sid))
    return out, n, dif


def replay():
    v = pd.read_parquet(VERDAD)
    v["shape_id"] = v.shape_id.fillna("").astype(str)
    mapa = recorrido_por_ramal(v)
    print("recorrido por ramal y sentido:", mapa, flush=True)
    orig = run.load_day
    resumen = []

    def load_day(day, lines, *a, **k):
        per_line = orig(day, lines, *a, **k)
        d = dict(tuple(v[v.day == day].groupby("vehicle_id")))
        tot = rep = dif = 0
        for vid, veh in per_line.get("39", {}).items():
            tot += len(veh.trips)
            if vid in d:
                veh.trips, n, x = reemplazar(veh.trips, d[vid], mapa)
                rep, dif = rep + n, dif + x
        resumen.append({"day": day, "viajes": tot, "con_verdad_usable": rep, "cambian_de_recorrido": dif})
        return per_line

    run.load_day = load_day
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        for day in DIAS:
            R.tarea((day, ["39"], str(OUT)))
    finally:
        run.load_day = orig
    if resumen:
        pd.DataFrame(resumen).to_csv(AN.OUT / "e2_verdad39_viajes.csv", index=False)
        print(M.md(pd.DataFrame(resumen)))


def analisis():
    esc = AN.ESCENARIOS["base"]
    todos = sorted(f for f in AN.E1.glob("*.parquet"))
    e0 = pd.read_csv(ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv", dtype={"line": str})
    unicas = set(e0[e0.nivel == "unico"].line)
    todos = [f for f in todos if f.stem.split("_")[1] not in unicas]     # ajuste sobre las 78 lineas, como E1 principal
    filas = []
    for nombre, carpeta in (("etiqueta del pipeline", AN.E1), ("verdad CuandoSubo", OUT)):
        mios = [carpeta / f"{d}_39.parquet" for d in DIAS]
        arch = [f for f in todos if not f.stem.endswith("_39")] + mios
        aj = AN.ajustar(arch, esc)
        sums, n = [], 0
        for f in mios:
            df = AN.cargar(f, esc)
            y, m, _, P = AN.probabilidades(df, esc, aj, *f.stem.split("_"))
            n += int(m.sum())
            sums.append(M.sumas(df, AN.terminos(df, esc, y, m, P, completo=False)))
        s = pd.concat(sums).fillna(0.0)
        b = M.Boot(s.index)
        r = AN.brecha(b, s, "E", "A", "D", None)
        rc = AN.brecha(b, s, "C", "A", "D", None)
        filas.append({"verdad": nombre, "n": n, **{f"Brier {x}": M.con_ic(*b.macro(s, f"brier_{x}")) for x in ("A", "B", "C", "E", "D")},
                      "brecha E %": M.con_ic(r[0], r[1], k=100, nd=1), "brecha C %": M.con_ic(rc[0], rc[1], k=100, nd=1),
                      "E - A": M.con_ic(*AN.dif(b, s, "brier_E", "brier_A"), signo=True),
                      "C - A": M.con_ic(*AN.dif(b, s, "brier_C", "brier_A"), signo=True),
                      "dsPrec120 E-A pp": M.con_ic(*AN.dif(b, s, "sprec_E_120", "sprec_A_120"), k=100, signo=True),
                      "dsCob120 E-A pp": M.con_ic(*AN.dif(b, s, "scob_E_120", "scob_A_120"), k=100, signo=True),
                      "Prec inf V %": M.con_ic(*b.macro(s, "prec_V_inf"), k=100, nd=1),
                      "Cob inf V %": M.con_ic(*b.macro(s, "cob_V_inf"), k=100, nd=1)})
    t = M.md(pd.DataFrame(filas).set_index("verdad").T.reset_index().rename(columns={"index": "medida"}))
    (AN.OUT / "e2_verdad39.md").write_text("# E2: linea 39 con las dos verdades (IC95 dia-parada)\n\n" + t + "\n", encoding="utf-8")
    print(t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"replay": replay, "analisis": analisis}[sys.argv[1]]()
