"""Tablas del experimento (sentido por route_id) a partir de data/ml/sentido_route_id/res/ (`analisis.py`).
Salida: experiments/sentido_route_id/salidas/ (tablas.md y csv por linea).
  python -m experiments.sentido_route_id.tablas [--B 1000]
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from experiments.sentido_route_id import logica as L
from experiments.sentido_route_id.analisis import CIRC, MAX_GEO_S, SAL, cargar
from experiments.servicio_recorrido.metricas_v2 import metricas as M

CLASES = (("F_sentido", "fantasma v0, causa otro sentido (masa pA·(1−y))"),
          ("N_sentido", "fuera de V a) sentido equivocado (pasos)"),
          ("N_cabecera", "fuera de V b) cabecera / entre viajes (pasos)"),
          ("N_cabecera_entre_viajes", "— b, entre viajes"),
          ("N_cabecera_fin_viaje_anterior", "— b, fin del viaje anterior"))
RES = ("correcto", "incorrecto", "sin_dato")
CRITERIO = 0.25


def pct(x, d):
    return round(100 * x / d, 1) if d else np.nan


def boot_ratio(n, d, B: int, seed: int = 0):
    """IC95 de sum(n)/sum(d) remuestreando clusters (posiciones de n y d)."""
    n, d = np.asarray(n, float), np.asarray(d, float)
    rng = np.random.default_rng(seed)
    r = np.empty(B)
    for b in range(B):
        i = rng.integers(0, len(n), len(n))
        r[b] = n[i].sum() / d[i].sum()
    return np.percentile(r, [2.5, 97.5])


def boot_mediana(x: pd.DataFrame, col: str, B: int, seed: int = 1):
    """IC95 del P50 de `col` remuestreando coche-dia (columna cd)."""
    g = [v for v in x.groupby("cd")[col].apply(np.array).values]
    rng = np.random.default_rng(seed)
    med = [np.median(np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)]
    return np.percentile(med, [2.5, 97.5])


def cobertura(md):
    cob, co, vi = cargar("cobertura"), cargar("coches"), cargar("viajes")
    g = cob.groupby("fase")[["n", "n_rid"]].sum().reindex(L.FASES)
    md.append("## 1. Cobertura\n\n### Pings con route_id por fase del viaje (129 líneas × 4 días)\n")
    t = pd.DataFrame({"fase": g.index, "pings": g.n.astype(int), "% con route_id": (100 * g.n_rid / g.n).round(1)})
    tot = cob[["n", "n_rid"]].sum()
    t.loc[len(t)] = ["total", int(tot.n), round(100 * tot.n_rid / tot.n, 1)]
    md.append(M.md(t.astype(str)))
    d = cob.groupby("day")[["n", "n_rid"]].sum()
    md.append("\nPor día: " + "; ".join(f"{k} {100 * r.n_rid / r.n:.1f} %" for k, r in d.iterrows()))
    pl = cob.groupby("line")[["n", "n_rid"]].sum()
    pl["f_pings"] = pl.n_rid / pl.n
    c = co.groupby("line")[["n_coche_dia", "n_coche_dia_rid", "n_rids"]].sum()
    pl["f_coche_dia"] = c.n_coche_dia_rid / c.n_coche_dia
    pl["rids_por_dia"] = c.n_rids / 4
    vi = vi.assign(con=vi.rid_viaje != "")
    pl["f_viajes"] = vi.groupby("line").con.mean()
    pf = cob.pivot_table(index="line", columns="fase", values=["n", "n_rid"], aggfunc="sum")
    for f in ("inicio", "medio", "fin", "entre_viajes"):
        pl[f"f_{f}"] = pf[("n_rid", f)] / pf[("n", f)]
    dl = cob.groupby(["line", "day"])[["n", "n_rid"]].sum().pipe(lambda x: x.n_rid / x.n)
    pl["dia_min"], pl["dia_max"] = dl.groupby("line").min(), dl.groupby("line").max()
    pl["clase"] = np.select([pl.f_pings >= 0.9, pl.f_pings < 0.01], ["siempre (>= 90 %)", "nunca (< 1 %)"], "a medias")
    pl = pl.sort_values("f_pings")
    pl.round(3).to_csv(SAL / "cobertura_por_linea.csv")
    k = pl.clase.value_counts()
    md.append("\n### Líneas por cobertura de pings\n")
    md.append(M.md(pd.DataFrame({"clase": k.index, "líneas": k.values}).astype(str)))
    q = pl.f_pings.quantile([0.1, 0.5, 0.9]).round(3)
    md.append(f"\nFracción de pings con route_id por línea, P10 / P50 / P90: {q.iloc[0]} / {q.iloc[1]} / {q.iloc[2]}.")
    md.append(f"\nCoche-día con algún route_id: {100 * c.n_coche_dia_rid.sum() / c.n_coche_dia.sum():.1f} % de "
              f"{int(c.n_coche_dia.sum())}. Viajes con route_id (>= 3 pings): {100 * vi.con.mean():.1f} % de {len(vi)}.")
    nunca = pl[pl.clase == "nunca (< 1 %)"].index.tolist()
    md.append(f"\nLíneas sin route_id (< 1 % de pings): {', '.join(nunca) if nunca else 'ninguna'}.")
    cols = ["f_pings", "f_coche_dia", "f_viajes", "f_inicio", "f_medio", "f_fin", "f_entre_viajes", "dia_min", "dia_max",
            "rids_por_dia"]
    md.append("\n### Las 12 de menor cobertura (fracciones)\n")
    md.append(M.md(pl.head(12)[cols].round(3).reset_index().astype(str)))
    return pl


def pureza(md):
    pu = cargar("pureza")
    pu = pu[~pu.line.isin(CIRC)]
    md.append("\n## 2. Pureza: ¿cada route_id apunta a un solo sentido? (sin 61 y 62)\n")
    rows, por_linea = [], {}
    for u in ("pings", "viajes"):
        x = pu[pu.unidad == u]
        r = x.groupby(["day", "line", "rid"]).n.agg(["sum", "max"])
        r = r.join(x.groupby(["day", "line"]).grupo.nunique().rename("ngr"), on=["day", "line"])
        r = r[r.ngr >= 2]
        rows.append({"unidad": u, "route_id (día-línea)": len(r), "n": int(r["sum"].sum()),
                     "pureza ponderada": round(r["max"].sum() / r["sum"].sum(), 4),
                     "% de n en route_id con pureza < 0,9": pct(r[r["max"] / r["sum"] < 0.9]["sum"].sum(), r["sum"].sum())})
        pli = r.groupby("line")[["sum", "max"]].sum()
        por_linea[u] = pli["max"] / pli["sum"]
    md.append(M.md(pd.DataFrame(rows).astype(str)))
    t = pd.DataFrame({"pureza_pings": por_linea["pings"], "pureza_viajes": por_linea["viajes"]})
    t.round(4).to_csv(SAL / "pureza_por_linea.csv")
    q = t.pureza_pings.quantile([0.1, 0.5, 0.9]).round(3)
    md.append(f"\nPor línea (pings; {len(t)} líneas): P10 {q.iloc[0]}, P50 {q.iloc[1]}, P90 {q.iloc[2]}. Bajo 0,9: " +
              (", ".join(f"{k} ({v:.2f})" for k, v in t[t.pureza_pings < 0.9].pureza_pings.sort_values().items())
               or "ninguna") + ".")
    for ln in ("39", "132", "42", "168"):
        if ln in t.index:
            md[-1] += f" {ln}: {t.pureza_pings[ln]:.3f}."


def vueltas(md, B):
    v = cargar("vueltas")
    v = v[~v.line.isin(CIRC)].copy()
    v["cd"] = v.day + "|" + v.line + "|" + v.vid
    md.append("\n## 3. Vuelta en la cabecera: route_id contra la geometría de v0 (sin 61 y 62)\n")
    k = v.tipo.value_counts()
    md.append(f"Vueltas: {len(v)}.\n")
    md.append(M.md(pd.DataFrame({"tipo": k.index, "vueltas": k.values, "%": (100 * k.values / k.sum()).round(1)})
                   .astype(str)))
    c = v[v.tipo == "cambia"]
    m = c.momento.value_counts().reindex(L.MOMENTOS).fillna(0).astype(int)
    md.append("\n### Primer ping con el route_id nuevo (vueltas que cambian)\n")
    md.append(M.md(pd.DataFrame({"momento": m.index, "vueltas": m.values, "%": (100 * m.values / m.sum()).round(1)})
                   .astype(str)))
    rows = []
    for col, nom, x in (("d_nuevo", "primer ping con el route_id nuevo − salida (vueltas que cambian)", c),
                        ("d_viejo", "último ping con el route_id viejo − salida (vueltas que cambian)", c),
                        ("hueco_s", "fin del viaje anterior → salida (todas)", v)):
        y = x[["cd", col]].dropna()
        q = np.percentile(y[col], [10, 50, 90]) / 60
        lo, hi = boot_mediana(y, col, B // 5) / 60
        rows.append({"medida (min)": nom, "n": len(y), "P10": round(q[0], 1), "P50": round(q[1], 1),
                     "P90": round(q[2], 1), "IC95 P50": f"[{lo:.1f}, {hi:.1f}]"})
    md.append("\n" + M.md(pd.DataFrame(rows).astype(str)))
    md.append(f"\nPings sin route_id entre el fin del viaje anterior y la salida: {100 * c.vacios.mean():.0f} % (media por "
              f"vuelta, n = {c.vacios.notna().sum()}).")

    md.append("\n### Geometría de v0 contra route_id, desde la salida del viaje nuevo\n")
    md.append("t_geo = primer ping (desde la salida) en que v0 tiene sentido confirmado con todos los candidatos del grupo "
              f"nuevo (se busca hasta el fin del viaje o {MAX_GEO_S / 60:.0f} min). t_rid = primer ping desde el fin del "
              "viaje anterior cuyo route_id mapea (mayoría del día) al grupo nuevo. Ambos en min respecto de la salida. "
              "Todas las vueltas, con o sin route_id.\n")
    e = v.estado_salida.value_counts()
    md.append("Estado de v0 en el primer ping del viaje nuevo: " +
              "; ".join(f"{k} {pct(n, len(v))} %" for k, n in e.items()) + ".")
    rows = []
    for col, nom in (("t_geo", "t_geo (geometría confirma y acierta)"), ("t_rid", "t_rid (aparece el route_id nuevo)")):
        y = v[["cd", col]].dropna()
        q = np.percentile(y[col], [10, 50, 90]) / 60
        lo, hi = boot_mediana(y, col, B // 5) / 60
        rows.append({"medida (min)": nom, "n con dato": len(y), "% sin dato": pct(len(v) - len(y), len(v)),
                     "P10": round(q[0], 1), "P50": round(q[1], 1), "P90": round(q[2], 1), "IC95 P50": f"[{lo:.1f}, {hi:.1f}]"})
    b = v.dropna(subset=["t_geo", "t_rid"]).assign(dif=lambda x: x.t_rid - x.t_geo)
    q = np.percentile(b.dif, [10, 50, 90]) / 60
    lo, hi = boot_mediana(b, "dif", B // 5) / 60
    rows.append({"medida (min)": "t_rid − t_geo (los dos con dato)", "n con dato": len(b), "% sin dato": "",
                 "P10": round(q[0], 1), "P50": round(q[1], 1), "P90": round(q[2], 1), "IC95 P50": f"[{lo:.1f}, {hi:.1f}]"})
    md.append("\n" + M.md(pd.DataFrame(rows).astype(str)))
    antes = b[b.dif < 0]
    a_ = (-antes.dif / 60).quantile([0.1, 0.5, 0.9]).round(1).tolist() if len(antes) else [np.nan] * 3
    solo_rid = v.t_geo.isna() & v.t_rid.notna()
    md.append(f"\n- Geometría confirma en el primer ping del viaje (t_geo = 0): {pct((v.t_geo == 0).sum(), len(v))} %; "
              f"a <= 2 min: {pct((v.t_geo <= 120).sum(), len(v))} %; a <= 5 min: {pct((v.t_geo <= 300).sum(), len(v))} %; "
              f"no confirma en el viaje / 40 min: {pct(v.t_geo.isna().sum(), len(v))} %.")
    md.append(f"- route_id llega antes que la geometría en {pct(len(antes), len(v))} % de todas las vueltas "
              f"({pct(len(antes), len(b))} % de las que tienen los dos); por P10 / P50 / P90 = {a_[0]} / {a_[1]} / {a_[2]} "
              f"min. Llegan en el mismo ping: {pct((b.dif == 0).sum(), len(v))} %; geometría antes: "
              f"{pct((b.dif > 0).sum(), len(v))} %; route_id sin geometría en el viaje: {pct(solo_rid.sum(), len(v))} %.")
    md.append(f"- Tiempo con v0 en el sentido viejo (confirmado) entre la salida y t_geo: media "
              f"{v.t_viejo.mean() / 60:.2f} min; vueltas con algo de tiempo en el viejo: {pct((v.t_viejo > 0).sum(), len(v))} %.")
    pl = v.groupby("line").agg(n=("t_geo", "size"), geo_P50=("t_geo", lambda s: np.nanmedian(s) / 60),
                               rid_P50=("t_rid", lambda s: np.nanmedian(s) / 60),
                               rid_antes=("t_rid", lambda s: np.nan))
    bb = b.groupby("line").dif.apply(lambda s: float((s < 0).mean()))
    pl["rid_antes"] = bb
    pl.round(2).to_csv(SAL / "vueltas_por_linea.csv")
    return v


def intervalo(md, v, t):
    """Masa de la capa 1 en [salida, salida + t_geo) del coche y qué hace R1 ahí."""
    w = v[["day", "line", "vid", "a1", "b1", "t_geo"]].copy()
    w["fin"] = np.where(w.t_geo.notna(), w.a1 + w.t_geo, np.minimum(w.b1, w.a1 + MAX_GEO_S))
    x = t[~t.line.isin(CIRC)][["day", "line", "vid", "t", "clase", "peso", "dia_R1", "dia_R0"]].sort_values("t")
    m = pd.merge_asof(x, w.sort_values("a1"), left_on="t", right_on="a1", by=["day", "line", "vid"])
    m = m[(m.t >= m.a1) & (m.t < m.fin)]
    m["g"] = m.clase.str.extract(r"^(F_sentido|N_sentido|N_cabecera|D_bien)")[0]
    rows = []
    for g, nom in (("F_sentido", "fantasma sentido"), ("N_sentido", "fuera a"), ("N_cabecera", "fuera b"),
                   ("D_bien", "pasos anunciados")):
        s, tot = m[m.g == g], t[(t.clase.str.startswith(g)) & ~t.line.isin(CIRC)].peso.sum()
        w_ = s.peso.sum()
        r = {"clase": nom, "masa en el intervalo": round(w_, 0), "% de la clase": pct(w_, tot)}
        for res in RES:
            r[f"R1 {res} %"] = pct(s[s.dia_R1 == res].peso.sum(), w_)
        r["R0 incorrecto %"] = pct(s[s.dia_R0 == "incorrecto"].peso.sum(), w_)
        rows.append(r)
    md.append("\n### Pasos de la capa 1 (2–15) entre la salida y la confirmación geométrica\n")
    md.append("Filas del techo y pasos anunciados del coche con t en [salida, salida + t_geo) (sin confirmación: hasta el fin "
              f"del viaje o {MAX_GEO_S / 60:.0f} min). Variante día.\n")
    md.append(M.md(pd.DataFrame(rows).astype(str)))


def techo(md, t, B, pl_cob):
    x = t[~t.line.isin(CIRC)].copy()
    x["cd"] = x.day + "|" + x.line + "|" + x.vid
    es_d = x.clase == "D_bien"
    md.append("\n## 4. Techo cubierto en la capa 1 (2–15 min, sin 61 y 62)\n")
    T, D = x[~es_d], x[es_d]
    md.append(f"Techo = fantasma por otro sentido + fuera de V a) + b): {T.peso.sum():.0f}. Pasos hoy anunciados (masa P): "
              f"{D.peso.sum():.0f}. Neto = (correcto − daño) / techo; daño = masa P de pasos anunciados cuyo route_id apunta a "
              f"otro sentido. Criterio: neto >= {100 * CRITERIO:.0f} %. IC95 bootstrap por coche-día "
              f"({x.cd.nunique()} coche-día, B = {B}).\n")
    res_rows, por_regla = [], {}
    for R in L.REGLAS:
        for var in ("dia", "causal"):
            col = f"{var}_{R}"
            ok = np.where(~es_d & (x[col] == "correcto"), x.peso, 0.0)
            bad = np.where(~es_d & (x[col] == "incorrecto"), x.peso, 0.0)
            tt = np.where(~es_d, x.peso, 0.0)
            dm = np.where(es_d & (x[col] == "incorrecto"), x.peso, 0.0)
            cl = pd.DataFrame({"cd": x.cd, "ok": ok, "tt": tt, "dm": dm, "neto": ok - dm}).groupby("cd").sum()
            tot = tt.sum()
            ic_n = boot_ratio(cl.neto, cl.tt, B)
            ic_o = boot_ratio(cl.ok, cl.tt, B)
            neto = (ok.sum() - dm.sum()) / tot
            res_rows.append({"regla": R, "variante": var, "correcto %": f"{pct(ok.sum(), tot)} [{100 * ic_o[0]:.1f}, "
                             f"{100 * ic_o[1]:.1f}]", "incorrecto %": pct(bad.sum(), tot),
                             "sin dato %": pct(tot - ok.sum() - bad.sum(), tot), "daño (% techo)": pct(dm.sum(), tot),
                             "daño (% anunciado)": pct(dm.sum(), D.peso.sum()),
                             "neto %": f"{100 * neto:.1f} [{100 * ic_n[0]:.1f}, {100 * ic_n[1]:.1f}]",
                             "pasa": "sí" if neto >= CRITERIO else "no"})
            por_regla[(R, var)] = neto
    md.append(M.md(pd.DataFrame(res_rows).astype(str)))
    for var in ("dia", "causal"):
        md.append(f"\n### Por clase, variante {var} (% de la masa de la clase: correcto / incorrecto / sin dato)\n")
        rows = []
        for pref, nom in CLASES + (("D_bien", "pasos hoy anunciados (masa P)"),):
            s = x[x.clase.str.startswith(pref)]
            w = s.peso.sum()
            r = {"clase": nom, "masa": round(w, 0)}
            for R in L.REGLAS:
                r[R] = " / ".join(str(pct(s[s[f"{var}_{R}"] == res].peso.sum(), w)) for res in RES)
            rows.append(r)
        md.append(M.md(pd.DataFrame(rows).astype(str)))
    mejor = max(L.REGLAS, key=lambda R: por_regla[(R, "dia")])
    pl = x.assign(ok=np.where(~es_d & (x[f"dia_{mejor}"] == "correcto"), x.peso, 0.0),
                  tt=np.where(~es_d, x.peso, 0.0),
                  dm=np.where(es_d & (x[f"dia_{mejor}"] == "incorrecto"), x.peso, 0.0)).groupby("line")[["tt", "ok", "dm"]].sum()
    pl["neto"] = pl.ok - pl.dm
    pl["neto_%"] = 100 * pl.neto / pl.tt
    pl["f_pings_rid"] = pl_cob.f_pings.reindex(pl.index)
    pl.round(2).sort_values("neto", ascending=False).to_csv(SAL / f"techo_por_linea_{mejor}.csv")
    top = pl.sort_values("neto", ascending=False).head(10)
    md.append(f"\n### Las 10 líneas con más neto (regla {mejor}, variante día; masa)\n")
    md.append(M.md(top.round(1).reset_index().astype(str)))
    md.append(f"\nLíneas con neto > 0: {(pl.neto > 0).sum()}; < 0: {(pl.neto < 0).sum()}; con neto >= 25 % de su techo: "
              f"{(pl['neto_%'] >= 25).sum()}.")
    c = t[t.line.isin(CIRC)]
    if len(c):
        T2 = c[c.clase != "D_bien"]
        md.append(f"\n61 y 62 (aparte, {mejor}, día): techo {T2.peso.sum():.0f}, correcto "
                  f"{pct(T2[T2[f'dia_{mejor}'] == 'correcto'].peso.sum(), T2.peso.sum())} %, daño "
                  f"{c[(c.clase == 'D_bien') & (c[f'dia_{mejor}'] == 'incorrecto')].peso.sum():.0f}.")
    return por_regla


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    SAL.mkdir(parents=True, exist_ok=True)
    md = ["# Sentido por route_id: tablas\n"]
    pl = cobertura(md)
    pureza(md)
    v = vueltas(md, a.B)
    t = cargar("techo")
    intervalo(md, v, t)
    techo(md, t, a.B, pl)
    (SAL / "tablas.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
