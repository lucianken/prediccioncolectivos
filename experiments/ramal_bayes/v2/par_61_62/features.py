"""Features en vivo del coche de un par declarado (unidad = patente), solo con sus pings <= t. Ver INFORME.md.

- Coche: los pings de todos los vehicle id de la patente unidos (`../unidad_61_62/comun.cargar_dia`), sobre una pseudo-linea con
  los recorridos de las dos lineas del par (export G1; cabeceras = origenes de los shapes, como `../vivo.py`).
- Estado: `vivo.Coche.estado` sin cambios, mas una regla de detencion en cabecera (`detenido`) general para cualquier cabecera:
  el ultimo ping esta a <= R_IN de una cabecera y los pings anteriores siguen a <= R_OUT sin hueco > GAP_MAX_S desde la llegada.
  Coche detenido: espera en esa cabecera; viaje anterior = pings [ultima salida, primer ping a <= R_IN de la llegada] etiquetado
  con la regla del ex post (geo3) sobre esos pings. Diferencia con vivo.py: alli la llegada se busca solo en una cabecera distinta
  de la de salida, asi que un circular (61A / 62A: Constitucion -> Constitucion) nunca "llega"; aca la vuelta a la misma cabecera
  tambien cuenta (la regla de salida exige haber pasado R_OUT, asi que un ping posterior a <= R_IN es una vuelta).
- Evidencia y revelado: `Coche.evidencia` (sin cambios). Revelado = regla dura desde la salida sobre los candidatos con origen en
  la cabecera de salida (como la version principal de la etapa 1).

Salidas en data/ml/ramal_bayes/v2/par_61_62/feat/:
  {dia}.sal.parquet   salidas de cabeceras multi-ramal (fit): etiqueta ex post del viaje que sale y viaje anterior en vivo
  {dia}.esp.parquet   coche detenido en cabecera cada 2 min (fit y medicion): cabecera, tiempo parado, hora, anterior en vivo,
                      W = tiempo hasta la proxima salida detectada de esa cabecera (inf si no sale en el dia)
  {dia}.trips.parquet viajes ex post del dia (para freq, fit)
  {dia}.q.parquet     consultas (patente, t) de las filas en V del replay (medicion), con S por candidato
  python -m experiments.ramal_bayes.v2.par_61_62.features --days a,b [--workers 2]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2.par_61_62 import comun_par as CP

FEAT = CP.DATA / "feat"
H = 14400.0          # historial del servidor (ventana aprobada, F2-cal)
HEV = 3600.0         # ventana de evidencia de F2-cal
MAX_EDAD_S = 600.0   # como ../extraer.py: ping mas viejo -> pA
PASO_ESP_S = 120


def pseudo_linea():
    from experiments.ramal_bayes.capa1 import calcular as CA
    from experiments.ramal_bayes.v2 import vivo as V
    from prediccion.replay import geometria
    from prediccion.v2.shapes import LineShapes
    shapes = []
    for ln in CP.PAR:
        shapes += json.load(open(CA.EXPORT / f"{ln}.json", encoding="utf8"))["shapes"]
    ls = LineShapes(geometria.G1_DIR)
    idx = {}
    for ln in CP.PAR:
        idx.update(ls.indices(ln))
    return V.Linea({"line": "+".join(CP.PAR), "shapes": shapes}, idx)


def detenido(co, j):
    """(indice de cabecera, ping de llegada a <= R_IN, primer ping de la estadia) si el coche esta detenido en una cabecera al ping
    j; None si no."""
    from experiments.ramal_bayes.v2 import vivo as V
    if j < 0:
        return None
    d = co.dist[j]
    k = int(np.argmin(d))
    if d[k] > V.R_IN:
        return None
    i = j
    while i > 0 and co.dist[i - 1, k] <= V.R_OUT and co.ts[i] - co.ts[i - 1] <= V.GAP_MAX_S:
        i -= 1
    near = np.flatnonzero(co.dist[i:j + 1, k] <= V.R_IN)
    return k, i + int(near[0]), i


def estado_par(co, t):
    """Estado de `vivo.Coche.estado` + detencion en cabecera. Claves extra: det_cab, det_desde_ts (primer ping de la estadia),
    parado_s = t - det_desde_ts."""
    e = co.estado(t)
    e.update(det_cab=None, det_desde_ts=np.nan, parado_s=np.nan)
    j = e["j"]
    r = detenido(co, j)
    if r is None:
        return e
    k, m, i0 = r
    cab = co.L.cabs[k]
    e.update(det_cab=cab, det_desde_ts=float(co.ts[i0]), parado_s=float(t - co.ts[i0]), esp_cab=cab, cab=cab,
             sal_cab=None, sal_ts=np.nan, sal_cerca_ts=np.nan, ant_sid=None, ant_ramal=None, ant_origen=None, ant_fin=np.nan,
             ant_cerca_ts=np.nan)
    ks = int(np.searchsorted(co.sal_i, i0, side="right")) - 1
    if ks >= 0:
        ck, ik, jk = co.sal[ks]
        lleg = np.flatnonzero(co.dist[ik:m + 1, k] <= 150.0)
        fin = ik + int(lleg[0]) if len(lleg) else m
        et = co.etiqueta(ik, fin)
        e.update(ant_fin=float(co.ts[fin]), ant_cerca_ts=float(co.ts[jk]))
        if et:
            e.update(ant_sid=et[0], ant_ramal=et[1], ant_origen=et[2])
    return e


def hora_local(t):
    return ((int(t) - 3 * 3600) % 86400) / 3600.0


def _coches(day, geo, ruido):
    from experiments.ramal_bayes.v2 import vivo as V
    from experiments.ramal_bayes.v2.unidad_61_62 import comun as K
    vehs, _ = K.cargar_dia(day)
    co = {pl: V.Coche(geo, v.ts, v.lat, v.lon, ruido) for pl, v in vehs.items() if len(v.ts) >= 2}
    return vehs, co


def esperas(day, geo, vehs, coches):
    from prediccion.replay import core
    rows = []
    for t in range(core.instants_for_day(day, 5, 23, 60)[0], core.instants_for_day(day, 5, 23, 60)[-1] + 3600, PASO_ESP_S):
        for pl, co in coches.items():
            j = co.ultimo(t)
            if j < 0 or t - co.ts[j] > MAX_EDAD_S:
                continue
            e = estado_par(co, t)
            if e["det_cab"] is None:
                continue
            k = geo.cabs.index(e["det_cab"])
            fut = [co.ts[i] for (kc, i, _) in co.sal if kc == k and co.ts[i] > t]
            W = float(fut[0] - t) if fut else np.inf
            vis = e["ant_ramal"] is not None and e["ant_cerca_ts"] >= t - H
            rows.append(dict(day=day, plate=pl, t=int(t), cab=e["det_cab"], parado_s=e["parado_s"], hora=hora_local(t),
                             prev=e["ant_ramal"] if vis else "sin", W=W, sid_sig=vehs[pl].true_shape(float(fut[0])) if fut else None))
    return pd.DataFrame(rows)


def salidas(day, geo, vehs, coches):
    rows = []
    for pl, co in coches.items():
        v = vehs[pl]
        for (kc, i, jn) in co.sal:
            cab = geo.cabs[kc]
            if cab not in geo.multi:
                continue
            det = float(co.ts[i])
            sid = v.true_shape(det)
            if sid is None or sid not in geo.ramal or geo.origen[sid] != cab:
                continue
            e = estado_par(co, float(co.ts[jn]))   # estado al ultimo ping a <= R_IN antes de salir (detenido en la cabecera)
            rows.append(dict(day=day, line="+".join(CP.PAR), vid=pl, cab=cab, det_ts=det, cerca_ts=float(co.ts[jn]),
                             label=geo.ramal[sid], ant_ramal=e["ant_ramal"], ant_origen=e["ant_origen"], ant_fin=e["ant_fin"],
                             ant_cerca_ts=e["ant_cerca_ts"]))
    return pd.DataFrame(rows)


def viajes(day, vehs):
    rows = []
    for pl, v in vehs.items():
        prev = None
        for (a, b, s), ti in zip(v.trips, v.trip_ids):
            if ti == prev or not s:
                prev = ti
                continue
            prev = ti
            rows.append(dict(day=day, plate=pl, a=a, b=b, sid=s))
    return pd.DataFrame(rows)


def consultas(day, geo, coches):
    f = pd.read_parquet(CP.archivo("filas", day), columns=["plate", "t", "in_v", "comp"])
    f = f[f.in_v & (f.comp != "")].drop_duplicates(["plate", "t"])
    Q = []
    for pl, t, comp in zip(f.plate, f.t.astype(int), f.comp):
        co = coches.get(pl)
        comp = comp.split(",")
        if co is None or any(c not in geo.col for c in comp):
            continue
        e = estado_par(co, t)
        j = e["j"]
        q = dict(day=day, plate=pl, t=t, ts_j=e["ts_j"], comp=",".join(comp),
                 **{k: e[k] for k in ("sal_cab", "sal_ts", "sal_cerca_ts", "esp_cab", "cab", "ant_ramal", "ant_origen", "ant_fin",
                                      "ant_cerca_ts", "det_cab", "parado_s")})
        cols = [geo.col[c] for c in comp]
        S = np.zeros(len(comp))
        rev = ""
        if j >= 0 and e["det_cab"] is None and e["esp_cab"] is None:
            sal_vis = e["sal_ts"] == e["sal_ts"] and e["sal_cerca_ts"] >= t - H
            desde = e["sal_ts"] if (sal_vis and e["sal_ts"] >= t - HEV) else t - HEV
            S, _, _ = co.evidencia(j, desde, cols)
            if sal_vis:
                c0 = [geo.col[c] for c in comp if geo.origen[c] == e["sal_cab"]]
                if c0:
                    _, _, rev = co.evidencia(j, e["sal_ts"], c0)
        q["S"] = ",".join(f"{x:.4f}" for x in S)
        q["rev"] = rev
        Q.append(q)
    return pd.DataFrame(Q)


def tarea(a):
    day, fit = a
    out = FEAT / f"{day}.{'sal' if fit else 'q'}.parquet"
    if out.exists():
        return day, 0, 0.0
    from experiments.ramal_bayes.capa1 import fuente_f as F
    t0 = time.time()
    geo = pseudo_linea()
    ruido, _ = F.cargar_ajuste()
    vehs, coches = _coches(day, geo, ruido)
    FEAT.mkdir(parents=True, exist_ok=True)
    esperas(day, geo, vehs, coches).to_parquet(FEAT / f"{day}.esp.parquet")
    if fit:
        viajes(day, vehs).to_parquet(FEAT / f"{day}.trips.parquet")
        d = salidas(day, geo, vehs, coches)
    else:
        d = consultas(day, geo, coches)
    d.to_parquet(out)
    return day, len(d), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="")
    ap.add_argument("--fit", action="store_true", help="dias fit (por defecto, si no se dan dias: los 14 fit)")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.days:
        dias = a.days.split(",")
    else:
        dias = list(CP.FIT) if a.fit else list(CP.MEDICION_10D)
    with ProcessPoolExecutor(a.workers) as ex:
        for day, n, el in ex.map(tarea, [(d, a.fit) for d in dias]):
            print("hecho", day, n, f"{el:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
