"""Distribucion por linea de las masas de error de la capa 1 (concentracion, grupos, sospechosas de ramal faltante).
Lee las sumas de data/ml/vara_capa1 (`correr.py`), los pasos fuera de V (`fuera_de_v/`) y `salidas/oraculo_causas_por_linea.csv`.
  python -m experiments.vara_capa1.distribucion.distribucion
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.vara_capa1 import capa1 as C
from experiments.vara_capa1.correr import AVISO_BAJA, DATA, ETAPA0, FC, NC
from experiments.vara_capa1.distribucion import SALIDAS
from experiments.vara_capa1.fuera_de_v.diagnostico import OUT as FDV

FANT_A = {"ramal": "fantasma A: ramal, mismo sentido", "sentido": "fantasma A: ramal, otro sentido",
          "atras": "fantasma A: parada atras", "se_corta": "fantasma A: el viaje se corta", "sin_cruce_firme":
          "fantasma A: sin cruce firme", "sin_ex_post": "fantasma A: sin ex post", "ya_paso": "fantasma A: ya paso",
          "espera": "fantasma A: espera entre viajes", "despues_40": "fantasma A: llega despues de 40 min",
          "no_ramal_otro": "fantasma A: otro"}
FANT_D = {k: f"fantasma oraculo: {v.split(': ')[1]}" for k, v in FANT_A.items()
          if k in ("se_corta", "sin_cruce_firme", "sin_ex_post", "ya_paso", "espera", "despues_40")}
FUERA = {("cabecera", "entre_viajes"): "fv_cab_entre_viajes", ("cabecera", "fin_viaje_anterior"): "fv_cab_fin_viaje_ant",
         ("sin_cand", "coche_fuera_del_recorrido"): "fv_fuera_del_recorrido",
         ("sin_cand", "sentido_incoherente"): "fv_sentido_incoherente", ("sentido", None): "fv_sentido_equivocado",
         ("real_fuera", None): "fv_real_no_candidato", ("atras", None): "fv_atras_otro", ("otro", None): "fv_atras_otro"}
NOMBRE_FV = {"fv_cab_entre_viajes": "fuera V: cabecera, entre viajes", "fv_cab_fin_viaje_ant": "fuera V: cabecera, fin viaje anterior",
             "fv_fuera_del_recorrido": "fuera V: coche fuera del recorrido", "fv_sentido_incoherente": "fuera V: sentido incoherente",
             "fv_sentido_equivocado": "fuera V: sentido equivocado", "fv_real_no_candidato": "fuera V: recorrido real no candidato",
             "fv_atras_otro": "fuera V: parada justo atras / otro"}


def cargar(conj: str):
    s = pd.read_parquet(DATA / "sumas_todo.parquet").xs(conj, level=0).droplevel(0)
    s = s.groupby(level=0).sum()
    p = pd.read_parquet(DATA / "pasos.parquet").xs(conj, level=0).groupby(level=0).sum()
    e0 = pd.read_csv(ETAPA0, dtype={"line": str}).set_index("line")
    t = pd.DataFrame(index=s.index)
    t["n_shapes"], t["n_ramales"], t["nivel"], t["multi"] = (e0.loc[t.index, c] for c in ("n_shapes", "n_ramales", "nivel", "multi"))
    t["aviso_baja"] = t.index.isin(AVISO_BAJA)
    t["filas"] = s["n|n"]
    t["pasos"] = p.pasos
    t["sumP_A"] = s["A_fantasma|d"]
    m = {"fant_A": s["A_fantasma|n"], "fant_D": s["D_fantasma|n"], "brier_A": s["A_brier|n"], "brier_D": s["D_brier|n"]}
    for k, nom in FANT_A.items():
        m["fcA_" + k] = s[f"fc_{k}|n"]
    oc = pd.read_csv(SALIDAS / "oraculo_causas_por_linea.csv", dtype={"line": str}).set_index(["conj", "line"]).loc[conj]
    for k in FANT_D:
        m["fcD_" + k] = oc["fcD_" + k].reindex(t.index).fillna(0)
    for c in NC:
        m["ncA_" + c] = s[f"nc_{c}|n"]
    m["noanV_A"], m["noanV_D"] = s["A_no_anunciado|n"], s["D_no_anunciado|n"]
    m["fv_sin_ping"], m["fv_con_ping"] = p.fuera_sin_ping, p.fuera_sin_parada
    if conj == "2-15":
        d = pd.concat([pd.read_parquet(f, columns=["line", "tp", "estado", "cat", "sub"]) for f in sorted(FDV.glob("*.parquet"))])
        d = d[(d.estado == "fuera") & (C.asignar_conjunto(d.tp.to_numpy(float)) == conj)]
        d["col"] = [FUERA.get((c, sb), FUERA.get((c, None))) for c, sb in zip(d.cat, d["sub"])]
        fv = d.groupby(["line", "col"]).size().unstack(fill_value=0).reindex(t.index).fillna(0)
        for c in fv.columns:
            m[c] = fv[c]
    m["noan_A"], m["noan_D"] = p.noan_A, p.noan_D
    m["error_total_A"] = m["fant_A"] + m["noan_A"]
    m["error_total_D"] = m["fant_D"] + m["noan_D"]
    for k, v in m.items():
        t[k] = v.reindex(t.index).fillna(0).astype(float)
    return t


# base de cada masa: las filas de V (denominador de los fantasmas y del Brier) o los pasos (no anunciado sobre todos los pasos)
def base_de(col: str) -> str:
    return "pasos" if col.startswith(("fv_", "noan_", "error_total")) else "filas"


def metricas_de(t: pd.DataFrame) -> list[str]:
    ini = ["fant_A", "fant_D", "brier_A", "brier_D", "noan_A", "noan_D", "error_total_A", "error_total_D"]
    r = [c for c in t.columns if c.startswith(("fcA_", "fcD_", "ncA_", "fv_", "noanV_"))]
    return ini + r


def concentracion(t: pd.DataFrame, col: str):
    v, b = t[col], t[base_de(col)]
    tot = v.sum()
    if tot <= 0:
        return None
    sh, sb = v / tot, b / b.sum()
    o = sh.sort_values(ascending=False)
    cum = o.cumsum().to_numpy()
    n50, n80 = int((cum < 0.5 - 1e-12).sum() + 1), int((cum < 0.8 - 1e-12).sum() + 1)
    ob = sb.sort_values(ascending=False).cumsum().to_numpy()
    top = o.head(10)
    top10 = pd.DataFrame({"linea": top.index, "masa": v[top.index].to_numpy(), "share_error": 100 * top.to_numpy(),
                          "share_base": 100 * sb[top.index].to_numpy()})
    top10["exceso_pp"] = top10.share_error - top10.share_base
    top10["rank"] = range(1, len(top10) + 1)
    fila = {"metrica": col, "base": base_de(col), "masa_total": tot, "n_lineas_50": n50, "n_lineas_80": n80,
            "ref_base_n50": int((ob < 0.5 - 1e-12).sum() + 1), "ref_base_n80": int((ob < 0.8 - 1e-12).sum() + 1),
            "top10_share_error": 100 * top.sum(), "top10_share_base": 100 * sb[top.index].sum(),
            "top10_exceso_pp": 100 * (top.sum() - sb[top.index].sum()),
            "top10": ", ".join(f"{l} ({100 * s:.1f}/{100 * sb[l]:.1f})" for l, s in top.items())}
    return fila, top10, o


def curva(ax, o: pd.Series, b: pd.Series, etiq, color):
    x = np.arange(0, len(o) + 1)
    ax.plot(x, np.r_[0, 100 * o.cumsum().to_numpy()], color=color, label=etiq, lw=1.8)


def pareto(t: pd.DataFrame, cols: list[tuple[str, str]], archivo, titulo, conj):
    fig, ax = plt.subplots(figsize=(8, 6), dpi=110)
    cm = plt.get_cmap("tab10")
    for i, (c, et) in enumerate(cols):
        r = concentracion(t, c)
        if r:
            curva(ax, r[2], None, et, cm(i % 10))
    b = t.filas.sort_values(ascending=False)
    ax.plot(np.arange(len(b) + 1), np.r_[0, 100 * (b / b.sum()).cumsum().to_numpy()], "k--", lw=1.2, label="filas (lineas grandes primero)")
    ax.plot([0, len(b)], [0, 100], color="0.6", lw=0.8, ls=":", label="reparto parejo")
    ax.axhline(50, color="0.8", lw=0.6), ax.axhline(80, color="0.8", lw=0.6)
    ax.set_xlabel("lineas ordenadas por aporte (de mayor a menor)"), ax.set_ylabel("% acumulado de la masa")
    ax.set_title(f"{titulo} (conjunto {conj} min)"), ax.legend(fontsize=7, loc="lower right"), ax.set_xlim(0, len(b)), ax.set_ylim(0, 100)
    fig.tight_layout(), fig.savefig(SALIDAS / archivo), plt.close(fig)


def heatmap(t: pd.DataFrame, archivo, conj):
    top = t.sort_values("error_total_A", ascending=False).head(25).index
    cols = [("fcA_" + k, v.replace("fantasma A: ", "F ")) for k, v in FANT_A.items() if k != "no_ramal_otro"]
    cols += [("ncA_ramal", "NA en V: ramal/sentido")] + [(c, NOMBRE_FV[c].replace("fuera V: ", "NA fuera: ")) for c in NOMBRE_FV if c in t.columns]
    cols += [("fv_sin_ping", "NA fuera: sin ping vigente")]
    cols = [(c, e) for c, e in cols if c in t.columns and t[c].sum() > 0]
    M = np.array([[100 * t.loc[l, c] / t[c].sum() for c, _ in cols] for l in top])
    fig, ax = plt.subplots(figsize=(14, 9), dpi=100)
    im = ax.imshow(M, cmap="viridis", aspect="auto", vmin=0, vmax=max(np.percentile(M, 97), 1))
    ax.set_xticks(range(len(cols)), [e for _, e in cols], rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(len(top)), [f"{l} ({100 * t.loc[l, 'error_total_A'] / t.error_total_A.sum():.1f}%)" for l in top], fontsize=8)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=6, color="w" if M[i, j] < 0.55 * im.norm.vmax else "k")
    ax.set_title(f"Top 25 lineas por error total (fantasma v0 + no anunciado, {conj} min): % de la masa nacional de cada causa "
                 "(entre parentesis: % del error total)", fontsize=10)
    fig.colorbar(im, ax=ax, shrink=0.6, label="% de la masa de la causa"), fig.tight_layout(), fig.savefig(SALIDAS / archivo), plt.close(fig)


def grupos(t: pd.DataFrame, clave: pd.Series, nombre) -> pd.DataFrame:
    g = t.assign(g=clave).groupby("g")
    r = pd.DataFrame({"lineas": g.size(), "share_filas": 100 * g.filas.sum() / t.filas.sum(),
                      "share_pasos": 100 * g.pasos.sum() / t.pasos.sum()})
    for c, e in (("fant_A", "fantasma_v0"), ("fant_D", "fantasma_orac"), ("noan_A", "noan_v0"), ("noan_D", "noan_orac"),
                 ("brier_A", "brier_v0"), ("brier_D", "brier_orac"), ("error_total_A", "error_total_v0")):
        r["share_" + e] = 100 * g[c].sum() / t[c].sum()
    r["exceso_error_total_pp"] = r.share_error_total_v0 - r.share_pasos
    r["fantasma_v0_%"] = 100 * g.fant_A.sum() / g.sumP_A.sum()
    r["noan_v0_%_pasos"] = 100 * g.noan_A.sum() / g.pasos.sum()
    r.index.name = nombre
    return r.reset_index()


def sospechosas(t: pd.DataFrame) -> pd.DataFrame:
    ind = pd.DataFrame({"fuera_del_recorrido_%pasos": 100 * t.fv_fuera_del_recorrido / t.pasos,
                        "se_corta_%sumP": 100 * t.fcA_se_corta / t.sumP_A, "sin_ex_post_%sumP": 100 * t.fcA_sin_ex_post / t.sumP_A})
    extra = pd.DataFrame({"sentido_incoherente_%pasos": 100 * t.fv_sentido_incoherente / t.pasos,
                          "noan_v0_%pasos": 100 * t.noan_A / t.pasos, "fantasma_v0_%sumP": 100 * t.fant_A / t.sumP_A})
    umbral = ind.quantile(0.75)
    flags = (ind > umbral).sum(axis=1)
    r = pd.concat([t[["n_shapes", "n_ramales", "nivel", "aviso_baja", "pasos"]], ind, flags.rename("indicadores_altos"),
                   ind.rank(pct=True).mean(axis=1).rename("rango_medio"), extra], axis=1)
    r["pctil_fuera_rec"], r["pctil_se_corta"], r["pctil_sin_ex_post"] = (ind[c].rank(pct=True) for c in ind.columns)
    return r[(r.n_ramales == 1)].sort_values(["indicadores_altos", "rango_medio"], ascending=False), umbral


def main():
    out = {}
    for conj in ("2-15", "15-40"):
        t = cargar(conj)
        sh = t[[c for c in t.columns if c in metricas_de(t) or c in ("filas", "pasos")]]
        res = t.copy()
        for c in sh.columns:
            res["s_" + c] = 100 * sh[c] / sh[c].sum()
        res["exceso_error_total_pp"] = res.s_error_total_A - res.s_pasos
        res["tasa_fant_A"] = 100 * t.fant_A / t.sumP_A
        res["tasa_noan_A"] = 100 * t.noan_A / t.pasos
        res.reset_index(names="linea").round(5).to_csv(SALIDAS / f"por_linea_masas_{conj.replace('-', '_')}.csv", index=False)
        filas, tops = [], []
        for c in metricas_de(t):
            r = concentracion(t, c)
            if r:
                filas.append(r[0]), tops.append(r[1].assign(metrica=c))
        cc = pd.DataFrame(filas)
        cc.round(4).to_csv(SALIDAS / f"concentracion_{conj.replace('-', '_')}.csv", index=False)
        pd.concat(tops).round(4).to_csv(SALIDAS / f"top10_{conj.replace('-', '_')}.csv", index=False)
        g1 = grupos(t, t.n_ramales.clip(upper=4).map(lambda x: "4+" if x >= 4 else str(int(x))), "n_ramales")
        g2 = grupos(t, t.nivel, "nivel")
        g1.round(3).to_csv(SALIDAS / f"grupo_n_ramales_{conj.replace('-', '_')}.csv", index=False)
        g2.round(3).to_csv(SALIDAS / f"grupo_nivel_{conj.replace('-', '_')}.csv", index=False)
        out[conj] = (t, cc, g1, g2)
        k = conj.replace("-", "_")
        pareto(t, [("fant_A", "fantasma v0"), ("noan_A", "no anunciado v0 (todos los pasos)"), ("brier_A", "Brier v0"),
                   ("fant_D", "fantasma oraculo"), ("error_total_A", "error total v0")], f"pareto_metricas_{k}.png", "Concentracion por linea", conj)
        pareto(t, [("fcA_" + c, FANT_A[c].replace("fantasma A: ", "")) for c in ("ramal", "sentido", "se_corta", "sin_cruce_firme", "sin_ex_post", "ya_paso", "espera", "despues_40")],
               f"pareto_causas_fantasma_{k}.png", "Causas del fantasma v0", conj)
        pareto(t, [("ncA_ramal", "en V: ramal/sentido")] + [(c, NOMBRE_FV[c].replace("fuera V: ", "fuera: ")) for c in NOMBRE_FV if c in t.columns]
               + [("fv_sin_ping", "fuera: sin ping vigente")], f"pareto_causas_noanunciado_{k}.png", "Causas del no anunciado v0", conj)
        heatmap(t, f"heatmap_top25_{k}.png", conj)
    t, cc, g1, g2 = out["2-15"]
    sp, umbral = sospechosas(t)
    sp.round(3).reset_index(names="linea").to_csv(SALIDAS / "sospechosas_ramal_faltante.csv", index=False)
    pd.DataFrame({"umbral_p75": umbral}).to_csv(SALIDAS / "sospechosas_umbrales.csv")
    # por_linea_masas.csv: 2-15 + columnas de 15-40 con sufijo
    a = pd.read_csv(SALIDAS / "por_linea_masas_2_15.csv", dtype={"linea": str})
    print(cc[["metrica", "n_lineas_50", "n_lineas_80", "top10_share_error", "top10_share_base"]].round(1).to_string())
    print(g1.round(2).T.to_string()), print(g2.round(2).T.to_string())
    print(umbral), print(sp.head(25).round(2).to_string())


if __name__ == "__main__":
    sys.exit(main())
