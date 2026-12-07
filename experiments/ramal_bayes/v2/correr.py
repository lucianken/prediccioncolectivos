"""Ajuste y eleccion de F2 en dias fit y aplicacion a las filas de la capa 1 (los 4 dias de medicion). Ver INFORME.md.

1. Seleccion (fit-train = dias fit <= 2026-08-31, fit-valid = 2026-09-01 -> 09-14): para cada (H, Hev) de modelo.GRID se ajustan
   F2-cal y F2-ml(a) en fit-train (memoria cross-fit por paridad de dia) y se miden en fit-valid (memoria ajustada en fit-train).
   Cada modelo se queda con su (H, Hev) de menor logloss en fit-valid; ml(b) y ml(c) usan el (H, Hev) de ml(a); lambda de ml(c)
   por logloss en fit-valid. F2 = el candidato de menor logloss en fit-valid.
2. Memoria en vivo contra ex post: logloss de P_mem (salidas de fit-valid, tablas de fit-train) por H y con el viaje anterior ex post.
3. Final: cada modelo se reajusta en los 20 dias fit (memoria cross-fit en 3 grupos de dias) y se aplica a las consultas de los 4
   dias de medicion (memoria con tablas de todos los dias fit). pF por fila de e1: suma de p de los candidatos que pasan; filas sin
   consulta (candidatos de un ramal, sin candidatos consistentes) = pA, como v1.
Salidas: salidas/seleccion.csv, salidas/memoria_vivo_vs_expost.csv, salidas/ajuste.json; data/ml/ramal_bayes/v2/pF/{dia}_{linea}.parquet.
  python -m experiments.ramal_bayes.v2.correr
"""
from __future__ import annotations

import glob
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.ramal_bayes.capa1 import calcular as CA
from experiments.ramal_bayes.v2 import modelo as MO

HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
PF = MO.DATA / "pF"
MEDICION = ["2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04"]
LAMS = [0.3, 1.0, 3.0, 10.0, 100.0, 1000.0, 10000.0]
NOMBRES = ["F2-cal", "F2-mla", "F2-mlb", "F2-mlc"]


def dias_fit():
    return sorted(Path(f).name[:10] for f in glob.glob(str(MO.FEAT / "*.q.parquet")) if Path(f).name[:10] not in MEDICION)


def memoria_crossfit(q, sal, H, rc, grupo_q, grupo_s):
    """Matrices de q con la memoria de cada consulta ajustada en salidas de los otros grupos de dias."""
    return {g: MO.tablas_memoria(sal[grupo_s != g], H, rc) for g in np.unique(grupo_q)}


def armar_crossfit(q, c, H, He, sal, rc, grupo_q, grupo_s):
    tabs = memoria_crossfit(q, sal, H, rc, grupo_q, grupo_s)
    partes = []
    for g, T in tabs.items():
        m = grupo_q == g
        qq = q[m].reset_index(drop=True)
        mp = np.full(len(q), -1); mp[np.flatnonzero(m)] = np.arange(m.sum())
        cc = c[m[c.qid.to_numpy()]].copy(); cc["qid"] = mp[cc.qid.to_numpy()]
        partes.append(MO.armar(qq, cc, H, He, T, rc))
    return unir(partes)


def unir(partes):
    K = max(p["K"] for p in partes)
    out = {}
    for k in partes[0]:
        v = partes[0][k]
        if k == "K":
            out[k] = K
        elif isinstance(v, np.ndarray) and v.ndim >= 2 and v.shape[1] == partes[0]["K"]:
            fill = "" if v.dtype == object else (False if v.dtype == bool else 0)
            out[k] = np.concatenate([np.pad(p[k], [(0, 0), (0, K - p[k].shape[1])] + [(0, 0)] * (v.ndim - 2), constant_values=fill)
                                     for p in partes])
        else:
            out[k] = np.concatenate([p[k] for p in partes])
    return out


def filtrar(q, c, m):
    q = q[m].reset_index(drop=True)
    mp = np.full(len(m), -1); mp[np.flatnonzero(m)] = np.arange(m.sum())
    c = c[m[c.qid.to_numpy()]].copy(); c["qid"] = mp[c.qid.to_numpy()]
    return q, c


def nuevo(nombre, desc, lineas, lam=None):
    if nombre == "F2-cal":
        return MO.Cal()
    v = nombre[-1]
    return MO.ML(v, lam=lam or 1.0, desc=desc, lineas=lineas)


def main():
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    fit = dias_fit()
    tr_d = [d for d in fit if d < MO.VALID_DESDE]
    va_d = [d for d in fit if d >= MO.VALID_DESDE]
    q, c, sal = MO.cargar(fit)
    q, c = filtrar(q, c, (q.label >= -1).to_numpy())
    rc = MO.ramales_cab(sorted(q.line.unique()))
    lineas = sorted(q.line.unique())
    es_tr = q.day.isin(tr_d).to_numpy()
    s_tr = sal.day.isin(tr_d).to_numpy()
    par_q = np.array([tr_d.index(d) % 2 if d in tr_d else 2 for d in q.day])
    par_s = np.array([tr_d.index(d) % 2 if d in tr_d else 2 for d in sal.day])
    print(f"fit: {len(fit)} dias ({len(tr_d)} train, {len(va_d)} valid), consultas {len(q)}, salidas {len(sal)}", flush=True)
    info = dict(dias_fit_train=tr_d, dias_fit_valid=va_d, consultas=int(len(q)), consultas_train=int(es_tr.sum()),
                frac_ninguno=float((q.label == -1).mean()), salidas=int(len(sal)))

    # 2. memoria en vivo contra ex post
    mem = []
    sv = sal[~s_tr].reset_index(drop=True)
    for H in MO.HS:
        T = MO.tablas_memoria(sal[s_tr], H, rc)
        mem.append(dict(fuente="vivo", H=H, **MO.logloss_memoria(sv, T, H, rc)))
    T = MO.tablas_memoria(sal[s_tr], 0, rc, "xp")
    mem.append(dict(fuente="ex post (<= 36 h)", H=np.nan, **MO.logloss_memoria(sv, T, 0, rc, "xp")))
    agree = sv.ant_ramal.notna() & sv.xp_ramal.notna()
    info["acuerdo_anterior_vivo_expost_valid"] = float((sv.ant_ramal[agree] == sv.xp_ramal[agree]).mean())
    pd.DataFrame(mem).to_csv(OUT / "memoria_vivo_vs_expost.csv", index=False)
    print(pd.DataFrame(mem).round(4).to_string(), flush=True)

    # 1. seleccion
    qt, ct = filtrar(q, c, es_tr)
    qv, cv = filtrar(q, c, ~es_tr)
    sel_rows = []
    best = {}
    cache = {}
    for H, He in MO.GRID:
        Mt = armar_crossfit(qt, ct, H, He, sal[s_tr].reset_index(drop=True), rc, par_q[es_tr], par_s[s_tr])
        Tv = MO.tablas_memoria(sal[s_tr], H, rc)
        Mv = MO.armar(qv, cv, H, He, Tv, rc)
        desc = MO.descriptores(rc, Tv)
        for nombre in ("F2-cal", "F2-mla"):
            m = nuevo(nombre, desc, lineas).fit(Mt, slice(None))
            r = MO.evaluar(m, Mv)
            sel_rows.append(dict(modelo=nombre, H=H, Hev=He, lam=np.nan, **r))
            print(nombre, H, He, {k: round(v, 4) for k, v in r.items()}, f"{time.time() - t0:.0f}s", flush=True)
            if nombre not in best or r["logloss"] < best[nombre][0]:
                best[nombre] = (r["logloss"], H, He)
        if (H, He) == (MO.HS[-1], MO.HS[-1]) or True:
            cache[(H, He)] = (Mt, Mv, desc)
        sel_rows.append(dict(modelo="v0 (1/n)", H=H, Hev=He, n=len(Mv["y"]), logloss_cond=MO.v0_logloss(Mv, slice(None))))
        # el filtro sin calibrar (T = 1, pi ~ 0) como referencia
        raw = MO.Cal(); raw.lpi = -20.0
        sel_rows.append(dict(modelo="filtro sin calibrar", H=H, Hev=He, **MO.evaluar(raw, Mv)))
        for k in list(cache):
            if k != (H, He) and k not in [(b[1], b[2]) for b in best.values()]:
                del cache[k]
    Ha, Hea = best["F2-mla"][1], best["F2-mla"][2]
    Mt, Mv, desc = cache[(Ha, Hea)]
    m = nuevo("F2-mlb", desc, lineas).fit(Mt, slice(None))
    r = MO.evaluar(m, Mv)
    sel_rows.append(dict(modelo="F2-mlb", H=Ha, Hev=Hea, **r)); best["F2-mlb"] = (r["logloss"], Ha, Hea)
    print("F2-mlb", r, flush=True)
    lam_best = None
    for lam in LAMS:
        m = nuevo("F2-mlc", desc, lineas, lam).fit(Mt, slice(None))
        r = MO.evaluar(m, Mv)
        sel_rows.append(dict(modelo="F2-mlc", H=Ha, Hev=Hea, lam=lam, **r))
        print("F2-mlc", lam, r, flush=True)
        if lam_best is None or r["logloss"] < lam_best[0]:
            lam_best = (r["logloss"], lam)
    best["F2-mlc"] = (lam_best[0], Ha, Hea)
    S = pd.DataFrame(sel_rows)
    S.to_csv(OUT / "seleccion.csv", index=False)
    elegido = min(NOMBRES, key=lambda k: best[k][0])
    info.update(elegido=elegido, ventanas={k: dict(H=v[1], Hev=v[2], logloss_valid=v[0]) for k, v in best.items()},
                lambda_mlc=lam_best[1])
    print("elegido", elegido, best, flush=True)
    del cache, Mt, Mv

    # 3. final: reajuste en todos los dias fit y aplicacion
    grupo_q = par_q; grupo_s = par_s
    modelos, finales = {}, {}
    for nombre in NOMBRES:
        _, H, He = best[nombre]
        key = (H, He)
        if key not in finales:
            Mf = armar_crossfit(q, c, H, He, sal, rc, grupo_q, grupo_s)
            Tall = MO.tablas_memoria(sal, H, rc)
            finales[key] = (Mf, Tall, MO.descriptores(rc, Tall))
        Mf, Tall, desc = finales[key]
        m = nuevo(nombre, desc, lineas, lam_best[1]).fit(Mf, slice(None))
        modelos[nombre] = (m, H, He, Tall)
        info.setdefault("parametros", {})[nombre] = ({"logT": m.logT.tolist(), "lpi": m.lpi} if nombre == "F2-cal" else m.guardar())
        info.setdefault("logloss_fit_insample", {})[nombre] = MO.evaluar(m, Mf)
    del finales
    (OUT / "ajuste.json").write_text(json.dumps(info, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    aplicar(modelos, rc)
    print(f"FIN {time.time() - t0:.0f}s", flush=True)


def aplicar(modelos, rc):
    PF.mkdir(parents=True, exist_ok=True)
    for day in MEDICION:
        q, c, _ = MO.cargar([day])
        pcs = {}
        for nombre, (m, H, He, T) in modelos.items():
            M = MO.armar(q, c, H, He, T, rc)
            _, pc = MO.probs(m, M)
            pcs[nombre] = pc
        cq = c[["qid", "k", "sid"]].copy()
        nc = c.groupby("qid").size()
        qk = q[["line", "vid", "t"]].copy(); qk["qid"] = np.arange(len(q)); qk["ncq"] = nc.reindex(qk.qid).to_numpy()
        for f in sorted(CA.E1.glob(f"{day}_*.parquet")):
            ln = f.stem.split("_", 1)[1]
            df = pd.read_parquet(f, columns=["vehicle", "t", "in_v", "pA", "n_comp", "sirven"])
            iv = df.in_v.to_numpy(bool)
            out = {n: np.where(iv, df.pA.to_numpy(float), np.nan) for n in modelos}
            tipo = np.where(iv, "v0", "").astype(object)
            r = pd.DataFrame({"r": np.arange(len(df)), "vid": df.vehicle.astype(str).to_numpy(), "t": df.t.astype(np.int64).to_numpy(),
                              "n_comp": df.n_comp.to_numpy(), "sirven": df.sirven.to_numpy()})
            r = r[iv & (df.n_comp.to_numpy() > 1)]
            r = r.merge(qk[qk.line == ln][["vid", "t", "qid", "ncq"]], on=["vid", "t"], how="inner")
            if len(r):
                e = r[["r", "qid", "sirven"]].assign(sid=r.sirven.str.split(",")).explode("sid")
                e = e[e.sid.notna() & (e.sid != "")]
                e = e.merge(cq, on=["qid", "sid"], how="left")
                falta = e.groupby("r").k.apply(lambda x: x.isna().any())
                malo = set(r.r[r.ncq != r.n_comp]) | set(falta.index[falta.to_numpy()])
                tipo[r.r.to_numpy()] = "f2"
                tipo[list(malo)] = "sin_cand"
                e = e[e.k.notna() & ~e.r.isin(malo)]
                ok = r.r[~r.r.isin(malo)].to_numpy()
                for n in out:
                    out[n][ok] = 0.0
                    v = pcs[n][e.qid.to_numpy(), e.k.to_numpy().astype(int)]
                    np.add.at(out[n], e.r.to_numpy(), v)
            res = pd.DataFrame({"fila": np.arange(len(df), dtype=np.int32), "tipo": tipo,
                                **{n: out[n].astype(np.float32) for n in out}})
            res.to_parquet(PF / f"{day}_{ln}.parquet")
        print("aplicado", day, flush=True)


if __name__ == "__main__":
    sys.exit(main())
