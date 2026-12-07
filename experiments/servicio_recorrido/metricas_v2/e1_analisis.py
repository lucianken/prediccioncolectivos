"""E1 (decision del prior de cabecera, criterio D.3) y E2 (robustez de la verdad) sobre las filas de `replay_e1.py`.

Criterio fijado ANTES de mirar resultados:
  Brecha cerrada = (Brier A - Brier prior) / (Brier A - Brier D), macro por linea, lineas con >= 3 recorridos.
  Prior principal para (i) y (iii): E (mezcla calibrada, ajustada en otros dias). C (prior crudo) y la version con las tres
  fuentes calibradas igual (Acal, Ccal, Dcal) se informan como sensibilidad.
  Sigue si: (i) brecha >= 25 % con IC95 > 0; (ii) Cob(120 s) o Prec(120 s) mejora con IC95 > 0 y la otra no empeora
  (IC95 no entero < 0); como la lista (todos los visibles) es la misma para cualquier fuente, se miden ponderadas por p;
  (iii) ninguna linea empeora mas de 0,01 de Brier (E contra A). Se descarta si la brecha < 10 %.
Horizonte 40 min (20 min en E2). El que ya paso cuenta como y = 0. Todas las paradas pesan igual.

Con --conjunto (2-15, 15-40 o <2) quedan solo las filas del conjunto de la vara vigente, con la misma definicion que
`experiments.vara_capa1` (`capa1.asignar_conjunto`): en V por `eta0` (ETA del modelo - antiguedad del ping), fuera de V por el
paso real `tp`. La verdad sigue siendo el cruce en 40 min; el resto del calculo no cambia. Sin --conjunto: 0-40 min, como antes.

  python -m experiments.servicio_recorrido.metricas_v2.e1_analisis [--lineas l1,l2] [--sufijo _14] [--conjunto 2-15]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import fuentes as F
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C1

ROOT = Path(__file__).resolve().parents[3]
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1"
OUT = Path(__file__).resolve().parent / "salidas"
DELTAS = (60.0, 120.0, 300.0, M.INF)
FUENTES = ("A", "B", "C", "D", "E", "Acal", "Ccal", "Dcal")
CAB_M = 2000.0
ESCENARIOS = {
    "base": dict(H=2400.0, nv="excluir", past="error", paradas=None),
    "nv_como_1": dict(H=2400.0, nv="1", past="error", paradas=None),
    "nv_como_0": dict(H=2400.0, nv="0", past="error", paradas=None),
    "H20": dict(H=1200.0, nv="excluir", past="error", paradas=None),
    "solo_exclusivas": dict(H=2400.0, nv="excluir", past="error", paradas="exclusivo"),
    "sin_ya_paso": dict(H=2400.0, nv="excluir", past="fuera", paradas=None),
}


def nd(d):
    return "inf" if np.isinf(d) else str(int(d))


def cargar(archivo, esc):
    df = pd.read_parquet(archivo)
    if esc.get("conjunto"):
        inv = df.in_v.to_numpy(bool)
        conj = np.where(inv, C1.asignar_conjunto(df.eta0.to_numpy(float)), C1.asignar_conjunto(df.tp.to_numpy(float)))
        df = df[conj == esc["conjunto"]].reset_index(drop=True)
    if esc["paradas"]:
        df = df[df.stop_class == esc["paradas"]].reset_index(drop=True)
    return df


def base_filas(df, esc):
    """(y, mascara de la poblacion de M1, celda, pA, pC, pD)."""
    eta = df.eta0.to_numpy(float)
    y = M.verdad(df, esc["H"], esc["nv"], esc["past"])
    m = df.in_v.to_numpy(bool) & (eta <= esc["H"])
    y = np.where(m, y, np.nan)
    g = pd.Categorical(df.group, categories=list(M.GRUPOS)).codes
    b = M.banda_idx(eta)
    celda = np.where(m & (g >= 0) & (b >= 0), g * 4 + b, -1).astype(int)
    pa = df.pA.to_numpy(float)
    pc = df.pC.to_numpy(float)
    pd_ = df.pD.to_numpy(float)
    pd_ = np.where(np.isnan(pd_), pa, pd_)
    return y, m & ~np.isnan(y), celda, pa, pc, pd_


def ajustar(archivos, esc):
    """Primera pasada: estadisticos de ajuste por dia. Devuelve {dia_medido: (freq, {fuente: tabla iso}, lambdas por tau)}."""
    cel, iso, lam = {}, {}, {}
    for f in archivos:
        df = cargar(f, esc)
        if not len(df):
            continue
        day, line = f.stem.split("_")
        y, m, celda, pa, pc, pdd = base_filas(df, esc)
        cel[day] = cel.get(day, 0) + F.cuentas_celda(celda, y)
        for s, p in (("A", pa), ("C", pc), ("D", pdd)):
            iso[(s, day)] = iso.get((s, day), 0) + F.cuentas_iso(celda, p, y)
        a, b = F.terminos_lambda(pa, pc, y, m)
        lam.setdefault(line, {})[day] = (a, b)
    dias = sorted(cel)
    out = {}
    for d in dias:
        tr = [x for x in dias if x != d] or [d]
        pl = {ln: (sum(v[x][0] for x in tr if x in v), sum(v[x][1] for x in tr if x in v)) for ln, v in lam.items()}
        out[d] = (F.frecuencia(sum(cel[x] for x in tr)),
                  {s: F.tabla_isotonica(sum(iso[(s, x)] for x in tr)) for s in ("A", "C", "D")},
                  {tau: F.lambdas(pl, tau) for tau in (10.0, F.TAU, 200.0)})
    return out


def probabilidades(df, esc, ajuste, day, line):
    y, m, celda, pa, pc, pdd = base_filas(df, esc)
    freq, iso, lam = ajuste[day]
    P = {"A": pa, "C": pc, "D": pdd, "B": np.where(celda >= 0, freq[np.maximum(celda, 0)], np.nan)}
    for tau, nombre in ((F.TAU, "E"), (10.0, "E10"), (200.0, "E200")):
        lam_l = lam[tau][0].get(line, lam[tau][1])
        P[nombre] = lam_l * pc + (1 - lam_l) * pa
    for s, p in (("A", pa), ("C", pc), ("D", pdd)):
        P[s + "cal"] = F.calibrar(iso[s], celda, p)
    return y, m, celda, P


def estratos(df):
    """{nombre del estrato: codigo por fila (texto)}"""
    n = len(df)
    eta = df.eta0.to_numpy(float)
    edad = df.age_s.to_numpy(float)
    div = df.div_m.to_numpy(float)
    hora = ((df.t.to_numpy() - 3 * 3600) % 86400) // 3600
    b = M.banda_idx(eta)
    return {
        "grupo": df.group.to_numpy(str),
        "banda_eta": np.array([x[2] for x in M.BANDAS] + ["-"])[b],
        "edad_ping_s": np.select([edad <= 30, edad <= 60, edad <= 180], ["0-30", "31-60", "61-180"], "181-600"),
        "divergencia": np.select([np.isnan(div), div <= 2000, div <= 5000, div <= 10000, np.isfinite(div)],
                                 ["sin ambiguedad", "<=2 km", "2-5 km", "5-10 km", ">10 km"], "no diverge adelante"),
        "ramal_propio_revelado": np.where(df.revelado.to_numpy(bool), "si", "no"),
        "prior_cambia_p": np.where(df.con_prior.to_numpy(bool), "si", "no"),
        "clase_parada": df.stop_class.to_numpy(str),
        "franja": np.select([np.isin(hora, (7, 8, 9, 17, 18, 19)), (hora >= 21)], ["pico", "noche"], "valle"),
        "tipo_dia": np.repeat({"2026-09-19": "sabado", "2026-10-04": "domingo"}.get(df.day.iloc[0], "habil"), n),
    }


def terminos(df, esc, y, m, P, completo: bool):
    H, nv, past = esc["H"], esc["nv"], esc["past"]
    V = df.in_v.to_numpy(bool)
    L5 = df.listed.to_numpy(bool)
    t = {}
    fs = FUENTES + (("E10", "E200") if completo else ())
    for s in fs:
        t[f"brier_{s}"] = M.brier_terms(P[s], y, m)
        t[f"ll_{s}"] = M.logloss_terms(P[s], y, m)
    past_cob = "fuera" if past == "fuera" else "hoy"
    for s in FUENTES:
        for d in DELTAS:
            t[f"sprec_{s}_{nd(d)}"] = M.soft_prec_terms(df, P[s], V, d, H, nv, past)
            t[f"scob_{s}_{nd(d)}"] = M.soft_cob_terms(df, P[s], V, d, M.W10, past_cob)
            if completo:
                t[f"sprec5_{s}_{nd(d)}"] = M.soft_prec_terms(df, P[s], L5, d, H, nv, past)
                t[f"scob5_{s}_{nd(d)}"] = M.soft_cob_terms(df, P[s], L5, d, M.W10, past_cob)
    hp = "fuera" if past == "fuera" else "hoy"
    conj = {"V": V, "5": L5}
    if completo:
        for s in ("C", "D", "E"):
            conj[f"p0{s}"] = V & (np.nan_to_num(P[s]) > 0)
    for k, A in conj.items():
        for d in DELTAS:
            t[f"prec_{k}_{nd(d)}"] = M.prec_terms(df, A, d, H, nv, hp)
            t[f"cob_{k}_{nd(d)}"] = M.cob_terms(df, A, d, M.W10, hp)
        if completo:
            t[f"cob20_{k}_inf"] = M.cob_terms(df, A, M.INF, 1200.0, hp)
            if k in ("V", "5"):
                t[f"cham_anun_{k}"], t[f"cham_real_{k}"] = M.chamfer_terms(df, A, H)
    pas = df.tp.to_numpy(float) <= M.W10
    t["pasos_sin_ping"] = ((pas & ~df.visible.to_numpy(bool)).astype(float), pas.astype(float))
    t["pasos_visibles_fuera_de_V"] = ((pas & df.visible.to_numpy(bool) & ~V).astype(float), (pas & df.visible.to_numpy(bool)).astype(float))
    return t


def terminos_extra(df, esc, y, m, P):
    """Solo escenario base: estratos, ya paso, conteos esperados, ETA por tramo de P."""
    t = {}
    for dim, cod in estratos(df).items():
        for v in np.unique(cod[m]):
            s = m & (cod == v)
            for f in ("A", "B", "C", "D", "E"):
                t[f"st~{dim}~{v}~{f}"] = M.brier_terms(P[f], y, s)
    ya = df.past.to_numpy(bool) & df.in_v.to_numpy(bool) & (df.eta0.to_numpy(float) <= esc["H"])
    t["ya_frac"] = ((ya & m).astype(float), m.astype(float))
    t["ya_y"] = (np.where(ya & m, np.nan_to_num(y), 0.0), (ya & m).astype(float))
    for f in ("A", "B", "C", "D", "E"):
        t[f"ya_p_{f}"] = (np.where(ya & m, np.nan_to_num(P[f]), 0.0), (ya & m).astype(float))
    for nombre, sel in (("listados", m & df.listed.to_numpy(bool)), ("no_listados", m & ~df.listed.to_numpy(bool))):
        t[f"obs_{nombre}"] = (np.where(sel, np.nan_to_num(y), 0.0), sel.astype(float))
        for f in ("A", "B", "C", "D", "E"):
            t[f"esp_{nombre}_{f}"] = (np.where(sel, np.nan_to_num(P[f]), 0.0), sel.astype(float))
    eta, tp = df.eta0.to_numpy(float), df.tp.to_numpy(float)
    banda = M.banda_idx(eta)
    e = np.where(np.isnan(tp), 0.0, tp - np.nan_to_num(eta))
    base = df.in_v.to_numpy(bool) & (tp <= M.H40) & (eta <= M.H40)
    pe = np.nan_to_num(P["E"])
    cortes = {"V": base, "5": base & df.listed.to_numpy(bool), "p>=0.9": base & (pe >= 0.9),
              "p0.5-0.9": base & (pe >= 0.5) & (pe < 0.9), "p<0.5": base & (pe < 0.5)}
    errores = {}
    for c, sel in cortes.items():
        for k, (_, _, nom) in enumerate(M.BANDAS):
            s = sel & (banda == k)
            t[f"m2~{c}~{nom}~mae"] = (np.where(s, np.abs(e), 0.0), s.astype(float))
            errores[f"{c}~{nom}"] = e[s]
    return t, errores


def cuentas_calibracion(y, m, P):
    out = {}
    for f in ("A", "B", "C", "D", "E"):
        p = P[f][m]
        k = np.round(np.clip(p, 0, 1) * 1000).astype(int)
        out[f] = np.stack([np.bincount(k, minlength=1001), np.bincount(k, weights=y[m], minlength=1001)]).astype(float)
    return out


def calibracion(c):
    """ECE (10 intervalos de p), pendiente y ordenada de la logistica de y contra logit(p), y tabla de deciles."""
    from sklearn.linear_model import LogisticRegression
    n, s = c
    x = np.arange(1001) / 1000
    dec = np.minimum((x * 10).astype(int), 9)
    N, S, Sp = (np.bincount(dec, weights=w, minlength=10) for w in (n, s, n * x))
    ece = float(np.abs(S - Sp).sum() / N.sum())
    m = n > 0
    q = np.clip(x[m], 1e-3, 1 - 1e-3)
    lg = np.log(q / (1 - q))
    X = np.concatenate([lg, lg])[:, None]
    yy = np.r_[np.ones(m.sum()), np.zeros(m.sum())]
    w = np.r_[s[m], n[m] - s[m]]
    r = LogisticRegression(C=1e9, max_iter=1000).fit(X, yy, sample_weight=w)
    tabla = [(f"{i/10:.1f}-{(i+1)/10:.1f}", int(N[i]), Sp[i] / N[i], S[i] / N[i]) for i in range(10) if N[i]]
    return ece, float(r.coef_[0, 0]), float(r.intercept_[0]), tabla


def correr(archivos):
    tablas, calib, hist, lam_out, nsh, cab = {}, {}, M.HistError(), {}, {}, {}
    for nombre, esc in ESCENARIOS.items():
        aj = ajustar(archivos, esc)
        sums = []
        for f in archivos:
            df = cargar(f, esc)
            if not len(df):
                continue
            day, line = f.stem.split("_")
            y, m, _, P = probabilidades(df, esc, aj, day, line)
            t = terminos(df, esc, y, m, P, completo=nombre == "base")
            if nombre == "base":
                ex, errores = terminos_extra(df, esc, y, m, P)
                t.update(ex)
                for k, v in errores.items():
                    hist.sumar(k, v)
                for k, v in cuentas_calibracion(np.nan_to_num(y), m, P).items():
                    calib[k] = calib.get(k, 0) + v
                nsh[line] = int(df.n_shapes.iloc[0])
                for s, c in df[["stop_id", "cab_m"]].drop_duplicates().itertuples(index=False):
                    cab[(line, s)] = float(c)
            sums.append(M.sumas(df, t))
        tablas[nombre] = pd.concat(sums).fillna(0.0)
        if nombre == "base":
            lam_out = {d: (a[2][F.TAU][1], a[2][F.TAU][0]) for d, a in aj.items()}
        print("escenario", nombre, "listo", flush=True)
    return tablas, calib, hist, lam_out, nsh, cab


def brecha(boot, s, x, a, d, lineas):
    pa, da = boot.macro(s, f"brier_{a}", lineas)
    px, dx = boot.macro(s, f"brier_{x}", lineas)
    pd_, dd = boot.macro(s, f"brier_{d}", lineas)
    return (pa - px) / (pa - pd_), (da - dx) / (da - dd), pa - pd_, da - dd


def dif(boot, s, a, b, lineas=None):
    p1, d1 = boot.macro(s, a, lineas)
    p0, d0 = boot.macro(s, b, lineas)
    return p1 - p0, d1 - d0


def peor_por_linea(boot, s, x="E", ref="A"):
    px, dx = boot.lineas_valores(s, f"brier_{x}")
    pa, da = boot.lineas_valores(s, f"brier_{ref}")
    q = pd.DataFrame({"linea": boot.lineas, "dBrier": px - pa, "lo": np.nanpercentile(dx - da, 2.5, axis=0),
                      "hi": np.nanpercentile(dx - da, 97.5, axis=0), "brier_A": pa, "brier_x": px})
    return q.sort_values("dBrier", ascending=False)


def informe(tablas, calib, hist, lam, nsh, cab, sufijo):
    L = []
    P = lambda *a: L.append(" ".join(str(x) for x in a))  # noqa: E731
    s = tablas["base"]
    boot = M.Boot(s.index)
    todas = set(boot.lineas)
    g3 = {ln for ln in todas if nsh[ln] >= 3}
    e0 = pd.read_csv(ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv", dtype={"line": str})
    unicas = set(e0[e0.nivel == "unico"].line) & todas
    sub = {f"todas ({len(todas)})": None, f">=3 recorridos ({len(g3)})": g3}
    for nom, f in (("1-2 recorridos", lambda n: n <= 2), ("3-4", lambda n: 3 <= n <= 4), ("5-6", lambda n: 5 <= n <= 6), (">=7", lambda n: n >= 7)):
        x = {ln for ln in todas if f(nsh[ln])}
        if x:
            sub[f"{nom} ({len(x)})"] = x
    if unicas:
        sub[f"multi-ramal ({len(todas - unicas)})"] = todas - unicas
        sub[f"un solo ramal ({len(unicas)})"] = unicas
    P(f"# E1 {sufijo}: {len(todas)} lineas, dias {sorted(s.index.get_level_values(1).unique())}\n")
    P("## M1: Brier y logloss macro (lineas iguales, paradas iguales) [IC95]\n")
    for n, x in sub.items():
        P(f"### {n}\n")
        P(M.md(pd.DataFrame([{"fuente": f, "Brier": M.con_ic(*boot.macro(s, f"brier_{f}", x)),
                              "logloss": M.con_ic(*boot.macro(s, f"ll_{f}", x), nd=3),
                              "skill vs B": M.con_ic(1 - boot.macro(s, f"brier_{f}", x)[0] / boot.macro(s, "brier_B", x)[0],
                                                     1 - boot.macro(s, f"brier_{f}", x)[1] / boot.macro(s, "brier_B", x)[1], k=100, nd=1),
                              "dBrier vs A": M.con_ic(*dif(boot, s, f"brier_{f}", "brier_A", x), signo=True)}
                             for f in FUENTES + ("E10", "E200")])), "\n")
    P("## D.3 (i): brecha A -> D cerrada (%)\n")
    filas = []
    for n, x in sub.items():
        f = {"lineas": n}
        for et, (xx, a, d) in {"E (principal)": ("E", "A", "D"), "C crudo": ("C", "A", "D"), "E tau=10": ("E10", "A", "D"),
                               "E tau=200": ("E200", "A", "D"), "calibradas Ccal/Acal/Dcal": ("Ccal", "Acal", "Dcal"),
                               "E vs techo calibrado": ("E", "A", "Dcal"), "Acal (calibrar sin prior)": ("Acal", "A", "D"),
                               "B (frecuencia grupo)": ("B", "A", "D")}.items():
            r = brecha(boot, s, xx, a, d, x)
            f[et] = M.con_ic(r[0], r[1], k=100, nd=1)
        r = brecha(boot, s, "E", "A", "D", x)
        f["brecha A-D (Brier)"] = M.con_ic(r[2], r[3])
        filas.append(f)
    P(M.md(pd.DataFrame(filas).set_index("lineas").T.reset_index().rename(columns={"index": "medida"})), "\n")
    P("## D.3 (ii): Prec y Cob ponderadas por p (A = todos los visibles), diferencia contra A, pp [IC95]\n")
    for n, x in list(sub.items())[:2]:
        P(f"### {n}\n")
        filas = []
        for f in ("B", "C", "D", "E", "Ccal"):
            r = {"fuente": f}
            for d in DELTAS:
                r[f"dPrec {nd(d)}"] = M.con_ic(*dif(boot, s, f"sprec_{f}_{nd(d)}", f"sprec_A_{nd(d)}", x), k=100, nd=2, signo=True)
                r[f"dCob {nd(d)}"] = M.con_ic(*dif(boot, s, f"scob_{f}_{nd(d)}", f"scob_A_{nd(d)}", x), k=100, nd=2, signo=True)
            filas.append(r)
        P(M.md(pd.DataFrame(filas).set_index("fuente").T.reset_index().rename(columns={"index": "medida"})), "\n")
        P("Niveles (%):", "; ".join(f"{f} Prec120 {M.con_ic(*boot.macro(s, f'sprec_{f}_120', x), k=100, nd=1)} Cob120 "
                                    f"{M.con_ic(*boot.macro(s, f'scob_{f}_120', x), k=100, nd=1)}" for f in ("A", "C", "E", "D")), "\n")
        P("Con A = 5 de hoy:", "; ".join(f"{f} - A: dPrec120 {M.con_ic(*dif(boot, s, f'sprec5_{f}_120', 'sprec5_A_120', x), k=100, signo=True)} "
                                         f"dCob120 {M.con_ic(*dif(boot, s, f'scob5_{f}_120', 'scob5_A_120', x), k=100, signo=True)}"
                                         for f in ("C", "E")), "\n")
    P("## D.3 (iii): por linea, Brier E - A\n")
    q = peor_por_linea(boot, s)
    q.to_csv(OUT / f"e1_por_linea{sufijo}.csv", index=False)
    P(f"lineas que empeoran > 0,01: {int((q.dBrier > 0.01).sum())} (con IC95 enteramente > 0,01: {int((q.lo > 0.01).sum())}); "
      f"empeoran con IC95 > 0: {int((q.lo > 0).sum())}; mejoran con IC95 < 0: {int((q.hi < 0).sum())}; "
      f"mejoran > 0,01: {int((q.dBrier < -0.01).sum())}; de {len(q)}\n")
    P(M.md(q.head(8)), "\n")
    P(M.md(q.tail(12)), "\n")
    qc = peor_por_linea(boot, s, "C")
    P(f"Con C crudo: {int((qc.dBrier > 0.01).sum())} lineas empeoran > 0,01; {int((qc.dBrier < -0.01).sum())} mejoran > 0,01.\n")
    for tau in ("E10", "E200"):
        qt = peor_por_linea(boot, s, tau)
        P(f"Con {tau}: {int((qt.dBrier > 0.01).sum())} lineas empeoran > 0,01 (max {qt.dBrier.max():+.4f}).")
    P("")
    P("lambda global por dia medido:", "; ".join(f"{d} {g:.2f}" for d, (g, _) in sorted(lam.items())))
    ll = pd.DataFrame({d: v for d, (_, v) in lam.items()}).mean(axis=1)
    P("lambda por linea (media de los pliegues): cuartiles", [round(float(x), 2) for x in ll.quantile([0.1, 0.25, 0.5, 0.75, 0.9])], "\n")
    veredicto(P, boot, s, g3, q)
    P("## M3: lista como conjunto, sin ponderar (identica para toda fuente salvo p > 0), macro, %\n")
    conj = ["V", "5", "p0C", "p0E", "p0D"]
    nombres = {"V": "todos (V)", "5": "los 5 de hoy", "p0C": "V con pC > 0", "p0E": "V con pE > 0", "p0D": "V con pD > 0"}
    for n, x in list(sub.items())[:2]:
        P(f"### {n}\n")
        filas = []
        for m in [f"prec_{{}}_{nd(d)}" for d in DELTAS] + [f"cob_{{}}_{nd(d)}" for d in DELTAS] + ["cob20_{}_inf"]:
            filas.append({"medida": m.replace("_{}", ""), **{nombres[k]: M.con_ic(*boot.macro(s, m.format(k), x), k=100, nd=2) for k in conj}})
        for m in ("cham_anun_{}", "cham_real_{}"):
            filas.append({"medida": m.replace("_{}", " (s)"), **{nombres[k]: (M.con_ic(*boot.macro(s, m.format(k), x), nd=1) if k in ("V", "5") else "-") for k in conj}})
        P(M.md(pd.DataFrame(filas)), "\n")
        P(f"pasos <= 10 min de coches sin ping vigente: {M.con_ic(*boot.macro(s, 'pasos_sin_ping', x), k=100, nd=2)} %; "
          f"pasos de coches visibles que no estan en V: {M.con_ic(*boot.macro(s, 'pasos_visibles_fuera_de_V', x), k=100, nd=2)} %\n")
    P("## Conteos esperados (micro): suma de p contra los que pasan\n")
    P(M.md(pd.DataFrame([{"conjunto": c, "pasan (obs)": s[f"obs_{c}|n"].sum(), **{f"esperado {f}": s[f"esp_{c}_{f}|n"].sum() for f in ("A", "B", "C", "D", "E")}}
                         for c in ("listados", "no_listados")])), "\n")
    P("## Calibracion (micro)\n")
    filas = []
    for f in ("A", "B", "C", "D", "E"):
        ece, pend, orden, tabla = calibracion(calib[f])
        filas.append({"fuente": f, "ECE": ece, "pendiente": pend, "ordenada": orden})
    P(M.md(pd.DataFrame(filas)), "\n")
    for f in ("A", "C", "E"):
        P(f"Deciles {f}:", "; ".join(f"{a}: n={n} p={p:.2f} obs={o:.2f}" for a, n, p, o in calibracion(calib[f])[3]), "\n")
    P("## Coche que ya paso (en V, ETA <= 40 min)\n")
    P(f"fraccion de V: {M.con_ic(*boot.macro(s, 'ya_frac'), k=100, nd=2)} %; vuelve a pasar (y): {M.con_ic(*boot.macro(s, 'ya_y'), nd=3)}; p media: "
      + "; ".join(f"{f} {M.con_ic(*boot.macro(s, f'ya_p_{f}'), nd=3)}" for f in ("A", "B", "C", "D", "E")), "\n")
    P("## Estratos: Brier macro (lineas >= 3 recorridos) y brecha cerrada por E\n")
    claves = sorted({tuple(c.split("~")[1:3]) for c in s.columns if c.startswith("st~")})
    filas = []
    for dim, v in claves:
        pref = f"st~{dim}~{v}~"
        d = s[pref + "A|d"].sum()
        vals = {f: boot.macro(s, pref + f, g3) for f in ("A", "B", "C", "D", "E")}
        num, den = vals["A"][1] - vals["E"][1], vals["A"][1] - vals["D"][1]
        gap = vals["A"][0] - vals["D"][0]
        filas.append({"estrato": dim, "valor": v, "n": int(d), "A": vals["A"][0], "B": vals["B"][0], "C": vals["C"][0], "E": vals["E"][0],
                      "D": vals["D"][0], "E - A": M.con_ic(*dif(boot, s, pref + "E", pref + "A", g3), signo=True),
                      "brecha E %": M.con_ic((vals["A"][0] - vals["E"][0]) / gap, num / den, k=100, nd=0) if gap > 0.005 else "-"})
    P(M.md(pd.DataFrame(filas)), "\n")
    P("## Paradas de cabecera (a <= 2 km del inicio de algun recorrido) y resto, lineas >= 3 recorridos\n")
    es = np.array([cab[(a, c)] <= CAB_M for a, _, c in s.index])
    filas = []
    for et, sel in (("cabecera", es), ("resto", ~es)):
        x = s[sel]
        b = M.Boot(x.index)
        r = brecha(b, x, "E", "A", "D", g3)
        filas.append({"paradas": f"{et} ({x.index.droplevel(1).nunique()})",
                      **{f"Brier {f}": M.con_ic(*b.macro(x, f"brier_{f}", g3)) for f in ("A", "B", "C", "E", "D")},
                      "brecha E %": M.con_ic(r[0], r[1], k=100, nd=1),
                      "dsPrec120 E-A": M.con_ic(*dif(b, x, "sprec_E_120", "sprec_A_120", g3), k=100, signo=True),
                      "dsCob120 E-A": M.con_ic(*dif(b, x, "scob_E_120", "scob_A_120", g3), k=100, signo=True),
                      "Prec120 V": M.con_ic(*b.macro(x, "prec_V_120", g3), k=100, nd=1), "Cob120 V": M.con_ic(*b.macro(x, "cob_V_120", g3), k=100, nd=1),
                      "Precinf V": M.con_ic(*b.macro(x, "prec_V_inf", g3), k=100, nd=1), "Cobinf V": M.con_ic(*b.macro(x, "cob_V_inf", g3), k=100, nd=1)})
    P(M.md(pd.DataFrame(filas).set_index("paradas").T.reset_index().rename(columns={"index": "medida"})), "\n")
    P("## M2: error de ETA de los que pasan, por banda de ETA anunciada (micro)\n")
    P(M.md(pd.DataFrame([{"corte": c, "banda": n, **hist.resumen(f"{c}~{n}")} for c in ("V", "5", "p>=0.9", "p0.5-0.9", "p<0.5") for _, _, n in M.BANDAS])), "\n")
    P("MAE macro (s):", "; ".join(f"{c} {n}: {M.con_ic(*boot.macro(s, f'm2~{c}~{n}~mae'), nd=1)}" for c in ("V", "5") for _, _, n in M.BANDAS), "\n")
    (OUT / f"e1_resultados{sufijo}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    e2(tablas, nsh, sufijo)


def veredicto(P, boot, s, g3, q):
    r = brecha(boot, s, "E", "A", "D", g3)
    lo, hi = M.ic(r[1])
    i_ok = r[0] >= 0.25 and lo > 0
    dp, ddp = dif(boot, s, "sprec_E_120", "sprec_A_120", g3)
    dc, ddc = dif(boot, s, "scob_E_120", "scob_A_120", g3)
    ip, ic_ = M.ic(ddp), M.ic(ddc)
    ii_ok = (ip[0] > 0 and ic_[1] >= 0) or (ic_[0] > 0 and ip[1] >= 0)
    n_peor = int((q.dBrier > 0.01).sum())
    v = "SE DESCARTA" if r[0] < 0.10 else ("SIGUE" if i_ok and ii_ok and n_peor == 0 else
                                           ("ZONA INTERMEDIA (10-25 %): solo por linea con shrinkage" if r[0] < 0.25 else "NO CUMPLE TODO"))
    P("## VEREDICTO D.3 (lineas >= 3 recorridos)\n")
    P(f"(i) brecha cerrada por E: {M.con_ic(r[0], r[1], k=100, nd=1)} % -> {'cumple' if i_ok else 'no cumple'}")
    P(f"(ii) dPrec120 {M.con_ic(dp, ddp, k=100, signo=True)} pp, dCob120 {M.con_ic(dc, ddc, k=100, signo=True)} pp -> {'cumple' if ii_ok else 'no cumple'}")
    P(f"(iii) lineas que empeoran > 0,01 de Brier: {n_peor} -> {'cumple' if n_peor == 0 else 'no cumple'}")
    P(f"**{v}**\n")


def e2(tablas, nsh, sufijo):
    L = [f"# E2 {sufijo}: robustez de la verdad (lineas >= 3 recorridos; macro; [IC95])\n"]
    filas = []
    for nom, s in tablas.items():
        b = M.Boot(s.index)
        g3 = {ln for ln in b.lineas if nsh[ln] >= 3}
        r = brecha(b, s, "E", "A", "D", g3)
        rc = brecha(b, s, "C", "A", "D", g3)
        rk = brecha(b, s, "Ccal", "Acal", "Dcal", g3)
        q = peor_por_linea(b, s)
        filas.append({"escenario": nom, **{f"Brier {f}": f"{b.macro(s, f'brier_{f}', g3)[0]:.4f}" for f in ("A", "B", "C", "E", "D")},
                      "brecha E %": M.con_ic(r[0], r[1], k=100, nd=1), "brecha C %": M.con_ic(rc[0], rc[1], k=100, nd=1),
                      "brecha calibradas %": M.con_ic(rk[0], rk[1], k=100, nd=1),
                      "E - A": M.con_ic(*dif(b, s, "brier_E", "brier_A", g3), signo=True),
                      "C - A": M.con_ic(*dif(b, s, "brier_C", "brier_A", g3), signo=True),
                      "dsPrec120 E-A pp": M.con_ic(*dif(b, s, "sprec_E_120", "sprec_A_120", g3), k=100, signo=True),
                      "dsCob120 E-A pp": M.con_ic(*dif(b, s, "scob_E_120", "scob_A_120", g3), k=100, signo=True),
                      "lineas E peor > 0,01": f"{int((q.dBrier > 0.01).sum())} de {len(q)}",
                      "Prec inf V %": f"{100 * b.macro(s, 'prec_V_inf', g3)[0]:.2f}", "Cob inf V %": f"{100 * b.macro(s, 'cob_V_inf', g3)[0]:.2f}",
                      "Prec120 V %": f"{100 * b.macro(s, 'prec_V_120', g3)[0]:.2f}", "Cob120 V %": f"{100 * b.macro(s, 'cob_V_120', g3)[0]:.2f}",
                      "Prec inf 5 %": f"{100 * b.macro(s, 'prec_5_inf', g3)[0]:.2f}", "Cob inf 5 %": f"{100 * b.macro(s, 'cob_5_inf', g3)[0]:.2f}",
                      "pasos sin ping %": f"{100 * b.macro(s, 'pasos_sin_ping', g3)[0]:.2f}"})
    L.append(M.md(pd.DataFrame(filas).set_index("escenario").T.reset_index().rename(columns={"index": "medida"})))
    (OUT / f"e2_resultados{sufijo}.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lineas", default="")
    ap.add_argument("--dir", default=str(E1))
    ap.add_argument("--sufijo", default="")
    ap.add_argument("--conjunto", default="", choices=["", *(c[0] for c in C1.CONJUNTOS)],
                    help="conjunto de la vara vigente (capa1.CONJUNTOS); vacio = 0-40 min")
    ap.add_argument("--sumas", default="", help="parquet de sumas; por defecto <dir>/../e1_sumas<sufijo>.parquet")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    archivos = sorted(Path(a.dir).glob("*.parquet"))
    if a.lineas:
        ls = set(a.lineas.split(","))
        archivos = [f for f in archivos if f.stem.split("_")[1] in ls]
    for esc in ESCENARIOS.values():
        esc["conjunto"] = a.conjunto or None
    OUT.mkdir(exist_ok=True)
    res = correr(archivos)
    pd.concat(res[0], names=["escenario"]).to_parquet(a.sumas or Path(a.dir).parent / f"{Path(a.dir).name}_sumas{a.sufijo}.parquet")
    informe(*res, a.sufijo)
    print("listo")


if __name__ == "__main__":
    main()
