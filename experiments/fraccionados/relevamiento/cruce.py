"""Relevamiento, paso 3b (desde 2026-12-14): cruza los candidatos observados con CuandoSubo y con las fuentes oficiales.

Regla: un candidato sale solo de los GPS (repetición en `analizar.py` / `reclasificar.py`). CuandoSubo y lo oficial lo
respaldan o no; nunca crean uno. Un ramal oficial sin candidato observado queda «oficial, no observado» (puede estar dado
de baja, ser viejo o no prestarse).

CuandoSubo (`experiments/cs_confusion/salidas/<línea>.csv`, unidad viaje, 7 días de octubre; mapa route_id → terna
verificado solo en 12 líneas): ramal = shortName de la terna; % sobre los viajes con terna; cuentan los ramales >= 3 %.
Columna `cuandosubo` de candidatos.csv:
- «respalda (extremos: R p %)»: alguna palabra propia del texto del ramal R (no compartida por todos los ramales de CuandoSubo
  de la línea) aparece en las paradas cercanas a los extremos del candidato (columna lugar); si coinciden más de
  MAX_COINC ramales, no discrimina y no cuenta (igual para el texto oficial).
- «respalda (porcentaje: R p % vs q %)»: CuandoSubo ve más ramales (>= 3 %) que refs cargados en G1 + 34A y la parte del
  servicio del candidato (q) está a <= max(10 puntos, la mitad de p) del % de un ramal que no es el mayor. Es la más débil.
- «no respalda»: hay dato y no se cumple lo anterior. «sin dato»: no hay salida de CuandoSubo o < 30 viajes con terna.
Oficial: columnas `oficial_ramal`, `oficial_firmeza`, `oficial_fuente`, `oficial_sin_osm`:
- geométrica (GeoJSON epok de GCBA, bajado 2026-11-26, todos los ramales de las 129 líneas): fraccionado con un extremo del
  trazado a <= 300 m del giro = firme, <= 1000 m = media; trazado cubierto (pings a <= 60 m) >= 60 % = firme, >= 30 % = media.
- texto (CNRT, PDF bajados 2026-11-24, o página de GCBA; `arreglar OSM/fuentes_oficiales/<línea>/ramales.json`): si la
  geométrica no da, una palabra propia de origen / destino / calificador de un ramal aparece en el lugar del candidato = débil.
- `oficial_sin_osm`: el ramal está en `arreglar OSM/ramales_oficiales_sin_osm.csv` (oficial sin relación OSM, 2026-11-24).
Salidas: candidatos.csv (columnas agregadas, se recalculan en cada corrida), salidas/oficiales_por_linea.csv,
salidas/oficiales_no_observados.csv.
  python "prediccion colectivos/experiments/fraccionados/relevamiento/cruce.py"   (desde la raíz del proyecto)
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "salidas"
PC = AQUI.parents[2]
CS = PC / "experiments/cs_confusion/salidas"
OSM = PC.parent / "arreglar OSM"
G1P = PC / "data/ml/recorridos/g1_mas_propios/line_shapes"
MIN_CS, MIN_CS_VIAJES = 3.0, 30
MAX_COINC = 2   # una coincidencia por texto que señala más de 2 ramales no discrimina: no cuenta
STOP = set("""ESTACION AVENIDA PLAZA TERMINAL CALLE RUTA PROVINCIAL NACIONAL CENTRO TRASBORDO TRANSBORDO BARRIO PARTIDO
PROVINCIA BUENOS AIRES CIUDAD AUTONOMA LINEA DESDE HASTA IDA REGRESO VUELTA RAMAL ENTRE GENERAL PRESIDENTE DOCTOR
INGENIERO TENIENTE CORONEL PLAYA REGULACION PREDIO PUERTO SOBRE TRAZA RECORRIDO EXPRESO RAPIDO SEMIRRAPIDO COMUN
OMNIBUS CRUCE PUENTE CAMINO AUTOPISTA ACCESO LATERAL NORTE OESTE ESTE PARADA SUBTERRANEA""".split())


def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return s.upper()


def tokens(s) -> set:
    return {t for t in re.split(r"[^A-Z0-9]+", norm(s)) if len(t) >= 4 and not any(ch.isdigit() for ch in t) and t not in STOP}


def lugar_tokens(lugar) -> set:
    # solo los nombres de parada, sin ids ni distancias entre paréntesis
    return tokens(re.sub(r"\([^)]*\)", " ", str(lugar)))


def cuandosubo(ln: str):
    f = CS / f"{ln}.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f)
    d = d[(d.unidad == "viaje") & d.categoria.str.contains("|", regex=False)
          & ~d.categoria.str.startswith(("OTRA_LINEA", "FUERA_MAPA", "SIN_DATO"))]
    if d.n.sum() < MIN_CS_VIAJES:
        return None
    p = d.categoria.str.split("|", n=2, expand=True)
    d = d.assign(ramal=p[1].str.strip(), texto=p[1] + " " + p[2].fillna(""))
    g = d.groupby("ramal").agg(n=("n", "sum"), texto=("texto", lambda s: " ".join(s)))
    g["pct"] = 100 * g.n / g.n.sum()
    g = g[g.pct >= MIN_CS].sort_values("pct", ascending=False)
    g["expreso"] = g.index.str.contains(r"expreso|s-r[aá]pid", case=False, regex=True) | g.texto.str.contains(
        r"expreso|s-r[aá]pid", case=False, regex=True)
    toks = {r: tokens(t) for r, t in g.texto.items()}
    comun = set.intersection(*toks.values()) if toks else set()
    g["propias"] = [toks[r] - comun for r in g.index]
    return g


def refs_cargados(ln: str) -> list:
    f = G1P / f"{ln}.json"
    if not f.exists():
        return []
    rs = json.loads(f.read_text(encoding="utf-8"))["ramales"]
    return [str(r.get("officialRef") or r.get("shortName") or r.get("shapeId")) for r in rs]


def oficiales_texto(ln: str):
    f = OSM / "fuentes_oficiales" / ln / "ramales.json"
    if not f.exists():
        return [], []
    j = json.loads(f.read_text(encoding="utf-8"))
    rs = [{"codigo": f"{ln}{r['codigo']}", "origen": r.get("origen", ""), "destino": r.get("destino", ""),
           "calificador": r.get("calificador", "")} for r in j.get("ramales", [])]
    toks = {r["codigo"]: tokens(f"{r['origen']} {r['destino']} {r['calificador']}") for r in rs}
    comun = set.intersection(*toks.values()) if toks else set()
    for r in rs:
        r["propias"] = toks[r["codigo"]] - comun
    return rs, j.get("documentos", [])


def epok_modalidad(ln: str) -> dict:
    fs = sorted((OSM / "fuentes_oficiales" / ln).glob("GCBA_shape_epok_geojson_*.json"))
    if not fs:
        return {}
    out = {}
    for f in json.loads(fs[-1].read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        out[codigo_epok(p.get("l_r_s"))] = p.get("modalidad")
    return out


def codigo_epok(lrs) -> str:
    """'079BIDA (COMUN)' / '079BIDA' -> '79B'."""
    s = str(lrs or "").split(" (")[0]
    s = re.sub(r"(IDA|VUELTA)$", "", s)
    return s.lstrip("0")


def fecha_doc(docs) -> str:
    out = []
    for d in docs:
        m = re.search(r"(20\d\d-\d\d-\d\d)", d)
        fuente = "CNRT" if d.startswith("CNRT") else "GCBA página" if d.startswith("GCBA") else d.split("_")[0]
        out.append(f"{fuente} {m.group(1) if m else '?'}")
    return "; ".join(sorted(set(out)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    Cn = pd.read_csv(OUT / "candidatos.csv")
    Cn["linea"] = Cn.linea.astype(str)
    Cn = Cn.drop(columns=[c for c in ("cuandosubo", "oficial_ramal", "oficial_firmeza", "oficial_fuente", "oficial_sin_osm")
                          if c in Cn])
    SO = pd.read_csv(OSM / "ramales_oficiales_sin_osm.csv", encoding="utf-8-sig")
    SO["linea"] = SO.linea.astype(str)
    sin_osm = set(SO.codigo.astype(str))
    lineas = sorted(set(p.stem for p in G1P.glob("*.json") if p.stem.isdigit()), key=int)
    CSd = {ln: cuandosubo(ln) for ln in lineas}
    OFd = {ln: oficiales_texto(ln) for ln in lineas}
    col_cs, col_or, col_of, col_fu, col_so = [], [], [], [], []
    for r in Cn.itertuples():
        ln = r.linea
        lt = lugar_tokens(r.lugar)
        # CuandoSubo
        g = CSd.get(ln)
        if g is None or not len(g):
            col_cs.append("sin dato")
        else:
            ext = [i for i, pr in g.propias.items() if pr & lt]
            ext = ext if len(ext) <= MAX_COINC else []
            n_osm = len(set(refs_cargados(ln)))
            parte = Cn.at[r.Index, "parte_del_servicio_%"]
            if ext:
                col_cs.append("respalda (extremos: " + ", ".join(f"{i} {g.pct[i]:.0f} %" for i in ext) + ")")
            elif len(g) > n_osm and len(g) > 1:
                pm = [i for i in g.index[1:] if parte == parte and abs(parte - g.pct[i]) <= max(10.0, 0.5 * g.pct[i])]
                col_cs.append(("respalda (porcentaje: " + ", ".join(f"{i} {g.pct[i]:.0f} % vs {parte:.0f} %" for i in pm) + ")")
                              if pm else f"no respalda (CuandoSubo ve {len(g)} ramales >= 3 %)")
            else:
                col_cs.append(f"no respalda (CuandoSubo ve {len(g)} ramal{'es' if len(g) > 1 else ''} >= 3 %)")
        # oficial geométrico (epok)
        of = Cn.at[r.Index, "oficial"]
        cod, firm = "", ""
        if isinstance(of, str) and of:
            d = Cn.at[r.Index, "oficial_d_m"]
            c = Cn.at[r.Index, "oficial_cubre_%"]
            if str(r.tipo).startswith("fraccionado") and d == d:
                firm = "firme" if d <= 300 else "media" if d <= 1000 else ""
                det = f"extremo a {d:.0f} m"
            elif c == c:
                firm = "firme" if c >= 60 else "media" if c >= 30 else ""
                det = f"cubre {c:.0f} %"
            if firm:
                cod = codigo_epok(of)
                col_of.append(f"{firm} ({det})")
                col_fu.append("GCBA epok 2026-11-26")
        if not firm:
            rs, docs = OFd.get(ln, ([], []))
            m = [x["codigo"] for x in rs if x["propias"] & lt]
            if m and len(m) <= MAX_COINC:
                cod = ",".join(m)
                col_of.append("débil (texto: " + ", ".join(sorted(set().union(*[x["propias"] & lt for x in rs if x["codigo"] in m]))) + ")")
                col_fu.append(fecha_doc(docs))
            else:
                col_of.append("")
                col_fu.append("")
        col_or.append(cod)
        col_so.append(",".join(c for c in cod.split(",") if c in sin_osm) if cod else "")
    Cn["cuandosubo"] = col_cs
    Cn["oficial_ramal"] = col_or
    Cn["oficial_firmeza"] = col_of
    Cn["oficial_fuente"] = col_fu
    Cn["oficial_sin_osm"] = col_so
    Cn.to_csv(OUT / "candidatos.csv", index=False)

    # ---------------- por línea
    OR = pd.read_csv(OSM / "official_refs.csv")
    OR["relation_id"] = OR.relation_id.astype(str)
    filas, noobs = [], []
    for ln in lineas:
        refs = refs_cargados(ln)
        rs, docs = OFd[ln]
        mod = epok_modalidad(ln)
        cods = [x["codigo"] for x in rs] or sorted({c for c in mod if c})
        g = CSd[ln]
        c_ln = Cn[Cn.linea == ln]
        obs_firm = set()
        for cod, f in zip(c_ln.oficial_ramal, c_ln.oficial_firmeza):
            if isinstance(cod, str) and cod and isinstance(f, str) and f.startswith(("firme", "media")):
                obs_firm |= set(cod.split(","))
        obs_deb = set()
        for cod, f in zip(c_ln.oficial_ramal, c_ln.oficial_firmeza):
            if isinstance(cod, str) and cod and isinstance(f, str) and f.startswith("débil"):
                obs_deb |= set(cod.split(","))
        so = SO[SO.linea == ln]
        cs_cods = set()
        if g is not None:
            for i in g.index:
                k = re.sub(r"\s+", "", norm(i))
                if re.fullmatch(rf"{ln}[A-Z]", k):
                    cs_cods.add(k)
        # official_ref de lo cargado (official_refs.csv) por relación OSM
        sid = [str(r["shapeId"]) for r in json.loads((G1P / f"{ln}.json").read_text(encoding="utf-8"))["ramales"]]
        orr = OR[OR.relation_id.isin(sid)]
        oref = "; ".join(f"{a}: {b if b == b else '—'} ({c})" for a, b, c in zip(orr.relation_id, orr.official_ref, orr.confidence))
        for x in so.itertuples():
            c = str(x.codigo)
            if c in obs_firm:
                continue
            noobs.append({"linea": ln, "codigo": c, "origen": x.origen, "destino": x.destino,
                          "modalidad_epok": mod.get(c, ""), "documento": x.documento,
                          "candidato_debil_texto": c in obs_deb, "cuandosubo_lo_marca": c in cs_cods,
                          "estado": "oficial, no observado" + (" (CuandoSubo lo marca)" if c in cs_cods else "")})
        tipos = c_ln.tipo.value_counts()
        filas.append({
            "linea": ln, "recorridos_cargados": len(refs), "refs_cargados": ",".join(sorted(set(refs))),
            "n_refs_cargados": len(set(refs)), "official_ref_de_lo_cargado": oref,
            "ramales_oficiales": len(cods), "codigos_oficiales": ",".join(f"{c}{'*' if mod.get(c, 'COMUN') not in ('COMUN', None) else ''}" for c in cods),
            "documento_oficial": fecha_doc(docs) if docs else ("GCBA epok 2026-11-26" if mod else ""),
            "oficiales_sin_osm": ",".join(so.codigo.astype(str)),
            "cs_ramales_3pct": "" if g is None else " · ".join(f"{i} {p:.0f} %" for i, p in g.pct.items()),
            "n_cs_ramales_3pct": 0 if g is None else int((~g.expreso).sum()),
            "candidatos_fraccionado": int(tipos.get("fraccionado", 0)), "candidatos_ramal_efectivo": int(tipos.get("ramal_efectivo", 0)),
            "candidatos_subcargada": int(tipos.get("ramal_subcargada", 0) + tipos.get("fraccionado_subcargada", 0)),
            "sin_osm_observados": ",".join(sorted(set(so.codigo.astype(str)) & obs_firm)),
            "sin_osm_solo_texto": ",".join(sorted((set(so.codigo.astype(str)) & obs_deb) - obs_firm)),
            "sin_osm_solo_cuandosubo": ",".join(sorted((set(so.codigo.astype(str)) & cs_cods) - obs_firm - obs_deb)),
            "sin_osm_no_observados": ",".join(sorted(set(so.codigo.astype(str)) - obs_firm - obs_deb - cs_cods)),
        })
    L = pd.DataFrame(filas)
    L.to_csv(OUT / "oficiales_por_linea.csv", index=False)
    pd.DataFrame(noobs).to_csv(OUT / "oficiales_no_observados.csv", index=False)
    print(Cn.groupby("tipo").cuandosubo.apply(lambda s: s.str.split(" ").str[0].value_counts()).unstack(fill_value=0))
    print(Cn.groupby("tipo").oficial_firmeza.apply(lambda s: s.fillna("").str.split(" ").str[0].replace("", "ninguna").value_counts()).unstack(fill_value=0))
    pri = ["177", "159", "193", "79", "86", "91", "51", "176", "70", "133", "65", "76", "2", "109"]
    for ln in pri:
        print("----", ln)
        for k, v in L.set_index("linea").loc[ln].items():
            print(f"  {k}: {v}")
    print("oficiales sin OSM no observados", len(noobs), "de", len(SO))


if __name__ == "__main__":
    sys.exit(main())
