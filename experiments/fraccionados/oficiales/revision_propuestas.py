"""Revisión de propuestas de official_ref (relación OSM propuesta, sin official_ref): paso 2, geometría + texto + CuandoSubo -> Excel.

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/revision_propuestas.py"
Antes: revision_cs.py (datos/revision_cs.pkl). No escribe en OSM. Salidas: revision_propuestas.xlsx, datos/revision_propuestas.json y la columna
«Revisión de la propuesta» en datos/lista_con_prueba.json y lista_ramales_oficiales.xlsx.

Geometría: oficial (epok) y relación de producción densificadas a 10 m; % oficial sobre OSM = fracción de puntos del oficial a <= 50 m de la
relación; % OSM sobre oficial = al revés. Puntaje = el menor de los dos. Se prueban los dos sentidos del oficial; con puntajes parecidos (<= 0,03)
manda el que acerca más los extremos en el orden de marcha. Margen = puntaje del código propuesto menos el mejor de los demás códigos de la línea.
Veredicto: confirmada = ambos >= 85 %, margen >= 5 puntos, extremos <= 1000 m y bien orientados, geometría usable, CS no contradice;
rechazada = otro código encaja >= 5 puntos mejor (con >= 85 % o el propuesto < 85 %), o el propuesto < 50 %; el resto, dudosa.
"""
import json
import os
import pickle
import re
import sys
import unicodedata
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402
import lista_ramales as LR  # noqa: E402
import revision_comun as C  # noqa: E402

UMBRAL = 0.85
MARGEN = 0.05
EXT_MAX = 1000.0
FIT = 0.75
STOP = {"de", "del", "la", "el", "los", "las", "y", "a", "en", "por", "av", "avenida", "calle", "est", "estacion", "term", "terminal", "pte",
        "partido", "provincia", "ciudad", "autonoma", "buenos", "aires", "linea", "ramal", "ruta", "rn", "rp", "x", "hasta", "con", "sin"}


def toks(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return {t for t in re.findall(r"[a-z0-9]+", s) if len(t) >= 3 and t not in STOP}


def contiene(a, b):
    return len(a & b) / len(a) if a else np.nan


def texto_score(doc, r):
    """doc: ramal del documento; r: dict con name, frm, to, first, last. Devuelve (0..1, orientación) o (nan, '')."""
    if not doc:
        return np.nan
    o, d = toks(doc.get("origen")), toks(doc.get("destino"))
    ini, fin, nom = toks(r["frm"] + " " + r["first"]), toks(r["to"] + " " + r["last"]), toks(r["name"])

    def lado(a, x):
        c = [contiene(a, x), 0.5 * contiene(a, nom)]
        c = [v for v in c if not np.isnan(v)]
        return max(c) if c else np.nan

    def prom(v):
        v = [x for x in v if not np.isnan(x)]
        return float(np.mean(v)) if v else np.nan

    s1, s2 = prom([lado(o, ini), lado(d, fin)]), prom([lado(o, fin), lado(d, ini)])
    m = [x for x in (s1, s2) if not np.isnan(x)]
    return max(m) if m else np.nan


def cobertura(Pa, treeb):
    return float(np.isfinite(treeb.query(Pa, distance_upper_bound=C.RADIO)[0]).mean())


def ep_get(ep, letra):
    return ep.get(letra) or (ep.get("NN") if letra == "Ñ" else None)


def trabajar_linea(ln, filas, props, cs_all, routes):
    ln = str(ln)
    rels = C.cargar_produccion(ln)
    por_id = {str(r["shapeId"]): r for r in rels}
    ids = [str(r["shapeId"]) for r in rels]
    XY = {i: G.xy([p[0] for p in por_id[i]["points"]], [p[1] for p in por_id[i]["points"]]) for i in ids}
    DEN = {i: C.densificar(XY[i]) for i in ids}
    TREE = {i: cKDTree(DEN[i]) for i in ids}
    ep = C.cargar_epok(ln)
    doc = C.cargar_doc(ln)
    grupos = C.grupos_linea(ln, props)
    # oficial densificado por (código, sentido)
    OD, OT = {}, {}
    for cod, ss in ep.items():
        for s, e in ss.items():
            OD[(cod, s)] = C.densificar(e["xy"])
            OT[(cod, s)] = cKDTree(OD[(cod, s)])
    # matriz de cobertura relación x oficial
    A, B = {}, {}
    for i in ids:
        for k in OD:
            A[(i, k)] = cobertura(OD[k], TREE[i])     # oficial sobre OSM
            B[(i, k)] = cobertura(DEN[i], OT[k])      # OSM sobre oficial
    S = {kk: min(A[kk], B[kk]) for kk in A}
    # letras que no cierran
    letras_doc = sorted(doc)
    letras_ep = sorted(ep)
    letras_cs = sorted({c for (n, c) in (C.cs_codigo(r.get("shortName")) for r in routes.values() if isinstance(r, dict)) if n == ln and c})
    csd = cs_all.get(ln)
    sal = []
    for fila in filas:
        code = norm_code(fila["Código"])
        letra = code[len(ln):]
        mias = [i for i, p in props.items() if p["linea"] == ln and p["code"] == code]
        for rid in mias:
            p = props[rid]
            f = dict(linea=int(ln), codigo=code, relacion=rid, conf=p["conf"], fuente=p["fuente"], nombre=p["name"], geom_usable=p["geom_usable"] or "-",
                 _letras=(letras_doc, letras_cs, letras_ep))
            if rid not in por_id:
                f.update(sentido="", a=np.nan, b=np.nan, margen=np.nan, ext_ini=np.nan, ext_fin=np.nan, veredicto="dudosa", alt_codigo="", alt_rel="",
                         cs_frac=np.nan, cs_n=0, cs_estado="sin datos", texto=np.nan, nota="la relación no figura hoy en los recorridos de producción")
                sal.append(f)
                continue
            r = por_id[rid]
            P0, P1 = XY[rid][0], XY[rid][-1]
            notas = []
            e_p = ep_get(ep, letra)
            kp = (letra if letra in ep else ("NN" if letra == "Ñ" and "NN" in ep else None))
            # --- geometría
            best_other, best_other_k = 0.0, None
            for k in OD:
                if k[0] != kp and S[(rid, k)] > best_other:
                    best_other, best_other_k = S[(rid, k)], k
            alt_codigo = ""
            if kp is None:
                f.update(sentido="", a=np.nan, b=np.nan, margen=np.nan, ext_ini=np.nan, ext_fin=np.nan)
                notas.append(f"el código {code} no tiene geometría oficial (epok: {', '.join(letras_ep) or 'ninguna'})")
                sp = np.nan
                ok_geo = None
            else:
                cands = [(S[(rid, (kp, s))], s) for s in ep[kp]]
                mx = max(c[0] for c in cands)
                cercanos = [s for sc, s in cands if sc >= mx - 0.03]

                def ext(s):
                    e = ep[kp][s]["xy"]
                    return float(np.hypot(*(P0 - e[0]))), float(np.hypot(*(P1 - e[-1]))), float(np.hypot(*(P0 - e[-1]))), float(np.hypot(*(P1 - e[0])))
                s_best = min(cercanos, key=lambda s: ext(s)[0] + ext(s)[1])
                di, df_, dri, drf = ext(s_best)
                sp = S[(rid, (kp, s_best))]
                f.update(sentido=s_best, a=A[(rid, (kp, s_best))], b=B[(rid, (kp, s_best))], ext_ini=di, ext_fin=df_)
                f["margen"] = sp - best_other
                invertido = (dri + drf) < 0.7 * (di + df_) and (di + df_) > 500
                if invertido:
                    notas.append(f"extremos más cerca en sentido contrario ({dri:.0f}/{drf:.0f} m contra {di:.0f}/{df_:.0f} m)")
                ok_geo = (f["a"] >= UMBRAL and f["b"] >= UMBRAL and f["margen"] >= MARGEN and max(di, df_) <= EXT_MAX and not invertido)
                if best_other_k and best_other - sp >= MARGEN:
                    alt_codigo = ln + best_other_k[0]
                    if alt_codigo.endswith("NN"):
                        alt_codigo = ln + "Ñ"
                elif best_other_k and f["margen"] < MARGEN:
                    notas.append(f"la geometría no desempata con {ln}{best_other_k[0]} ({best_other:.0%} contra {sp:.0%})")
                # relación mejor para el oficial
                otras = [(S[(i, (kp, s_best))], i) for i in ids if i != rid and grupos.get(i) != code]
                f["alt_rel"] = ""
                if otras:
                    mo, io = max(otras)
                    if mo >= sp + MARGEN:
                        f["alt_rel"] = io
                        notas.append(f"la relación {io} ({grupos.get(io, '')}) encaja mejor con el {code} oficial {s_best} ({mo:.0%} contra {sp:.0%})")
            f.setdefault("alt_rel", "")
            f["alt_codigo"] = alt_codigo
            # --- texto
            st = r.get("stops") or []
            tr = dict(name=p["name"] or r.get("name", ""), frm=p["frm"], to=p["to"], first=st[0]["name"] if st else "", last=st[-1]["name"] if st else "")
            f["texto"] = texto_score(doc.get(letra), tr)
            if doc:
                sc = {l: texto_score(d, tr) for l, d in doc.items()}
                sc = {l: v for l, v in sc.items() if not np.isnan(v)}
                if sc and not np.isnan(f["texto"]):
                    mejor = max(sc, key=sc.get)
                    if mejor != letra and sc[mejor] >= f["texto"] + 0.25:
                        notas.append(f"el texto oficial se parece más al {ln}{mejor} ({sc[mejor]:.2f} contra {f['texto']:.2f})")
            if letra not in doc:
                notas.append(f"el código {code} no figura en el documento oficial")
            # --- CuandoSubo
            f.update(cs_frac=np.nan, cs_n=0, cs_estado="sin datos CS")
            if csd and csd["trips"]:
                idx = {x: j for j, x in enumerate(csd["rels"])}
                trips = csd["trips"]
                cod_cs = np.array([t[2] for t in trips])
                Fm = np.array([t[4] for t in trips]) >= FIT
                gcols = defaultdict(list)
                for x, j in idx.items():
                    gcols[grupos.get(x, f"sin:{x}")].append(j)
                fitg = {g: Fm[:, js].any(axis=1) for g, js in gcols.items()}
                if letra in set(cod_cs):
                    sel = cod_cs == letra
                    n = int(sel.sum())
                    fp = float(fitg[code][sel].mean()) if code in fitg else np.nan
                    otros = {g: float(v[sel].mean()) for g, v in fitg.items() if g != code}
                    go, fo = (max(otros.items(), key=lambda kv: kv[1]) if otros else ("", 0.0))
                    f["cs_n"] = n
                    f["cs_frac"] = float(Fm[sel, idx[rid]].mean())
                    if n < 10:
                        f["cs_estado"] = "poca data"
                    elif fp >= 0.7 and fo <= fp + 0.1:
                        f["cs_estado"] = "a favor"
                    elif fp < 0.5 and fo >= fp + 0.25:
                        f["cs_estado"] = "contradice"
                    else:
                        f["cs_estado"] = "débil"
                    notas.append(f"CS {letra}: {n} viajes, {fp:.0%} sobre el código (mejor otro: {go} {fo:.0%})")
                else:
                    f["cs_estado"] = "sin letra CS"
                    if code in fitg:
                        sel = fitg[code]
                        if sel.sum() >= 20:
                            c = Counter(cod_cs[sel]).most_common(2)
                            notas.append("el código no está en CS (CS: " + ", ".join(letras_cs) + "); viajes que encajan: " + ", ".join(f"CS {k} {v}" for k, v in c))
            # letras que no cierran
            if letras_doc and letras_cs and set(letras_doc) != set(letras_cs):
                notas.append(f"letras no cierran: oficial {LR.rango(letras_doc)}, CS {LR.rango(letras_cs)}, epok {LR.rango(letras_ep)}")
            elif letras_ep and set(letras_ep) != set(letras_doc) and letras_doc:
                notas.append(f"letras no cierran: oficial {LR.rango(letras_doc)}, epok {LR.rango(letras_ep)}")
            f["_letras"] = (letras_doc, letras_cs, letras_ep)
            # --- veredicto
            usable = not f["geom_usable"].lower().startswith("n")
            if not usable:
                notas.append("la geometría oficial de la línea no se usa (letras del shape distintas del PDF): " + (p["motivo"] or ""))
            v = "dudosa"
            otro_mejor = bool(alt_codigo)
            if kp is None:
                v = "dudosa"
            elif not usable:
                v = "dudosa"
            elif otro_mejor and (best_other >= UMBRAL or sp < UMBRAL):
                v = "rechazada"
            elif sp < 0.5:
                v = "rechazada"
            elif ok_geo and f["cs_estado"] != "contradice" and not f["alt_rel"]:
                v = "confirmada"
            if v == "confirmada" and f["conf"] == "baja":
                pass
            if f["cs_estado"] == "contradice" and v == "confirmada":
                v = "dudosa"
            f["veredicto"] = v
            f["nota"] = "; ".join(notas)
            sal.append(f)
    return sal


def norm_code(s):
    return re.sub(r"\s+", "", s).upper()


def _tarea(args):
    ln, filas, props, cs_all, routes = args
    return trabajar_linea(ln, filas, props, cs_all, routes)


def main():
    from concurrent.futures import ProcessPoolExecutor
    props = C.cargar_props()
    filas = C.filas_objetivo()
    cs_all = pickle.load(open(os.path.join(HERE, "datos", "revision_cs.pkl"), "rb"))
    routes = json.load(open("proyectoconsola/ROUTE_AGENCY_MAP.json", encoding="utf-8"))["routes"]
    por_linea = defaultdict(list)
    for f in filas:
        por_linea[str(f["Línea"])].append(f)
    print(len(filas), "códigos propuestos en", len(por_linea), "líneas", flush=True)
    tareas = [(ln, fs, props, {ln: cs_all.get(ln)}, routes) for ln, fs in sorted(por_linea.items(), key=lambda kv: int(kv[0]))]
    out = []
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(_tarea, tareas):
            out += r
    df = pd.DataFrame(out)
    # códigos de la lista sin ninguna relación revisada
    revisados = set(df["codigo"])
    faltan = [f["Código"] for f in filas if norm_code(f["Código"]) not in revisados]
    print("códigos sin relación en los CSV de propuestas:", faltan)
    df.drop(columns=["_letras"]).to_json(os.path.join(HERE, "datos", "revision_propuestas.json"), orient="records", force_ascii=False, indent=1)
    escribir(df, filas, faltan)
    print(pd.crosstab(df["conf"], df["veredicto"]))
    print(pd.crosstab(df["cs_estado"], df["veredicto"]))
    cod = df.groupby(["codigo", "conf"])["veredicto"].agg(lambda s: "rechazada" if "rechazada" in set(s) else ("dudosa" if "dudosa" in set(s) else "confirmada")).reset_index()
    print("por código:\n", pd.crosstab(cod["conf"], cod["veredicto"]))
    actualizar_lista(df, filas)


def veredicto_codigo(g):
    vs = set(g["veredicto"])
    return "rechazada" if "rechazada" in vs else ("dudosa" if "dudosa" in vs else "confirmada")


def actualizar_lista(df, filas_obj):
    lista = json.load(open(C.LISTA, encoding="utf-8"))
    resumen = {}
    for cod, g in df.groupby("codigo"):
        v = veredicto_codigo(g)
        alts = sorted({a for a in g["alt_codigo"] if a} | {("rel " + str(a)) for a in g["alt_rel"] if a})
        mot = "; ".join(sorted({n for n in g["nota"] if n and ("letras no cierran" not in n)}))[:300]
        resumen[cod] = f"{v}" + (f" (alternativa: {', '.join(alts)})" if alts and v != "confirmada" else "") + (f" — {mot}" if v != "confirmada" and mot else "")
    for r in lista:
        r["Revisión de la propuesta"] = resumen.get(norm_code(r["Código"]), "") if str(r["Estado de carga"]).startswith("relación OSM propuesta") else ""
    json.dump(lista, open(C.LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    d = pd.DataFrame(lista)
    LR.escribir_xlsx(d, os.path.join(HERE, "lista_ramales_oficiales.xlsx"))
    print("lista actualizada:", sum(1 for r in lista if r["Revisión de la propuesta"]), "filas con revisión")


def escribir(df, filas, faltan):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    cols = [("linea", "Línea"), ("codigo", "Código propuesto"), ("relacion", "Relación OSM"), ("sentido", "Sentido oficial"), ("conf", "Confianza original"),
            ("a", "% oficial sobre OSM"), ("b", "% OSM sobre oficial"), ("margen", "Margen contra la segunda mejor"), ("ext", "Extremos (m) ini / fin"),
            ("cs", "CS (fracción de viajes y n)"), ("cs_estado", "CS: estado"), ("texto", "Texto oficial (0-1)"), ("veredicto", "Veredicto"),
            ("alt", "Relación / código alternativo"), ("nota", "Nota")]
    d = df.copy()
    d["ext"] = [("" if np.isnan(a) else f"{a:.0f} / {b:.0f}") for a, b in zip(d["ext_ini"], d["ext_fin"])]
    d["cs"] = [("" if n == 0 else f"{f:.0%} (n {n})") for f, n in zip(d["cs_frac"].fillna(0), d["cs_n"])]
    d["alt"] = [" | ".join(x for x in (a, ("relación " + b) if b else "") if x) for a, b in zip(d["alt_codigo"], d["alt_rel"])]
    d = d.sort_values(["linea", "codigo", "relacion"])
    out = d[[c for c, _ in cols]].copy()
    out.columns = [n for _, n in cols]
    for c in ("% oficial sobre OSM", "% OSM sobre oficial", "Margen contra la segunda mejor"):
        out[c] = out[c].astype(float).round(3)
    out["Texto oficial (0-1)"] = out["Texto oficial (0-1)"].astype(float).round(2)
    path = os.path.join(HERE, "revision_propuestas.xlsx")
    pal = ["DDEBF7", "FCE4D6", "E2EFDA", "FFF2CC", "EDEDED", "E4DFEC"]
    colv = {"confirmada": "C6EFCE", "dudosa": "FFEB9C", "rechazada": "FFC7CE"}
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        out.to_excel(xw, sheet_name="relaciones", index=False)
        ws = xw.sheets["relaciones"]
        ws.freeze_panes = "D2"
        ws.auto_filter.ref = ws.dimensions
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="305496")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        anchos = [7, 12, 12, 10, 10, 11, 11, 12, 14, 18, 14, 10, 12, 22, 110]
        for i, w in enumerate(anchos, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        lineas = sorted(out["Línea"].unique())
        cl = {ln: pal[k % len(pal)] for k, ln in enumerate(lineas)}
        iv = list(out.columns).index("Veredicto") + 1
        for row in ws.iter_rows(min_row=2):
            ln = row[0].value
            for c in row:
                c.fill = PatternFill("solid", fgColor=cl[ln])
            row[iv - 1].fill = PatternFill("solid", fgColor=colv[row[iv - 1].value])
            row[iv - 1].font = Font(bold=True)
        # resumen
        res = pd.crosstab([d["conf"]], d["veredicto"]).reset_index()
        res.to_excel(xw, sheet_name="resumen relaciones", index=False)
        cod = d.groupby(["linea", "codigo", "conf"]).apply(lambda g: pd.Series({
            "veredicto": veredicto_codigo(g), "relaciones": len(g),
            "alternativas": " | ".join(sorted({a for a in g["alt_codigo"] if a} | {"relación " + str(a) for a in g["alt_rel"] if a}))}), include_groups=False).reset_index()
        cod.to_excel(xw, sheet_name="por código", index=False)
        wc = xw.sheets["por código"]
        wc.freeze_panes = "A2"
        wc.auto_filter.ref = wc.dimensions
        for c in wc[1]:
            c.font = Font(bold=True)
        pd.crosstab(cod["conf"], cod["veredicto"]).reset_index().to_excel(xw, sheet_name="resumen por código", index=False)
        ln = []
        for l, g in d.groupby("linea"):
            ld, lc, le = g.iloc[0]["_letras"]
            ln.append(dict(linea=l, oficial=LR.rango(ld), CS=LR.rango(lc), epok=LR.rango(le), cierran="sí" if (set(ld) == set(lc) == set(le) or (not lc and set(ld) == set(le))) else "NO"))
        pd.DataFrame(ln).to_excel(xw, sheet_name="letras por línea", index=False)
        if faltan:
            pd.DataFrame({"código sin relación en los CSV": faltan}).to_excel(xw, sheet_name="sin relación", index=False)


if __name__ == "__main__":
    main()
