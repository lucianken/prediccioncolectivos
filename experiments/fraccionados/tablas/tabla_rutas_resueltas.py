import json, math, os, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

sys.stdout.reconfigure(encoding="utf-8")
BASE = "proyectoconsola-rutas/data"
OUT = "prediccion colectivos/experiments/fraccionados/RUTAS_RESUELTAS.xlsx"

CRIT = {
    "1": "Ramal único oficial y CuandoSubo no ve otro",
    "2": "officialRef completo (cada ramal oficial GCBA tiene su recorrido)",
    "3": "Confirmada por el usuario",
}
LINEAS = {
    "1": "1", "4": "2", "7": "2", "10": "1", "12": "3", "17": "1", "19": "1",
    "25": "1,2", "26": "1,2", "34": "3", "39": "3", "41": "1", "42": "3",
    "44": "1,2", "49": "1", "56": "1", "64": "2", "67": "1", "68": "2",
    "74": "1", "84": "1,2", "97": "1", "106": "2", "107": "2", "108": "1,2",
    "119": "1", "123": "1", "124": "1", "132": "3", "134": "1", "135": "1",
    "140": "1", "146": "1", "151": "3", "154": "1", "158": "1", "168": "3",
    "184": "1",
}


# Ramales que ya no circulan: se excluyen de la tabla aunque sigan en line_shapes.
with open("prediccion colectivos/experiments/fraccionados/tablas/officialref_docs.json", encoding="utf-8") as _f:
    DOCS = json.load(_f)

ANULADOS = {"68B": "anulado la semana del 2026-12-08 (era expreso), según el usuario"}


def km(pts):
    t = 0.0
    for (a, b), (c, d) in zip(pts, pts[1:]):
        x = math.radians(d - b) * math.cos(math.radians((a + c) / 2))
        y = math.radians(c - a)
        t += 6371.0 * math.hypot(x, y)
    return round(t, 1)


def desde_hasta(texto):
    if not texto:
        return "", ""
    s = texto.split(":", 1)[1] if ":" in texto else texto
    partes = [p.strip() for p in s.split("→")]
    partes = [p for p in partes if p and not p.lower().startswith("x ")]
    if len(partes) >= 2:
        return partes[0], partes[-1]
    return s.strip(), ""


def propio(linea, sid):
    p = f"{BASE}/recorridos_propios/{linea}/{sid}.json"
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None


def resumen_evidencia(pr):
    out = []
    ev = pr.get("evidencia") or {}
    for k, v in ev.items():
        if isinstance(v, list) and v:
            d = v[0].get("dice", "") if isinstance(v[0], dict) else str(v[0])
            out.append(f"{k}: {d[:220]}")
        elif isinstance(v, str):
            out.append(f"{k}: {v[:220]}")
    return " | ".join(out)


rows = []
for linea in sorted(LINEAS, key=int):
    with open(f"{BASE}/line_shapes/{linea}.json", encoding="utf-8") as f:
        data = json.load(f)
    crit = LINEAS[linea]
    crit_txt = "; ".join(CRIT[c] for c in crit.split(","))
    ramales = data.get("ramales", [])
    for r in sorted(ramales, key=lambda r: (r.get("shortName") or "", str(r.get("shapeId")))):
        if r.get("shortName") in ANULADOS:
            continue
        sid = str(r.get("shapeId", ""))
        pts = r.get("points") or []
        stops = r.get("stops") or r.get("paradas") or []
        pr = propio(linea, sid) if sid.startswith("propio") else None
        if pr:
            nombre = pr.get("nombre", r.get("name", ""))
            d, h = desde_hasta(pr.get("sentido") or nombre)
            fuente = f"Ruta propia ({pr.get('tipo','')})"
            madre = pr.get("relacion_osm_madre", "") or ""
            just = f"{crit_txt}. Ruta propia {pr.get('tipo','')}: {resumen_evidencia(pr)}"
            fecha = pr.get("fecha", "") or pr.get("fecha_alta", "")
        else:
            nombre = r.get("name", "")
            d, h = desde_hasta(nombre)
            fuente = "OSM"
            madre = ""
            just = crit_txt
            fecha = ""
        codigo = r.get("officialRef", "") or ""
        origen = "officialRef en OSM" if codigo else ""
        if fuente != "OSM" and codigo:
            origen = "Ruta propia (documento oficial en su evidencia)"
        if not codigo and sid in DOCS:
            dd = DOCS[sid]
            if dd.get("codigo"):
                codigo = f"{linea}{dd['codigo']}"
                origen = f"Documento oficial {dd['documento']}: {dd['dice']}"
            else:
                origen = f"Sin decidir: {dd['dice']}"
        rows.append([
            int(linea), r.get("shortName", ""), codigo,
            nombre, d, h, fuente,
            sid if fuente == "OSM" else madre,
            len(stops), km(pts), crit, just, fecha, origen,
        ])

wb = Workbook()
ws = wb.active
ws.title = "Rutas resueltas"
head = ["Línea", "Ramal", "Código oficial", "Nombre", "Desde", "Hasta",
        "Fuente", "Relación OSM (o madre)", "Paradas", "Largo km", "Criterio",
        "Justificación", "Fecha ruta propia", "Origen del código oficial"]
ws.append(head)
for row in rows:
    ws.append(row)

thin = Side(style="thin", color="BFBFBF")
hfill = PatternFill("solid", fgColor="1F4E78")
alt = PatternFill("solid", fgColor="EAF1F8")
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF")
    c.fill = hfill
    c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
PALETA = ["FDE2E4", "DCEBFA", "E2F0D9", "FFF2CC", "EADCF8", "D9F2EF", "FCE4D6", "E7E6E6"]
gruesa = Side(style="medium", color="404040")
prev, k = None, -1
for i in range(2, ws.max_row + 1):
    lin = ws.cell(i, 1).value
    nueva = lin != prev
    if nueva:
        k, prev = k + 1, lin
    fill = PatternFill("solid", fgColor=PALETA[k % len(PALETA)])
    propia = ws.cell(i, 7).value.startswith("Ruta propia")
    for j in range(1, len(head) + 1):
        c = ws.cell(i, j)
        c.border = Border(top=gruesa if nueva else thin, bottom=thin, left=thin, right=thin)
        c.alignment = Alignment(vertical="top", wrap_text=j in (4, 12))
        c.fill = fill
        c.font = Font(bold=(j == 1 and nueva) or (propia and j in (2, 7)),
                      color="000000" if (j != 1 or nueva) else "A0A0A0")
    if not nueva:
        ws.row_dimensions[i].outlineLevel = 1
ws.sheet_properties.outlinePr.summaryBelow = False
widths = [7, 9, 10, 48, 30, 30, 22, 14, 9, 9, 9, 80, 12, 70]
for j, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "B2"
ws.auto_filter.ref = ws.dimensions

ws2 = wb.create_sheet("Criterios")
ws2.append(["Criterio", "Significado"])
for k, v in CRIT.items():
    ws2.append([k, v])
ws2.append([])
ws2.append(["Fuente", "Recorridos de proyectoconsola origin/main 863cb26 (line_shapes r20261215b)"])
for k, v in ANULADOS.items():
    ws2.append([f"Excluido {k}", f"{v}; sigue en producción hasta el próximo reexport"])
ws2.column_dimensions["A"].width = 12
ws2.column_dimensions["B"].width = 90

wb.save(OUT)
print(len(rows), "filas,", len(LINEAS), "líneas ->", OUT)
print("sin officialRef:", sum(1 for r in rows if not r[2]))
