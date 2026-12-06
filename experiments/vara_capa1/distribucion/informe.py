"""Arma INFORME.md desde las salidas. python -m experiments.vara_capa1.distribucion.informe"""
import pandas as pd

from experiments.vara_capa1.distribucion import SALIDAS

NOM = {"fant_A": "Fantasma v0", "fant_D": "Fantasma oraculo", "brier_A": "Brier v0", "brier_D": "Brier oraculo",
       "noan_A": "No anunciado v0 (todos los pasos)", "noan_D": "No anunciado oraculo (todos los pasos)",
       "error_total_A": "Error total v0 (fantasma + no anunciado)", "error_total_D": "Error total oraculo"}


def md(df):
    d = df.astype(str)
    return "\n".join(["| " + " | ".join(d.columns) + " |", "|" + "---|" * len(d.columns)] + ["| " + " | ".join(r) + " |" for r in d.values])


def main():
    o = ["# Distribucion por linea del error de la capa 1 (2026-12-06, recorridos G1)", "",
         "Masas absolutas por linea (129 lineas x 4 dias), sumadas desde las mismas filas de la vara (`../salidas`, `data/ml/vara_capa1_g1`; recorridos G1 = proyectoconsola 89bdc9c, export `path_v4_l1_s1`, ver `../salidas/meta.json`). "
         "Totales de 2-15 min: fantasma v0 11,07 % de sum pA, oraculo 5,17 %, no anunciado v0 17,75 % de los pasos (3 148 035), Brier 0,0976: reproducen el INFORME de la vara. Reemplaza a la version del 2026-12-05, medida con los recorridos G2 del 2026-11-26 (copia en `data/ml/auditoria_g2_salidas/`); diferencias por linea en `../INFORME.md`, seccion «Diferencia contra la version del 2026-12-03». "
         "share_error = % de la masa total que aporta la linea; share_base = % de las filas de V (fantasma, Brier, causas dentro de V) o de los pasos (no anunciado sobre todos los pasos, causas fuera de V). "
         "n50 / n80 = cuantas lineas (de mayor a menor aporte) hacen el 50 % / 80 %; ref = lo mismo para el tamano (base) solo. Share del top 10 entre parentesis en la lista: error/base.", ""]
    for c, t in (("2_15", "2-15 min"), ("15_40", "15-40 min (secundaria; sin causas fuera de V, solo total)")):
        cc = pd.read_csv(SALIDAS / f"concentracion_{c}.csv")
        cc["metrica"] = cc.metrica.map(lambda m: NOM.get(m, m))
        cc = cc[["metrica", "masa_total", "n_lineas_50", "n_lineas_80", "ref_base_n50", "ref_base_n80", "top10_share_error", "top10_share_base", "top10"]]
        cc = cc.round({"masa_total": 0, "top10_share_error": 1, "top10_share_base": 1})
        cc["masa_total"] = cc.masa_total.astype(int)
        o += [f"## Concentracion, {t}", "", md(cc), ""]
        for g in ("n_ramales", "nivel"):
            o += [f"### Por {g} ({t})", "", md(pd.read_csv(SALIDAS / f"grupo_{g}_{c}.csv").round(1)), ""]
    s = pd.read_csv(SALIDAS / "sospechosas_ramal_faltante.csv", dtype={"linea": str})
    o += ["## Sospechosas de ramal faltante (2-15 min)", "",
          "Lineas con n_ramales = 1 y indicadores por encima del percentil 75 de las 129: fuera del recorrido (% de pasos), el viaje se corta (% sum pA), sin ex post (% sum pA). "
          "Umbrales en `salidas/sospechosas_umbrales.csv`. Tabla completa de las 1-ramal en `salidas/sospechosas_ramal_faltante.csv`.", "",
          md(s[s.indicadores_altos >= 1].round(2).drop(columns=["rango_medio"])), "",
          "La 124: " + s[s.linea == "124"].round(2).iloc[0].to_dict().__repr__(), "",
          "Archivos: `salidas/por_linea_masas.csv` (2-15) y `por_linea_masas_15_40.csv`; `top10_*.csv`; `pareto_*.png`; `heatmap_top25_*.png`. Codigo: `oraculo_causas.py`, `distribucion.py`, `informe.py`."]
    (SALIDAS.parent / "INFORME.md").write_text("\n".join(o) + "\n", encoding="utf-8")


main()
