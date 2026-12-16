"""Insumos compartidos de la revisión de las propuestas de official_ref (solo lectura; no escribe en OSM).

Propuestas: arreglar OSM/official_ref_propuesto.csv (CABA, v1) y nacion_v2/official_ref_propuesto_NACION_v3.csv (Nación v3; pisa a v1 en las
líneas que tiene). Producción: datos/line_shapes (copia de origin/main de proyectoconsola, refrescada desde OSM el 2026-12-15).
Oficial: arreglar OSM/fuentes_oficiales/<línea>/GCBA_shape_epok*.json (+ ramales.json para el texto).
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import giros as G  # noqa: E402

FO = "arreglar OSM/fuentes_oficiales"
LS = os.path.join(HERE, "datos", "line_shapes")
LISTA = os.path.join(HERE, "datos", "lista_con_prueba.json")
RADIO = 50.0


def norm(s):
    return re.sub(r"\s+", "", s).upper() if isinstance(s, str) else ""


def arreglar(s):
    if not isinstance(s, str):
        return s
    try:
        return s.encode("latin1").decode("utf-8")
    except Exception:
        return s


def densificar(P, paso=10.0):
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        d = float(np.hypot(*(b - a)))
        n = max(int(np.ceil(d / paso)), 1)
        for k in range(1, n + 1):
            out.append(a + (b - a) * k / n)
    return np.array(out)


def cargar_props():
    """{relation_id: dict(linea, code, conf, name, frm, to, geom_usable, motivo, fuente)} (v3 pisa a v1 por línea)."""
    v1 = pd.read_csv("arreglar OSM/official_ref_propuesto.csv", encoding="utf-8-sig", dtype=str)
    v3 = pd.read_csv("arreglar OSM/nacion_v2/official_ref_propuesto_NACION_v3.csv", encoding="utf-8-sig", dtype=str)
    v1 = v1[~v1["linea"].isin(set(v3["linea"]))]
    out = {}
    for df, fuente in ((v1, "v1 CABA"), (v3, "v3 Nación")):
        for _, r in df.iterrows():
            code = norm(r["official_ref_propuesto"])
            if not code or not isinstance(r["confianza"], str):
                continue
            out[str(r["relation_id"])] = dict(
                linea=str(r["linea"]), code=code, conf=r["confianza"], name=r["name_osm"] if isinstance(r["name_osm"], str) else "",
                frm=r["from_osm"] if isinstance(r["from_osm"], str) else "", to=r["to_osm"] if isinstance(r["to_osm"], str) else "",
                geom_usable=(r["geometria_usable"] if "geometria_usable" in r and isinstance(r["geometria_usable"], str) else ""),
                motivo=(r["motivo_geometria"] if "motivo_geometria" in r and isinstance(r["motivo_geometria"], str) else ""),
                fuente=fuente)
    return out


def filas_objetivo():
    """Filas de la lista con relación propuesta sin official_ref."""
    lista = json.load(open(LISTA, encoding="utf-8"))
    return [r for r in lista if str(r["Estado de carga"]).startswith("relación OSM propuesta")]


def cargar_produccion(linea):
    f = os.path.join(LS, f"{linea}.json")
    if not os.path.exists(f):
        return []
    d = json.load(open(f, encoding="utf-8"))
    return [r for r in d["ramales"] if len(r.get("points", [])) >= 2]


def cargar_epok(linea):
    """{código: {sentido: dict(xy, desde, hasta)}}"""
    fs = glob.glob(f"{FO}/{linea}/GCBA_shape_epok*.json")
    res = {}
    if not fs:
        return res
    d = json.load(open(fs[0], encoding="utf-8"))
    for ft in d["features"]:
        p = ft["properties"]
        cod = (p.get("Recorrido") or "").upper()
        sent = (p.get("sentido") or "").upper()
        co = ft["geometry"]["coordinates"]
        xy = G.xy([c[1] for c in co], [c[0] for c in co])
        res.setdefault(cod, {})[sent] = {"xy": xy, "desde": arreglar(p.get("desde")), "hasta": arreglar(p.get("hasta"))}
    return res


def cargar_doc(linea):
    f = f"{FO}/{linea}/ramales.json"
    if not os.path.exists(f):
        return {}
    return {r["codigo"].upper(): r for r in json.load(open(f, encoding="utf-8"))["ramales"]}


def grupos_linea(linea, props):
    """{shapeId: clave de grupo} por código: officialRef de producción, o código propuesto, o 'sin:<id>'."""
    g = {}
    for r in cargar_produccion(linea):
        sid = str(r["shapeId"])
        g[sid] = norm(r.get("officialRef")) or (props[sid]["code"] if sid in props and props[sid]["linea"] == linea else "") or f"sin:{sid}"
    return g


def cs_codigo(sn):
    """shortName de CuandoSubo -> (número de línea, código de ramal o None)."""
    if not isinstance(sn, str):
        return None, None
    t = re.sub(r"\s+", " ", sn).strip()
    if t == "99A":
        return "106", "A"
    m = re.match(r"^(\d+)\s*(.*)$", t)
    if not m:
        return None, None
    num, resto = str(int(m.group(1))), m.group(2).upper()
    if resto == "ENIE":
        return num, "Ñ"
    m2 = re.fullmatch(r"([A-ZÑ]{1,2})(\d*)", resto)
    return num, (m2.group(1) if m2 else None)
