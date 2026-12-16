"""Arma RUTAS_REVISAR_CABA.xlsx y RUTAS_REVISAR_NACION.xlsx: líneas no resueltas.

Hojas: Resumen (una fila por línea), Rutas (una fila por ruta cargada),
Ramales oficiales (de fuentes_oficiales/<línea>/ramales.json) y Candidatos
(relevamiento/salidas/candidatos.csv).
"""
import csv, glob, json, math, os, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

sys.stdout.reconfigure(encoding="utf-8")
BASE = "proyectoconsola-rutas/data"
OFI = "arreglar OSM/fuentes_oficiales"
CAND = "prediccion colectivos/experiments/fraccionados/relevamiento/salidas/candidatos.csv"
OUTDIR = "prediccion colectivos/experiments/fraccionados"

RESUELTAS = {"1", "4", "7", "10", "12", "17", "19", "25", "26", "34", "39", "41", "42",
             "44", "49", "56", "64", "67", "68", "74", "84", "97", "106", "107", "108",
             "119", "123", "124", "132", "134", "135", "140", "146", "151", "154", "158",
             "168", "184"}
ANULADOS = {"68B"}

lineas = sorted((os.path.basename(p)[:-5] for p in glob.glob(f"{BASE}/line_shapes/*.json")
                 if not p.endswith("index.json")), key=int)
caba = {os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{OFI}/*/GCBA_pagina*")}


def km(pts):
    t = 0.0
    for (a, b), (c, d) in zip(pts, pts[1:]):
        x = math.radians(d - b) * math.cos(math.radians((a + c) / 2))
        t += 6371.0 * math.hypot(x, math.radians(c - a))
    return round(t, 1)


def desde_hasta(texto):
    if not texto:
        return "", ""
    s = texto.split(":", 1)[1] if ":" in texto else texto
    partes = [p.strip() for p in s.split("→") if p.strip() and not p.strip().lower().startswith("x ")]
    return (partes[0], partes[-1]) if len(partes) >= 2 else (s.strip(), "")


def leer(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def rutas_linea(linea):
    out = []
    data = leer(f"{BASE}/line_shapes/{linea}.json")
    for r in sorted(data.get("ramales", []), key=lambda r: (r.get("shortName") or "", str(r.get("shapeId")))):
        if r.get("shortName") in ANULADOS:
            continue
        sid = str(r.get("shapeId", ""))
        pp = f"{BASE}/recorridos_propios/{linea}/{sid}.json"
        pr = leer(pp) if sid.startswith("propio") and os.path.exists(pp) else None
        if pr:
            nombre = pr.get("nombre", r.get("name", ""))
            d, h = desde_hasta(pr.get("sentido") or nombre)
            fuente, rel = f"Ruta propia ({pr.get('tipo', '')})", pr.get("relacion_osm_madre", "") or ""
        else:
            nombre = r.get("name", "")
            d, h = desde_hasta(nombre)
            fuente, rel = "OSM", sid
        stops = r.get("stops") or r.get("paradas") or []
        out.append([int(linea), r.get("shortName", ""), r.get("officialRef", "") or "", nombre, d, h,
                    fuente, rel, len(stops), km(r.get("points") or [])])
    return out


def ramales_oficiales(linea):
    p = f"{OFI}/{linea}/ramales.json"
    if not os.path.exists(p):
        return None
    j = leer(p)
    docs = ", ".join(j.get("documentos", []))
    return [[int(linea), f"{linea}{r.get('codigo', '')}", r.get("origen", ""), r.get("destino", ""),
             r.get("calificador", "") or r.get("titulo_pagina", ""), docs] for r in j.get("ramales", [])]


with open(CAND, encoding="utf-8-sig") as f:
    cands = list(csv.DictReader(f))
CAND_COLS = [("linea", "Línea"), ("tipo", "Tipo"), ("lugar", "Lugar"), ("salidas_habil", "Salidas hábil"),
             ("salidas_sabado", "Salidas sábado"), ("salidas_domingo_feriado", "Salidas dom/fer"),
             ("coches_%_mediana", "Coches %"), ("parte_del_servicio_%", "Parte del servicio %"),
             ("oficial_ramal", "Ramal oficial que coincide"), ("oficial_firmeza", "Firmeza oficial"),
             ("cuandosubo", "CuandoSubo"), ("corte_paradas", "Corte de paradas")]


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


thin = Side(style="thin", color="BFBFBF")
gruesa = Side(style="medium", color="404040")
PALETA = ["FDE2E4", "DCEBFA", "E2F0D9", "FFF2CC", "EADCF8", "D9F2EF", "FCE4D6", "E7E6E6"]


def hoja(ws, head, rows, widths, wrap=()):
    ws.append(head)
    for r in rows:
        ws.append(r)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    prev, k = None, -1
    for i in range(2, ws.max_row + 1):
        lin = ws.cell(i, 1).value
        nueva = lin != prev
        if nueva:
            k, prev = k + 1, lin
        fill = PatternFill("solid", fgColor=PALETA[k % len(PALETA)])
        for j in range(1, len(head) + 1):
            c = ws.cell(i, j)
            c.border = Border(top=gruesa if nueva else thin, bottom=thin, left=thin, right=thin)
            c.alignment = Alignment(vertical="top", wrap_text=j in wrap)
            c.fill = fill
            if j == 1:
                c.font = Font(bold=nueva, color="000000" if nueva else "A0A0A0")
        if not nueva:
            ws.row_dimensions[i].outlineLevel = 1
    ws.sheet_properties.outlinePr.summaryBelow = False
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


def armar(nombre, conjunto):
    resumen, rutas, ofis, cs = [], [], [], []
    for linea in conjunto:
        rr = rutas_linea(linea)
        oo = ramales_oficiales(linea)
        cc = [c for c in cands if c["linea"] == linea]
        codigos = {r[2] for r in rr if r[2]}
        for o in oo or []:
            n = sum(1 for r in rr if r[2] == o[1])
            ofis.append(o + [n if n else "no"])
        sin_ruta = [o[1] for o in (oo or []) if o[1] not in codigos]
        fuera = sorted({r[1] or "?" for r in rr if not r[2]})
        fuertes = [c for c in cc if c["tipo"] != "variante_local" and (num(c["salidas_habil"]) or 0) >= 10]
        resumen.append([int(linea), len(rr), len({r[1] for r in rr}),
                        "sin documento" if oo is None else len(oo),
                        ", ".join(sin_ruta), ", ".join(fuera), len(cc), len(fuertes)])
        rutas += rr
        for c in sorted(cc, key=lambda c: -(num(c["salidas_habil"]) or 0)):
            cs.append([int(c["linea"])] + [num(c[k]) for k, _ in CAND_COLS[1:]])
    wb = Workbook()
    hoja(wb.active, ["Línea", "Rutas cargadas", "Ramales cargados", "Ramales oficiales",
                     "Ramales oficiales sin ruta cargada", "Ramales cargados sin código oficial",
                     "Candidatos relevamiento", "Candidatos ≥ 10 salidas/día hábil (sin variantes locales)"],
         resumen, [7, 10, 10, 11, 30, 30, 12, 18])
    wb.active.title = "Resumen"
    hoja(wb.create_sheet("Rutas"), ["Línea", "Ramal", "Código oficial", "Nombre", "Desde", "Hasta",
                                     "Fuente", "Relación OSM (o madre)", "Paradas", "Largo km"],
         rutas, [7, 9, 10, 48, 30, 30, 22, 14, 9, 9], wrap=(4,))
    hoja(wb.create_sheet("Ramales oficiales"), ["Línea", "Código", "Origen", "Destino", "Calificador",
                                                 "Documento", "Rutas cargadas con ese código"],
         ofis, [7, 9, 35, 35, 25, 35, 12])
    hoja(wb.create_sheet("Candidatos relevamiento"), [h for _, h in CAND_COLS], cs,
         [7, 14, 35, 9, 9, 9, 9, 10, 12, 18, 30, 60], wrap=(3, 11, 12))
    nota = wb.create_sheet("Fuentes")
    for fila in [["Rutas", "proyectoconsola origin/main 863cb26 (line_shapes r20261215b); 68B excluido (anulado)"],
                 ["Código oficial", "officialRef de la copia de producción: puede estar atrasado respecto de OSM (las nacionales no se refrescaron tras la subida del 2026-11-26)"],
                 ["Ramales oficiales", "arreglar OSM/fuentes_oficiales/<línea>/ramales.json"],
                 ["Candidatos", "relevamiento 2026-12-11, 25 días sep–oct 2026"]]:
        nota.append(fila)
    nota.column_dimensions["A"].width = 18
    nota.column_dimensions["B"].width = 120
    out = f"{OUTDIR}/{nombre}"
    wb.save(out)
    print(out, len(conjunto), "líneas,", len(rutas), "rutas,", len(ofis), "ramales oficiales,", len(cs), "candidatos")


pend = [l for l in lineas if l not in RESUELTAS]
armar("RUTAS_REVISAR_CABA.xlsx", [l for l in pend if l in caba])
armar("RUTAS_REVISAR_NACION.xlsx", [l for l in pend if l not in caba])
