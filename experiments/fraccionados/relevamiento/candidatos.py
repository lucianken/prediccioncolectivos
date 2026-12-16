"""Relevamiento, paso 3: lista ordenada de candidatos y de salvedades, a partir de salidas/grupos.csv (de `analizar.py`).

Por candidato (clase `candidato`):
- fraccionado: punto de giro, parada más cercana de la línea (nombre, id y distancia), madre del sentido que termina y del que
  arranca con su km; propuesta de corte de paradas por id de nodo: última parada de la madre del fin con km <= km del giro
  + 50 m y primera de la madre del inicio con km >= km del giro − 50 m (prefijo / sufijo contiguo de la relación madre).
- ramal efectivo / variante local: extremos del corredor, paradas de la línea más cercanas a cada extremo, madre y km de
  salida / vuelta.
Orden: por salidas por día hábil (media sobre los días hábiles con datos de la línea, incluidos los días sin eventos).
«punto compartido»: otras >= 3 líneas tienen un grupo del mismo tipo a <= 500 m (terminal común o causa externa: el método
no lo distingue).
Desde 2026-12-14 suma los trazados de `reclasificar.py` (salidas/trazados.csv): `ramal_subcargada` y
`fraccionado_subcargada` (alternativas en una línea subcargada) y los `candidato` que estaban escondidos en una corrección
de trazado encadenada (tipo ramal_efectivo / variante_local, origen `reclasificacion_2026-12-14`).
Salidas: salidas/candidatos.csv, salidas/salvedades.csv
  python "prediccion colectivos/experiments/fraccionados/relevamiento/candidatos.py"   (desde la raíz del proyecto)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_PC = Path(__file__).resolve().parents[3]
if str(_PC) not in sys.path:
    sys.path.insert(0, str(_PC))

import numpy as np
import pandas as pd

from red.geometria import ShapeIndex

from experiments.fraccionados.relevamiento.extraer import SETS, dist_m

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "salidas"
DOW = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def ramales(ln):
    return {str(r["shapeId"]): r for r in json.loads((SETS["g1p"] / f"{ln}.json").read_text(encoding="utf-8"))["ramales"]}


def parada_cercana(rs, la, lo):
    best = None
    for r in rs.values():
        for s in r["stops"]:
            d = float(dist_m(la, lo, s["lat"], s["lng"]))
            if best is None or d < best[0]:
                best = (d, s)
    return (f"{best[1].get('name', '?')} ({best[1]['id']}, {best[0]:.0f} m)") if best else ""


def corte(r, km, lado):
    ix = ShapeIndex([tuple(p) for p in r["points"]], fast=False)
    st = r["stops"]
    k = np.array([ix.project(s["lat"], s["lng"])[0] for s in st]) / 1000
    if lado == "fin":
        i = np.flatnonzero(k <= km + 0.05)
        if not len(i):
            return ""
        s = st[i[-1]]
        return f"prefijo hasta {s.get('name', '?')} ({s['id']}, parada {i[-1] + 1} de {len(st)}, km {k[i[-1]]:.2f})"
    i = np.flatnonzero(k >= km - 0.05)
    if not len(i):
        return ""
    s = st[i[0]]
    return f"sufijo desde {s.get('name', '?')} ({s['id']}, parada {i[0] + 1} de {len(st)}, km {k[i[0]]:.2f})"


def fila_trazado(n, rs) -> dict:
    """Candidato que sale de `reclasificar.py` (trazado separado de una corrección de trazado) con tramo fuera."""
    a = [float(x) for x in n.extremo_a.split(",")]
    b = [float(x) for x in n.extremo_b.split(",")]
    md = str(n.madre).split(".")[0]
    tipo = ("ramal_subcargada" if n.decision == "subcargada_ramal"
            else "ramal_efectivo" if n.escala == "trazado" else "variante_local")
    return {"linea": n.line, "grupo": f"{n.grupo_origen}/{n.trazado}", "origen": "reclasificacion_2026-12-14",
            "salidas_habil": n.por_dia_habil, "salidas_sabado": n.por_dia_sabado, "salidas_domingo_feriado": n.por_dia_domingo,
            "dias": f"{n.dias}/{n.dias_linea}", "habiles": f"{n.habiles}/{n.habiles_linea}", "eventos": n.eventos,
            "dow_hab_max_%": n.dow_hab_max__, "coches_%_mediana": n.coches___mediana,
            "parte_del_servicio_%": n.parte_del_servicio__,
            "pasan_de_largo_por_dia": n.pasan_de_largo_por_dia, "horas_p10_p90": f"{n.hora_p10:.0f}–{n.hora_p90:.0f}",
            "oficial": n.oficial, "oficial_d_m": np.nan, "oficial_cubre_%": n.oficial_cubre__,
            "punto_compartido": False, "otras_lineas_500m": np.nan, "tipo": tipo, "punto": f"{n.extremo_a} → {n.extremo_b}",
            "lugar": f"{parada_cercana(rs, *a)} → {parada_cercana(rs, *b)}", "madre_fin": md, "km_fin": f"sale km {n.km_sale}",
            "madre_ini": md, "km_ini": f"vuelve km {n.km_vuelve}", "largo_med_m": n.largo_med_m, "perp_max_med_m": n.perp_max_med_m,
            "alternativas": n.alternativas,
            "corte_paradas": "trazado propio: paradas de la madre hasta la salida y desde la vuelta; en el tramo nuevo, paradas "
                             "propias con fuente (no hay en OSM)"}


def main():
    T = pd.read_csv(AQUI / "salidas/grupos.csv")
    T["line"] = T.line.astype(str)
    filas = []
    # trazados de reclasificar.py: giros subcargada (se arman como fraccionado desde su grupo) y tramos fuera
    TZ = pd.read_csv(AQUI / "salidas/trazados.csv") if (AQUI / "salidas/trazados.csv").exists() else pd.DataFrame()
    giros_sub = {}
    if len(TZ):
        TZ["line"] = TZ.line.astype(str)
        TZ = TZ.rename(columns=lambda c: c.replace("%", "_"))
        for n in TZ[TZ.decision.isin(["subcargada_ramal", "candidato"]) & TZ.tipo.eq("fuera")].itertuples():
            filas.append(fila_trazado(n, ramales(n.line)))
        giros_sub = {(n.line, int(n.grupo_origen)): (n.trazado, n.alternativas)
                     for n in TZ[TZ.decision.eq("subcargada_fraccionado")].itertuples()}
    es_sub = np.array([t == "fraccionado" and (l, g) in giros_sub for t, l, g in zip(T.tipo, T.line, T.grupo)], dtype=bool)
    sel = T[(T.clase == "candidato") | es_sub]
    for r in sel.itertuples():
        rs = ramales(r.line)
        sub = (r.line, r.grupo) in giros_sub and r.tipo == "fraccionado" and r.clase != "candidato"
        base = {"linea": r.line, "grupo": f"{r.grupo}/{giros_sub[(r.line, r.grupo)][0]}" if sub else str(r.grupo),
                "origen": "reclasificacion_2026-12-14" if sub else "relevamiento_2026-12-11",
                "alternativas": giros_sub[(r.line, r.grupo)][1] if sub else "", "salidas_habil": r.por_dia_habil, "salidas_sabado": r.por_dia_sabado,
                "salidas_domingo_feriado": r.por_dia_domingo, "dias": f"{r.dias}/{r.dias_linea}",
                "habiles": f"{r.habiles}/{r.habiles_linea}", "eventos": r.eventos}
        d = r._asdict()
        base.update({"dow_hab_max_%": T.loc[r.Index, "dow_hab_max_%"], "coches_%_mediana": T.loc[r.Index, "coches_%_mediana"],
                     "parte_del_servicio_%": T.loc[r.Index, "parte_del_servicio_%"],
                     "pasan_de_largo_por_dia": T.loc[r.Index, "pasan_de_largo_por_dia"],
                     "horas_p10_p90": f"{T.loc[r.Index, 'hora_p10']:.0f}–{T.loc[r.Index, 'hora_p90']:.0f}",
                     "oficial": T.loc[r.Index, "oficial"], "oficial_d_m": T.loc[r.Index, "oficial_d_m"],
                     "oficial_cubre_%": T.loc[r.Index, "oficial_cubre_%"],
                     "punto_compartido": T.loc[r.Index, "otras_lineas_500m"] >= 3,
                     "otras_lineas_500m": T.loc[r.Index, "otras_lineas_500m"]})
        if r.tipo == "fraccionado":
            mf, mi = str(int(r.madre_fin)), str(int(r.madre_ini))
            base.update({"tipo": "fraccionado_subcargada" if sub else "fraccionado", "punto": f"{r.lat:.5f},{r.lon:.5f}",
                         "lugar": parada_cercana(rs, r.lat, r.lon), "madre_fin": mf, "km_fin": f"{r.km_fin} de {r.L_madre_fin}",
                         "madre_ini": mi, "km_ini": f"{r.km_ini} de {r.L_madre_ini}",
                         "corte_paradas": f"{mf}: {corte(rs[mf], r.km_fin, 'fin')}; {mi}: {corte(rs[mi], r.km_ini, 'ini')}"})
        else:
            a = [float(x) for x in r.extremo_a.split(",")]
            b = [float(x) for x in r.extremo_b.split(",")]
            md = str(d["madre"]).split(".")[0]
            base.update({"tipo": "ramal_efectivo" if r.escala == "trazado" else "variante_local",
                         "punto": f"{r.extremo_a} → {r.extremo_b}",
                         "lugar": f"{parada_cercana(rs, *a)} → {parada_cercana(rs, *b)}",
                         "madre_fin": md, "km_fin": f"sale km {r.km_sale}", "madre_ini": md, "km_ini": f"vuelve km {r.km_vuelve}",
                         "largo_med_m": r.largo_med_m, "perp_max_med_m": r.perp_max_med_m,
                         "corte_paradas": "trazado propio: paradas de la madre hasta la salida y desde la vuelta; en el tramo "
                                          "nuevo, paradas propias con fuente (no hay en OSM)"})
        filas.append(base)
    Cn = pd.DataFrame(filas)
    orden = {"fraccionado": 0, "ramal_efectivo": 1, "variante_local": 2, "ramal_subcargada": 3, "fraccionado_subcargada": 4}
    Cn = Cn.sort_values(["tipo", "salidas_habil"], key=lambda s: s.map(orden) if s.name == "tipo" else -s)
    Cn.to_csv(OUT / "candidatos.csv", index=False)
    S = T[T.clase.isin(["desvio_obra", "feria_recurrente", "cambio_temporal", "cambio_set", "correccion_trazado"])].copy()
    S["dow_max"] = S.dow_max.map(lambda i: DOW[int(i)] if i == i and i >= 0 else "")
    cols = ["line", "grupo", "tipo", "clase", "lat", "lon", "extremo_a", "extremo_b", "eventos", "dias", "primer_dia",
            "ultimo_dia", "dow_max", "dow_max_%", "ventana3_%", "coches_%_mediana", "parte_del_servicio_%", "por_dia_habil",
            "madre", "madre_fin", "km_fin", "km_sale", "cub_g2_%", "cub_actual_%", "dias_lista"]
    S[[c for c in cols if c in S]].sort_values(["clase", "eventos"], ascending=[True, False]).to_csv(OUT / "salvedades.csv",
                                                                                                    index=False)
    print(Cn.groupby("tipo").size())
    print(S.groupby(["clase", "tipo"]).size())
    return Cn


if __name__ == "__main__":
    sys.exit(main())
