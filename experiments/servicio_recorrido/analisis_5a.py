"""Etapa 5a: tablas de la vara de producto. base / v0_* (control 1/n) / prior_* sobre las corridas de replay_recorrido.
Vara corregida, hora comun (ann0), banda 3-7 min (MAE del proximo coche), bondi fantasma = falsa alarma corregida.
Intervalos: bootstrap por cluster (linea, dia, parada) de la diferencia pareada (variante - v0), 1000 remuestreos.
Uso: PYTHONPATH=. python -m experiments.servicio_recorrido.analisis_5a [--run dir] > salida
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from prediccion.replay import metrics as M
from prediccion.replay.report_vara import flat

ROOT = Path(__file__).resolve().parents[2]
RULES = ("i", "ii", "iii")
KEY = ["line", "day", "stop_id"]


def load(run):
    I = [pd.read_parquet(p) for p in sorted(Path(run).glob("*.inst.parquet"))]
    V = [pd.read_parquet(p) for p in sorted(Path(run).glob("*.veh.parquet"))]
    return pd.concat(I, ignore_index=True), pd.concat(V, ignore_index=True)


def band_err(inst):
    """Error absoluto del primer arribo anunciado por instante en la banda 3-7 (sin los de paso previo no verificable). Serie indexada por (KEY, t)."""
    real = inst.real_next2_s
    unv = M._unverifiable(inst, real)
    s = inst[~unv & (real >= 180) & (real <= 420)]
    e = (s.real_next2_s - s.ann0_any_s).abs()
    e.index = pd.MultiIndex.from_frame(s[KEY + ["t"]])
    return e


def fa_rows(veh):
    l = veh[veh.listed]
    fuera = l.eta0_s > M.HORIZON_S
    unv = ~fuera & l.tp2_s.isna() & l.unv
    b = l[~fuera & ~unv]
    fa = (b.tp2_s.isna() & ~b.past).astype(float)
    fa.index = pd.MultiIndex.from_frame(b[KEY + ["t", "vehicle"]])
    return fa


def om_rows(veh):
    """Bondi no anunciado: coche con ping vigente que pasa en <= 10 min (vara corregida) y no esta entre los 5 mostrados. 1 = no anunciado."""
    p = veh[veh.tp2_s <= 600]
    p = p[p.visible]
    o = (~p.listed).astype(float)
    o.index = pd.MultiIndex.from_frame(p[KEY + ["t", "vehicle"]])
    return o


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{x:.2f}" if isinstance(x, float) else str(x) for x in r) + " |")
    return chr(10).join(out)


def _sums(x):
    g = x.groupby(x.index.droplevel(list(range(3, x.index.nlevels)))).agg(["sum", "size"])
    return g


def boot(a, b, n=1000, seed=0, paired=True):
    """Diferencia a - b de tasas (media), IC95 por bootstrap de clusters (linea, dia, parada). paired: solo filas presentes en las dos
    series (instantes de MAE y coches no anunciados: mismo universo en las dos variantes). No paired (bondi fantasma: el conjunto de
    coches listados cambia con la variante): tasa de cada una con su propio denominador, clusters comunes. Devuelve (delta, lo, hi, n)."""
    if paired:
        a, b = a.align(b, join="inner")
    ga, gb = _sums(a), _sums(b)
    cl = ga.index.union(gb.index)
    sa, na = ga["sum"].reindex(cl, fill_value=0).values, ga["size"].reindex(cl, fill_value=0).values
    sb, nb = gb["sum"].reindex(cl, fill_value=0).values, gb["size"].reindex(cl, fill_value=0).values
    if len(cl) == 0 or na.sum() == 0 or nb.sum() == 0:
        return np.nan, np.nan, np.nan, 0
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(cl), (n, len(cl)))
    est = sa[idx].sum(1) / np.maximum(na[idx].sum(1), 1) - sb[idx].sum(1) / np.maximum(nb[idx].sum(1), 1)
    return float(sa.sum() / na.sum() - sb.sum() / nb.sum()), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5)), int(na.sum())


def agg_table(inst, veh, variants):
    rows = []
    for v in variants:
        i, w = inst[inst.variant == v], veh[veh.variant == v]
        f = flat(i, w, True)
        t = M.within_tol(i, "ann0_any_s", (120.0,), 180.0, 420.0, corrected=True)
        rows.append({"variante": v, "n_banda": f["n_band"], "MAE_3_7_s": f["mae"], "dentro120_%": t["dentro_120_con_pct"], "antes_%": f["antes"],
                     "despues_%": f["desp"], "fantasma_%": f["fa"], "n_eval_fa": f["n_eval"], "no_anunciado_%": f["om"], "n_om": f["om_n"],
                     "sin_aviso_firme_%": f["vacio"]})
    return pd.DataFrame(rows)


def fmt(d, k=1.0, nd=2):
    return f"{k*d[0]:+.{nd}f} [{k*d[1]:+.{nd}f}, {k*d[2]:+.{nd}f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "data/ml/replay/recorrido/run"))
    ap.add_argument("--csv", default=str(Path(__file__).with_name("5a_por_linea.csv")))
    ap.add_argument("--days", default="")
    ap.add_argument("--lines", default="")
    a = ap.parse_args()
    inst, veh = load(a.run)
    if a.days:
        inst, veh = inst[inst.day.isin(a.days.split(","))], veh[veh.day.isin(a.days.split(","))]
    if a.lines:
        inst, veh = inst[inst.line.isin(a.lines.split(","))], veh[veh.line.isin(a.lines.split(","))]
    days = sorted(inst.day.unique())
    lines = sorted(inst.line.unique(), key=int)
    print(f"dias {days}; lineas {len(lines)}: {lines}")
    variants = ["base", "ctrl_min"] + [f"v0_token_{r}" for r in RULES] + [f"prior_token_{r}" for r in RULES]
    print("\n### Agregado\n")
    print(md(agg_table(inst, veh, variants)))
    E = {v: band_err(inst[inst.variant == v]) for v in variants}
    F = {v: fa_rows(veh[veh.variant == v]) for v in variants}
    O = {v: om_rows(veh[veh.variant == v]) for v in variants}
    print("\n### Diferencias agregadas (variante - referencia; IC95 bootstrap de clusters linea-dia-parada)\n")
    print("| comparacion | dMAE 3-7 (s) | d bondi fantasma (pp) | d no anunciado (pp) |\n|---|---|---|---|")
    for ref in ("v0_token_%s", "base"):
        for r in RULES:
            v = f"prior_token_{r}"
            rf = ref % r if "%" in ref else ref
            print(f"| {v} - {rf} | {fmt(boot(E[v], E[rf]))} | {fmt(boot(F[v], F[rf], paired=False), 100)} | {fmt(boot(O[v], O[rf]), 100)} |")
    rows = []
    for ln in lines:
        sel = lambda s, ln=ln: s[s.index.get_level_values(0) == ln]  # noqa: E731
        rate = lambda s, ln=ln: sel(s).mean() * 100  # noqa: E731
        for r in RULES:
            v, rf = f"prior_token_{r}", f"v0_token_{r}"
            dm, df, do = boot(sel(E[v]), sel(E[rf])), boot(sel(F[v]), sel(F[rf]), paired=False), boot(sel(O[v]), sel(O[rf]))
            rows.append({"line": ln, "regla": r, "n_band": dm[3], "MAE_v0": sel(E[rf]).mean(), "MAE_prior": sel(E[v]).mean(), "dMAE_vs_v0": dm[0],
                         "lo": dm[1], "hi": dm[2], "n_fa": df[3], "fa_v0_n": int(sel(F[rf]).sum()), "fa_prior_n": int(sel(F[v]).sum()),
                         "FA_v0_%": rate(F[rf]), "FA_prior_%": rate(F[v]), "dFA_pp_vs_v0": 100 * df[0], "fa_lo": 100 * df[1], "fa_hi": 100 * df[2],
                         "n_om": do[3], "om_v0_n": int(sel(O[rf]).sum()), "om_prior_n": int(sel(O[v]).sum()), "OM_v0_%": rate(O[rf]),
                         "OM_prior_%": rate(O[v]), "dOM_pp_vs_v0": 100 * do[0], "om_lo": 100 * do[1], "om_hi": 100 * do[2],
                         "dMAE_vs_base": boot(sel(E[v]), sel(E["base"]))[0]})
    pl = pd.DataFrame(rows)
    pl.to_csv(a.csv, index=False)
    for r in RULES:
        x = pl[pl.regla == r].sort_values("dMAE_vs_v0")
        print(f"\n### Por linea, regla {r}: prior - v0\n")
        print(md(x[["line", "n_band", "MAE_v0", "MAE_prior", "dMAE_vs_v0", "lo", "hi", "n_fa", "fa_v0_n", "fa_prior_n", "FA_v0_%", "FA_prior_%", "dFA_pp_vs_v0", "fa_lo",
                    "fa_hi", "n_om", "om_v0_n", "om_prior_n", "OM_v0_%", "OM_prior_%", "dOM_pp_vs_v0", "om_lo", "om_hi"]]))
        c = lambda lo, hi: f"{int((x[hi] < 0).sum())} / {int((x[lo] > 0).sum())}"  # noqa: E731
        print(f"{chr(10)}lineas con IC95 < 0 / > 0 (de {len(x)}): MAE {c('lo', 'hi')}; fantasma {c('fa_lo', 'fa_hi')}; no anunciado {c('om_lo', 'om_hi')}")
    print("\n### Por dia (agregado, prior - v0, regla ii y iii)\n")
    for d in days:
        i = lambda s, d=d: s[s.index.get_level_values(1) == d]  # noqa: E731
        for r in ("ii", "iii"):
            v, rf = f"prior_token_{r}", f"v0_token_{r}"
            print(f"{d} regla {r}: dMAE {fmt(boot(i(E[v]), i(E[rf])))} s; dFA {fmt(boot(i(F[v]), i(F[rf]), paired=False), 100)} pp; dNoAnunc {fmt(boot(i(O[v]), i(O[rf])), 100)} pp")


if __name__ == "__main__":
    main()
