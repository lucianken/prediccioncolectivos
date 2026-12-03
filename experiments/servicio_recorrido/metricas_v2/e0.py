"""E0: metricas nuevas sobre los parquets que ya existen (sin replay). Primero la consistencia exacta con las cifras viejas;
si no cierra, termina con codigo 1.

  python -m experiments.servicio_recorrido.metricas_v2.e0 consistencia
  python -m experiments.servicio_recorrido.metricas_v2.e0 tablas
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from prediccion.replay import core
from prediccion.replay import metrics as VIEJA

ROOT = Path(__file__).resolve().parents[3]
REP = ROOT / "data/ml/replay"
OUT = Path(__file__).resolve().parent / "salidas"
CINCO_A = REP / "recorrido/run"
BIS = REP / "recorrido/run_bis"
V4 = REP / "v4prod/v4"
DELTAS = (60.0, 120.0, 300.0, M.INF)
CAB_M = 2000.0


def nd(d):
    return "inf" if np.isinf(d) else str(int(d))


def leer_veh(carpeta, patron, variantes) -> dict:
    cols = ["variant", "line", "day", "stop_id", "t", "vehicle", "visible", "group", "eta0_s", "listed", "tp2_s", "unv", "past"]
    f = [pd.read_parquet(p, columns=cols, filters=[("variant", "in", list(variantes))]) for p in sorted(Path(carpeta).glob(patron))]
    v = M.legado(pd.concat(f, ignore_index=True))
    return {k: v[v.variant == k].reset_index(drop=True) for k in variantes}


def tasas(v):
    """(fantasma %, listados evaluados, fallas, no anunciado %, pasos visibles, omitidos) micro, con las funciones nuevas."""
    n, d = M.prec_terms(v, v.listed.to_numpy(bool))
    cn, cd = M.cob_terms(v, v.listed.to_numpy(bool))
    return (100 * (1 - n.sum() / d.sum()), int(d.sum()), int(d.sum() - n.sum()),
            100 * (1 - cn.sum() / cd.sum()), int(cd.sum()), int(cd.sum() - cn.sum()))


def v4_viejas_pareadas() -> pd.DataFrame:
    """Las filas de la fila «12 líneas viejas» de V4_PRODUCCION.md: v4 restringido a los (linea, dia, parada, t) que tambien
    corrio v3 con la vara vigente."""
    lineas = (REP / "v4prod/lines_118.txt").read_text().strip().split(",")[:12]
    dias = ["2026-09-15", "2026-09-16", "2026-09-17", "2026-09-18", "2026-09-19", "2026-09-20", "2026-10-03", "2026-10-04",
            "2026-10-06", "2026-10-08"]
    out = []
    K = ["line", "day", "stop_id", "t"]
    for ln in lineas:
        claves = []
        for d, carpeta in [(x, "vara/run_base_xp") for x in dias if x != "2026-10-03"] + [("2026-10-03", "vara/run_cs_xp")]:
            p = REP / carpeta / f"{d}_{ln}.inst.parquet"
            if p.exists():
                claves.append(pd.read_parquet(p, columns=K + ["variant"], filters=[("variant", "==", "base")])[K])
        claves = pd.concat(claves).drop_duplicates()
        v = leer_veh(V4, f"*_{ln}.veh.parquet", ["base"])["base"].drop_duplicates(K + ["vehicle"])
        i4 = pd.concat([pd.read_parquet(p, columns=K) for p in V4.glob(f"*_{ln}.inst.parquet")]).drop_duplicates()
        out.append(v.merge(claves.merge(i4, on=K), on=K))
    return pd.concat(out, ignore_index=True)


def consistencia() -> bool:
    filas, ok = [], True

    def chequear(nombre, v, esperado_fa, esperado_om, dec, casos=None, vieja=True):
        nonlocal ok
        fa, nfa, kfa, om, nom, kom = tasas(v)
        bien = f"{fa:.{dec}f}" == f"{esperado_fa:.{dec}f}" and f"{om:.{dec}f}" == f"{esperado_om:.{dec}f}"
        if casos:
            bien &= all(a == b for a, b in zip((nfa, kfa, nom, kom), casos) if b is not None)
        if vieja:   # identidad con las funciones de prediccion.replay.metrics sobre la misma muestra
            w = v.rename(columns={"eta0": "eta0_s", "tp": "tp2_s"})
            a = VIEJA.false_alarms(w, corrected=True)
            b = VIEJA.omissions(w, corrected=True)
            bien &= abs(a["falsa_alarma_pct"] - fa) < 1e-9 and a["n_evaluados"] == nfa and abs(b["omision_pct"] - om) < 1e-9
        ok &= bool(bien)
        filas.append({"muestra": nombre, "fantasma_%": round(fa, 4), "esperado_fa": esperado_fa, "evaluados": nfa, "fallas": kfa,
                      "no_anunciado_%": round(om, 4), "esperado_na": esperado_om, "pasos": nom, "omitidos": kom,
                      "cierra": "si" if bien else "NO"})

    a = leer_veh(CINCO_A, "2026-09-15_*.veh.parquet", ["base", "v0_token_ii", "prior_token_ii"])
    chequear("5a 09-15 78 lineas base", a["base"], 26.41, 12.16, 2, (1203383, None, 465527, None))
    chequear("5a 09-15 v0_token_ii", a["v0_token_ii"], 26.15, 12.12, 2, (None, 313865, None, 56423))
    chequear("5a 09-15 prior_token_ii", a["prior_token_ii"], 25.00, 11.48, 2, (None, 297413, None, 53463))
    del a
    for var, fa, om in (("base", 27.70, 11.21), ("prior_token_ii", 26.44, 10.63), ("v0_token_ii", 27.44, 11.17)):
        v = leer_veh(BIS, "*.veh.parquet", [var])[var]
        chequear(f"5a-bis 78x4 {var}", v, fa, om, 2, (4180375, None, 1417485, None) if var == "base" else None)
        del v
    chequear("v4 prod, 12 lineas viejas (pareado con v3)", v4_viejas_pareadas(), 17.1, 9.5, 1)
    t = M.md(pd.DataFrame(filas))
    print(t)
    OUT.mkdir(exist_ok=True)
    (OUT / "e0_consistencia.md").write_text(t + "\n", encoding="utf-8")
    return ok


def cabeceras(lineas, bundle_dir, shapes_dir) -> dict:
    """{(linea, parada): metros desde el inicio del recorrido mas cercano a su cabecera} de las 40 paradas de la muestra."""
    from red import path_reference as PR
    b = PR.load_bundle(bundle_dir)
    out = {}
    for ln in lineas:
        for s in core.prepare_stops(b, ln, shapes_dir, 40):
            out[(ln, s.id)] = min(s.serving.values())
    return out


def terminos(v: pd.DataFrame, chamfer: bool) -> dict:
    A = v.listed.to_numpy(bool)
    t = {}
    for d in DELTAS:
        t[f"prec{nd(d)}"] = M.prec_terms(v, A, d)
        t[f"cob{nd(d)}"] = M.cob_terms(v, A, d)
    t["cob20inf"] = M.cob_terms(v, A, M.INF, 1200.0)
    # pasos <= 10 min de coches sin ping vigente (fraccion de todos los pasos)
    pas = v.tp.to_numpy(float) <= M.W10
    t["sin_ping"] = ((pas & ~v.visible.to_numpy(bool)).astype(float), pas.astype(float))
    if chamfer:
        t["cham_anun"], t["cham_real"] = M.chamfer_terms(v, A)
    eta, tp = v.eta0.to_numpy(float), v.tp.to_numpy(float)
    m = A & (tp <= M.H40) & (eta <= M.H40)
    e = np.where(m, tp - eta, 0.0)
    banda = M.banda_idx(eta)
    for k, (_, _, nom) in enumerate(M.BANDAS):
        s = m & (banda == k)
        t[f"mae_{nom}"] = (np.where(s, np.abs(e), 0.0), s.astype(float))
        t[f"antes_{nom}"] = ((s & (e < -60)).astype(float), s.astype(float))
        t[f"despues_{nom}"] = ((s & (e > 60)).astype(float), s.astype(float))
    return t


def celdas(v):
    """celda = grupo x banda de ETA anunciado, sobre listados con ETA <= 40 min."""
    banda = M.banda_idx(v.eta0.to_numpy(float))
    g = pd.Categorical(v.group, categories=list(M.GRUPOS)).codes
    c = np.where((banda >= 0) & (g >= 0) & v.listed.to_numpy(bool), g * 4 + banda, -1)
    return c


def procesar(carpeta, variantes, lineas, chamfer: bool):
    """Dos pasadas por linea: (1) frecuencia por celda y dia; (2) sumas por cluster, con el Brier de P = frecuencia del grupo
    estimada en los otros dias (todas las lineas)."""
    freq = {v: {} for v in variantes}   # variante -> dia -> (n[12], y[12])
    hist = {v: M.HistError() for v in variantes}
    for ln in lineas:
        d = leer_veh(carpeta, f"*_{ln}.veh.parquet", variantes)
        for var, v in d.items():
            c = celdas(v)
            for past in ("error", "fuera"):
                y = M.verdad(v, past=past)
                for day in v.day.unique():
                    s = (v.day.to_numpy() == day) & (c >= 0) & ~np.isnan(y)
                    a = freq[var].setdefault((past, day), np.zeros((2, 12)))
                    a[0] += np.bincount(c[s], minlength=12)
                    a[1] += np.bincount(c[s], weights=y[s], minlength=12)
    prob = {}
    for var in variantes:
        for past in ("error", "fuera"):
            tot = sum(a for (p, _), a in freq[var].items() if p == past)
            dias = [d for (p, d) in freq[var] if p == past]
            for day in dias:
                r = tot - freq[var][(past, day)] if len(dias) > 1 else tot
                prob[(var, past, day)] = r[1] / np.maximum(r[0], 1)
    sums = {v: [] for v in variantes}
    for ln in lineas:
        d = leer_veh(carpeta, f"*_{ln}.veh.parquet", variantes)
        for var, v in d.items():
            t = terminos(v, chamfer)
            c = celdas(v)
            for past in ("error", "fuera"):
                P = np.full(len(v), np.nan)
                for day in v.day.unique():
                    s = (v.day.to_numpy() == day) & (c >= 0)
                    P[s] = prob[(var, past, day)][c[s]]
                y = M.verdad(v, past=past)
                t[f"brier_{past}"] = M.brier_terms(P, y, c >= 0)
                t[f"base1_{past}"] = M.brier_terms(np.ones(len(v)), y, c >= 0)
            P = np.full(len(v), np.nan)
            for day in v.day.unique():
                q = (v.day.to_numpy() == day) & (c >= 0)
                P[q] = prob[(var, "error", day)][c[q]]
            for g in M.GRUPOS:
                t[f"brier_{g}"] = M.brier_terms(P, M.verdad(v), (v.group.to_numpy() == g) & (c >= 0))
            sums[var].append(M.sumas(v, t))
            eta, tp = v.eta0.to_numpy(float), v.tp.to_numpy(float)
            m = v.listed.to_numpy(bool) & (tp <= M.H40) & (eta <= M.H40)
            banda = M.banda_idx(eta)
            for k, (_, _, nom) in enumerate(M.BANDAS):
                s = m & (banda == k)
                hist[var].sumar(nom, tp[s] - eta[s])
    sums = {v: pd.concat(x) for v, x in sums.items()}
    tabla = {}
    for var in variantes:
        for past in ("error", "fuera"):
            tot = sum(a for (p, _), a in freq[var].items() if p == past)
            tabla[(var, past)] = tot
    return sums, tabla, hist


def informe(nombre, sums, tabla, hist, unicas, cab, chamfer, ref=None):
    L = []
    P = lambda *a: L.append(" ".join(str(x) for x in a))  # noqa: E731
    variantes = list(sums)
    claves = sums[variantes[0]].index
    boot = M.Boot(claves)
    lineas = set(boot.lineas)
    subconj = {f"todas ({len(lineas)})": None}
    if lineas & unicas:
        subconj[f"multi-ramal ({len(lineas - unicas)})"] = lineas - unicas
        subconj[f"un solo ramal ({len(lineas & unicas)})"] = lineas & unicas
    mets = [f"prec{nd(d)}" for d in DELTAS] + [f"cob{nd(d)}" for d in DELTAS] + ["cob20inf", "sin_ping", "brier_error", "brier_fuera"]
    if chamfer:
        mets += ["cham_anun", "cham_real"]
    P(f"## {nombre}\n")
    for sn, sub in subconj.items():
        P(f"### Macro por linea (paradas iguales), {sn}; [IC95 bootstrap linea-dia-parada]\n")
        filas = []
        for m in mets:
            f = {"metrica": m}
            for var in variantes:
                k, dec = (1.0, 1) if m.startswith("cham") else (1.0, 4) if m.startswith("brier") else (100.0, 2)
                f[var] = M.con_ic(*boot.macro(sums[var], m, sub), k=k, nd=dec)
            if ref and len(variantes) > 1:
                for var in variantes[1:]:
                    p0, d0 = boot.macro(sums[ref], m, sub)
                    p1, d1 = boot.macro(sums[var], m, sub)
                    k, dec = (1.0, 1) if m.startswith("cham") else (1.0, 4) if m.startswith("brier") else (100.0, 2)
                    f[f"{var} - {ref}"] = M.con_ic(p1 - p0, d1 - d0, k=k, nd=dec, signo=True)
            filas.append(f)
        P(M.md(pd.DataFrame(filas)), "\n")
    P("### Micro (para continuidad)\n")
    P(M.md(pd.DataFrame([{"metrica": m, **{v: M.micro(sums[v], m) for v in variantes}} for m in mets])), "\n")
    P("### M2: error de ETA de los que pasan, por banda de ETA anunciada (listados; micro)\n")
    P(M.md(pd.DataFrame([{"variante": v, "banda": n, **hist[v].resumen(n)} for v in variantes for _, _, n in M.BANDAS])), "\n")
    P("### M2 macro (MAE s, % antes > 60 s, % despues > 60 s)\n")
    P(M.md(pd.DataFrame([{"variante": v, "banda": n, "MAE_s": M.con_ic(*boot.macro(sums[v], f"mae_{n}"), nd=1),
                          "antes_%": M.con_ic(*boot.macro(sums[v], f"antes_{n}"), k=100, nd=1),
                          "despues_%": M.con_ic(*boot.macro(sums[v], f"despues_{n}"), k=100, nd=1)}
                         for v in variantes for _, _, n in M.BANDAS])), "\n")
    P("### Calibracion de grupos: P(pasa en 40 min) por grupo x banda de ETA anunciada (listados)\n")
    filas = []
    for v in variantes:
        a, b = tabla[(v, "error")], tabla[(v, "fuera")]
        for gi, g in enumerate(M.GRUPOS):
            for k, (_, _, n) in enumerate(M.BANDAS):
                c = gi * 4 + k
                if a[0, c] < 100:
                    continue
                p = a[1, c] / a[0, c]
                filas.append({"variante": v, "grupo": g, "banda": n, "n": int(a[0, c]), "P_pasa": p, "P_pasa_sin_ya_paso": b[1, c] / b[0, c],
                              "brier_frecuencia": p * (1 - p), "brier_decir_1": 1 - p})
    P(M.md(pd.DataFrame(filas)), "\n")
    P("Brier por grupo (P = frecuencia fuera del dia), macro: " + "; ".join(
        f"{v} {g} {M.con_ic(*boot.macro(sums[v], f'brier_{g}'))}" for v in variantes for g in M.GRUPOS) + "\n")
    P("### Paradas de cabecera (a <= 2 km del inicio de algun recorrido) y resto, macro\n")
    es = pd.Series([cab.get((a, c), np.nan) <= CAB_M for a, _, c in claves], index=claves)
    filas = []
    for etiqueta, sel in (("cabecera", es), ("resto", ~es)):
        for v in variantes:
            s = sums[v][sel.reindex(sums[v].index).to_numpy(bool)]
            b = M.Boot(s.index)
            filas.append({"paradas": f"{etiqueta} ({s.index.droplevel(1).nunique()})", "variante": v,
                          **{m: M.con_ic(*b.macro(s, m), k=1 if m.startswith("brier") else 100, nd=4 if m.startswith("brier") else 1)
                             for m in ("precinf", "prec120", "cobinf", "cob120", "brier_error")}})
    P(M.md(pd.DataFrame(filas)), "\n")
    P("### Por linea (base)\n")
    v = variantes[0]
    filas = {}
    for m in ("precinf", "prec120", "cobinf", "cob120", "brier_error"):
        filas[m] = boot.lineas_valores(sums[v], m)[0]
    pl = pd.DataFrame(filas, index=boot.lineas)
    pl.to_csv(OUT / f"e0_{nombre.split()[0]}_por_linea.csv")
    P(M.md(pl.describe().reset_index()), "\n")
    return "\n".join(L)


def tablas():
    e0 = pd.read_csv(ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv", dtype={"line": str})
    unicas = set(e0[e0.nivel == "unico"].line)
    OUT.mkdir(exist_ok=True)
    shapes = ROOT.parent / "proyectoconsola/data/line_shapes"
    lineas_v4 = sorted({p.name.split("_")[1].split(".")[0] for p in V4.glob("*.veh.parquet")}, key=int)
    lineas_bis = sorted({p.name.split("_")[1].split(".")[0] for p in BIS.glob("*.veh.parquet")}, key=int)
    man = ROOT / "data/ml/export/path_v4_l1_s1_r20261126"
    cab = cabeceras(sorted(set(lineas_v4) | set(lineas_bis), key=int), man, shapes)
    textos = []
    for nombre, carpeta, vs, lineas, cham, ref in (
            ("v4prod (base, 10 dias)", V4, ["base"], lineas_v4, True, None),
            ("bis (78 lineas x 4 dias; run_bis: sin Chamfer porque solo guarda pasos <= 10 min de los no listados)", BIS,
             ["base", "v0_token_ii", "prior_token_ii"], lineas_bis, False, "base"),
            ("5a (78 lineas x 09-15, con Chamfer)", CINCO_A, ["base", "v0_token_ii", "prior_token_ii"], None, True, "base")):
        if lineas is None:
            lineas = sorted({p.name.split("_")[1].split(".")[0] for p in carpeta.glob("2026-09-15_*.veh.parquet")}, key=int)
        if carpeta == CINCO_A:
            sums, tabla, hist = procesar_dia(carpeta, vs, lineas, cham)
        else:
            sums, tabla, hist = procesar(carpeta, vs, lineas, cham)
        t = informe(nombre, sums, tabla, hist, unicas, cab, cham, ref)
        textos.append(t)
        pd.concat(sums, names=["variant"]).to_parquet(REP / f"metricas_v2/e0_sumas_{nombre.split()[0]}.parquet")
        (OUT / "e0_tablas.md").write_text("\n\n".join(textos), encoding="utf-8")
        print("listo", nombre, flush=True)


def procesar_dia(carpeta, variantes, lineas, chamfer):
    """Como `procesar`, solo con 2026-09-15 (la carpeta 5a tiene 4 dias para 14 lineas). Con un solo dia la frecuencia del
    grupo se estima dentro de la muestra."""
    global leer_veh
    orig = leer_veh

    def solo(c, patron, vs):
        return orig(c, patron.replace("*_", "2026-09-15_", 1), vs)

    leer_veh = solo
    try:
        return procesar(carpeta, variantes, lineas, chamfer)
    finally:
        leer_veh = orig


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "consistencia":
        sys.exit(0 if consistencia() else 1)
    tablas()
