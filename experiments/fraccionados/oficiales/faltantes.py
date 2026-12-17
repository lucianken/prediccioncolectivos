"""Listado de lo que falta y eliminación (solo lectura; no escribe en OSM).

Uso (desde la raíz): python "prediccion colectivos/experiments/fraccionados/oficiales/faltantes.py"
Entradas: datos/lista_con_prueba.json (543 ramales oficiales), datos/revision_propuestas.json (veredictos por relación) y los recorridos de
producción de proyectoconsola-osm/data/line_shapes (refrescados desde OSM con los official_ref ya cargados; officialRef sin espacios).
Salidas: faltantes_2026-12-15.xlsx y datos/faltantes_2026-12-15.json.

Estado: un código está resuelto si alguna relación de producción lleva ese officialRef (o un recorrido propio lo lleva). Una (código, sentido) está
«tomada» si una relación con ese officialRef es la que mejor la cubre. Eliminación: se recalcula la geometría de cada relación libre (sin officialRef)
contra los (código, sentido) NO tomados, con los mismos umbrales de la revisión (>= 85 % en los dos sentidos de cobertura a 50 m, margen >= 5 puntos
sobre el mejor otro código libre, extremos <= 1000 m y bien orientados, geometría oficial usable, CuandoSubo no contradice, ninguna otra relación libre
encaja >= 5 puntos mejor). Caso (a): un solo código oficial sin relación y una sola relación libre (ida + vuelta) con cobertura >= 75 % en ambos sentidos.
"""
import json
import os
import re
import sys
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402
import revision_comun as C  # noqa: E402

C.LS = "proyectoconsola-osm/data/line_shapes"
UMBRAL, FIT_A, MARGEN, EXT_MAX = 0.85, 0.75, 0.05, 1000.0
FECHA = "2026-12-15"


def ncode(s):
    return re.sub(r"\s+", "", s or "").upper()


def pct(x):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.0%}"


def num(x, d):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def oficial_real(f):
    """Código que figura en el documento oficial o en el epok (no solo en CuandoSubo) y no es variante."""
    return ("CNRT" in f["Fuentes"] or "epok" in f["Fuentes"]) and f["Tipo probable"] != "variante del mismo trazado de otro ramal"


def analizar_linea(ln, filas, rev_rows, props):
    ln = str(ln)
    rels = C.cargar_produccion(ln)
    ids = [str(r["shapeId"]) for r in rels]
    por_id = {str(r["shapeId"]): r for r in rels}
    oref = {i: ncode(por_id[i].get("officialRef")) for i in ids}
    ep = C.cargar_epok(ln)

    def key_for(code):
        letra = code[len(ln):]
        if letra in ep:
            return letra
        if letra == "Ñ" and "NN" in ep:
            return "NN"
        return None

    XY = {i: G.xy([p[0] for p in por_id[i]["points"]], [p[1] for p in por_id[i]["points"]]) for i in ids if re.fullmatch(r"\d+", i)}
    DEN = {i: C.densificar(XY[i]) for i in XY}
    TREE = {i: cKDTree(DEN[i]) for i in XY}
    OD, OT = {}, {}
    for cod, ss in ep.items():
        for s, e in ss.items():
            OD[(cod, s)] = C.densificar(e["xy"])
            OT[(cod, s)] = cKDTree(OD[(cod, s)])
    A, B = {}, {}
    for i in XY:
        for k in OD:
            A[(i, k)] = float(np.isfinite(TREE[i].query(OD[k], distance_upper_bound=C.RADIO)[0]).mean())
            B[(i, k)] = float(np.isfinite(OT[k].query(DEN[i], distance_upper_bound=C.RADIO)[0]).mean())
    S = {kk: min(A[kk], B[kk]) for kk in A}

    def ext(i, k):
        e = ep[k[0]][k[1]]["xy"]
        P0, P1 = XY[i][0], XY[i][-1]
        return (float(np.hypot(*(P0 - e[0]))), float(np.hypot(*(P1 - e[-1]))),
                float(np.hypot(*(P0 - e[-1]))), float(np.hypot(*(P1 - e[0]))))

    # --- estado: códigos resueltos y (clave, sentido) tomadas
    codigos = {ncode(f["Código"]): f for f in filas}
    resueltos = {}   # código -> [descripción de la relación]
    tomadas = {}     # (clave, sentido) -> id de relación
    for i in ids:
        c = oref[i]
        if not c:
            continue
        if not re.fullmatch(r"\d+", i):  # propio
            resueltos.setdefault(c, []).append(i)
            k = key_for(c)
            if k:
                for s in ep[k]:
                    tomadas.setdefault((k, s), i)
            continue
        resueltos.setdefault(c, []).append(i)
        k = key_for(c)
        if k:
            s = max(ep[k], key=lambda s_: S[(i, (k, s_))])
            tomadas.setdefault((k, s), i)
    libres = [i for i in XY if not oref[i]]
    sin_resolver = [c for c in codigos if c not in resueltos]

    # --- candidatos por relación libre (contra claves no tomadas)
    cand = {}
    for i in libres:
        porcod = {}
        for k in ep:
            ss = [s for s in ep[k] if (k, s) not in tomadas]
            if not ss:
                continue
            sc = [(S[(i, (k, s))], s) for s in ss]
            mx = max(v for v, _ in sc)
            cerc = [s for v, s in sc if v >= mx - 0.03]
            s_best = min(cerc, key=lambda s: ext(i, (k, s))[0] + ext(i, (k, s))[1])
            di, df_, dri, drf = ext(i, (k, s_best))
            invertido = (dri + drf) < 0.7 * (di + df_) and (di + df_) > 500
            porcod[k] = dict(key=k, s=s_best, sp=S[(i, (k, s_best))], a=A[(i, (k, s_best))], b=B[(i, (k, s_best))],
                             di=di, df=df_, invertido=invertido)
        # mejor y rival (contra libres) y rival original (contra todo)
        orden = sorted(porcod.values(), key=lambda d: -d["sp"])
        todas = {}
        for k in ep:
            for s in ep[k]:
                todas[(k, s)] = S[(i, (k, s))]
        cand[i] = dict(orden=orden, todas=todas)

    def alt_libre(i, d):
        """Otra relación libre que encaja >= 5 puntos mejor con la misma clave y sentido."""
        k = (d["key"], d["s"])
        o = [(S[(j, k)], j) for j in libres if j != i]
        if not o:
            return None
        mo, jo = max(o)
        return (jo, mo) if mo >= d["sp"] + MARGEN else None

    def mejor_otro_original(i, key):
        o = [(v, kk) for kk, v in cand[i]["todas"].items() if kk[0] != key]
        return max(o) if o else (0.0, None)

    def nombre_clave(k):
        return ln + ("Ñ" if k == "NN" else k)

    revs_por_rel = defaultdict(list)
    for r in rev_rows:
        revs_por_rel[str(r["relacion"])].append(r)

    # --- motor general sobre las relaciones libres
    firmes = {}  # id relación -> dict
    for i in libres:
        orden = cand[i]["orden"]
        if not orden:
            continue
        top = orden[0]
        seg = orden[1]["sp"] if len(orden) > 1 else 0.0
        margen = top["sp"] - seg
        code = nombre_clave(top["key"])
        row = next((r for r in revs_por_rel.get(i, []) if ncode(r["codigo"]) == code), None)
        prev = revs_por_rel.get(i, [])
        ok = (top["a"] >= UMBRAL and top["b"] >= UMBRAL and margen >= MARGEN and max(top["di"], top["df"]) <= EXT_MAX and not top["invertido"])
        usable = True
        cs_ok = True
        if row:
            usable = not str(row["geom_usable"]).lower().startswith("n")
            cs_ok = row["cs_estado"] != "contradice"
        al = alt_libre(i, top)
        # margen original (contra todos los códigos, tomados o no) y su rival
        riv_sc, riv_k = mejor_otro_original(i, top["key"])
        margen_orig = top["sp"] - riv_sc
        riv_tomado = bool(riv_k) and riv_k in tomadas
        riv_resuelto = bool(riv_k) and nombre_clave(riv_k[0]) in resueltos
        # casos permitidos: (b) propuesta dudosa del mismo código con duda por empate; (c) rechazada con alternativa
        caso = None
        if row and row["veredicto"] == "dudosa" and margen_orig < MARGEN and (riv_tomado or riv_resuelto):
            caso = "b"
        elif row and row["veredicto"] == "confirmada":
            caso = "confirmada"
        elif any(r["veredicto"] == "rechazada" and ncode(r.get("alt_codigo") or "") == code for r in prev):
            caso = "c_codigo"
        elif any(r["veredicto"] == "rechazada" and str(r.get("alt_rel") or "") == i and ncode(r["codigo"]) == code for r in rev_rows):
            caso = "c_relacion"
        cand[i]["top"] = dict(code=code, **{k: top[k] for k in ("key", "s", "sp", "a", "b", "di", "df")}, margen=margen, segundo=seg, ok_geo=ok,
                              usable=usable, cs_ok=cs_ok, alt=al, row=row, caso=caso, margen_orig=margen_orig,
                              rival=(nombre_clave(riv_k[0]) + " " + riv_k[1]) if riv_k else "", rival_sc=riv_sc, rival_tomado=riv_tomado or riv_resuelto,
                              rival_rel=tomadas.get(riv_k, "") if riv_k else "")
        if ok and usable and cs_ok and not al and caso and code in codigos and code not in resueltos:
            firmes[i] = cand[i]["top"]
    return dict(ln=ln, ids=ids, oref=oref, ep=ep, codigos=codigos, resueltos=resueltos, tomadas=tomadas, libres=libres,
                sin_resolver=sin_resolver, cand=cand, firmes=firmes, S=S, A=A, B=B, XY=XY, ext=ext, key_for=key_for,
                por_id=por_id, mejor_otro_original=mejor_otro_original, nombre_clave=nombre_clave)


def tarea(args):
    ln, filas, rev_rows, props = args
    R = analizar_linea(ln, filas, rev_rows, props)
    # lo serializable
    out = dict(ln=ln, ids=R["ids"], oref=R["oref"], resueltos=R["resueltos"], tomadas={f"{k[0]}|{k[1]}": v for k, v in R["tomadas"].items()},
               libres=R["libres"], sin_resolver=R["sin_resolver"], firmes=R["firmes"])
    out["cand"] = {i: dict(top=v.get("top"), orden=v["orden"][:3]) for i, v in R["cand"].items()}
    # casos (a): un código oficial sin relación y una sola relación libre (ida + vuelta)
    U = [c for c in R["sin_resolver"] if oficial_real(R["codigos"][c])]
    F = R["libres"]
    a = None
    if len(U) == 1 and 1 <= len(F) <= 2:
        c = U[0]
        k = R["key_for"](c)
        if k is None:
            a = dict(code=c, estado="sin geometría oficial: no se puede comprobar", rels=F)
        else:
            det = []
            ok = True
            usados = set()
            for i in F:
                ss = [s for s in R["ep"][k] if (k, s) not in R["tomadas"]]
                if not ss:
                    ok = False
                    det.append(dict(rel=i, error="los dos sentidos del código ya están tomados"))
                    continue
                sc = sorted(((R["S"][(i, (k, s))], s) for s in ss), reverse=True)
                v, s = sc[0]
                di, df_, dri, drf = R["ext"](i, (k, s))
                inv = (dri + drf) < 0.7 * (di + df_) and (di + df_) > 500
                det.append(dict(rel=i, sentido=s, a=R["A"][(i, (k, s))], b=R["B"][(i, (k, s))], sp=v, di=di, df=df_, invertido=inv))
                usados.add(s)
                if not (R["A"][(i, (k, s))] >= FIT_A and R["B"][(i, (k, s))] >= FIT_A and max(di, df_) <= EXT_MAX and not inv):
                    ok = False
            if len(F) == 2 and len(usados) < 2:
                ok = False
                det.append(dict(error="las dos relaciones libres cubren el mismo sentido"))
            a = dict(code=c, estado="firme" if ok else "contradice la geometría", rels=F, det=det)
    out["a"] = a
    out["U"] = U
    return out


def main():
    from concurrent.futures import ProcessPoolExecutor
    import pandas as pd
    lista = json.load(open(os.path.join(HERE, "datos", "lista_con_prueba.json"), encoding="utf-8"))
    rev = json.load(open(os.path.join(HERE, "datos", "revision_propuestas.json"), encoding="utf-8"))
    props = C.cargar_props()
    por_linea = defaultdict(list)
    for f in lista:
        por_linea[str(f["Línea"])].append(f)
    rev_ln = defaultdict(list)
    for r in rev:
        rev_ln[str(r["linea"])].append(r)
    tareas = [(ln, fs, rev_ln.get(ln, []), {}) for ln, fs in sorted(por_linea.items(), key=lambda kv: int(kv[0]))]
    res = {}
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(tarea, tareas):
            res[r["ln"]] = r
    json.dump(res, open(os.path.join(HERE, "datos", f"faltantes_{FECHA}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    construir(res, lista, rev, props)


def construir(res, lista, rev, props):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    import pandas as pd

    rev_por_code = defaultdict(list)
    for r in rev:
        rev_por_code[ncode(r["codigo"])].append(r)
    rev_por_rel = defaultdict(list)
    for r in rev:
        rev_por_rel[str(r["relacion"])].append(r)
    nombres = {}
    for ln in res:
        for r in C.cargar_produccion(ln):
            nombres[str(r["shapeId"])] = (r.get("name") or "")

    firmes_rel = {}   # relación -> dict con caso y cadena
    for ln, R in res.items():
        for i, top in R["firmes"].items():
            if top["caso"] != "confirmada":
                firmes_rel[i] = dict(ln=ln, **top)

    pasan = []   # filas hoja «Pasan a firme»
    por_codigo_firme = defaultdict(list)  # código -> filas
    for ln, R in res.items():
        tom = R["tomadas"]
        # asignaciones por (a)
        a = R["a"]
        if a and a["estado"] == "firme":
            c = a["code"]
            cad = (f"(a) Eliminación pura. En la línea {ln} el único código oficial sin relación es {c}; las demás relaciones y códigos ya están emparejados por los official_ref "
                   f"cargados en OSM. Queda libre una sola relación (ida y vuelta): " + " y ".join(a["rels"]) + ". Geometría contra el oficial de " + c + ": " +
                   "; ".join(f"{d['rel']} ({d['sentido']}) cubre {pct(d['a'])} del oficial y {pct(d['b'])} de sí misma, extremos a {d['di']:.0f}/{d['df']:.0f} m" for d in a["det"] if "a" in d) +
                   f". No contradice (>= {FIT_A:.0%} en los dos sentidos de cobertura, extremos <= {EXT_MAX:.0f} m). Pasa a firme: {c}.")
            for d in a["det"]:
                if "a" not in d:
                    continue
                pasan.append(dict(linea=int(ln), codigo=c, relacion=d["rel"], sentido=d["sentido"], caso="(a) un código sin relación y una sola relación libre",
                                  nombre=nombres.get(d["rel"], ""), a=d["a"], b=d["b"], margen=None, cadena=cad, previo=""))
                por_codigo_firme[c].append(d["rel"])
        for i, top in R["firmes"].items():
            if a and a["estado"] == "firme" and i in a["rels"] and top["code"] == a["code"]:
                continue  # ya listado como (a)
            code = top["code"]
            prev = rev_por_rel.get(i, [])
            rows = [r for r in prev if ncode(r["codigo"]) == code]
            row = rows[0] if rows else None
            tom_txt = ", ".join(f"{k.split('|')[0]} {k.split('|')[1]} → rel {v}" for k, v in sorted(tom.items()))
            if top["caso"] == "confirmada":
                continue  # ya estaba confirmada: no es eliminación
            prop_txt = "; ".join(f"{r['codigo']} ({r['veredicto']}, margen {num(r['margen'], 2)})" for r in prev) or "ninguna"
            if top["caso"] == "b":
                caso = "(b) propuesta dudosa: la duda era el empate con un código que ya está asignado a otra relación"
                antes = (f"Propuesta original: {code}, dudosa. Con todos los códigos de la línea, {code} {top['s']} empataba con {top['rival']} (margen original "
                         f"{top['margen_orig']:.2f}, {top['rival']} a {pct(top['rival_sc'])}); {top['rival']} ya figura en OSM con official_ref en la relación {top['rival_rel']}, "
                         f"así que deja de ser rival de esta relación.")
            else:
                caso = "(c) propuesta rechazada: la alternativa quedó libre y la confirma la geometría"
                antes = (f"Propuesta original: {prop_txt}, rechazada con alternativa " + (f"código {code}" if top["caso"] == "c_codigo" else f"relación {i} para el código {code}") +
                         f". {code} {top['s']} no tiene hoy ninguna relación con official_ref en OSM (sigue libre).")
            cadena = (f"{caso}. {antes} Hoy los official_ref cargados dejan tomados: {tom_txt or 'ninguno'}. Contra los (código, sentido) libres, la relación {i} "
                      f"({nombres.get(i, '')}) encaja con {code} {top['s']}: {pct(top['a'])} del oficial sobre OSM, {pct(top['b'])} de OSM sobre el oficial, extremos "
                      f"{top['di']:.0f}/{top['df']:.0f} m, margen {top['margen']:.2f} sobre el mejor otro código libre (puntaje {pct(top['segundo'])}); ninguna otra relación libre encaja >= 5 puntos mejor"
                      + ("; CuandoSubo: " + str(row["cs_estado"]) if row else "; CuandoSubo no se recomprobó para este par (otro código que el propuesto)") + ". Pasa a firme.")
            pasan.append(dict(linea=int(ln), codigo=code, relacion=i, sentido=top["s"], caso=caso, nombre=nombres.get(i, ""), a=top["a"], b=top["b"],
                              margen=top["margen"], cadena=cadena, previo=antes))
            por_codigo_firme[code].append(i)

    # --- hoja principal
    filas = []
    for ln, R in sorted(res.items(), key=lambda kv: int(kv[0])):
        for f in [x for x in lista if str(x["Línea"]) == ln]:
            c = ncode(f["Código"])
            if c in R["resueltos"]:
                continue
            revs = rev_por_code.get(c, [])
            veredictos = {r["veredicto"] for r in revs}
            confs = {r["conf"] for r in revs}
            tipo = f["Tipo probable"]
            se_hace = f["¿Se hace?"]
            if revs:
                if confs == {"baja"}:
                    cat = "relación OSM sin official_ref: confianza baja"
                elif "rechazada" in veredictos:
                    cat = "relación OSM sin official_ref: propuesta rechazada (con alternativa)" if any(r["alt_rel"] or r["alt_codigo"] for r in revs if r["veredicto"] == "rechazada") else "relación OSM sin official_ref: propuesta rechazada (sin alternativa)"
                elif "dudosa" in veredictos:
                    cat = "relación OSM sin official_ref: propuesta dudosa"
                else:
                    cat = "relación OSM sin official_ref: propuesta confirmada (sin subir)"
            else:
                if tipo == "fraccionado de otro ramal":
                    cat = {"sí": "ramal sin relación en OSM: fraccionado, se hace", "dudoso": "ramal sin relación en OSM: fraccionado, dudoso",
                           "no": "ramal sin relación en OSM: fraccionado, no se hace", "sin prueba": "ramal sin relación en OSM: fraccionado, sin prueba"}.get(se_hace, "ramal sin relación en OSM: fraccionado, sin prueba")
                elif tipo == "ramal con trazado propio":
                    cat = "ramal sin relación en OSM: trazado propio sin probar"
                elif tipo == "sin datos":
                    cat = "ramal sin relación en OSM: sin datos"
                elif tipo == "cambio reciente: vale OSM":
                    cat = "ramal sin relación en OSM: cambio reciente, vale OSM"
                elif tipo == "variante del mismo trazado de otro ramal":
                    cat = "ramal sin relación en OSM: variante del trazado de otro ramal"
                elif tipo == "ya cargado":
                    cat = "ramal sin relación en OSM: antes cargado, el valor se corrigió en OSM el 2026-12-15 y quedó sin relación"
                else:
                    cat = "ramal sin relación en OSM: " + tipo
            cands = []
            geo = []
            cs = []
            for r in sorted(revs, key=lambda r: (str(r["relacion"]), str(r["sentido"]))):
                cands.append(f"{r['relacion']} ({r['veredicto']}, confianza {r['conf']})")
                geo.append(f"rel {r['relacion']} {r['sentido'] or '-'}: oficial/OSM {pct(r['a'])}/{pct(r['b'])}, margen {num(r['margen'], 2)}, extremos {num(r['ext_ini'], 0)}/{num(r['ext_fin'], 0)} m"
                           + (f"; alternativa {r['alt_codigo']}" if r["alt_codigo"] else "") + (f"; relación {r['alt_rel']} encaja mejor" if r["alt_rel"] else ""))
                if r["cs_n"]:
                    cs.append(f"rel {r['relacion']}: CS {r['cs_estado']}, {pct(r['cs_frac'])} de {r['cs_n']} viajes")
                else:
                    cs.append(f"rel {r['relacion']}: {r['cs_estado']}")
            if not revs:
                geo.append(f"geometría disponible: {f['Geometría disponible']}" + (f"; ramal madre probable {f['Ramal madre probable']}" if f["Ramal madre probable"] else "")
                           + (f"; corte: {f['Punto de corte']}" if f["Punto de corte"] else ""))
                cs.append(f"fuentes: {f['Fuentes']}")
            giro = ""
            if f["Giros por día hábil"] not in ("", None) or f["Prueba del giro (detalle)"]:
                giro = f"¿Se hace? {se_hace or '-'}: " + (f"{f['Giros por día hábil']} giros por día hábil, {f['% días hábiles con giro']}% de los días hábiles. " if f["Giros por día hábil"] not in ("", None) else "") + (f["Prueba del giro (detalle)"] or "")
            elim = ""
            razon = ""
            if c in por_codigo_firme:
                rs = set(por_codigo_firme[c])
                total = {str(r["relacion"]) for r in revs}
                ok_n = len(rs | {str(r["relacion"]) for r in revs if r["veredicto"] == "confirmada"})
                elim = "pasa a firme por eliminación" if (not total or ok_n >= len(total | rs)) else f"pasa a firme por eliminación solo en parte ({ok_n} de {len(total | rs)} relaciones propuestas)"
                razon = " || ".join(p["cadena"] for p in pasan if p["codigo"] == c)
            else:
                a = R["a"]
                if a and a["code"] == c:
                    elim = "no: " + a["estado"]
                    razon = (f"Único código oficial sin relación de la línea y {len(a['rels'])} relación(es) libre(s) ({', '.join(a['rels'])}), pero " + a["estado"]
                             + ("; " + "; ".join(f"{d['rel']} ({d['sentido']}): oficial sobre OSM {pct(d.get('a'))}, OSM sobre oficial {pct(d.get('b'))}, extremos {d['di']:.0f}/{d['df']:.0f} m"
                                                 + (", orientación invertida" if d.get("invertido") else "") for d in a.get("det", []) if "a" in d) if a.get("det") else ""))
            filas.append({"Línea": int(ln), "Código": f["Código"], "Origen – destino": " – ".join(x for x in (f["Origen"], f["Destino"]) if x) + (f" ({f['Calificador']})" if f["Calificador"] else ""),
                          "Categoría": cat, "Relación(es) candidatas": "; ".join(cands) or (f"ramal madre {f['Ramal madre probable']}" if f["Ramal madre probable"] else ""),
                          "Evidencia: geometría": " | ".join(geo), "Evidencia: CuandoSubo": " | ".join(cs), "Evidencia: prueba del giro": giro,
                          "Eliminación": elim, "Razonamiento de la eliminación": razon, "Nota de la lista": f["Nota"]})
    df = pd.DataFrame(filas)

    # --- relaciones libres sin ninguna propuesta
    libres = []
    for ln, R in sorted(res.items(), key=lambda kv: int(kv[0])):
        for i in R["libres"]:
            if i in props or rev_por_rel.get(i):
                continue
            top = R["cand"].get(i, {}).get("top")
            libres.append({"Línea": int(ln), "Relación OSM": i, "Nombre": nombres.get(i, ""),
                           "Mejor código libre por geometría": (f"{top['code']} {top['s']} ({pct(top['a'])}/{pct(top['b'])}, margen {top['margen']:.2f})" if top else "sin geometría oficial para comparar"),
                           "Pasa a firme": "sí" if i in firmes_rel else ""})
    dfl = pd.DataFrame(libres)
    dfp = pd.DataFrame([{"Línea": p["linea"], "Código": p["codigo"], "Relación": p["relacion"], "Sentido oficial": p["sentido"], "Caso": p["caso"],
                         "Nombre de la relación": p["nombre"], "% oficial sobre OSM": round(p["a"], 3), "% OSM sobre oficial": round(p["b"], 3),
                         "Margen": (None if p["margen"] is None else round(p["margen"], 3)), "Razonamiento": p["cadena"]} for p in sorted(pasan, key=lambda p: (p["linea"], p["codigo"], p["relacion"]))])

    resumen = df.groupby("Categoría").size().reset_index(name="Ramales").sort_values("Ramales", ascending=False)
    tot = pd.DataFrame([{"Categoría": "TOTAL ramales oficiales sin resolver", "Ramales": int(len(df))},
                        {"Categoría": "  de ellos pasan a firme por eliminación", "Ramales": int(df["Eliminación"].str.startswith("pasa a firme").sum())}])
    resumen = pd.concat([resumen, tot], ignore_index=True)

    path = os.path.join(HERE, f"faltantes_{FECHA}.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        resumen.to_excel(xw, sheet_name="Resumen", index=False)
        df.to_excel(xw, sheet_name="Faltantes", index=False)
        dfp.to_excel(xw, sheet_name="Pasan a firme", index=False)
        dfl.to_excel(xw, sheet_name="Relaciones sin official_ref", index=False)
        for name, d in (("Resumen", resumen), ("Faltantes", df), ("Pasan a firme", dfp), ("Relaciones sin official_ref", dfl)):
            ws = xw.sheets[name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for j, col in enumerate(d.columns, 1):
                w = min(max(len(str(col)), int(d[col].astype(str).str.len().quantile(0.9)) if len(d) else 10) + 2, 60)
                ws.column_dimensions[get_column_letter(j)].width = w
                for row in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                    for cell in row:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="DDEBF7")
                cell.alignment = Alignment(wrap_text=True, vertical="center")
    print(resumen.to_string())
    print("pasan a firme (filas relación):", len(dfp), "códigos:", dfp["Código"].nunique() if len(dfp) else 0)
    print("relaciones libres sin propuesta:", len(dfl))
    print(dfp[["Línea", "Código", "Relación", "Caso"]].to_string() if len(dfp) else "")


if __name__ == "__main__":
    main()
