"""Aplica la prueba del giro a los fraccionados de la lista (los que tienen punto de corte).

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/aplicar_prueba.py"
Entrada: datos/lista.json (lista_ramales.py) y los pings de cache_dias. Salida: lista_ramales_oficiales.xlsx completa.
Umbral (de calibracion_39.xlsx): sí  = >= 8 salidas por día hábil cada 100 coches, >= 3 por día hábil y giro en >= 70 % de los hábiles;
no = < 4 cada 100 coches o < 1 por día hábil; el resto, dudoso.
"""
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402
import lista_ramales as L  # noqa: E402

RADIO = 250.0
SI_100, SI_ABS, SI_PCT = 8.0, 3.0, 70.0
NO_100, NO_ABS = 4.0, 1.0


def madre_de(linea, ref):
    d = json.load(open(os.path.join(HERE, "datos", "line_shapes", f"{linea}.json"), encoding="utf-8"))
    L.REL2REF.clear()
    L.cargar_propuestas()
    rs = [r for r in d["ramales"] if (L.norm(r.get("officialRef")) or L.REL2REF.get(str(r.get("shapeId")), "")) == ref]
    rs = [r for r in rs if len(r["points"]) >= 2][:2]
    shapes, stops = [], []
    for k, r in enumerate(rs):
        shapes.append((G.Poly(r["points"]), k, ref))
        stops.append((k, ref, r["stops"]))
    return G.Madre(shapes, G.fusionar_paradas(stops))


def otras_cabeceras(linea, ref):
    """Cabeceras (primer y último punto) de los recorridos de la línea que no son de la madre."""
    d = json.load(open(os.path.join(HERE, "datos", "line_shapes", f"{linea}.json"), encoding="utf-8"))
    L.REL2REF.clear()
    L.cargar_propuestas()
    out = []
    for r in d["ramales"]:
        rr = L.norm(r.get("officialRef")) or L.REL2REF.get(str(r.get("shapeId")), "") or r.get("shortName", "")
        if rr == ref or len(r["points"]) < 2:
            continue
        for p in (r["points"][0], r["points"][-1]):
            out.append((rr, G.xy([p[0]], [p[1]])[0]))
    return out


def tarea(a):
    linea, ref, dia = a
    madre = madre_de(linea, ref)
    vs = G.cargar_dia(dia, linea)
    ev, ind = [], []
    for vid, v in vs.items():
        e1, i1 = G.eventos_vehiculo(madre, v.lat, v.lon, v.ts)
        for e in e1:
            e.update(vehiculo=vid, dia=dia)
        for e in i1:
            e.update(vehiculo=vid, dia=dia)
        ev += e1
        ind += i1
    return linea, ref, dia, ev, ind, len(vs)


def main():
    lista = pd.read_json(os.path.join(HERE, "datos", "lista.json"), dtype=False)
    for c in ("Giros por día hábil", "% días hábiles con giro", "Giros por día hábil cada 100 coches"):
        lista[c] = np.nan
    lista["¿Se hace?"] = ""
    lista["Prueba del giro (detalle)"] = ""
    cand = lista[(lista["Tipo probable"] == "fraccionado de otro ramal") & (lista["_cortes"].apply(lambda x: len(x) > 0))]
    print(len(cand), "fraccionados con punto de corte")
    pares = sorted({(str(r["Línea"]), r["_madre_refs"]) for _, r in cand.iterrows()})
    tareas = []
    for ln, ref in pares:
        for d in G.dias_cache(ln):
            tareas.append((ln, ref, d))
    print(len(pares), "madres,", len(tareas), "línea-día-madre")
    pk = os.path.join(HERE, "datos", "giros_fraccionados.pkl")
    if "--solo-veredicto" in sys.argv and os.path.exists(pk):
        acc = pickle.load(open(pk, "rb"))   # eventos ya calculados; solo se rehace el veredicto
    else:
        acc = {p: {"ev": [], "ind": [], "nveh": {}} for p in pares}
        t0 = time.time()
        with ProcessPoolExecutor(5) as ex:
            for i, (ln, ref, dia, ev, ind, nveh) in enumerate(ex.map(tarea, tareas, chunksize=4)):
                a = acc[(ln, ref)]
                a["ev"] += ev
                a["ind"] += ind
                a["nveh"][dia] = nveh
                if i % 100 == 0:
                    print(i, len(tareas), f"{time.time() - t0:.0f}s", flush=True)
        pickle.dump(acc, open(pk, "wb"))
    for idx, r in cand.iterrows():
        ln = str(r["Línea"])
        a = acc[(ln, r["_madre_refs"])]
        dias = sorted(a["nveh"])
        habiles = [d for d in dias if G.es_habil(d)]
        if not habiles:
            lista.at[idx, "Prueba del giro (detalle)"] = "sin días con datos"
            continue
        coches = float(np.mean([a["nveh"][d] for d in habiles]))
        evs = G.dedup(a["ev"])
        mejor, det = None, []
        for k in r["_cortes"]:
            if k["dist_m"] > 300:
                det.append(f"{k['extremo']} ({k['parada']}): extremo a {k['dist_m']:.0f} m de la parada más cercana de la madre, fuera de ella; no se prueba")
                continue
            p = G.xy([k["lat"]], [k["lon"]])[0]
            c = G.contar_cerca(evs, p, RADIO, dias)
            s = G.resumen_conteo(c, dias)
            s["p100"] = 100 * s["giros_hab"] / coches
            ci = G.contar_cerca([{**e, "x": q[0], "y": q[1]} for e in a["ind"] for q in [G.xy([e["lat"]], [e["lon"]])[0]]], p, 500.0, dias)
            si = G.resumen_conteo(ci, dias)
            conf = [(rr, float(np.hypot(*(q - p)))) for rr, q in otras_cabeceras(ln, r["_madre_refs"])]
            conf = [c for c in conf if c[1] <= 500]
            s["confundido"] = sorted({c[0] for c in conf})
            det.append(f"{k['extremo']} ({k['parada']}): {s['giros_hab']:.1f}/día hábil, {s['p100']:.1f} cada 100 coches, "
                       f"{s['pct_dias_hab']:.0f}% de hábiles, fin de semana {s['giros_fin']:.1f}; indeterminados cercanos {si['giros_hab']:.1f}/día"
                       + (f"; a ≤ 500 m de la cabecera de {', '.join(s['confundido'])}" if conf else ""))
            if mejor is None or s["p100"] > mejor["p100"]:
                mejor = s
        if mejor is None:
            lista.at[idx, "¿Se hace?"] = "sin prueba"
            lista.at[idx, "Prueba del giro (detalle)"] = " | ".join(det)
            continue
        if mejor["p100"] >= SI_100 and mejor["giros_hab"] >= SI_ABS and mejor["pct_dias_hab"] >= SI_PCT:
            veredicto = "sí" if not mejor["confundido"] else "dudoso"   # cabecera de otro ramal en el mismo punto: no se separa
        elif mejor["p100"] < NO_100 or mejor["giros_hab"] < NO_ABS:
            veredicto = "no"
        else:
            veredicto = "dudoso"
        lista.at[idx, "Giros por día hábil"] = round(mejor["giros_hab"], 2)
        lista.at[idx, "% días hábiles con giro"] = round(mejor["pct_dias_hab"], 1)
        lista.at[idx, "Giros por día hábil cada 100 coches"] = round(mejor["p100"], 2)
        lista.at[idx, "¿Se hace?"] = veredicto
        lista.at[idx, "Prueba del giro (detalle)"] = f"{len(habiles)} días hábiles, {coches:.0f} coches/día. " + " | ".join(det)
    lista.to_json(os.path.join(HERE, "datos", "lista_con_prueba.json"), orient="records", force_ascii=False, indent=1)
    L.escribir_xlsx(lista, os.path.join(HERE, "lista_ramales_oficiales.xlsx"))
    print(lista[lista["¿Se hace?"] != ""]["¿Se hace?"].value_counts())


if __name__ == "__main__":
    main()
