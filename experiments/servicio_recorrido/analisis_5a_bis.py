"""Etapa 5a-bis: tablas sobre la tabla de clusters (`clusters_bis.py`). Todo con el mismo conjunto de (linea, dia, parada, instante).
Secciones: 1 comparables, 2 por dia, 3 criterio de activacion por linea (seleccion en unos dias, validacion en otros), 4 umbrales de la regla ii.
Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.analisis_5a_bis --cl data/ml/replay/recorrido/cl/bis.parquet > salida.md
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

KEY = ["line", "day", "stop_id"]
METRICS = {"mae": ("e_S_sum", "e_S_n", 1.0), "fa": ("fa_sum", "fa_n", 100.0), "om": ("om_sum", "om_n", 100.0)}
BASE, PRI, V0, CTRL, P3 = "base", "prior_token_ii", "v0_token_ii", "ctrl_min", "prior_token_iii"


def sums(df, v, m):
    s, n, _ = METRICS[m]
    return df[df.variant == v].groupby(KEY)[[s, n]].sum().rename(columns={s: "s", n: "n"})


def rate(df, v, m, lines=None):
    x = sums(df if lines is None else df[df.line.isin(lines)], v, m)
    return METRICS[m][2] * x.s.sum() / max(x.n.sum(), 1)


def diff(df, a, b, m, nb=1000, lines=None, seed=0):
    """a - b (misma metrica) y IC95 bootstrap de clusters (linea, dia, parada). Devuelve (d, lo, hi)."""
    d = df if lines is None else df[df.line.isin(lines)]
    A, B = sums(d, a, m), sums(d, b, m)
    cl = A.index.union(B.index)
    A, B = A.reindex(cl, fill_value=0), B.reindex(cl, fill_value=0)
    k = METRICS[m][2]
    if len(cl) == 0 or A.n.sum() == 0 or B.n.sum() == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(cl), (nb, len(cl)))
    est = A.s.values[idx].sum(1) / np.maximum(A.n.values[idx].sum(1), 1) - B.s.values[idx].sum(1) / np.maximum(B.n.values[idx].sum(1), 1)
    pt = A.s.sum() / A.n.sum() - B.s.sum() / B.n.sum()
    return k * pt, k * np.percentile(est, 2.5), k * np.percentile(est, 97.5)


def f(d, nd=2):
    return f"{d[0]:+.{nd}f} [{d[1]:+.{nd}f}, {d[2]:+.{nd}f}]"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{x:.2f}" if isinstance(x, (float, np.floating)) else str(x) for x in r) + " |")
    return "\n".join(out)


def comparables(df, variants, title):
    g = df[df.variant.isin(variants)].groupby("variant").sum(numeric_only=True)
    n_l, n_d = df.line.nunique(), df.day.nunique()
    print(f"\n#### {title} ({n_l} lineas, {n_d} dias, {df.groupby(['line','day']).ngroups} linea-dias)\n")
    rows = []
    for v in variants:
        r = g.loc[v]
        rows.append({"variante": v, "n_band": int(r.band_n), "n_S": int(r.e_S_n), "n_con_anuncio_propio": int(r.e_own_n),
                     "MAE_S_s": r.e_S_sum / r.e_S_n, "MAE_propio_s": r.e_own_sum / r.e_own_n, "fantasma_%": 100 * r.fa_sum / r.fa_n, "n_listados_eval": int(r.fa_n),
                     "no_anunciado_%": 100 * r.om_sum / r.om_n, "n_coches_10min": int(r.om_n)})
    print(md(pd.DataFrame(rows)))


def vs_table(df, pairs, lines=None):
    print("\n| comparacion | dMAE 3-7 (s) | d fantasma (pp) | d no anunciado (pp) |\n|---|---|---|---|")
    for a, b in pairs:
        print(f"| {a} - {b} | {f(diff(df, a, b, 'mae', lines=lines), 1)} | {f(diff(df, a, b, 'fa', lines=lines))} | {f(diff(df, a, b, 'om', lines=lines))} |")


def per_line(df, a, b, lines):
    rows = []
    for ln in lines:
        d = df[df.line == ln]
        r = {"line": ln}
        for m in ("mae", "fa", "om"):
            x = diff(d, a, b, m, nb=300)
            r[m], r[m + "_lo"], r[m + "_hi"] = x
        rows.append(r)
    return pd.DataFrame(rows).set_index("line")


def mix(df, act, a, b):
    """Variante 'mix': las lineas de `act` usan `a`, el resto `b`."""
    x = pd.concat([df[df.line.isin(act) & (df.variant == a)], df[~df.line.isin(act) & (df.variant == b)]])
    x = x.assign(variant="mix")
    return pd.concat([df, x], ignore_index=True)


CRITERIA = {
    "C1 dFA<0 y dNoAnun<=0": lambda r: (r.fa < 0) & (r.om <= 0),
    "C2 dFA<0 y dNoAnun<=+0,3pp": lambda r: (r.fa < 0) & (r.om <= 0.3),
    "C3 dFA<0, dNoAnun<=0, dMAE<=0": lambda r: (r.fa < 0) & (r.om <= 0) & (r.mae <= 0),
    "C4 dFA IC95<0 y dNoAnun<=0": lambda r: (r.fa_hi < 0) & (r.om <= 0),
    "C5 dFA<0 y dNoAnun<=0,dMAE<=+10": lambda r: (r.fa < 0) & (r.om <= 0) & (r.mae <= 10),
}


def activation(df, sel, hold, label):
    ds, dh = df[df.day.isin(sel)], df[df.day.isin(hold)]
    lines = sorted(df.line.unique(), key=int)
    pl = per_line(ds, PRI, BASE, lines)
    print(f"\n#### Activacion: seleccion {sel} -> validacion {hold} ({label})\n")
    print(f"Referencia en validacion ({dh.line.nunique()} lineas): prior_ii en todas vs base")
    vs_table(dh, [(PRI, BASE), (V0, BASE), (CTRL, BASE)])
    rows = []
    for name, fn in CRITERIA.items():
        act = list(pl.index[fn(pl)])
        dm = mix(dh, act, PRI, BASE)
        r = {"criterio": name, "lineas_activas": f"{len(act)}/{len(lines)}"}
        for m in ("mae", "fa", "om"):
            x = diff(dm, "mix", BASE, m)
            r["d" + m] = f(x, 1 if m == "mae" else 2)
        # lineas activadas que en validacion empeoran (IC95 > 0 en no anunciado o fantasma, o MAE)
        w = per_line(dh, PRI, BASE, act) if act else pd.DataFrame()
        r["activas_que_empeoran_sig"] = int(((w.om_lo > 0) | (w.fa_lo > 0) | (w.mae_lo > 0)).sum()) if act else 0
        r["activas_que_empeoran_punto"] = int(((w.om > 0) | (w.fa > 0)).sum()) if act else 0
        r["activas_que_mejoran_sig"] = int(((w.fa_hi < 0) | (w.om_hi < 0)).sum()) if act else 0
        rows.append(r)
    print("\nMix (activadas: prior_ii; resto: base) menos base, en validacion; IC95 bootstrap de clusters:\n")
    print(md(pd.DataFrame(rows)))
    return pl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cl", required=True)
    ap.add_argument("--csv", default="")
    a = ap.parse_args()
    df = pd.read_parquet(a.cl)
    days = sorted(df.day.unique())
    full = [ln for ln, g in df.groupby("line") if g.day.nunique() == len(days)]
    df = df[df.line.isin(full)]
    print(f"dias {days}; lineas con todos los dias: {len(full)}")
    heads = [BASE, V0, PRI, CTRL, P3]
    print("\n### 1. Mismo conjunto de (linea, dia, parada, instante)")
    for d in [None] + days:
        x = df if d is None else df[df.day == d]
        comparables(x, heads, "todos los dias" if d is None else d)
    print("\nDiferencias (variante - referencia), todos los dias:")
    vs_table(df, [(PRI, V0), (PRI, BASE), (CTRL, BASE), (P3, CTRL), (V0, BASE)])
    print("\n### Controles y variantes de la regla iii (todos los dias, MAE 3-7 s)\n")
    rows = [{"variante": v, "MAE_s": rate(df, v, "mae"), "d_vs_ctrl_min": f(diff(df, v, CTRL, "mae"), 1)}
            for v in [BASE, CTRL, "ctrl_min_tok01", "ctrl_min_tok02", "ctrl_min_tok05", "ctrl_min_v02", "ctrl_min_v05", "v0_token_iii", P3] if v in set(df.variant)]
    print(md(pd.DataFrame(rows)))
    print("\n### 2. Por dia: prior_ii - base y ctrl_min - base\n")
    for d in days:
        x = df[df.day == d]
        print(f"- {d}: prior_ii-base: dMAE {f(diff(x, PRI, BASE, 'mae'), 1)}; dFA {f(diff(x, PRI, BASE, 'fa'))}; dOM {f(diff(x, PRI, BASE, 'om'))} | ctrl_min-base dMAE {f(diff(x, CTRL, BASE, 'mae'), 1)}")
    print("\n### 3. Criterio de activacion por linea")
    n = len(days)
    splits = [(days[:n // 2], days[n // 2:], "primeros dias -> ultimos"), (days[n // 2:], days[:n // 2], "al reves")]
    if n >= 4:
        splits.append(([days[0], days[2]], [days[1], days[3]], "alternados"))
    for sel, hold, lab in splits:
        pl = activation(df, sel, hold, lab)
        if a.csv and lab.startswith("primeros"):
            pl.to_csv(a.csv)
    print("\n### 4. Umbrales de la regla ii (L = baja al final si P < L; H = sube a «viene» si P >= H)")
    grid = sorted({v for v in df.variant.unique() if v.startswith("pthr_")})
    if grid:
        for sel, hold, lab in splits:
            ds, dh = df[df.day.isin(sel)], df[df.day.isin(hold)]
            rows = []
            for v in grid:
                r = {"variante": v}
                for m in ("fa", "om", "mae"):
                    r[f"sel_d{m}"] = diff(ds, v, BASE, m, nb=200)[0]
                    r[f"hold_d{m}"] = diff(dh, v, BASE, m, nb=200)[0]
                r["sel_obj"] = r["sel_dfa"] + r["sel_dom"]
                r["hold_obj"] = r["hold_dfa"] + r["hold_dom"]
                rows.append(r)
            t = pd.DataFrame(rows).sort_values("sel_obj")
            best = t.iloc[0].variante
            print(f"\n#### seleccion {sel} -> validacion {hold} ({lab}). obj = dFA + dNoAnun (pp, vs base; menor es mejor)\n")
            print(md(t))
            print(f"\nElegida en seleccion: {best}. En validacion contra base: dMAE {f(diff(dh, best, BASE, 'mae'), 1)}; dFA {f(diff(dh, best, BASE, 'fa'))}; "
                  f"dOM {f(diff(dh, best, BASE, 'om'))}. Contra el umbral de hoy (pthr_20_80): dFA {f(diff(dh, best, 'pthr_20_80', 'fa'))}; dOM {f(diff(dh, best, 'pthr_20_80', 'om'))}")


if __name__ == "__main__":
    main()
