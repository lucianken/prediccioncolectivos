"""(A) Lista cerrada de ramales oficiales y su estado de carga.

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/lista_ramales.py"
Antes: bajar_shapes.py (recorridos de producción, origin/main de proyectoconsola).
Salida: datos/lista.json y lista_ramales_oficiales.xlsx (sin la prueba del giro; la completa aplicar_prueba.py).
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
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402

FO = "arreglar OSM/fuentes_oficiales"
LS = os.path.join(HERE, "datos", "line_shapes")
REL2REF = {}            # id de relación OSM (shapeId) -> código propuesto (alta/media), para recorridos sin official_ref
RECIENTES = {"29", "88", "68", "143", "163", "136"}
COB_MIN = 0.90          # cobertura (<= 40 m) para decir que un trazado está contenido en otro
COB_TOL = 40.0
CORTE_TERMINAL_M = 500.0  # un extremo a menos de esto de una cabecera de la madre es cabecera, no corte


def norm(s):
    if not isinstance(s, str):
        return ""
    return re.sub(r"\s+", "", s).upper()


def arreglar(s):
    if not isinstance(s, str):
        return s
    try:
        return s.encode("latin1").decode("utf-8")
    except Exception:
        return s


def rango(letras):
    """['A','B','C','E'] -> 'A–C, E' (solo letras simples consecutivas)."""
    letras = sorted(set(letras), key=lambda x: (len(x), x))
    simples = [x for x in letras if len(x) == 1 and "A" <= x <= "Z"]
    otros = [x for x in letras if x not in simples]
    out, i = [], 0
    while i < len(simples):
        j = i
        while j + 1 < len(simples) and ord(simples[j + 1]) == ord(simples[j]) + 1:
            j += 1
        out.append(simples[i] if i == j else f"{simples[i]}–{simples[j]}" if j > i + 1 else f"{simples[i]}, {simples[j]}")
        i = j + 1
    return ", ".join(out + otros) if (out or otros) else "—"


def densificar(pts_xy, paso=20.0):
    out = [pts_xy[0]]
    for a, b in zip(pts_xy[:-1], pts_xy[1:]):
        d = float(np.hypot(*(b - a)))
        n = max(int(d // paso), 1)
        for k in range(1, n + 1):
            out.append(a + (b - a) * k / n)
    return np.array(out)


def cargar_epok(linea):
    fs = glob.glob(f"{FO}/{linea}/GCBA_shape_epok*.json")
    res = {}
    if not fs:
        return res
    d = json.load(open(fs[0], encoding="utf-8"))
    for ft in d["features"]:
        p = ft["properties"]
        cod = (p.get("Recorrido") or "").upper()
        sent = (p.get("sentido") or "").upper()
        res.setdefault(cod, {})[sent] = {
            "xy": G.xy([c[1] for c in ft["geometry"]["coordinates"]], [c[0] for c in ft["geometry"]["coordinates"]]),
            "ll": [(c[1], c[0]) for c in ft["geometry"]["coordinates"]],
            "desde": arreglar(p.get("desde")), "hasta": arreglar(p.get("hasta")), "modalidad": p.get("modalidad"),
            "jur": p.get("jurisdicci")}
    return res


def cargar_cs():
    m = json.load(open("proyectoconsola/ROUTE_AGENCY_MAP.json", encoding="utf-8"))["routes"]
    por_linea = defaultdict(lambda: defaultdict(list))
    for rid, r in m.items():
        ln = (r.get("longName") or "")
        if not (ln.startswith("JNAMBA") or ln.startswith("JCCABA")):
            continue
        sn = (r.get("shortName") or "").strip()
        mm = re.match(r"^(\d+)\s*(.*)$", sn)
        if not mm:
            continue
        num, resto = mm.group(1), mm.group(2)
        mm2 = re.fullmatch(r"([A-ZÑ]{1,2})(\d*)", resto.upper())
        cod = mm2.group(1) if mm2 else None
        por_linea[num][cod or ("txt:" + sn)].append(r.get("description") or "")
    return por_linea


def cargar_propuestas():
    v1 = pd.read_csv("arreglar OSM/official_ref_propuesto.csv", encoding="utf-8-sig", dtype=str)
    v3 = pd.read_csv("arreglar OSM/nacion_v2/official_ref_propuesto_NACION_v3.csv", encoding="utf-8-sig", dtype=str)
    lin_v3 = set(v3["linea"])
    v1 = v1[~v1["linea"].isin(lin_v3)]
    out = defaultdict(dict)
    for df, fuente in ((v1, "v1"), (v3, "v3")):
        for _, r in df.iterrows():
            ref = norm(r["official_ref_propuesto"])
            if not ref or not isinstance(r["confianza"], str):
                continue
            conf = r["confianza"]
            if conf in ("alta", "media"):
                REL2REF[str(r["relation_id"])] = ref
            prev = out[r["linea"]].get(ref)
            orden = {"alta": 3, "media": 2, "baja": 1}
            if prev is None or orden.get(conf, 0) > orden.get(prev, 0):
                out[r["linea"]][ref] = conf
    return out


def produccion(linea):
    f = os.path.join(LS, f"{linea}.json")
    if not os.path.exists(f):
        return {}
    d = json.load(open(f, encoding="utf-8"))
    g = defaultdict(list)
    for r in d["ramales"]:
        ref = norm(r.get("officialRef")) or REL2REF.get(str(r.get("shapeId")), "")
        g[ref or "sin_ref"].append(r)
    return g


def info_geometria(linea, cod, ep, prod):
    """Clasifica el ramal no cargado: contenido en una madre (fraccionado) o trazado propio. Punto de corte."""
    ep = ep[cod]
    sent = "IDA" if "IDA" in ep else sorted(ep)[0]
    e = ep[sent]
    pts = densificar(e["xy"])
    largo_ep = float(np.hypot(*np.diff(e["xy"], axis=0).T).sum())
    cand = {}
    todos = []
    for ref, rs in prod.items():
        polys = [G.Poly(r["points"]) for r in rs if len(r["points"]) >= 2]
        if not polys:
            continue
        cov = np.min([p.project(pts)[0] for p in polys], axis=0)
        cand[ref] = (float((cov <= COB_TOL).mean()), max(p.total for p in polys), rs, polys)
        todos += polys
    if not todos:
        return {"tipo": "ramal con trazado propio", "nota_geo": "la línea no tiene recorridos cargados", "largo_ep": largo_ep}
    cov_union = float((np.min([p.project(pts)[0] for p in todos], axis=0) <= COB_TOL).mean())
    # madre = la de mayor cobertura; ante empate, la más corta que contiene
    ranking = sorted(cand.items(), key=lambda kv: (-round(kv[1][0], 2), kv[1][1]))
    ref, (cov, largo_m, rs, polys) = ranking[0]
    info = {"cob_madre": cov, "cob_union": cov_union, "largo_ep": largo_ep, "madre": ref}
    if cov >= COB_MIN:
        if largo_ep <= 0.9 * largo_m:
            info["tipo"] = "fraccionado de otro ramal"
        else:
            info["tipo"] = "variante del mismo trazado de otro ramal"
    else:
        info["tipo"] = "ramal con trazado propio"
        info["nota_geo"] = f"mejor cobertura {cov:.0%} ({ref}), unión de la línea {cov_union:.0%}"
        return info
    # punto de corte: extremos de la geometría oficial contra las cabeceras de la madre
    cabeceras = np.array([polys[0].P[0], polys[0].P[-1]] + ([polys[1].P[0], polys[1].P[-1]] if len(polys) > 1 else []))
    stops = []
    for r in rs[:2]:
        for st in r["stops"]:
            stops.append((st["name"], st["lat"], st["lng"], st["id"], G.xy([st["lat"]], [st["lng"]])[0]))
    cortes = []
    for nombre_ext, p in (("inicio", e["xy"][0]), ("fin", e["xy"][-1])):
        dcab = float(np.hypot(*(cabeceras - p).T).min())
        if dcab < CORTE_TERMINAL_M:
            continue
        j = min(range(len(stops)), key=lambda i: np.hypot(*(stops[i][4] - p)))
        cortes.append({"extremo": nombre_ext, "parada": stops[j][0], "lat": stops[j][1], "lon": stops[j][2], "id": stops[j][3],
                       "dist_m": float(np.hypot(*(stops[j][4] - p))),
                       "texto_ext": e["desde"] if nombre_ext == "inicio" else e["hasta"]})
    info["cortes"] = cortes
    info["madre_refs"] = ref
    return info


def main():
    props = cargar_propuestas()
    cs = cargar_cs()
    lineas = sorted([d for d in os.listdir(FO) if os.path.isdir(f"{FO}/{d}")], key=int)
    filas = []
    for ln in lineas:
        f = f"{FO}/{ln}/ramales.json"
        docs = {}
        orgs = set()
        if os.path.exists(f):
            for r in json.load(open(f, encoding="utf-8"))["ramales"]:
                docs[r["codigo"].upper()] = r
                orgs.add(r.get("organismo", ""))
        ep = cargar_epok(ln)
        prod = produccion(ln)
        csl = cs.get(ln, {})
        cs_cods = {k for k in csl if not k.startswith("txt:")}
        cs_txt = [k[4:] for k in csl if k.startswith("txt:")]
        cargados = {norm(r.get("officialRef")) for rs in prod.values() for r in rs if r.get("officialRef")}
        prop = props.get(ln, {})
        codigos = list(docs) + [c for c in sorted(set(ep) | cs_cods) if c not in docs]
        nota_linea = (f"oficial {rango(list(docs))}, CS {rango(list(cs_cods))}"
                      + (f" (+texto: {', '.join(cs_txt)})" if cs_txt else "") + f", epok {rango(list(ep))}"
                      + (f", cargados {rango([c[len(ln):] for c in cargados])}" if cargados else ", sin official_ref cargado"))
        for c in codigos:
            d = docs.get(c)
            ref = norm(ln + c)
            cargado_estricto = ref in cargados
            conf = prop.get(ref)
            fuentes = []
            if d:
                fuentes.append("CNRT" if "CNRT" in d.get("documento", "") else "GCBA")
            if c in ep:
                fuentes.append("epok")
            if c in cs_cods:
                fuentes.append("CuandoSubo")
            if c in ep:
                geom = "epok" + ("+CS" if c in cs_cods else "")
            else:
                geom = "ninguna"
            e0 = ep.get(c, {})
            e1 = e0.get("IDA") or (e0[sorted(e0)[0]] if e0 else {})
            fila = {"Línea": int(ln), "Código": ln + c, "Origen": (d or {}).get("origen") or e1.get("desde") or "",
                    "Destino": (d or {}).get("destino") or e1.get("hasta") or "",
                    "Calificador": (d or {}).get("calificador") or "",
                    "Fuentes": "/".join(fuentes), "Geometría disponible": geom,
                    "Cargado": "sí" if cargado_estricto else ("sí (sin official_ref)" if conf in ("alta", "media") else "no"),
                    "Estado de carga": ("official_ref en producción" if cargado_estricto else
                                        f"relación OSM propuesta (confianza {conf}), sin official_ref" if conf else "sin relación OSM"),
                    "Tipo probable": "", "Ramal madre probable": "", "Punto de corte": "", "Corte lat": None, "Corte lon": None,
                    "Corte distancia (m)": None, "Nota": "", "_cortes": [], "_madre_refs": ""}
            nota = [nota_linea]
            if not d:
                nota.append("no figura en el documento oficial (solo " + "/".join(fuentes) + ")")
            if ln in RECIENTES:
                fila["Tipo probable"] = "cambio reciente: vale OSM"
                nota.append("cambio reciente: vale OSM; no es candidato")
            elif fila["Cargado"] != "no":
                fila["Tipo probable"] = "ya cargado"
            elif c in ep:
                gi = info_geometria(ln, c, ep, prod)
                fila["Tipo probable"] = gi["tipo"]
                if "nota_geo" in gi:
                    nota.append(gi["nota_geo"])
                if gi["tipo"] == "fraccionado de otro ramal":
                    fila["Ramal madre probable"] = gi["madre"]
                    nota.append(f"cobertura de la geometría oficial por la madre {gi['cob_madre']:.0%}, largo {gi['largo_ep']/1000:.1f} km")
                    fila["_madre_refs"] = gi["madre"]
                    fila["_cortes"] = gi.get("cortes", [])
                    if gi.get("cortes"):
                        fila["Punto de corte"] = " | ".join(f"{k['parada']} ({k['extremo']}; {k['lat']:.5f}, {k['lon']:.5f}; {k['dist_m']:.0f} m)" for k in gi["cortes"])
                        k0 = gi["cortes"][0]
                        fila["Corte lat"], fila["Corte lon"], fila["Corte distancia (m)"] = k0["lat"], k0["lon"], round(k0["dist_m"])
                    else:
                        nota.append("ambos extremos coinciden con cabeceras de la madre: mismo recorrido")
                elif gi["tipo"].startswith("variante"):
                    fila["Ramal madre probable"] = gi["madre"]
                    nota.append(f"geometría oficial cubierta {gi['cob_madre']:.0%} por {gi['madre']} y de largo parecido")
            else:
                fila["Tipo probable"] = "sin datos"
                nota.append("sin geometría oficial")
            if e1 and e1.get("modalidad") and e1["modalidad"] != "COMUN":
                nota.append(f"modalidad {e1['modalidad']}")
            fila["Nota"] = "; ".join(nota)
            filas.append(fila)
    df = pd.DataFrame(filas)
    df.to_json(os.path.join(HERE, "datos", "lista.json"), orient="records", force_ascii=False, indent=1)
    escribir_xlsx(df, os.path.join(HERE, "lista_ramales_oficiales.xlsx"))
    print(len(df), "ramales")
    print(df["Cargado"].value_counts())
    print(df[df["Cargado"] == "no"]["Tipo probable"].value_counts())
    print(df[df["Cargado"] != "no"]["Tipo probable"].value_counts())


def escribir_xlsx(df, path):
    cols = [c for c in df.columns if not c.startswith("_")]
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        df[cols].to_excel(xw, sheet_name="lista", index=False)
        ws = xw.sheets["lista"]
        ws.freeze_panes = "C2"
        ws.auto_filter.ref = ws.dimensions
        anchos = {"Línea": 7, "Código": 9, "Origen": 28, "Destino": 28, "Calificador": 18, "Tipo probable": 28, "Ramal madre probable": 14,
                  "Punto de corte": 60, "Nota": 90, "Estado de carga": 34}
        for i, c in enumerate(cols, 1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = anchos.get(c, 14)


if __name__ == "__main__":
    main()
