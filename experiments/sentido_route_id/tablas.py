"""Tablas de la etapa 0 (sentido por route_id) a partir de data/ml/sentido_route_id/res/ (`analisis.py`).
Salida: experiments/sentido_route_id/salidas/ (tablas.md y csv por linea).
  python -m experiments.sentido_route_id.tablas [--B 1000]
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from experiments.sentido_route_id import logica as L
from experiments.sentido_route_id.analisis import CIRC, SAL, cargar
from experiments.servicio_recorrido.metricas_v2 import metricas as M

CLASES = {"F_sentido": "fantasma v0, causa otro sentido (masa pA·(1−y))",
          "N_sentido": "fuera de V a) sentido equivocado (pasos)",
          "N_cabecera": "fuera de V b) cabecera / entre viajes (pasos)"}
RES = ("correcto", "incorrecto", "sin_dato")


def pct(x, d):
    return round(100 * x / d, 1) if d else np.nan


def boot_ratio(df: pd.DataFrame, num: str, den: str, B: int, seed: int = 0):
    """IC95 de sum(num)/sum(den) por bootstrap de clusters (filas de df = clusters)."""
    n, d = df[num].to_numpy(float), df[den].to_numpy(float)
    rng = np.random.default_rng(seed)
    r = np.empty(B)
    for b in range(B):
        i = rng.integers(0, len(n), len(n))
        r[b] = n[i].sum() / d[i].sum()
    return np.percentile(r, [2.5, 97.5])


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
    vi = vi.copy()
    vi["con"] = vi.rid_viaje != ""
    pl["f_viajes"] = vi.groupby("line").con.mean()
    pl["viajes"] = vi.groupby("line").size()
    pf = cob.pivot_table(index="line", columns="fase", values=["n", "n_rid"], aggfunc="sum")
    for f in ("inicio", "medio", "fin", "entre_viajes"):
        pl[f"f_{f}"] = pf[("n_rid", f)] / pf[("n", f)]
    pl["dia_min"] = cob.groupby(["line", "day"])[["n", "n_rid"]].sum().pipe(lambda x: x.n_rid / x.n).groupby("line").min()
    pl["dia_max"] = cob.groupby(["line", "day"])[["n", "n_rid"]].sum().pipe(lambda x: x.n_rid / x.n).groupby("line").max()
    pl["clase"] = np.select([pl.f_pings >= 0.9, pl.f_pings < 0.01], ["siempre (>= 90 %)", "nunca (< 1 %)"], "a medias")
    pl = pl.sort_values("f_pings")
    pl.round(3).to_csv(SAL / "cobertura_por_linea.csv")
    k = pl.clase.value_counts()
    md.append("\n### Líneas por cobertura de pings\n")
    md.append(M.md(pd.DataFrame({"clase": k.index, "líneas": k.values}).astype(str)))
    q = pl.f_pings.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(3)
    md.append("\nCuantiles de la fracción de pings con route_id por línea (P10/P25/P50/P75/P90): " + " / ".join(map(str, q)))
    md.append(f"\nCoche-día con algún route_id: {100 * c.n_coche_dia_rid.sum() / c.n_coche_dia.sum():.1f} % de "
              f"{int(c.n_coche_dia.sum())}. Viajes con route_id (>= 3 pings con route_id): "
              f"{100 * vi.con.mean():.1f} % de {len(vi)}.")
    nunca = pl[pl.clase == "nunca (< 1 %)"].index.tolist()
    md.append(f"\nLíneas sin route_id (< 1 % de pings): {', '.join(nunca) if nunca else 'ninguna'}.")
    md.append("\n### Las 15 de menor cobertura y las 10 de mayor (fracciones)\n")
    cols = ["f_pings", "f_coche_dia", "f_viajes", "f_inicio", "f_medio", "f_fin", "f_entre_viajes", "dia_min", "dia_max",
            "rids_por_dia"]
    x = pd.concat([pl.head(15), pl.tail(10)])[cols].round(3).reset_index()
    md.append(M.md(x.astype(str)))
    return pl


def pureza(md, pl):
    pu = cargar("pureza")
    pu = pu[~pu.line.isin(CIRC)]
    md.append("\n## 2. Consistencia: ¿cada route_id apunta a un solo sentido? (sin 61 y 62)\n")
    md.append("Pureza = fracción del grupo de cabecera mayoritario del route_id (dentro de día y línea), ponderada por pings "
              "(pings en viaje) o por viajes (route_id mayoritario del viaje, >= 3 pings). El sentido es el del viaje ex post "
              "(geo2 + geo3): etiqueta aproximada.\n")
    rows = []
    por_linea = {}
    for u in ("pings", "viajes"):
        x = pu[pu.unidad == u]
        r = x.groupby(["day", "line", "rid"]).n.agg(["sum", "max"])
        ng = x.groupby(["day", "line"]).grupo.nunique()
        r = r.join(ng.rename("ngr"), on=["day", "line"])
        r = r[r.ngr >= 2]
        rows.append({"unidad": u, "route_id (día-línea)": len(r), "n": int(r["sum"].sum()),
                     "pureza ponderada": round(r["max"].sum() / r["sum"].sum(), 4),
                     "route_id con pureza < 0,9 (% de n)": pct(r[r["max"] / r["sum"] < 0.9]["sum"].sum(), r["sum"].sum())})
        pli = r.groupby("line")[["sum", "max"]].sum()
        por_linea[u] = pli["max"] / pli["sum"]
    md.append(M.md(pd.DataFrame(rows).astype(str)))
    t = pd.DataFrame({"pureza_pings": por_linea["pings"], "pureza_viajes": por_linea["viajes"]})
    t.round(4).to_csv(SAL / "pureza_por_linea.csv")
    q = t.pureza_pings.quantile([0.1, 0.5, 0.9]).round(3)
    md.append(f"\nPor línea (pings): P10 {q.iloc[0]}, P50 {q.iloc[1]}, P90 {q.iloc[2]} ({len(t)} líneas con route_id y >= 2 "
              "grupos).")
    bajas = t[t.pureza_pings < 0.9].sort_values("pureza_pings")
    md.append("\nLíneas con pureza por pings < 0,9: " + (", ".join(f"{k} ({v:.2f})" for k, v in bajas.pureza_pings.items())
                                                        or "ninguna") + ".")
    c = pu[(pu.unidad == "pings") & pu.line.isin(CIRC)]
    if len(c):
        r = c.groupby(["day", "line", "rid"]).n.agg(["sum", "max"])
        md.append(f"\n61 y 62 (aparte): pureza por pings {r['max'].sum() / r['sum'].sum():.3f} (n = {int(r['sum'].sum())}).")
    return t


def vueltas(md, B):
    v = cargar("vueltas")
    md.append("\n## 3. Vuelta en la cabecera: ¿cuándo cambia el route_id?\n")
    md.append("Vuelta = dos viajes ex post consecutivos del mismo coche, con recorrido, de grupos de cabecera distintos y "
              f"separados <= {L.HUECO_MAX_S / 60:.0f} min. route_id de cada viaje = mayoría en su mitad central (>= 3 pings). "
              "Tiempos respecto del inicio del viaje nuevo (primer ping del viaje, geo2: salida de la cabecera); negativo = "
              "antes de salir. Resolución ~1 min (ts por lote).\n")
    vx = v[~v.line.isin(CIRC)]
    k = vx.tipo.value_counts()
    md.append(M.md(pd.DataFrame({"tipo": k.index, "vueltas": k.values, "%": (100 * k.values / k.sum()).round(1)}).astype(str)))
    c = vx[vx.tipo == "cambia"].copy()
    m = c.momento.value_counts().reindex(L.MOMENTOS).fillna(0).astype(int)
    md.append("\n### Primer ping con el route_id nuevo (vueltas que cambian)\n")
    md.append(M.md(pd.DataFrame({"momento": m.index, "vueltas": m.values, "%": (100 * m.values / m.sum()).round(1)})
                   .astype(str)))
    c["cd"] = c.day + "|" + c.line + "|" + c.vid
    rows = []
    for col, nom in (("d_nuevo", "primer ping con el rid nuevo − salida"), ("d_viejo", "último ping con el rid viejo − salida"),
                     ("d_nuevo_fin", "primer ping con el rid nuevo − fin del viaje anterior"), ("hueco_s", "fin anterior → salida")):
        x = c[["cd", col]].dropna()
        q = np.percentile(x[col], [10, 50, 90]) / 60
        g = x.groupby("cd")[col].apply(np.array)
        arr = list(g.values)
        rng = np.random.default_rng(1)
        med = [np.median(np.concatenate([arr[i] for i in rng.integers(0, len(arr), len(arr))])) / 60 for _ in range(B // 5)]
        lo, hi = np.percentile(med, [2.5, 97.5])
        rows.append({"medida (min)": nom, "n": len(x), "P10": round(q[0], 1), "P50": round(q[1], 1), "P90": round(q[2], 1),
                     "IC95 P50 (coche-día)": f"[{lo:.1f}, {hi:.1f}]"})
    md.append("\n" + M.md(pd.DataFrame(rows).astype(str)))
    md.append(f"\nFracción de pings sin route_id entre el fin del viaje anterior y la salida (media por vuelta): "
              f"{c.vacios.mean():.2f} (n = {c.vacios.notna().sum()}).")
    pl = c.groupby("line").agg(n=("d_nuevo", "size"), P10=("d_nuevo", lambda s: np.nanpercentile(s, 10) / 60),
                               P50=("d_nuevo", lambda s: np.nanpercentile(s, 50) / 60),
                               P90=("d_nuevo", lambda s: np.nanpercentile(s, 90) / 60),
                               viejo_P50=("d_viejo", lambda s: np.nanpercentile(s, 50) / 60),
                               viejo_P90=("d_viejo", lambda s: np.nanpercentile(s, 90) / 60),
                               antes_de_salir=("d_nuevo", lambda s: float((s <= 0).mean())))
    tv = vx.groupby("line").tipo.value_counts().unstack(fill_value=0)
    pl = pl.join(tv, how="outer")
    pl.round(2).to_csv(SAL / "vueltas_por_linea.csv")
    p20 = pl[pl.n >= 20]
    md.append(f"\nPor línea (>= 20 vueltas que cambian: {len(p20)} líneas), P50 del primer ping con el rid nuevo − salida: "
              f"P10 entre líneas {p20.P50.quantile(0.1):.1f} min, mediana {p20.P50.median():.1f}, P90 {p20.P50.quantile(0.9):.1f}. "
              f"Fracción de vueltas con el rid nuevo antes de salir: mediana entre líneas {p20.antes_de_salir.median():.2f} "
              f"(P10 {p20.antes_de_salir.quantile(0.1):.2f}, P90 {p20.antes_de_salir.quantile(0.9):.2f}).")
    md.append("\nLíneas donde el route_id NO distingue el sentido (>= 50 % de las vueltas con route_id en los dos viajes "
              "tienen el mismo): ")
    tv2 = tv.reindex(columns=["cambia", "mismo route_id en los dos sentidos"], fill_value=0)
    mismo = tv2["mismo route_id en los dos sentidos"] / tv2.sum(1)
    mm = mismo[(mismo >= 0.5) & (tv2.sum(1) >= 10)].sort_values(ascending=False)
    md[-1] += (", ".join(f"{k} ({v:.2f}, n = {int(tv2.sum(1)[k])})" for k, v in mm.items()) or "ninguna") + "."
    cc = v[v.line.isin(CIRC) & (v.tipo == "cambia")]
    if len(cc):
        md.append(f"\n61 y 62 (aparte): {len(cc)} vueltas que cambian; P50 primer ping nuevo − salida "
                  f"{np.nanmedian(cc.d_nuevo) / 60:.1f} min.")
    return pl


def techo(md, B, pl_cob, dias=None, titulo=""):
    t = cargar("techo")
    if dias is not None:
        t = t[t.day.isin(dias)]
    t["grupo"] = t.clase.str.extract(r"^(F_sentido|N_sentido|N_cabecera|D_bien)")[0]
    t["cd"] = t.day + "|" + t.line + "|" + t.vid
    md.append(f"\n## 4{titulo}. Techo cubierto en la vara de la capa 1 (2–15 min, sin 61 y 62)\n")
    if titulo:
        return _techo_corto(md, t, B)
    md.append("route_id del coche = el del último ping con route_id entre t − 15 min y t. Sentido del route_id: (día) grupo "
              "mayoritario del route_id con todos los pings del día de la línea; (causal) mayoría con pings de otros coches "
              "anteriores a t (>= 3, sin empate). Sentido real: fantasma → grupo del recorrido ex post (`sid_real`); fuera de "
              "V y pasos bien → grupo del viaje ex post del cruce.\n")
    out = {}
    for var in ("dia", "causal"):
        x = t[~t.line.isin(CIRC)]
        rows = []
        for g in ("F_sentido", "N_sentido", "N_cabecera"):
            s = x[x.grupo == g]
            tot = s.peso.sum()
            r = {"clase": CLASES[g], "masa": round(tot, 1)}
            for res in RES:
                r[f"{res} %"] = pct(s[s[f"res_{var}"] == res].peso.sum(), tot)
            rows.append(r)
        for sub in sorted(x[x.grupo == "N_cabecera"].clase.unique()):
            s = x[x.clase == sub]
            tot = s.peso.sum()
            r = {"clase": "  — " + sub.replace("N_cabecera_", ""), "masa": round(tot, 1)}
            for res in RES:
                r[f"{res} %"] = pct(s[s[f"res_{var}"] == res].peso.sum(), tot)
            rows.append(r)
        T = x[x.grupo != "D_bien"]
        tot = T.peso.sum()
        ok = T[T[f"res_{var}"] == "correcto"].peso.sum()
        bad = T[T[f"res_{var}"] == "incorrecto"].peso.sum()
        nd = T[T[f"res_{var}"] == "sin_dato"].peso.sum()
        D = x[x.grupo == "D_bien"]
        dmg = D[D[f"res_{var}"] == "incorrecto"].peso.sum()
        rows.append({"clase": "**techo (F + a + b)**", "masa": round(tot, 1), "correcto %": pct(ok, tot),
                     "incorrecto %": pct(bad, tot), "sin_dato %": pct(nd, tot)})
        dsum = D.peso.sum()
        rows.append({"clase": "pasos hoy anunciados (P > 0, y = 1; masa P)", "masa": round(dsum, 1),
                     "correcto %": pct(D[D[f"res_{var}"] == "correcto"].peso.sum(), dsum),
                     "incorrecto %": pct(dmg, dsum), "sin_dato %": pct(D[D[f"res_{var}"] == "sin_dato"].peso.sum(), dsum)})
        # bootstrap por coche-dia
        cl = x.assign(ok=np.where((x.grupo != "D_bien") & (x[f"res_{var}"] == "correcto"), x.peso, 0.0),
                      tt=np.where(x.grupo != "D_bien", x.peso, 0.0),
                      dm=np.where((x.grupo == "D_bien") & (x[f"res_{var}"] == "incorrecto"), x.peso, 0.0))
        cl["neto"] = cl.ok - cl.dm
        cl = cl.groupby("cd")[["ok", "tt", "dm", "neto"]].sum()
        ic_ok = boot_ratio(cl, "ok", "tt", B)
        ic_net = boot_ratio(cl, "neto", "tt", B)
        ic_dm = boot_ratio(cl, "dm", "tt", B)
        md.append(f"\n### Variante {var}\n")
        md.append(M.md(pd.DataFrame(rows).astype(str)))
        md.append(f"\nCubierto correcto: {pct(ok, tot)} % del techo [IC95 {100 * ic_ok[0]:.1f}, {100 * ic_ok[1]:.1f}]; daño "
                  f"(pasos hoy anunciados que el route_id mandaría al otro sentido, masa P): {dmg:.0f} = {pct(dmg, tot)} % del "
                  f"techo [{100 * ic_dm[0]:.1f}, {100 * ic_dm[1]:.1f}]; **neto {pct(ok - dmg, tot)} %** "
                  f"[{100 * ic_net[0]:.1f}, {100 * ic_net[1]:.1f}] (criterio: >= 25 %). IC95 bootstrap por coche-día "
                  f"({len(cl)} coche-día, B = {B}).")
        out[var] = {"tot": tot, "ok": ok, "bad": bad, "nd": nd, "dmg": dmg, "ic_net": ic_net, "ic_ok": ic_ok}
        # por linea
        pl = x.groupby(["line", "grupo", f"res_{var}"]).peso.sum().unstack([1, 2], fill_value=0.0)
        def col(g, r):
            return pl[(g, r)] if (g, r) in pl.columns else 0.0
        L_ = pd.DataFrame(index=pl.index)
        L_["techo"] = sum(col(g, r) for g in ("F_sentido", "N_sentido", "N_cabecera") for r in RES)
        L_["correcto"] = sum(col(g, "correcto") for g in ("F_sentido", "N_sentido", "N_cabecera"))
        L_["incorrecto"] = sum(col(g, "incorrecto") for g in ("F_sentido", "N_sentido", "N_cabecera"))
        L_["sin_dato"] = sum(col(g, "sin_dato") for g in ("F_sentido", "N_sentido", "N_cabecera"))
        L_["dano"] = col("D_bien", "incorrecto")
        L_["neto"] = L_.correcto - L_.dano
        L_["neto_%"] = 100 * L_.neto / L_.techo
        L_["f_pings_rid"] = pl_cob.f_pings.reindex(L_.index)
        L_.round(2).sort_values("neto", ascending=False).to_csv(SAL / f"techo_por_linea_{var}.csv")
        if var == "dia":
            top = L_.sort_values("neto", ascending=False).head(10)
            md.append("\nLas 10 líneas con más techo cubierto neto (variante día; masa):\n")
            md.append(M.md(top.round(1).reset_index().astype(str)))
            md.append(f"\nNeto sumado de las líneas con neto > 0: {L_.neto.clip(lower=0).sum():.0f}; el top 10 es el "
                      f"{100 * top.neto.sum() / L_.neto.clip(lower=0).sum():.0f} %. Líneas con "
                      f"neto > 0: {(L_.neto > 0).sum()}; con neto < 0: {(L_.neto < 0).sum()}.")
        c = t[t.line.isin(CIRC)]
        if len(c) and var == "dia":
            T2 = c[c.grupo != "D_bien"]
            md.append(f"\n61 y 62 (aparte): techo {T2.peso.sum():.0f}, correcto "
                      f"{pct(T2[T2.res_dia == 'correcto'].peso.sum(), T2.peso.sum())} %, daño "
                      f"{c[(c.grupo == 'D_bien') & (c.res_dia == 'incorrecto')].peso.sum():.0f}.")
    return out


def min_viaje(t: pd.DataFrame) -> np.ndarray:
    """Minutos desde el inicio del viaje ex post que contiene t (NaN si t cae fuera de todo viaje)."""
    from experiments.sentido_route_id.cache import CACHE
    out = np.full(len(t), np.nan)
    for (d, ln), idx in t.groupby(["day", "line"]).indices.items():
        tr = pd.read_parquet(CACHE / f"{d}_{ln}.trips.parquet")
        tr["vid"] = tr.vid.astype(str)
        q = t.iloc[idx][["vid", "t"]].assign(_i=idx).sort_values("t")
        m = pd.merge_asof(q, tr.sort_values("a")[["vid", "a", "b"]], left_on="t", right_on="a", by="vid")
        ok = (m.t <= m.b).to_numpy()
        out[m._i.to_numpy()[ok]] = ((m.t - m.a) / 60).to_numpy()[ok]
    return out


def _techo_corto(md, t, B):
    """Techo y daño de la variante día, y su reparto por minutos desde la salida del viaje en curso del coche en t."""
    x = t[~t.line.isin(CIRC)].copy()
    x["grupo"] = x.clase.str.extract(r"^(F_sentido|N_sentido|N_cabecera|D_bien)")[0]
    x["cd"] = x.day + "|" + x.line + "|" + x.vid
    md.append(f"Días sanos (sin el 2026-09-15, sin route_id de 03 a 14 h): {', '.join(sorted(x.day.unique()))}.\n")
    for var in ("dia", "causal"):
        T, D = x[x.grupo != "D_bien"], x[x.grupo == "D_bien"]
        tot = T.peso.sum()
        ok = T[T[f"res_{var}"] == "correcto"].peso.sum()
        bad = T[T[f"res_{var}"] == "incorrecto"].peso.sum()
        dm = D[D[f"res_{var}"] == "incorrecto"].peso.sum()
        cl = x.assign(ok=np.where((x.grupo != "D_bien") & (x[f"res_{var}"] == "correcto"), x.peso, 0.0),
                      tt=np.where(x.grupo != "D_bien", x.peso, 0.0),
                      dm=np.where((x.grupo == "D_bien") & (x[f"res_{var}"] == "incorrecto"), x.peso, 0.0))
        cl["neto"] = cl.ok - cl.dm
        cl = cl.groupby("cd")[["ok", "tt", "dm", "neto"]].sum()
        io, inn = boot_ratio(cl, "ok", "tt", B), boot_ratio(cl, "neto", "tt", B)
        md.append(f"- Variante {var}: techo {tot:.0f}; correcto {pct(ok, tot)} % [{100 * io[0]:.1f}, {100 * io[1]:.1f}], "
                  f"incorrecto {pct(bad, tot)} %, sin dato {pct(tot - ok - bad, tot)} %; daño {dm:.0f} "
                  f"({pct(dm, D.peso.sum())} % de la masa anunciada que pasa; {pct(dm, tot)} % del techo); "
                  f"**neto {pct(ok - dm, tot)} %** [{100 * inn[0]:.1f}, {100 * inn[1]:.1f}].")
    x["min"] = min_viaje(x)
    x["tramo"] = pd.cut(x["min"], [-1e-9, 5, 10, 20, 1e9], labels=["0-5", "5-10", "10-20", "> 20"]).astype(object)
    x["tramo"] = x.tramo.fillna("fuera de viaje")
    md.append("\nPor minutos desde la salida del viaje en curso del coche en t (variante día; % de la masa de cada clase):\n")
    rows = []
    for g, nom in (("F_sentido", "fantasma sentido"), ("N_sentido", "fuera a"), ("N_cabecera", "fuera b"),
                   ("D_bien", "pasos anunciados")):
        s = x[x.grupo == g]
        for tr_, u in s.groupby("tramo"):
            w = u.peso.sum()
            rows.append({"clase": nom, "min desde la salida": tr_, "% de la masa": pct(w, s.peso.sum()),
                         "correcto %": pct(u[u.res_dia == "correcto"].peso.sum(), w),
                         "incorrecto %": pct(u[u.res_dia == "incorrecto"].peso.sum(), w)})
    md.append(M.md(pd.DataFrame(rows).astype(str)))
    D = x[x.grupo == "D_bien"]
    dmg = D[D.res_dia == "incorrecto"]
    md.append(f"\nDel daño (variante día), {pct(dmg[dmg['min'] <= 10].peso.sum(), dmg.peso.sum())} % cae en los primeros "
              f"10 min del viaje en curso y {pct(dmg[dmg['min'].isna()].peso.sum(), dmg.peso.sum())} % fuera de viaje.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    SAL.mkdir(parents=True, exist_ok=True)
    md = ["# Etapa 0 — sentido por route_id: tablas\n"]
    pl = cobertura(md)
    pureza(md, pl)
    vueltas(md, a.B)
    techo(md, a.B, pl)
    techo(md, a.B, pl, dias=["2026-09-16", "2026-09-19", "2026-10-04"], titulo="b")
    (SAL / "tablas.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
