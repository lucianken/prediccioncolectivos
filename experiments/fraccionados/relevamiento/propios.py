"""Recorridos propios (ADR 0010 de `bondi`) de los candidatos principales, SOLO para medir la capa 1 en este experimento.
No entran a producción ni a `proyectoconsola/data/recorridos_propios/`.

Cada candidato es un fraccionado: por cada recorrido madre (G1) en que terminan (o arrancan) los viajes que giran en el punto,
un propio = tramo de la madre desde su inicio hasta el giro (sentido que termina en el punto) o desde el giro hasta su final
(sentido que arranca). Se arma un propio por madre con >= 20 % de los giros del grupo.
- Geometría: los puntos de la madre en el tramo (origen `relacion_osm_madre`), cortada en el km mediano del giro sobre esa
  madre (fin del viaje o inicio del siguiente).
- Paradas: tramo contiguo de la relación madre por id de nodo (prefijo: paradas con km <= corte + 50 m; sufijo: km >=
  corte - 50 m). Ninguna parada propia.
- Vigencia: desde 0001-01-01 (como el 34A; el período medido es 2026-09-15 → 10-14).
Salida: propios/<línea>/<id>.json
  python -m experiments.fraccionados.relevamiento.propios
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from red.geometria import ShapeIndex

from experiments.fraccionados.relevamiento.extraer import OUT as DIAS, SETS, dist_m

AQUI = Path(__file__).resolve().parent
SAL = AQUI / "propios"
MIN_PARTE = 0.20
MARGEN_KM = 0.05
# Geometría extendida (m) antes del corte en el sentido que arranca, donde la madre pasa dos veces por el punto (lazo de
# la cabecera) y el chequeo de la madre del armado (geometría entre la primera y la última parada a <= 30 m) lo pide.
EXTRA_INI_M = {"117": 400.0}

# (línea, grupo de giros en salidas/grupos.csv, rótulo corto, nombre del punto de giro, oficial que respalda o None)
CANDIDATOS = [
    ("152", 0, "152B", "Estación Bartolomé Mitre (Av. Maipú y J. B. Alberdi, Vicente López)",
     "GCBA epok 152BIDA / 152BVUELTA y CNRT (ver experiments/fraccionados/152/INFORME.md)"),
    ("194", 0, "194F", "Plaza Italia",
     "GCBA epok 194FIDA / 194FVUELTA: Recorrido F, Estación Escobar – Plaza Italia (expreso reconvertido)"),
    ("164", 0, "164 Monte Grande", "Monte Grande (Esteban Echeverría)",
     "GCBA epok 164AIDA/164AVUELTA y 164CIDA/164CVUELTA terminan en Monte Grande; los recorridos G1 siguen ~12 km más"),
    ("117", 0, "117 Liniers", "Estación Liniers",
     "GCBA epok 117BIDA/117BVUELTA (Iparraguirre y Av. Juan XXIII – Liniers) y 117CIDA (Liniers – Est. Rivadavia) "
     "terminan en Liniers"),
]


def cum(p: np.ndarray) -> np.ndarray:
    return np.r_[0, np.cumsum(dist_m(p[:-1, 0], p[:-1, 1], p[1:, 0], p[1:, 1]))]


def cortar(p: np.ndarray, desde: float, hasta: float) -> list:
    c = cum(p)
    m = (c > desde) & (c < hasta)
    a = [np.interp(desde, c, p[:, 0]), np.interp(desde, c, p[:, 1])]
    b = [np.interp(hasta, c, p[:, 0]), np.interp(hasta, c, p[:, 1])]
    return [[round(x, 7), round(y, 7)] for x, y in [a, *p[m].tolist(), b]]


def main():
    G = pd.read_parquet(DIAS.parent / "giros_anticipados.parquet")
    T = pd.read_csv(AQUI / "salidas/grupos.csv")
    T["line"] = T.line.astype(str)
    resumen = []
    for ln, gid, rot, lugar, oficial in CANDIDATOS:
        rs = {str(r["shapeId"]): r for r in json.loads((SETS["g1p"] / f"{ln}.json").read_text(encoding="utf-8"))["ramales"]}
        ev = G[(G.line == ln) & (G.grupo == gid)]
        fila = T[(T.line == ln) & (T.tipo == "fraccionado") & (T.grupo == gid)].iloc[0]
        lados = [("fin", ev.shape_id, ev.km1), ("ini", ev.sig_shape, ev.sig_km0)]
        for lado, sh, km in lados:
            parte = sh.value_counts(normalize=True)
            for madre, fr in parte[parte >= MIN_PARTE].items():
                r = rs[madre]
                p = np.array(r["points"], float)
                L = cum(p)[-1]
                corte = float(km[sh == madre].median()) * 1000
                ix = ShapeIndex([tuple(x) for x in p], fast=False)
                kst = [ix.project(s["lat"], s["lng"])[0] for s in r["stops"]]
                if lado == "fin":
                    pts = cortar(p, 0.0, corte)
                    ids = [s["id"] for s, k in zip(r["stops"], kst) if k <= corte + MARGEN_KM * 1000]
                    sentido = f"{r['name'].split(':')[-1].strip()} cortado en {lugar}"
                    desc = f"prefijo de {madre} hasta el km {corte / 1000:.2f} de {L / 1000:.2f}"
                else:
                    pts = cortar(p, max(0.0, corte - EXTRA_INI_M.get(ln, 0.0)), L)
                    ids = [s["id"] for s, k in zip(r["stops"], kst) if k >= corte - MARGEN_KM * 1000]
                    sentido = f"desde {lugar}: {r['name'].split(':')[-1].strip()}"
                    desc = f"sufijo de {madre} desde el km {corte / 1000:.2f} de {L / 1000:.2f}"
                # contiguo en la madre
                mids = [s["id"] for s in r["stops"]]
                i0 = mids.index(ids[0])
                assert mids[i0:i0 + len(ids)] == ids, (ln, madre)
                pid = f"propio_rel_{ln}_{lado}_{madre}"
                doc = {
                    "id": pid, "linea": ln, "shortName": rot, "nombre": f"Línea {ln} - {rot} ({lado} en {lugar}; madre {madre})",
                    "tipo": "fraccionado", "sentido": sentido, "estado": "activo", "relacion_osm_madre": madre,
                    "evidencia": {
                        "oficial": [{"documento": "arreglar OSM/fuentes_oficiales/" + ln, "dice": oficial}] if oficial else [],
                        "medicion": [{"documento": "prediccion colectivos/experiments/fraccionados/relevamiento (salidas/grupos.csv)",
                                      "dice": (f"grupo de giros {gid}: {int(fila.eventos)} giros en {int(fila.dias)} días "
                                               f"(2026-09-15 → 10-14); por día hábil {fila.por_dia_habil}, sábado "
                                               f"{fila.por_dia_sabado}, domingo/feriado {fila.por_dia_domingo}; "
                                               f"{fila['parte_del_servicio_%']} % del servicio que pasa por el punto; "
                                               f"{100 * fr:.0f} % de los giros del grupo {'terminan' if lado == 'fin' else 'siguen'} "
                                               f"en {madre}")}]},
                    "versiones": [{
                        "vigente_desde": "0001-01-01", "vigente_hasta": None,
                        "geometria": {"origen": "relacion_osm_madre", "documento": f"G1 {madre}", "nota": desc, "puntos": pts},
                        "paradas": {"origen": "relacion_osm_madre", "relacion": madre, "ids": ids,
                                    "corte": f"{desc}: {len(ids)} de {len(mids)} paradas", "propias": []}}],
                    "historial": [{"fecha": "2026-12-11", "cambio": "creado para medir la capa 1",
                                   "motivo": "relevamiento de ramales faltantes (experimento, no producción)"}]}
                (SAL / ln).mkdir(parents=True, exist_ok=True)
                (SAL / ln / f"{pid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
                resumen.append({"linea": ln, "id": pid, "lado": lado, "madre": madre, "parte_%": round(100 * fr),
                                "corte_km": round(corte / 1000, 2), "largo_madre_km": round(L / 1000, 2),
                                "paradas": len(ids), "paradas_madre": len(mids), "primera": ids[0], "ultima": ids[-1]})
    R = pd.DataFrame(resumen)
    R.to_csv(AQUI / "salidas/propios_medidos.csv", index=False)
    print(R.to_string())


if __name__ == "__main__":
    sys.exit(main())
