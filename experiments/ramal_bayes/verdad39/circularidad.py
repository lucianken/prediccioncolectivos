"""Tarea 2: chequeo de circularidad del posterior blando de ramal_bayes con la unica verdad independiente (verdad_39, linea 39).

Salidas de cabecera de la 39 en los dias de test de ramal_bayes (2026-09-15 a 10-14), emparejadas con viajes `usable` de
verdad_39 con `mapa_fuente == 'foto'`. Mismo posterior que ../analisis.py (ruido y tau de ../ajuste.json, freq de fit, prior
causal P_token de la etapa 1), puntuado contra la etiqueta ex post y contra verdad_39 sobre las MISMAS salidas.
Subconjuntos: todas; ex post != verdad; viajes que no pisan tramo exclusivo de B ni de C (exc_B < 3 y exc_C < 3 en todo el viaje).
Correr desde 'prediccion colectivos' (Python313, PYTHONPATH=.): python experiments/ramal_bayes/verdad39/circularidad.py
Escribe circularidad.csv y circularidad_out.txt aca."""
from __future__ import annotations
import glob, json
from pathlib import Path
import numpy as np, pandas as pd

from experiments.ramal_bayes import analisis as A, bayes as B

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERDAD = ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet"
PINGS = ROOT / "data/ml/ramal_bayes/pings"
LINEA = "39"
MINP = 3            # como verdad_39: pisar tramo exclusivo = >= 3 pings
VENTANA = 600       # s: viaje cuyo inicio queda a <= esto de det_ts si ningun viaje contiene det_ts
NBOOT = 1000
OUT = []


def P(*a):
    s = " ".join(str(i) for i in a)
    OUT.append(s)
    print(s, flush=True)


def cargar():
    meta = {k: v for k, v in json.load(open(A.ETAPA1 / "meta.json")).items() if k.startswith(LINEA + "|")}
    evs = []
    for f in sorted(glob.glob(str(A.ETAPA1 / "eventos/*.eventos.parquet"))):
        day = Path(f).name[:10]
        if not (PINGS / f"{day}.parquet").exists():
            continue
        e = pd.read_parquet(f); e["ev"] = np.arange(len(e)); evs.append(e[e.line == LINEA])
    E = pd.concat(evs, ignore_index=True)
    E["gkey"] = E.line + "|" + E.cab
    E = E[E.gkey.isin(meta)].reset_index(drop=True)
    E["vid"] = E.vid.astype(str)
    Pe = pd.read_parquet(A.ETAPA1 / "P_eventos.parquet")
    Pe = Pe[Pe.gkey.isin(meta)]
    Pe["vid"] = Pe.vid.astype(str)
    cols = [f"P_token_{d}" for d in sorted(set(A.TOK_D.values()))]
    E = E.merge(Pe[["gkey", "vid", "det_ts"] + cols].drop_duplicates(["gkey", "vid", "det_ts"]), on=["gkey", "vid", "det_ts"], how="left")
    E["eid"] = np.arange(len(E))
    mapa = {}
    for day, g in E.groupby("day"):
        m = np.full(int(g.ev.max()) + 1, -1, np.int64); m[g.ev.values] = g.eid.values; mapa[day] = m
    return meta, E, mapa


def emparejar(E, V):
    """Por salida: indice del viaje de verdad_39 del mismo dia y coche que contiene det_ts; si no hay, el de inicio mas cercano a
    <= VENTANA s. -1 si ninguno."""
    V = V.assign(vehicle_id=V.vehicle_id.astype(str)).reset_index(drop=True)
    idx = np.full(len(E), -1)
    como = np.array([""] * len(E), dtype=object)
    vg = {k: g for k, g in V.groupby(["day", "vehicle_id"])}
    for i, (day, vid, t) in enumerate(zip(E.day.values, E.vid.values, E.det_ts.values)):
        g = vg.get((day, vid))
        if g is None:
            continue
        c = g[(g.t_ini <= t) & (g.t_fin >= t)]
        if len(c):
            idx[i] = c.index[np.argmin(np.abs(c.t_ini.values - t))]; como[i] = "contiene"
            continue
        d = np.abs(g.t_ini.values - t)
        if d.min() <= VENTANA:
            idx[i] = g.index[np.argmin(d)]; como[i] = "cercano"
    return V, idx, como


def main():
    meta, E, mapa = cargar()
    n = len(E)
    K, valid, y, tgt, rv, kk = A.matrices(meta, E)
    day = E.day.values
    train = (day >= A.TRAIN[0]) & (day <= A.TRAIN[1]); test = (day >= A.TEST[0]) & (day <= A.TEST[1])
    fit, te = train & tgt, test & tgt
    freq = np.zeros((n, K))
    for gk, ix in E.groupby("gkey").indices.items():
        k = kk[ix[0]]; c = np.bincount(y[ix[fit[ix]]], minlength=k).astype(float)
        freq[ix, :k] = (c + 1) / (c.sum() + k)
    aj = json.load(open(HERE.parent / "ajuste.json"))
    ruido = B.Ruido(w=aj["ruido"]["w"], s=aj["ruido"]["s"], rmax=aj["ruido"]["rmax"])
    ruido_pl = B.Ruido(w=aj["ruido_sin_sentido"]["w"], s=aj["ruido_sin_sentido"]["s"])
    tau = aj["tau"]
    Sd, _, con = A.evidencias(PINGS, mapa, n, K, ruido, ruido_pl)

    # verdad_39
    V0 = pd.read_parquet(VERDAD)
    V0 = V0[(V0.day >= A.TEST[0]) & (V0.day <= A.TEST[1])]
    V, vi, como = emparejar(E, V0)
    ok = vi >= 0
    vv = V.loc[np.where(ok, vi, 0)]
    usable = ok & vv.usable.values & (vv.mapa_fuente.values == "foto")
    ram = meta[LINEA + "|Barracas"]["ramales"]
    assert all(meta[g]["ramales"] == ram for g in meta)
    yv = np.array([ram.index("39" + r) if isinstance(r, str) else -1 for r in vv.ramal.values])
    S = te & usable & (yv >= 0)
    P(f"salidas de test de la 39 con etiqueta ex post: {int(te.sum())} | emparejadas con un viaje de verdad_39: {int((te & ok).sum())} "
      f"(contiene det_ts {int((te & (como == 'contiene')).sum())}, inicio a <= {VENTANA} s {int((te & (como == 'cercano')).sum())})")
    P(f"  de ellas usable: {int((te & ok & vv.usable.values).sum())} | usable y foto: {int(S.sum())} | dias foto {sorted(set(day[S]))[0]}..{sorted(set(day[S]))[-1]} ({len(set(day[S]))} dias)")
    P(f"  inferido (excluidas): {int((te & ok & vv.usable.values & (vv.mapa_fuente.values == 'inferido')).sum())}")
    sen_ok = np.where(E.cab.values == "Barracas", vv.sentido_cs.values == "a_chacarita", vv.sentido_cs.values == "desde_chacarita")
    P(f"  control del emparejamiento: sentido de verdad_39 coherente con la cabecera de salida en {sen_ok[S].mean():.4f}")
    P(f"  acuerdo etiqueta ex post - verdad_39 en S: {(y[S] == yv[S]).mean():.4f} (n {int(S.sum())})")
    P("  matriz (filas verdad_39, columnas ex post):")
    P(pd.crosstab(pd.Series(np.array(ram)[yv[S]], name="verdad"), pd.Series(np.array(ram)[y[S]], name="expost")).to_string())
    excv = vv.exc_B.values, vv.exc_C.values
    no_exc = (excv[0] < MINP) & (excv[1] < MINP)
    subs = {"todas": S, "ex post != verdad": S & (y != yv), "sin tramo exclusivo B/C": S & no_exc}
    for k_, m in subs.items():
        P(f"  subconjunto {k_}: n {int(m.sum())}")

    rows = []
    rng = np.random.default_rng(0)
    for D in A.DS:
        Sx = np.where(valid, Sd[D], 0)
        Ptok = A.pmat(E, f"P_token_{A.TOK_D[D]}", K)
        lf = A.logp(freq, valid)
        mods = {"freq": freq, "causal": Ptok, "post_unif": B.posterior(np.where(valid, 0.0, -np.inf), Sx, tau),
                "post_freq": B.posterior(lf, Sx, tau), "post_causal": B.posterior(A.logp(Ptok, valid), Sx, tau)}
        dur = (rv >= 0) & (E.reveal_ts.values <= E.det_ts.values + D)
        for sub_, m in subs.items():
            for lab, yy in (("expost", y), ("verdad39", yv)):
                row = dict(D=D, sub=sub_, etiqueta=lab, n=int(m.sum()),
                           duro_ok=float((dur & (rv == yy))[m].mean()), duro_err=float((dur & (rv != yy))[m].mean()))
                for k, Pm in mods.items():
                    r = A.metr(Pm, yy, m)
                    for kk_, v in r.items():
                        if kk_ != "n":
                            row[f"{k}_{kk_}"] = v
                # IC 95 % por bootstrap de dias de la ganancia de logloss (prior - posterior)
                ix = np.flatnonzero(m)
                if len(ix):
                    def nll(Pm):
                        return -np.log(np.clip(Pm[ix, yy[ix]], 1e-9, 1))
                    gf, gc = nll(freq) - nll(mods["post_freq"]), nll(Ptok) - nll(mods["post_causal"])
                    dd = day[ix]; ud = np.unique(dd); pos = {d: np.flatnonzero(dd == d) for d in ud}
                    bf, bc = [], []
                    for _ in range(NBOOT):
                        sel = np.concatenate([pos[d] for d in rng.choice(ud, len(ud))])
                        bf.append(gf[sel].mean()); bc.append(gc[sel].mean())
                    row.update(gan_freq=gf.mean(), gan_freq_lo=np.percentile(bf, 2.5), gan_freq_hi=np.percentile(bf, 97.5),
                               gan_causal=gc.mean(), gan_causal_lo=np.percentile(bc, 2.5), gan_causal_hi=np.percentile(bc, 97.5))
                rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(HERE / "circularidad.csv", index=False)
    pct = lambda v: f"{100 * v:.1f}"
    for sub_ in subs:
        P(f"\n## {sub_} (% de salidas; acc / logloss; ganancia = logloss prior - logloss posterior, IC 95 % bootstrap por dia)")
        P("D | etiqueta | n | duro ok / err | blando unif ok / err | blando freq ok / err | blando causal ok / err | freq | causal | post freq | post causal | ganancia freq | ganancia causal")
        for _, r in R[R["sub"] == sub_].iterrows():
            ll = lambda k: f"{r[k + '_acc']:.3f} / {r[k + '_ll']:.3f}"
            P(f"{r.D} | {r.etiqueta} | {r.n} | {pct(r.duro_ok)} / {pct(r.duro_err)} | {pct(r.post_unif_blando)} / {pct(r.post_unif_err_conf)} | "
              f"{pct(r.post_freq_blando)} / {pct(r.post_freq_err_conf)} | {pct(r.post_causal_blando)} / {pct(r.post_causal_err_conf)} | "
              + " | ".join(ll(k) for k in ("freq", "causal", "post_freq", "post_causal"))
              + f" | {r.gan_freq:+.3f} [{r.gan_freq_lo:+.3f}, {r.gan_freq_hi:+.3f}] | {r.gan_causal:+.3f} [{r.gan_causal_lo:+.3f}, {r.gan_causal_hi:+.3f}]")
    open(HERE / "circularidad_out.txt", "w", encoding="utf8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
