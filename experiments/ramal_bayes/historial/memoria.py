"""Memoria del ramal entre viajes del mismo coche como prior, sola y combinada con el prior causal de la etapa 1.

Mismas salidas, etiqueta ex post, dias fit/test y geometria (G1) que `../analisis.py`. Ver INFORME.md.
- Viaje anterior del coche: el ultimo viaje ex post (data/ml/v4/daily/*.trips.parquet, G1) del mismo coche y linea que empieza antes
  del viaje de la salida (o antes de det - 900 s si la salida no tiene viaje); puede ser del dia anterior. Ramal = short_name de su
  shape; sentido = mismo si su origen es la cabecera de la salida.
- Fin del viaje anterior: ultimo ts_p del viaje en el dataset diario; si falta, inicio de la espera en terminal anterior al viaje
  siguiente (waiting.parquet); si falta, inicio + mediana de duracion del shape. hueco = det_ts - fin, franjas <= 30, 30-120, > 120 min.
- Memoria: P(ramal | ficha) por cabecera, ficha = (ramal anterior o "fuera de la cabecera", sentido, franja) o "sin anterior";
  suavizada hacia freq con alfa por leave-one-out en fit. En fit se usa su version LOO para ajustar la combinacion.
- Causal x memoria: log P = log P_causal + w_g * (log P_mem - log freq), normalizado; g = sentido x franja (6) + sin anterior;
  los 7 w, unicos para todas las lineas, se ajustan por logloss en fit (78 lineas), uno por D.
- Posterior blando: el de ../bayes.py con el ruido y tau = 0,2 de ../ajuste.json, evidencia de los pings con t <= 300 s.
Correr desde 'prediccion colectivos' (Python313, PYTHONPATH=.): python experiments/ramal_bayes/historial/memoria.py
"""
from __future__ import annotations
import glob, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize

from experiments.ramal_bayes import bayes as B
from experiments.ramal_bayes import analisis as A
from experiments.prior_ramal_cabecera.causal.eventos import origin_of

HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
ROOT = HERE.parents[2]
DAILY = ROOT / "data/ml/v4/daily"
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1/lines"
PINGS = ROOT / "data/ml/ramal_bayes/pings"
VERDAD39 = ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet"
FRANJAS = [30 * 60, 120 * 60]              # <= 30, 30-120, > 120 min
NOMBRE_FR = ["<=30", "30-120", ">120"]
LINEAS = ["180", "86", "164", "28", "57", "197", "96", "188", "21", "93", "194", "55", "182", "34", "63", "8", "7", "127", "71", "37"]
REFERENCIA = ["39", "132", "42"]
NBOOT = 1000


def franja(gap_s):
    return np.searchsorted(FRANJAS, gap_s, side="left").astype(int)   # <=30 -> 0, (30,120] -> 1, >120 -> 2


def geo_shapes(lineas):
    sid2r, sid2o = {}, {}
    for L in lineas:
        d = json.load(open(EXPORT / f"{L}.json", encoding="utf8"))
        for s in d["shapes"]:
            sid2r[(L, str(s["id"]))] = s["short_name"].replace(" ", "")
            sid2o[(L, str(s["id"]))] = origin_of(s["name"])
    return sid2r, sid2o


def viajes(dias, lineas):
    """Viajes ex post de los dias (y el anterior al primero) con ramal, origen, fin estimado."""
    todos = sorted(Path(p).name[:10] for p in glob.glob(str(DAILY / "*.trips.parquet")))
    usar = [d for d in todos if d in set(dias)]
    i0 = todos.index(usar[0])
    if i0 > 0:
        usar = [todos[i0 - 1]] + usar
    sid2r, sid2o = geo_shapes(lineas)
    T = []
    for d in usar:
        t = pd.read_parquet(DAILY / f"{d}.trips.parquet", columns=["line", "vehicle_id", "start_ts", "shape_id", "start_unknown"])
        t = t[t.line.isin(lineas)].copy()
        t["vehicle_id"] = t.vehicle_id.astype(str); t["shape_id"] = t.shape_id.astype(str)
        x = pd.read_parquet(DAILY / f"{d}.parquet", columns=["line", "shape_id", "ts_p", "time_since_start"])
        x = x[x.line.isin(lineas) & x.time_since_start.notna()]
        x = x.assign(start_ts=(x.ts_p - x.time_since_start).astype("int64"), shape_id=x.shape_id.astype(str))
        g = x.groupby(["line", "shape_id", "start_ts"]).ts_p.max().rename("tmax").reset_index()
        g = g[~g.duplicated(["line", "shape_id", "start_ts"], keep=False)]
        t = t.merge(g, on=["line", "shape_id", "start_ts"], how="left")
        w = pd.read_parquet(DAILY / f"{d}.waiting.parquet", columns=["vehicle_id", "line", "wait_start_ts", "trip_start_ts"])
        w = w.assign(vehicle_id=w.vehicle_id.astype(str)).rename(columns={"trip_start_ts": "start_ts"}).drop_duplicates(["vehicle_id", "line", "start_ts"])
        t = t.merge(w, on=["vehicle_id", "line", "start_ts"], how="left")
        T.append(t)
    T = pd.concat(T, ignore_index=True).drop_duplicates(["line", "vehicle_id", "start_ts"]).sort_values(["line", "vehicle_id", "start_ts"]).reset_index(drop=True)
    T["ramal"] = [sid2r.get(k, "") for k in zip(T.line, T.shape_id)]
    T["origen"] = [sid2o.get(k, "") for k in zip(T.line, T.shape_id)]
    nxt_same = (T.line.shift(-1) == T.line) & (T.vehicle_id.shift(-1) == T.vehicle_id)
    T["next_start"] = np.where(nxt_same, T.start_ts.shift(-1), np.nan)
    T["wait_next"] = np.where(nxt_same, T.wait_start_ts.shift(-1), np.nan)
    dur = (T.tmax - T.start_ts)
    med = dur.groupby([T.line, T.shape_id]).transform("median")
    fin = T.tmax.copy(); fuente = np.where(fin.notna(), "ts_p", "").astype(object)
    m = fin.isna() & pd.notna(T.wait_next); fin[m] = T.wait_next[m]; fuente[m.values] = "espera"
    m = fin.isna(); fin[m] = T.start_ts[m] + med[m].fillna(dur.median()); fuente[m.values] = "imputado"
    fin = np.where(pd.notna(T.next_start), np.minimum(fin, T.next_start), fin)
    T["fin"] = fin; T["fin_fuente"] = fuente
    return T


def viaje_anterior(E, T):
    """Por salida: ramal, origen, fin y fuente del viaje anterior del coche (o vacio)."""
    n = len(E)
    out = dict(prev_ramal=np.full(n, "", object), prev_origen=np.full(n, "", object), prev_fin=np.full(n, np.nan),
               prev_fuente=np.full(n, "", object))
    tg = {k: g for k, g in T.groupby(["line", "vehicle_id"])}
    for (L, v), ix in E.groupby(["line", "vid"]).indices.items():
        g = tg.get((L, v))
        if g is None:
            continue
        st = g.start_ts.values.astype(float)
        det = E.det_ts.values[ix]
        h = np.searchsorted(st, det + 60, side="right") - 1          # ultimo viaje que empieza <= det + 60
        cur = (h >= 0) & (st[np.maximum(h, 0)] >= det - 900)          # es el viaje de esta salida
        lim = np.where(cur, st[np.maximum(h, 0)], det - 900)
        j = np.searchsorted(st, lim, side="left") - 1
        ok = (j >= 0) & (det - st[np.maximum(j, 0)] <= 36 * 3600)
        ii, jj = ix[ok], j[ok]
        out["prev_ramal"][ii] = g.ramal.values[jj]; out["prev_origen"][ii] = g.origen.values[jj]
        out["prev_fin"][ii] = g.fin.values[jj]; out["prev_fuente"][ii] = g.fin_fuente.values[jj]
    return out


def fichas(E, prev, meta, kk):
    """ficha por salida: tok * 6 + sentido * 3 + franja (tok = indice del ramal anterior en la cabecera o k = fuera); (k+1)*6 = sin anterior.
    grupo de la combinacion: sentido * 3 + franja, 6 = sin anterior."""
    n = len(E)
    tok = np.zeros(n, int); sen = np.zeros(n, int); fr = np.zeros(n, int); grupo = np.full(n, 6)
    gap = E.det_ts.values - prev["prev_fin"]
    tiene = prev["prev_ramal"] != ""
    for gk, ix in E.groupby("gkey").indices.items():
        m = {r: i for i, r in enumerate(meta[gk]["ramales"])}; k = kk[ix[0]]
        tok[ix] = [m.get(r, k) if t else k + 1 for r, t in zip(prev["prev_ramal"][ix], tiene[ix])]
    sen[:] = np.where(prev["prev_origen"] == E.cab.values, 0, 1)
    fr[:] = franja(np.maximum(np.nan_to_num(gap, nan=0.0), 0))
    grupo[tiene] = sen[tiene] * 3 + fr[tiene]
    ficha = np.where(tiene, tok * 6 + sen * 3 + fr, (kk + 1) * 6)
    return ficha, grupo, tok, sen, fr, np.where(tiene, gap, np.nan)


def prior_memoria(E, ficha, y, fit, kk, freq):
    """P(ramal | ficha) por cabecera con alfa LOO en fit; devuelve (P para todas las filas con la tabla de fit, P LOO para filas de fit)."""
    n, K = freq.shape
    P = np.zeros((n, K)); Ploo = np.zeros((n, K)); alfas = {}
    for gk, ix in E.groupby("gkey").indices.items():
        k = kk[ix[0]]; f = freq[ix[0], :k]; nf = (k + 2) * 6
        tr = ix[fit[ix]]
        C = np.zeros((nf, k)); np.add.at(C, (ficha[tr], y[tr]), 1)
        best, ba = np.inf, A.ALFAS[0]
        for a in A.ALFAS:
            c = C[ficha[tr], y[tr]] - 1; s = C[ficha[tr]].sum(1) - 1
            l = -np.log((c + a * f[y[tr]]) / (s + a)).mean() if len(tr) else 0
            if l < best:
                best, ba = l, a
        alfas[gk] = ba
        Ci = C[ficha[ix]]
        P[ix, :k] = (Ci + ba * f) / (Ci.sum(1, keepdims=True) + ba)
        Cl = Ci.copy(); Cl[np.arange(len(ix)), y[ix]] -= fit[ix]       # LOO solo para filas de fit
        Ploo[ix, :k] = (Cl + ba * f) / (Cl.sum(1, keepdims=True) + ba)
    return P, Ploo, alfas


def combinar(Pc, Pm, freq, valid, grupo, w):
    z = A.logp(Pc, valid) + np.asarray(w)[grupo][:, None] * np.where(valid, np.log(np.clip(Pm, 1e-12, 1)) - np.log(np.clip(freq, 1e-12, 1)), 0)
    return B.posterior(z, 0.0)


def ajustar_w(Pc, Pm, freq, valid, grupo, y, m):
    Lc = A.logp(Pc[m], valid[m]); R = np.where(valid[m], np.log(np.clip(Pm[m], 1e-12, 1)) - np.log(np.clip(freq[m], 1e-12, 1)), 0)
    g = grupo[m]; yy = y[m]; G = np.zeros((len(g), 7)); G[np.arange(len(g)), g] = 1

    def f(w):
        z = Lc + (G @ w)[:, None] * R
        zm = z.max(1, keepdims=True); lse = zm[:, 0] + np.log(np.exp(z - zm).sum(1))
        p = np.exp(z - lse[:, None])
        ll = lse - z[np.arange(len(yy)), yy]
        dz = p.copy(); dz[np.arange(len(yy)), yy] -= 1
        grad = G.T @ (dz * R).sum(1)
        return ll.mean(), grad / len(yy)
    r = minimize(f, np.full(7, 0.5), jac=True, method="L-BFGS-B", bounds=[(0, 3)] * 7)
    return r.x, float(r.fun)


def ece(P, y, valid, m):
    p = P[m][valid[m]]; o = (np.arange(P.shape[1])[None, :] == y[m][:, None])[valid[m]].astype(float)
    if not len(p):
        return np.nan
    q = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).values
    s = pd.DataFrame(dict(p=p, o=o, q=q)).groupby("q").agg(p=("p", "mean"), o=("o", "mean"), n=("p", "size"))
    return float((s.n * (s.p - s.o).abs()).sum() / s.n.sum())


def nll(P, y):
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-9, 1))


def evidencia300(E, mapa, n, K):
    aj = json.load(open(HERE.parent / "ajuste.json"))
    ruido = B.Ruido(w=aj["ruido"]["w"], s=aj["ruido"]["s"], rmax=aj["ruido"]["rmax"])
    S = np.zeros((n, K))
    for day in sorted(mapa):
        q = A.leer_pings(PINGS, day, mapa)
        if q is None:
            continue
        k = q["tb"] <= A.DS.index(300)
        np.add.at(S, (q["eid"][k], q["r"][k]), ruido.logpdf(q["d_dir"][k]))
    return S, aj["tau"]


def boot_ic(d, cl, rng, nboot=NBOOT):
    """IC95 de la media de d con remuestreo de conglomerados cl."""
    u, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d); c = np.bincount(inv).astype(float)
    W = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=nboot)
    b = (W @ s) / (W @ c)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def verdad39(dias_test):
    """Persistencia del ramal en la 39 con la verdad CuandoSubo (usable, mapa de foto) contra la etiqueta del pipeline en los mismos pares."""
    v = pd.read_parquet(VERDAD39)
    v = v.sort_values(["vehicle_id", "t_ini"]).reset_index(drop=True)
    ok = v.usable & (v.mapa_fuente == "foto") & v.pipe_ramal.isin(["A", "B", "C"])
    pv = v.shift(1)
    par = ok & ok.shift(1, fill_value=False) & (pv.vehicle_id == v.vehicle_id) & ((v.t_ini - pv.t_fin) <= 36 * 3600)
    P = pd.DataFrame(dict(day=v.day, verdad=v.ramal, verdad_prev=pv.ramal, pipeline=v.pipe_ramal, pipeline_prev=pv.pipe_ramal,
                          sentido=np.where(v.sentido_cs == pv.sentido_cs, "mismo", "otro"),
                          franja=np.array(NOMBRE_FR)[franja(np.maximum((v.t_ini - pv.t_fin).fillna(0).values, 0))], sent_act=v.sentido_cs))[par]
    rows = []
    for nombre, sub in (("todos los dias", P), ("dias de test", P[P.day.isin(dias_test)])):
        for (s, f), g in [(("todas", "todas"), sub)] + list(sub.groupby(["sentido", "franja"])):
            base = g.groupby("sent_act").verdad.agg(lambda x: x.value_counts(normalize=True).iloc[0] * len(x)).sum() / len(g) if len(g) else np.nan
            rows.append(dict(muestra=nombre, sentido=s, franja=f, pares=len(g), repite_verdad=(g.verdad == g.verdad_prev).mean(),
                             repite_pipeline=(g.pipeline == g.pipeline_prev).mean(), base_mas_frecuente_verdad=base))
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(exist_ok=True)
    meta, E, mapa = A.cargar(PINGS)
    n = len(E)
    K, valid, y, tgt, rv, kk = A.matrices(meta, E)
    day = E.day.values
    train = (day >= A.TRAIN[0]) & (day <= A.TRAIN[1]); test = (day >= A.TEST[0]) & (day <= A.TEST[1])
    fit, te = train & tgt, test & tgt
    freq = np.zeros((n, K))
    for gk, ix in E.groupby("gkey").indices.items():
        k = kk[ix[0]]; c = np.bincount(y[ix[fit[ix]]], minlength=k).astype(float)
        freq[ix, :k] = (c + 1) / (c.sum() + k)
    lineas78 = sorted(E.line.unique())
    T = viajes(sorted(set(day)), lineas78)
    prev = viaje_anterior(E, T)
    ficha, grupo, tok, sen, fr, gap = fichas(E, prev, meta, kk)
    Pm, Pm_loo, alfas = prior_memoria(E, ficha, y, fit, kk, freq)
    S300, tau = evidencia300(E, mapa, n, K)
    S300 = np.where(valid, S300, 0)
    info = dict(eventos=n, fit=int(fit.sum()), test=int(te.sum()), tau=tau,
                con_anterior=float((prev["prev_ramal"] != "")[te].mean()),
                fuente_fin_test={k: float(v) for k, v in pd.Series(prev["prev_fuente"][te]).value_counts(normalize=True).items()},
                grupo_test={str(k): float(v) for k, v in pd.Series(grupo[te]).value_counts(normalize=True).sort_index().items()})
    mods, ws = {}, {}
    for D in (0, 300):
        Pc = A.pmat(E, f"P_token_{D}", K)
        w, llf = ajustar_w(Pc, Pm_loo, freq, valid, grupo, y, fit)
        ws[D] = dict(w=dict(zip([f"{s}|{f}" for s in ("mismo", "otro") for f in NOMBRE_FR] + ["sin anterior"], map(float, w))), logloss_fit=llf,
                     logloss_fit_causal=float(nll(Pc[fit], y[fit]).mean()), logloss_fit_mem_loo=float(nll(Pm_loo[fit], y[fit]).mean()))
        Pcm = combinar(Pc, Pm, freq, valid, grupo, w)
        mods[D] = {"freq": freq, "causal": Pc, "memoria": Pm, "causal_x_memoria": Pcm}
        if D == 300:
            for k_, P in (("causal", Pc), ("memoria", Pm), ("causal_x_memoria", Pcm)):
                mods[D]["post_" + k_] = B.posterior(A.logp(P, valid), S300, tau)
    info["combinacion"] = ws
    json.dump(info, open(OUT / "ajuste.json", "w"), indent=1)

    sel = LINEAS + REFERENCIA
    rng = np.random.default_rng(0)
    agg, lin = [], []
    conj = {"20 lineas": te & np.isin(E.line.values, LINEAS), "78 lineas": te}
    for D, M in mods.items():
        for nombre, m in conj.items():
            for k_, P in M.items():
                r = A.metr(P, y, m)
                agg.append(dict(conjunto=nombre, D=D, prior=k_, n=r["n"], acc=r["acc"], logloss=r["ll"], ece=ece(P, y, valid, m)))
    vid = E.vid.values
    for L in sel:
        m = te & (E.line.values == L)
        idx = np.flatnonzero(m)
        row = dict(line=L, grupo="top20" if L in LINEAS else "referencia", n=len(idx))
        for D, M in mods.items():
            for k_, P in M.items():
                row[f"ll_{k_}_{D}"] = float(nll(P[idx], y[idx]).mean()); row[f"acc_{k_}_{D}"] = float((P[idx].argmax(1) == y[idx]).mean())
            pares = [("causal_x_memoria", "causal")] + ([("post_causal_x_memoria", "post_causal")] if D == 300 else [])
            for a_, b_ in pares:
                d = nll(M[a_][idx], y[idx]) - nll(M[b_][idx], y[idx])
                lo_c, hi_c = boot_ic(d, vid[idx], rng); lo_d, hi_d = boot_ic(d, day[idx], rng)
                tag = f"{a_}-{b_}_{D}"
                row[f"d_{tag}"] = float(d.mean()); row[f"lo_{tag}"] = min(lo_c, lo_d); row[f"hi_{tag}"] = max(hi_c, hi_d)
        lin.append(row)
    Ag = pd.DataFrame(agg); Ag.to_csv(OUT / "agregado.csv", index=False)
    Ln = pd.DataFrame(lin); Ln.to_csv(OUT / "por_linea.csv", index=False)

    # persistencia descriptiva por linea, cabecera, sentido y franja (test)
    rep = []
    tiene = prev["prev_ramal"] != ""
    for (L, cab), ix in E[te & np.isin(E.line.values, sel)].groupby(["line", "cab"]).indices.items():
        ixx = np.flatnonzero(te & np.isin(E.line.values, sel))[ix]
        for s in (0, 1):
            for f in (0, 1, 2):
                q = ixx[tiene[ixx] & (sen[ixx] == s) & (fr[ixx] == f)]
                if not len(q):
                    continue
                rep.append(dict(line=L, cab=cab, sentido_anterior=("mismo", "otro")[s], franja=NOMBRE_FR[f], n=len(q),
                                repite=float((tok[q] == y[q]).mean()), base_freq=float((freq[q].argmax(1) == y[q]).mean()),
                                acc_memoria=float((Pm[q].argmax(1) == y[q]).mean())))
    pd.DataFrame(rep).to_csv(OUT / "persistencia.csv", index=False)
    V = verdad39(sorted(set(day[test])))
    V.to_csv(OUT / "verdad39.csv", index=False)
    # mismo cuadro con la etiqueta ex post de la 39 en los eventos (test), para comparar
    print(json.dumps(info, indent=1))
    print(Ag.round(4).to_string())
    print(Ln.round(4).to_string())
    print(V.round(3).to_string())


if __name__ == "__main__":
    main()
