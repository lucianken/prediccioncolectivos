"""Relevamiento, evidencia oficial: cada trazado oficial de GCBA (GeoJSON `epok` del mapa de la Ciudad, uno por ramal y
sentido, en `arreglar OSM/fuentes_oficiales/<línea>/GCBA_shape_epok_geojson_*.json`) contra los recorridos cargados en el
período (G1 + 34A).

Por trazado oficial, muestreado cada 50 m:
- fuera_45m_%: puntos a > 45 m de todos los recorridos de la línea; tramos fuera sostenidos >= 500 m (desde / hasta, máx.).
- recorrido más parecido (menor % a > 45 m) y el tramo que cubre sobre él (km de inicio y fin de la proyección).
- tipo: `cargado` (<= 5 % fuera, sin tramo fuera >= 500 m, extremos a <= 1 km de los del recorrido más parecido);
  `fraccionado_oficial` (<= 5 % fuera y sin tramo fuera, pero empieza o termina a > 1 km del extremo del más parecido: es un
  tramo de un recorrido cargado); `trazado_propio` (algún tramo fuera >= 500 m); `parcial` (el resto).
El GeoJSON tiene pocos vértices en autopistas y rutas (cuerdas rectas): un tramo fuera ahí puede ser geometría gruesa y no un
trazado distinto; por eso el umbral de tramo es 500 m y se informa la distancia máxima.
Salida: salidas/oficial_vs_cargados.csv
  python -m experiments.fraccionados.relevamiento.oficial
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.fraccionados.relevamiento.extraer import LINEAS, SETS, TOL, dist_m, indices

ROOT = Path(__file__).resolve().parents[3]
FUENTES = ROOT.parent / "arreglar OSM/fuentes_oficiales"
OUT = Path(__file__).resolve().parent / "salidas"
PASO = 50.0
TRAMO_M = 500.0
EXTREMO_M = 1000.0
FUERA_MAX = 0.05


def muestrear(ll: np.ndarray):
    d = np.r_[0, np.cumsum(dist_m(ll[:-1, 0], ll[:-1, 1], ll[1:, 0], ll[1:, 1]))]
    s = np.arange(0, d[-1], PASO)
    return s, np.interp(s, d, ll[:, 0]), np.interp(s, d, ll[:, 1]), d[-1]


def tramos(s, fuera, perp):
    res, i = [], 0
    while i < len(s):
        if fuera[i]:
            j = i
            while j + 1 < len(s) and fuera[j + 1]:
                j += 1
            if s[j] - s[i] >= TRAMO_M:
                res.append((s[i] / 1000, s[j] / 1000, float(perp[i:j + 1].max()), i, j))
            i = j + 1
        else:
            i += 1
    return res


def main():
    OUT.mkdir(exist_ok=True)
    filas = []
    for ln in LINEAS.read_text().strip().split(","):
        fs = sorted((FUENTES / ln).glob("GCBA_shape_epok_geojson_*.json"))
        idx = indices(ln, "g1p")
        if not fs or not idx:
            continue
        for f in json.loads(fs[-1].read_text(encoding="utf-8"))["features"]:
            pr, g = f["properties"], f["geometry"]
            cs = g["coordinates"] if g["type"] == "LineString" else [c for parte in g["coordinates"] for c in parte]
            ll = np.array(cs, float)[:, ::-1]
            if len(ll) < 2:
                continue
            s, la, lo, L = muestrear(ll)
            if len(s) < 2:
                continue
            proy = {sid: ix.project_many(la, lo) for sid, ix in idx.items()}
            pmin = np.min(np.vstack([p for _, p in proy.values()]), 0)
            fuera = pmin > TOL
            tr = tramos(s, fuera, pmin)
            def extremos(k):
                dk, pk = proy[k]
                ok = pk <= TOL
                km0 = float(dk[ok][0]) / 1000 if ok.any() else np.nan
                km1 = float(dk[ok][-1]) / 1000 if ok.any() else np.nan
                Lb = idx[k].total_length_m / 1000
                return ok, km0, km1, Lb, max(km0 * 1000, (Lb - km1) * 1000)
            # más parecido: entre los que dejan <= FUERA_MAX afuera, el de extremos más cercanos; si no, el de menos fuera
            cand = [k for k in proy if (proy[k][1] > TOL).mean() <= FUERA_MAX]
            best = (min(cand, key=lambda k: extremos(k)[4]) if cand
                    else min(proy, key=lambda k: (proy[k][1] > TOL).mean()))
            ok, km0, km1, Lb, _ = extremos(best)
            fr = float(fuera.mean())
            ini_lejos = km0 * 1000 > EXTREMO_M
            fin_lejos = (Lb - km1) * 1000 > EXTREMO_M
            cub = {}
            for c in ("g2", "actual"):
                ix2 = indices(ln, c)
                if ix2:
                    p2 = np.min(np.vstack([q.project_many(la, lo)[1] for q in ix2.values()]), 0)
                    cub[f"fuera_45m_{c}_%"] = round(100 * float((p2 > TOL).mean()), 1)
                    cub[f"km_fuera_{c}"] = round(sum(b - a for a, b, *_ in tramos(s, p2 > TOL, p2)), 2)
            if tr:
                tipo = "trazado_propio"
            elif fr <= FUERA_MAX and not (ini_lejos or fin_lejos):
                tipo = "cargado"
            elif fr <= FUERA_MAX:
                tipo = "fraccionado_oficial"
            else:
                tipo = "parcial"
            filas.append({"linea": ln, "oficial": pr.get("l_r_s"), "ramal": pr.get("l_r"), "sentido": pr.get("sentido"),
                          "modalidad": pr.get("modalidad"), "desde": pr.get("desde"), "hasta": pr.get("hasta"),
                          "largo_km": round(L / 1000, 2), "vertices": len(ll), "fuera_45m_%": round(100 * fr, 1),
                          "tramos_fuera": "; ".join(f"{a:.1f}-{b:.1f} km (max {m:.0f} m; {la[i]:.5f},{lo[i]:.5f} -> "
                                                     f"{la[j]:.5f},{lo[j]:.5f})" for a, b, m, i, j in tr),
                          "km_fuera_total": round(sum(b - a for a, b, *_ in tr), 2),
                          "mas_parecido": best, "fuera_vs_mas_parecido_%": round(100 * float((~ok).mean()), 1),
                          "km_desde": round(km0, 2), "km_hasta": round(km1, 2), "largo_mas_parecido_km": round(Lb, 2),
                          "inicio": f"{ll[0, 0]:.5f},{ll[0, 1]:.5f}", "fin": f"{ll[-1, 0]:.5f},{ll[-1, 1]:.5f}",
                          "tipo": tipo, **cub})
    T = pd.DataFrame(filas)
    T.to_csv(OUT / "oficial_vs_cargados.csv", index=False)
    print(T.groupby("tipo").size())
    print(T[T.tipo != "cargado"].groupby("linea").tipo.value_counts().unstack(fill_value=0).to_string())
    return T


if __name__ == "__main__":
    sys.exit(main())
