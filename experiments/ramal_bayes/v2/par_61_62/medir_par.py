"""Capa 1 por vehiculo en el par 61/62, 10 dias de v2_10d: A0 / A1 / P (prior ex post de ../unidad_61_62, referencia) / F2-par0 /
F2-par / D. Filas, verdad por patente, conjunto 2-15 y bootstrap (dia -> parada por linea del label, pareado; macro = promedio de
las 2 lineas) iguales a `../unidad_61_62/medir.py` (sus funciones de fuentes se importan sin cambios; `tabla` y `sumas` copiadas
aca con la lista de fuentes de este modulo). Ademas: calibracion de la probabilidad de salida en los dias de medicion.
  python -m experiments.ramal_bayes.v2.par_61_62.medir_par [--B 1000]"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2.par_61_62 import comun_par as CP
from experiments.ramal_bayes.v2.par_61_62 import modelo_par as MP
from experiments.ramal_bayes.v2.unidad_61_62 import comun as K
from experiments.ramal_bayes.v2.unidad_61_62 import medir as UM
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

SRC = ("A0", "A1", "P", "F2par0", "F2par", "D")
DIFS = (("A1", "A0"), ("P", "A0"), ("F2par0", "A0"), ("F2par", "A0"), ("F2par", "F2par0"), ("F2par", "P"), ("D", "A0"))


def cargar(dias):
    fit = pd.concat([pd.read_parquet(CP.DATA_UNIDAD / f"estados_{d}.parquet") for d in K.FIT])
    tabs = {"P": UM.Tabla(fit, UM.NIV), "Psa": UM.Tabla(fit, UM.NIV_SA)}
    out = []
    for d in dias:
        f = pd.read_parquet(CP.archivo("filas", d))
        e = pd.read_parquet(CP.archivo("estados", d))
        out.append(f.merge(e.rename(columns={"linea": "linea_e"}), on=["t", "plate"], how="left"))
    return tabs, pd.concat(out, ignore_index=True)


def sumas(df, F, y, k):
    cols = {}
    for s in SRC:
        for m, (n, d) in C.terminos(F[s], y, k).items():
            cols[f"{s}_{m}|n"], cols[f"{s}_{m}|d"] = np.asarray(n, float), np.asarray(d, float)
    cols["n|n"], cols["n|d"] = (k & ~np.isnan(y)).astype(float), np.ones(len(df))
    x = pd.DataFrame(cols)
    x["line"], x["day"], x["stop_id"] = df.linea.to_numpy(), df.day.to_numpy(), df.stop_id.to_numpy()
    num = [c for c in x.columns if "|" in c]
    return x[k].groupby(["line", "day", "stop_id"])[num].sum()


def tabla(S, B):
    boot = M.Boot(S.index.unique(), B=B)
    out = []
    for m in ("fantasma", "no_anunciado", "brier"):
        kf, nd = (1.0, 4) if m == "brier" else (100.0, 2)
        base = {s: boot.macro(S, f"{s}_{m}") for s in SRC}
        micro = {s: C.micro_boot(boot, S, f"{s}_{m}") for s in SRC}
        for s in SRC:
            out.append({"metrica": m, "fuente": s, "macro": round(kf * base[s][0], nd), "macro_lo": round(kf * M.ic(base[s][1])[0], nd),
                        "macro_hi": round(kf * M.ic(base[s][1])[1], nd), "micro": round(kf * micro[s][0], nd),
                        "micro_lo": round(kf * M.ic(micro[s][1])[0], nd), "micro_hi": round(kf * M.ic(micro[s][1])[1], nd)})
        for s, ref in DIFS:
            dm, du = base[s][1] - base[ref][1], micro[s][1] - micro[ref][1]
            out.append({"metrica": m, "fuente": f"{s} - {ref}", "macro": round(kf * (base[s][0] - base[ref][0]), nd),
                        "macro_lo": round(kf * M.ic(dm)[0], nd), "macro_hi": round(kf * M.ic(dm)[1], nd),
                        "micro": round(kf * (micro[s][0] - micro[ref][0]), nd), "micro_lo": round(kf * M.ic(du)[0], nd),
                        "micro_hi": round(kf * M.ic(du)[1], nd)})
    return pd.DataFrame(out)


def calibracion_salida(par):
    """P(sale en <= N) predicha contra observada, dias de medicion, por cabecera y N; y Brier contra el respaldo sin claves."""
    esp = MP.leer("esp", CP.MEDICION_10D)
    rows = []
    for N in (300, 600, 1200, 1800, 2400):
        p = par.salida.p(esp, N)
        y = (esp.W.to_numpy(float) <= N).astype(float)
        p_raiz = float(np.mean(np.concatenate([par.salida.tab[-1][()][0] <= N, np.zeros(par.salida.tab[-1][()][1]
                                                                                        - len(par.salida.tab[-1][()][0]), bool)])))
        for cab, ix in esp.groupby("cab").indices.items():
            rows.append(dict(N_min=N // 60, cab=cab, n=len(ix), p_media=round(p[ix].mean(), 4), obs=round(y[ix].mean(), 4),
                             brier=round(float(np.mean((p[ix] - y[ix]) ** 2)), 4),
                             brier_raiz=round(float(np.mean((p_raiz - y[ix]) ** 2)), 4),
                             brier_siempre_sale=round(float(np.mean((1 - y[ix]) ** 2)), 4)))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    par = MP.Par()
    info = dict(salidas_fit=par.n_sal, viajes_fit=par.n_trips, pi=par.pi, freq=par.freq,
                memoria_cabeceras=[k[1] for k in par.mem])
    tabs, df = cargar(CP.MEDICION_10D)
    F = UM.fuentes(df, tabs)
    q = MP.leer("q", CP.MEDICION_10D)
    F["F2par0"], F["F2par"], ps, det = MP.aplicar(par, df, q, F["A1"])
    df["y"] = M.verdad(df, C.H40, "excluir", "error")
    conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "").astype(object)
    k = conj == "2-15"
    y = df.y.to_numpy(float)
    enm = np.array([l in m.split(",") for l, m in zip(df.linea, df.en_muestreo)])
    base = k & enm
    zc = (df.zona == "Constitucion").to_numpy()
    conjuntos = {"principal": base, "Constitucion": base & zc, "resto": base & ~zc, "detenido en cabecera": base & det,
                 "Constitucion, detenido": base & zc & det, "todo": k}
    CP.OUT.mkdir(exist_ok=True)
    res = []
    for nom, kk in conjuntos.items():
        S = sumas(df, F, y, kk)
        t = tabla(S, a.B)
        t.insert(0, "conjunto", nom)
        t["n"] = int(S["n|n"].sum())
        res.append(t)
        print(nom, int(S["n|n"].sum()), flush=True)
    r = pd.concat(res)
    r.to_csv(CP.OUT / "medicion_10d.csv", index=False)
    pdia = []
    for d, g in df[base].groupby("day"):
        S = sumas(g, {s: F[s][g.index] for s in SRC}, y[g.index], np.ones(len(g), bool))
        row = {"day": d, "n": int(S["n|n"].sum())}
        for s in SRC:
            row[f"brier_{s}"] = round(S[f"{s}_brier|n"].sum() / S[f"{s}_brier|d"].sum(), 4)
        pdia.append(row)
    pd.DataFrame(pdia).to_csv(CP.OUT / "por_dia_10d.csv", index=False)
    cal = calibracion_salida(par)
    cal.to_csv(CP.OUT / "calibracion_salida.csv", index=False)
    kd = base & det & ~np.isnan(y)
    info.update(filas_principal=int((base & ~np.isnan(y)).sum()), filas_detenido=int(kd.sum()),
                p_salida_media_detenido=float(np.nanmean(ps[kd])), y_media_detenido=float(np.nanmean(y[kd])))
    json.dump(info, open(CP.OUT / "info.json", "w", encoding="utf8"), ensure_ascii=False, indent=1, default=float)
    print(pd.DataFrame(pdia).to_string())
    print(cal.to_string())
    for nom in conjuntos:
        x = r[r.conjunto == nom]
        print("==", nom, x.n.iloc[0])
        print(x.drop(columns=["conjunto", "n"]).to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
