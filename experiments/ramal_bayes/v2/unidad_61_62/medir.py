"""Capa 1 por vehiculo en 61/62: A0 (v0 por linea del label), A1 (v0 con los 4 recorridos), P (prior por vehiculo con historia unida), D (oraculo).
Mismas filas (vehiculos en V del par, conjunto 2-15 por ETA del modelo - antiguedad), verdad por patente. Bootstrap dia -> parada por linea del
label (pareado), macro = promedio de las 2 lineas. Salidas en salidas/.
  python -m experiments.ramal_bayes.v2.unidad_61_62.medir [--dias 4|10]"""
from __future__ import annotations
import argparse
import sys
import numpy as np
import pandas as pd
from experiments.ramal_bayes.v2.unidad_61_62 import comun as K
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

K_SUAV = 5.0
R5 = K.R4 + ("ninguno",)
SRC = ("A0", "A1", "P", "Psa", "D")
NIV = (("zona", "mov", "linea", "prev", "hora"), ("zona", "mov", "linea", "prev"), ("zona", "mov", "linea"), ("mov",), ())
NIV_SA = (("zona", "mov", "linea", "hora"), ("zona", "mov", "linea"), ("mov",), ())


class Tabla:
    """P(recorrido del viaje en curso / proximo | estado) con respaldo jerarquico (suavizado de K_SUAV por nivel)."""

    def __init__(self, est: pd.DataFrame, niveles):
        e = est.assign(true=est.true.where(est.true != "", "ninguno"))   # "ninguno": sin viaje en curso ni proximo (<= 20 min)
        self.niv = niveles
        self.cnt = []
        for cols in niveles:
            if cols:
                c = pd.crosstab([e[x] for x in cols], e.true).reindex(columns=R5, fill_value=0)
                self.cnt.append({(k if isinstance(k, tuple) else (k,)): v.to_numpy(float) for k, v in c.iterrows()})
            else:
                self.cnt.append({(): pd.crosstab(e.true, e.true).reindex(index=R5, columns=R5, fill_value=0).sum(1).to_numpy(float)})
        self.cache = {}

    def w(self, key: dict) -> np.ndarray:
        kk = tuple(key.values())
        r = self.cache.get(kk)
        if r is None:
            p = np.full(5, 0.2)
            for cols, cnt in zip(self.niv[::-1], self.cnt[::-1]):
                v = cnt.get(tuple(key[x] for x in cols))
                if v is not None:
                    p = (v + K_SUAV * p) / (v.sum() + K_SUAV)
            r = self.cache[kk] = p
        return r


def cargar(dias):
    fit = pd.concat([pd.read_parquet(K.DATA / f"estados_{d}.parquet") for d in K.FIT])
    tabs = {"P": Tabla(fit, NIV), "Psa": Tabla(fit, NIV_SA)}
    out = []
    for d in dias:
        f = pd.read_parquet(K.DATA / f"filas_{d}.parquet")
        e = pd.read_parquet(K.DATA / f"estados_{d}.parquet")
        f = f.merge(e.rename(columns={"linea": "linea_e"}), on=["t", "plate"], how="left")
        out.append(f)
    return tabs, pd.concat(out, ignore_index=True)


def fuentes(df, tabs):
    n = len(df)
    A0, A1, P, Psa = (np.full(n, np.nan) for _ in range(4))
    pL = {ln: {s for s, r in K.RECORRIDOS.items() if r[:2] == ln} for ln in K.PAR}
    comp = df.comp.to_numpy(object)
    pas = df.pasan.to_numpy(object)
    near4 = df.near4.to_numpy(object)
    pas4 = df.pasan4.to_numpy(object)
    lin = df.linea.to_numpy(object)
    keys = df[["zona", "mov", "linea", "prev", "hora"]].fillna("").to_dict("records")
    for i in range(n):
        if not comp[i]:
            continue
        c = comp[i].split(",")
        pa = set(pas[i].split(",")) if pas[i] else set()
        A1[i] = len(pa) / len(c)
        c0 = [x for x in c if x in pL.get(lin[i], ())]
        A0[i] = (len([x for x in c0 if x in pa]) / len(c0)) if c0 else 0.0
        nr = near4[i].split(",") if near4[i] else c       # prior sobre los recorridos cerca del ping (no solo los compatibles)
        pa4 = set(pas4[i].split(",")) if pas4[i] else set()
        for nombre, out in (("P", P), ("Psa", Psa)):
            w = tabs[nombre].w(keys[i])
            ws = np.array([w[K.R4.index(K.RECORRIDOS[x])] for x in nr])
            tot = ws.sum() + w[4]          # + la opcion externa (el coche no hace ninguno de los recorridos cerca: espera / se retira)
            out[i] = sum(wi for x, wi in zip(nr, ws) if x in pa4) / tot
    D = np.where(df.pD.isna(), A1, df.pD.to_numpy(float))
    return {"A0": A0, "A1": A1, "P": P, "Psa": Psa, "D": D}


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


def tabla(S, B=1000):
    boot = M.Boot(S.index.unique(), B=B)
    out = []
    for m in ("fantasma", "no_anunciado", "brier"):
        kf, nd = (1.0, 4) if m == "brier" else (100.0, 2)
        base = {s: boot.macro(S, f"{s}_{m}") for s in SRC}
        micro = {s: C.micro_boot(boot, S, f"{s}_{m}") for s in SRC}
        for s in SRC:
            r = {"metrica": m, "fuente": s, "macro": round(kf * base[s][0], nd), "macro_lo": round(kf * M.ic(base[s][1])[0], nd),
                 "macro_hi": round(kf * M.ic(base[s][1])[1], nd), "micro": round(kf * micro[s][0], nd),
                 "micro_lo": round(kf * M.ic(micro[s][1])[0], nd), "micro_hi": round(kf * M.ic(micro[s][1])[1], nd)}
            out.append(r)
        for s, ref in (("A1", "A0"), ("P", "A0"), ("P", "A1"), ("D", "A0"), ("D", "P")):
            dm = base[s][1] - base[ref][1]
            du = micro[s][1] - micro[ref][1]
            out.append({"metrica": m, "fuente": f"{s} - {ref}", "macro": round(kf * (base[s][0] - base[ref][0]), nd),
                        "macro_lo": round(kf * M.ic(dm)[0], nd), "macro_hi": round(kf * M.ic(dm)[1], nd),
                        "micro": round(kf * (micro[s][0] - micro[ref][0]), nd), "micro_lo": round(kf * M.ic(du)[0], nd),
                        "micro_hi": round(kf * M.ic(du)[1], nd)})
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int, default=4)
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    dias = K.MEDICION + (K.MEDICION_LARGA if a.dias > 4 else ())
    tabs, df = cargar(dias)
    F = fuentes(df, tabs)
    df["y"] = M.verdad(df, C.H40, "excluir", "error")
    conj = np.where(df.in_v.to_numpy(bool), C.asignar_conjunto(df.eta0.to_numpy(float)), "").astype(object)
    df["conj"] = conj
    sfx = "10d" if a.dias > 4 else "4d"
    for c in F:
        df[f"p_{c}"] = F[c]
    df[df.conj == "2-15"].drop(columns=["comp", "pasan", "near4", "pasan4"]).to_parquet(K.DATA / f"eval_{sfx}.parquet")
    k = conj == "2-15"
    y = df.y.to_numpy(float)
    K.OUT.mkdir(exist_ok=True)
    res = {}
    enm = np.array([l in m.split(",") for l, m in zip(df.linea, df.en_muestreo)])
    cam = np.array([bool(t) and t[:2] != l for t, l in zip(df["true"].fillna(""), df.linea)])
    sin = np.array([bool(t) and t[:2] == l for t, l in zip(df["true"].fillna(""), df.linea)])
    base = k & enm
    conjuntos = {"principal": base, "todo": k, "principal, zona=Constitucion": base & (df.zona == "Constitucion").to_numpy(),
                 "principal, zona=Retiro": base & (df.zona == "Retiro").to_numpy(), "principal, zona=otro": base & (df.zona == "otro").to_numpy(),
                 "principal, el viaje en curso/proximo es de la otra linea del par": base & cam,
                 "principal, el viaje en curso/proximo es de la misma linea": base & sin}
    for nom, kk in conjuntos.items():
        S = sumas(df, F, y, kk)
        t = tabla(S, a.B)
        t["conjunto"] = nom
        t["n"] = int(S["n|n"].sum())
        res[nom] = t
        print(nom, int(S["n|n"].sum()), flush=True)
    r = pd.concat(res.values())
    r.to_csv(K.OUT / f"medicion_{sfx}.csv", index=False)
    # por dia (puntos, micro) para ver la dispersion
    pd_ = []
    for d, g in df[k].groupby("day"):
        S = sumas(g, {s: F[s][g.index] for s in SRC}, y[g.index], np.ones(len(g), bool))
        row = {"day": d, "n": int(S["n|n"].sum())}
        for s in SRC:
            row[f"brier_{s}"] = round(S[f"{s}_brier|n"].sum() / S[f"{s}_brier|d"].sum(), 4)
        pd_.append(row)
    pd.DataFrame(pd_).to_csv(K.OUT / f"por_dia_{sfx}.csv", index=False)
    print(pd.DataFrame(pd_).to_string())
    for nom in res:
        print("==", nom, res[nom].n.iloc[0])
        print(res[nom][res[nom].fuente.isin(SRC)].drop(columns=["conjunto", "n"]).to_string(index=False))
        print(res[nom][~res[nom].fuente.isin(SRC)].drop(columns=["conjunto", "n"]).to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
