"""Posterior blando de ramal por salida (prior x evidencia de pings) contra la revelacion dura, freq, prior causal y techo de la etapa 1.

Entradas: eventos y P de la etapa 1 (`data/ml/replay/prior/etapa1/`: eventos/, P_eventos.parquet, meta.json) y las distancias de
`pings.py` (`data/ml/ramal_bayes/pings/`). Fit = dias de train de la etapa 1 (2026-07-20 a 09-14), test = 2026-09-15 a 10-14.
Ajustado solo en fit: modelo de ruido (bayes.Ruido sobre la distancia de los pings al ramal de la etiqueta ex post), tau
(temperatura de la evidencia, por logloss con prior freq sobre todas las D), freq, y la tabla del prior por viaje anterior del coche.
Escribe en experiments/ramal_bayes/: resultados.txt, agregado.csv, por_linea.csv, calibracion.csv, ajuste.json.
Correr desde 'prediccion colectivos' (Python313, PYTHONPATH=.): python experiments/ramal_bayes/analisis.py
"""
from __future__ import annotations
import argparse, glob, json
from pathlib import Path
import numpy as np, pandas as pd

from experiments.ramal_bayes import bayes as B

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ETAPA1 = ROOT / "data/ml/replay/prior/etapa1"
TRAIN = ("2026-07-20", "2026-09-14"); TEST = ("2026-09-15", "2026-10-14")
DS = [60, 120, 300, 600, 1200, 2400]
TOK_D = {60: 0, 120: 120, 300: 300, 600: 600, 1200: 1200, 2400: 2400}   # P_token a D = 60 s: la de D = 0 (contexto a det_ts)
UMBRAL = 0.9
TAUS = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0]
ALFAS = [1, 3, 10, 30, 100, 300, 1000]


def cargar(pings_dir):
    """Eventos de la etapa 1 de los dias con pings, con P_token / P_techo, y por dia el mapa fila del eventos -> eid (o -1)."""
    meta = json.load(open(ETAPA1 / "meta.json"))
    evs, dias = [], []
    for f in sorted(glob.glob(str(ETAPA1 / "eventos/*.eventos.parquet"))):
        day = Path(f).name[:10]
        if not (Path(pings_dir) / f"{day}.parquet").exists():
            continue
        e = pd.read_parquet(f); e["ev"] = np.arange(len(e)); evs.append(e); dias.append(day)
    E = pd.concat(evs, ignore_index=True)
    E["gkey"] = E.line + "|" + E.cab
    E = E[E.gkey.isin(meta)].reset_index(drop=True)
    E["vid"] = E.vid.astype(str)
    Pe = pd.read_parquet(ETAPA1 / "P_eventos.parquet")
    Pe["vid"] = Pe.vid.astype(str)
    cols = [f"P_token_{d}" for d in sorted(set(TOK_D.values()))] + ["P_techo"]
    E = E.merge(Pe[["gkey", "vid", "det_ts"] + cols].drop_duplicates(["gkey", "vid", "det_ts"]), on=["gkey", "vid", "det_ts"], how="left")
    E["eid"] = np.arange(len(E))
    mapa = {}
    for day, g in E.groupby("day"):
        m = np.full(int(g.ev.max()) + 1, -1, np.int64); m[g.ev.values] = g.eid.values; mapa[day] = m
    return meta, E, mapa


def leer_pings(pings_dir, day, mapa):
    """Pings del dia con eid y tb = indice de la menor D de DS con t <= D (se descartan t > max(DS))."""
    p = pd.read_parquet(Path(pings_dir) / f"{day}.parquet")
    m = mapa.get(day)
    if m is None or not len(p):
        return None
    ev = p.ev.values
    eid = np.where(ev < len(m), m[np.minimum(ev, len(m) - 1)], -1)
    t = p.t.values
    ok = (eid >= 0) & (t <= DS[-1])
    return dict(eid=eid[ok], tb=np.searchsorted(DS, t[ok]).astype(np.int8), r=p.r.values[ok].astype(np.int64),
                d_dir=p.d_dir.values[ok].astype(float), d_pl=p.d_pl.values[ok].astype(float))


def muestra_fit(pings_dir, mapa, y, fit, nmax=3_000_000, seed=0):
    """Distancias (con y sin sentido) de pings de salidas de fit a su ramal ex post (muestra uniforme)."""
    dd, dp = [], []
    for day in sorted(mapa):
        q = leer_pings(pings_dir, day, mapa)
        if q is None:
            continue
        k = fit[q["eid"]] & (q["r"] == y[q["eid"]])
        dd.append(q["d_dir"][k]); dp.append(q["d_pl"][k])
    dd = np.concatenate(dd); dp = np.concatenate(dp)
    s = np.random.default_rng(seed).choice(len(dd), min(len(dd), nmax), replace=False)
    return dd, dd[s], dp[s]


def evidencias(pings_dir, mapa, n, K, ruido, ruido_pl):
    """S[D] (n, K): suma de log L de los pings con t <= D, con sentido (ruido) y sin sentido (ruido_pl)."""
    nb = len(DS)
    A = np.zeros((n, K, nb)); Apl = np.zeros((n, K, nb)); con = np.zeros(n, bool)
    for day in sorted(mapa):
        q = leer_pings(pings_dir, day, mapa)
        if q is None:
            continue
        con[q["eid"]] = True
        np.add.at(A, (q["eid"], q["r"], q["tb"].astype(np.int64)), ruido.logpdf(q["d_dir"]))
        np.add.at(Apl, (q["eid"], q["r"], q["tb"].astype(np.int64)), ruido_pl.logpdf(q["d_pl"]))
    A = np.cumsum(A, axis=2); Apl = np.cumsum(Apl, axis=2)
    return {D: A[:, :, i] for i, D in enumerate(DS)}, {D: Apl[:, :, i] for i, D in enumerate(DS)}, con


def matrices(meta, E):
    n = len(E); K = max(len(v["ramales"]) for v in meta.values())
    valid = np.zeros((n, K), bool); y = np.zeros(n, int); tgt = np.zeros(n, bool); rv = np.full(n, -1); kk = np.zeros(n, int)
    for gk, ix in E.groupby("gkey").indices.items():
        ram = meta[gk]["ramales"]; m = {r: i for i, r in enumerate(ram)}
        valid[ix, :len(ram)] = True; kk[ix] = len(ram)
        lab = E.label.values[ix]
        yy = np.array([m.get(l, -1) for l in lab]); y[ix] = np.maximum(yy, 0)
        tgt[ix] = (yy >= 0) & ~E.label_start_unknown.values[ix]
        rv[ix] = [m.get(r, -1) for r in E.reveal_ramal.values[ix]]
    return K, valid, y, tgt, rv, kk


def pmat(E, col, K):
    out = np.zeros((len(E), K))
    for i, v in enumerate(E[col].values):
        if v is not None and not (isinstance(v, float) and np.isnan(v)):
            out[i, :len(v)] = v
    return out


def logp(P, valid):
    with np.errstate(divide="ignore"):
        L = np.log(np.clip(np.nan_to_num(P, nan=0.0), 1e-12, 1))
    return np.where(valid, L, -np.inf)


def metr(P, y, m):
    P = P[m]; yy = y[m]
    if not len(yy):
        return dict(n=0)
    pm = P.max(1); am = P.argmax(1); ok = am == yy
    return dict(n=int(len(yy)), acc=float(ok.mean()), ll=float(-np.log(np.clip(P[np.arange(len(yy)), yy], 1e-9, 1)).mean()),
                blando=float(((pm >= UMBRAL) & ok).mean()), err_conf=float(((pm >= UMBRAL) & ~ok).mean()))


def prior_prev(E, rv, y, tgt, kk, freq, D, train):
    """P(ramal | ramal revelado por la salida anterior del mismo coche en la misma cabecera y dia, si ya se revelo a det + D).
    Fichas: 0..K-1 ramal, K desconocido (no revelado aun), K+1 sin salida anterior. Suavizado hacia freq con alfa por LOO en fit."""
    n = len(E); K = freq.shape[1]
    o = np.lexsort((E.det_ts.values, E.vid.values, E.day.values, E.gkey.values))
    key = (E.gkey + "|" + E.day + "|" + E.vid).values[o]
    prim = np.r_[True, key[1:] != key[:-1]]
    b, a = o[1:], o[:-1]
    rts = E.reveal_ts.values; dts = E.det_ts.values
    tok = np.zeros(n, int)
    tok[b] = np.where((rv[a] >= 0) & (rts[a] <= dts[b] + D), rv[a], kk[b])
    tok[o[prim]] = kk[o[prim]] + 1
    P = np.zeros((n, K))
    for gk, ix in E.groupby("gkey").indices.items():
        k = kk[ix[0]]; f = freq[ix[0], :k]
        tr = ix[train[ix] & tgt[ix]]
        C = np.zeros((k + 2, k)); np.add.at(C, (tok[tr], y[tr]), 1)
        best, ba = np.inf, ALFAS[0]
        for a in ALFAS:   # leave-one-out en fit
            c = C[tok[tr], y[tr]] - 1; s = C[tok[tr]].sum(1) - 1
            l = -np.log((c + a * f[y[tr]]) / (s + a)).mean()
            if l < best:
                best, ba = l, a
        P[ix, :k] = (C[tok[ix]] + ba * f) / (C[tok[ix]].sum(1, keepdims=True) + ba)
    return P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pings", default=str(ROOT / "data/ml/ramal_bayes/pings"))
    a = ap.parse_args()
    meta, E, mapa = cargar(a.pings)
    n = len(E)
    K, valid, y, tgt, rv, kk = matrices(meta, E)
    day = E.day.values
    train = (day >= TRAIN[0]) & (day <= TRAIN[1]); test = (day >= TEST[0]) & (day <= TEST[1])
    fit, te = train & tgt, test & tgt
    # freq por cabecera (train), como la etapa 1: (cuenta + 1) / (N + K)
    freq = np.zeros((n, K))
    for gk, ix in E.groupby("gkey").indices.items():
        k = kk[ix[0]]; c = np.bincount(y[ix[fit[ix]]], minlength=k).astype(float)
        freq[ix, :k] = (c + 1) / (c.sum() + k)
    # modelo de ruido: distancia (con sentido) de los pings de fit a su ramal ex post
    d_fit, s_dir, s_pl = muestra_fit(a.pings, mapa, y, fit)
    ruido = B.Ruido().fit(s_dir)
    ruido_pl = B.Ruido().fit(s_pl)
    Sd, Spl, con_pings = evidencias(a.pings, mapa, n, K, ruido, ruido_pl)
    # tau: logloss en fit con prior freq, todas las D juntas
    lf = logp(freq, valid)
    sc = {t: np.mean([metr(B.posterior(lf, np.where(valid, Sd[D], 0), t), y, fit)["ll"] for D in DS]) for t in TAUS}
    tau = min(sc, key=sc.get)
    sc_pl = {t: np.mean([metr(B.posterior(lf, np.where(valid, Spl[D], 0), t), y, fit)["ll"] for D in DS]) for t in TAUS}
    tau_pl = min(sc_pl, key=sc_pl.get)
    aj = dict(ruido=dict(w=ruido.w.tolist(), s=ruido.s.tolist(), rmax=ruido.rmax), ruido_sin_sentido=dict(w=ruido_pl.w.tolist(), s=ruido_pl.s.tolist()),
              tau=tau, logloss_fit_por_tau={str(k): v for k, v in sc.items()}, tau_sin_sentido=tau_pl,
              n_pings_fit=int(len(d_fit)), frac_contramano_ramal_verdadero_fit=float(np.isinf(d_fit).mean()),
              eventos=int(n), eventos_test_con_etiqueta=int(te.sum()), frac_test_con_pings=float(con_pings[te].mean()))
    json.dump(aj, open(HERE / "ajuste.json", "w"), indent=1)
    uni = np.where(valid, 0.0, -np.inf)
    Ptecho = pmat(E, "P_techo", K)
    agg, lin, cal = [], [], []
    for D in DS:
        S = np.where(valid, Sd[D], 0)
        Ptok = pmat(E, f"P_token_{TOK_D[D]}", K)
        Pprev = prior_prev(E, rv, y, tgt, kk, freq, D, train)
        dur = (rv >= 0) & (E.reveal_ts.values <= E.det_ts.values + D)
        mods = {"freq": freq, "causal": Ptok, "techo": Ptecho, "prev_coche": Pprev,
                "post_unif": B.posterior(uni, S, tau), "post_freq": B.posterior(lf, S, tau),
                "post_causal": B.posterior(logp(Ptok, valid), S, tau), "post_prev": B.posterior(logp(Pprev, valid), S, tau),
                "post_freq_tau1": B.posterior(lf, S, 1.0),
                "post_freq_sin_sentido": B.posterior(lf, np.where(valid, Spl[D], 0), tau_pl)}
        for sub_, m in (("todas", te), ("ambiguas", te & ~dur)):
            row = dict(D=D, sub=sub_, n=int(m.sum()), duro=float((dur & (rv == y))[m].mean()), duro_err=float((dur & (rv != y))[m].mean()))
            for k, P in mods.items():
                r = metr(P, y, m)
                for kk_, v in r.items():
                    if kk_ != "n":
                        row[f"{k}_{kk_}"] = v
            agg.append(row)
        for L, ix in E[te].groupby("line").indices.items():
            ixx = np.flatnonzero(te)[ix]; m = np.zeros(n, bool); m[ixx] = True
            row = dict(line=L, D=D, n=int(m.sum()), duro=float((dur & (rv == y))[m].mean()), duro_err=float((dur & (rv != y))[m].mean()),
                       ambiguas=float((~dur)[m].mean()))
            for k in ("freq", "causal", "techo", "prev_coche", "post_unif", "post_freq", "post_causal", "post_prev"):
                r = metr(mods[k], y, m)
                for kk_, v in r.items():
                    if kk_ != "n":
                        row[f"{k}_{kk_}"] = v
            lin.append(row)
        if D == 300:
            for k in ("post_freq", "post_causal", "post_unif", "causal"):
                P = mods[k][te]; v = valid[te]; yy = y[te]
                p = P[v]; o = (np.arange(K)[None, :] == yy[:, None])[v].astype(float)
                d = pd.DataFrame(dict(p=p, o=o)); d["q"] = pd.qcut(d.p.rank(method="first"), 10, labels=False)
                g = d.groupby("q").agg(p=("p", "mean"), o=("o", "mean"), n=("p", "size")).reset_index()
                g["modelo"] = k; g["tipo"] = "decil_pares"; cal.append(g)
                pm = P.max(1); ok = (P.argmax(1) == yy).astype(float)
                bins = [0, .5, .6, .7, .8, .9, .95, .99, 1.0001]
                b = pd.cut(pm, bins, right=False)
                g = pd.DataFrame(dict(p=pm, o=ok, q=b)).groupby("q", observed=True).agg(p=("p", "mean"), o=("o", "mean"), n=("p", "size")).reset_index()
                g["q"] = g.q.astype(str); g["modelo"] = k; g["tipo"] = "max_p"; cal.append(g)
    A = pd.DataFrame(agg); A.to_csv(HERE / "agregado.csv", index=False)
    Lr = pd.DataFrame(lin); Lr.to_csv(HERE / "por_linea.csv", index=False)
    C = pd.concat(cal); C.to_csv(HERE / "calibracion.csv", index=False)
    out = [f"ajuste: {json.dumps(aj)}"]
    pct = lambda v: f"{100 * v:.1f}"
    for sub_ in ("todas", "ambiguas"):
        out.append(f"\n## {sub_} (test; % de salidas; acc / logloss)")
        out.append("D | n | duro ok | duro err | blando unif | blando freq | err conf freq | blando causal | err conf causal | freq | causal | techo | prev_coche | post_unif | post_freq | post_causal | post_prev | post_freq tau1 | post_freq sin sentido")
        for _, r in A[A["sub"] == sub_].iterrows():
            ll = lambda k: f"{r[k + '_acc']:.3f} / {r[k + '_ll']:.3f}"
            out.append(f"{r.D} | {r.n} | {pct(r.duro)} | {pct(r.duro_err)} | {pct(r.post_unif_blando)} | {pct(r.post_freq_blando)} | {pct(r.post_freq_err_conf)} | "
                       f"{pct(r.post_causal_blando)} | {pct(r.post_causal_err_conf)} | " + " | ".join(ll(k) for k in
                       ("freq", "causal", "techo", "prev_coche", "post_unif", "post_freq", "post_causal", "post_prev", "post_freq_tau1", "post_freq_sin_sentido")))
    out.append("\n## calibracion D=300 (test)\n" + C.round(3).to_string())
    open(HERE / "resultados.txt", "w", encoding="utf8").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
