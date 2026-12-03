"""Etapa 2b: granularidad temporal del prior de cabecera (etiquetas ex post; techo). Usa prior.py tal cual.
(1) dia de la semana vs tipo de dia vs 'mismo dia de las k semanas anteriores', con conteo de observaciones por celda.
(2) mezcla de ramales por ventana de ultimos 7/14/28/56 dias y decaimiento exponencial (vida media 7/14/28 d) contra la frecuencia fija de train.
(3) origen movil (predecir el dia d con lo sabido hasta d-1: freq, hora x dia y cq refit por dia) ademas del corte fijo.
(4) feriados con tipo propio; saltos de mezcla y deriva train->test por cabecera.
Correr desde 'prediccion colectivos' (Python313), 2 workers:  python experiments/prior_ramal_cabecera/etapa2b.py
Salidas: etapa2b_grupos.csv, etapa2b_celdas.csv, etapa2b_deriva.csv, etapa2b_lineas.csv, etapa2b_out.txt"""
import sys, time
from pathlib import Path
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import minimize
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import prior
from prior import Tabs, sm, pred_a, pred_b, pred_q, comb, ll, encode, TRAIN, TEST, EPS, GRID
from etapa2 import prep

MA = [3, 10, 30, 100, 300]; DA = [2, 5, 10, 25, 60]
MIXES = [('W7', 'w', 7), ('W14', 'w', 14), ('W28', 'w', 28), ('W56', 'w', 56), ('E7', 'e', 7), ('E14', 'e', 14), ('E28', 'e', 28)]


def core(g, ram):
    K = len(ram); y, prev, rec = encode(g, ram); hour = g.hour.values; tipo = g.tipo.values; day = g.day.values; n = len(y)
    tr = (day >= TRAIN[0]) & (day <= TRAIN[1]); te = (day >= TEST[0]) & (day <= TEST[1])
    tr_days = sorted(set(day[tr])); fold = {d: i % 6 for i, d in enumerate(tr_days)}; fo = np.array([fold.get(d, -1) for d in day])
    pairs = [((tr & (fo != f)), (tr & (fo == f))) for f in range(6)]; pairs = [(a, b) for a, b in pairs if b.sum() > 0]
    Tf = [Tabs(K, y, hour, tipo, prev, a) for a, _ in pairs]; Tall = Tabs(K, y, hour, tipo, prev, tr)
    best = {}; oof = {k: np.zeros((n, K)) for k in GRID}
    for name, grid in GRID.items():
        sc = []
        for hp in grid:
            tot = 0; m = 0
            for T, (_, va) in zip(Tf, pairs):
                P = prior.predict(name, T, hp, hour[va], tipo[va], prev[va], rec[va]); tot += -np.log(np.clip(P[np.arange(va.sum()), y[va]], EPS, 1)).sum(); m += va.sum()
            sc.append(tot / m)
        best[name] = grid[int(np.argmin(sc))]
        for T, (_, va) in zip(Tf, pairs): oof[name][va] = prior.predict(name, T, best[name], hour[va], tipo[va], prev[va], rec[va])
    for k in GRID: oof[k][te] = prior.predict(k, Tall, best[k], hour[te], tipo[te], prev[te], rec[te])
    return dict(K=K, y=y, prev=prev, rec=rec, hour=hour, tipo=tipo, day=day, tr=tr, te=te, pairs=pairs, Tf=Tf, Tall=Tall, best=best, P=oof)


def run_group(args):
    gk, g, ram = args; t0 = time.time(); c = core(g, ram); K = c['K']; y, hour, tipo, day, tr, te, n = c['y'], c['hour'], c['tipo'], c['day'], c['tr'], c['te'], len(c['y'])
    pairs, Tf, Tall, best, P = c['pairs'], c['Tf'], c['Tall'], c['best'], c['P']; ts = g.start_ts.values
    lt = pd.to_datetime(g.start_ts, unit='s', utc=True).dt.tz_convert('America/Argentina/Buenos_Aires'); ld = lt.dt.tz_localize(None).dt.normalize()
    dord = ((ld - ld.min()).dt.days).values; dow = lt.dt.weekday.values.copy(); fer = np.isin(day, list(prior.FERIADOS)); dow[fer] = 6
    nd = dord.max() + 1; yt = y[tr]; nte = int(te.sum()); yte = y[te]; ar = np.arange(n)
    pg = Tall.pg
    # tablas diarias
    C = np.zeros((nd, K)); np.add.at(C, (dord, y), 1); C3 = np.zeros((nd, 24, K)); np.add.at(C3, (dord, hour, y), 1)
    Cc = np.vstack([np.zeros((1, K)), np.cumsum(C, 0)])
    # el pico de un dia es parcial hacia atras: solo dias < d (estricto), por fila
    E = {}  # nombre -> (P train (causal / OOF), P test, hp)

    def pick(grid, predf):
        sc = [ll(predf(hp)[tr], yt) for hp in grid]; hp = grid[int(np.argmin(sc))]; Pf = predf(hp); return Pf, hp
    # (2) mezcla por ventana / decaimiento, a nivel dia, sin hora
    for nm, kind, v in MIXES:
        if kind == 'w': S = Cc[dord] - Cc[np.maximum(0, dord - v)]
        else:
            dec = 2.0 ** (-1.0 / v); Ed = np.zeros((nd, K))
            for d in range(1, nd): Ed[d] = dec * Ed[d - 1] + C[d - 1]
            S = Ed[dord]
        Pf, hp = pick(MA, lambda a, S=S: (S + a * pg) / (S.sum(1, keepdims=True) + a)); E['mix' + nm] = (Pf[tr], Pf[te], hp)
    # (1) dia de la semana: tabla estatica train (por folds) y k semanas previas
    def pdow_fold(hp, trm, rows):
        T = Tf[[i for i, (a, _) in enumerate(pairs) if a is trm][0]] if trm is not tr else Tall
        h2 = np.zeros((7, 24, K)); np.add.at(h2, (dow[trm], hour[trm], y[trm]), 1)
        return sm(h2[dow[rows], hour[rows]], pred_a(T, hour[rows], tipo[rows], *best['a']), hp)
    sc = []
    for hp in DA:
        tot = 0; m = 0
        for (a, b) in pairs: Pv = pdow_fold(hp, a, b); tot += -np.log(np.clip(Pv[np.arange(b.sum()), y[b]], EPS, 1)).sum(); m += b.sum()
        sc.append(tot / m)
    hp = DA[int(np.argmin(sc))]; Po = np.zeros((n, K))
    for (a, b) in pairs: Po[b] = pdow_fold(hp, a, b)
    Pt = pdow_fold(hp, tr, te); E['dowfix'] = (Po[tr], Pt, hp)
    base_a = P['a']  # hora x tipo (OOF en train, tabla completa en test)
    for k in (1, 2, 4):
        R = np.zeros((n, K))
        for j in range(1, k + 1):
            dj = dord - 7 * j; ok = dj >= 0; R[ok] += C3[dj[ok], hour[ok]]
        Pf, hp = pick(DA, lambda a, R=R: sm(R, base_a, a)); E['dowprev%d' % k] = (Pf[tr], Pf[te], hp)
    # (4) feriado con tipo propio: tabla (fer, hora) de train (1 dia) con retroceso a hora x tipo
    Pa_f = base_a.copy(); hf = np.zeros((24, K)); mf = tr & fer; np.add.at(hf, (hour[mf], y[mf]), 1)
    Pa_f[te & fer] = sm(hf[hour[te & fer]], base_a[te & fer], 10)
    E['feriado'] = (base_a[tr], Pa_f[te], 10)
    # combinaciones con cq
    ws0 = [base_a[tr], P['b'][tr], P['q'][tr]]
    f0 = lambda w: ll(comb(w, ws0), yt); w0 = minimize(f0, np.ones(3) * .5, method='Nelder-Mead').x
    Pcq = comb(w0, [base_a[te], P['b'][te], P['q'][te]])
    rows = []

    def emit(name, Pm, mask=None):
        yy = yte if mask is None else yte[mask]; PP = Pm if mask is None else Pm[mask]
        if len(yy): rows.append(dict(gkey=gk, model=name, n=len(yy), llsum=ll(PP, yy) * len(yy), correct=int((PP.argmax(1) == yy).sum())))
    for mk, mname in ((None, ''), (fer[te], '@fer'), (~fer[te], '@nofer')):
        emit('freq' + mname, np.tile(pg, (nte, 1)), mk); emit('a' + mname, base_a[te], mk); emit('cq' + mname, Pcq, mk)
        for k, v in E.items(): emit('x:' + k + mname, v[1], mk)
    for k, v in E.items():
        f1 = lambda w, v=v: ll(comb(w, ws0 + [v[0]]), yt); w1 = minimize(f1, np.append(w0, 0.3), method='Nelder-Mead').x
        emit('cq+' + k, comb(w1, [base_a[te], P['b'][te], P['q'][te], v[1]]))
        if k == 'feriado': emit('cq+' + k + '@fer', comb(w1, [base_a[te], P['b'][te], P['q'][te], v[1]])[fer[te]], None) if False else None
    # (3) origen movil: tablas refit con todo lo conocido hasta d-1 (hp y pesos del corte fijo)
    te_days = sorted(set(day[te])); Pfr = np.zeros((nte, K)); Par = np.zeros((nte, K)); Pcr = np.zeros((nte, K)); pos = np.where(te)[0]; dte = day[te]
    prev, rec = c['prev'], c['rec']
    for d in te_days:
        m = dte == d; rows_ = pos[m]; known = day < d
        T = Tabs(K, y, hour, tipo, prev, known); Pfr[m] = T.pg
        pa = pred_a(T, hour[rows_], tipo[rows_], *best['a']); pb = pred_b(T, prev[rows_], *best['b']); pq = pred_q(rec[rows_], T, best['q'])
        Par[m] = pa; Pcr[m] = comb(w0, [pa, pb, pq])
    emit('roll:freq', Pfr); emit('roll:a', Par); emit('roll:cq', Pcr)
    # mezcla movil de 28 dias del origen movil de cabecera ya esta en x:mixW28 (causal). Tabla de celdas y deriva
    cells = []
    cnt = np.zeros((7, 24)); np.add.at(cnt, (dow[tr], hour[tr]), 1); ct = np.zeros((3, 24)); np.add.at(ct, (tipo[tr], hour[tr]), 1)
    nweeks = len({dd for dd in set(dord[tr])}) / 7
    act_dow = cnt[cnt > 0]; act_t = ct[ct > 0]
    cells.append(dict(gkey=gk, ntrain=int(tr.sum()), dias_train=len(set(day[tr])), cel_dow_med=np.median(act_dow), cel_dow_lt10=(act_dow < 10).mean(), cel_tipo_med=np.median(act_t), cel_tipo_lt10=(act_t < 10).mean(), dow_dia_med=int(tr.sum() / max(1, len(set(dord[tr]))) / 1)))
    # deriva: TV train/test, salto de mezcla (mayor diferencia de medias diarias a ambos lados de un corte, >=7 dias cada lado)
    dd = pd.DataFrame(C, columns=range(K)); tot = dd.sum(1); dd = dd[tot >= 20].div(tot[tot >= 20], axis=0)
    jm, jd = 0.0, -1; jr = -1
    if len(dd) >= 16:
        V = dd.values; idx = dd.index.values
        for t in range(7, len(V) - 7):
            df = V[t:].mean(0) - V[:t].mean(0); k = int(np.argmax(np.abs(df)))
            if abs(df[k]) > jm: jm, jd, jr = abs(df[k]), int(idx[t]), k
    mtr = np.bincount(y[tr], minlength=K) / tr.sum(); mte = np.bincount(y[te], minlength=K) / te.sum()
    der = dict(gkey=gk, K=K, tv_train_test=0.5 * np.abs(mtr - mte).sum(), maxshift_train=float(np.abs(mtr).max()), salto_max=jm, salto_dia=str((ld.min() + pd.Timedelta(days=jd)).date()) if jd >= 0 else '', salto_ramal=ram[jr] if jr >= 0 else '',
               sh_tr=';'.join(f'{r}:{v:.2f}' for r, v in zip(ram, mtr)), sh_te=';'.join(f'{r}:{v:.2f}' for r, v in zip(ram, mte)), n_fer_test=int(fer[te].sum()))
    return gk, rows, cells[0], der, time.time() - t0


def main():
    x = prep(pd.read_parquet(HERE / 'trips48.parquet')); jobs = []
    for gk, g in x.groupby('gkey', sort=False):
        g = g.reset_index(drop=True); ntr = ((g.day >= TRAIN[0]) & (g.day <= TRAIN[1])).sum(); nte = ((g.day >= TEST[0]) & (g.day <= TEST[1])).sum()
        if ntr < 150 or nte < 100: continue
        jobs.append((gk, g, sorted(g.ramal.unique())))
    jobs.sort(key=lambda j: -len(j[1]))
    if '--limit' in sys.argv: jobs = jobs[:int(sys.argv[sys.argv.index('--limit') + 1])]
    R, Cl, Dr = [], [], []; t0 = time.time()
    with Pool(2) as p:
        for i, (gk, rows, cell, der, dt) in enumerate(p.imap_unordered(run_group, jobs)):
            R += rows; Cl.append(cell); Dr.append(der); print(i + 1, len(jobs), gk, round(dt), round(time.time() - t0), flush=True)
    pd.DataFrame(R).to_csv(HERE / 'etapa2b_grupos.csv', index=False); pd.DataFrame(Cl).to_csv(HERE / 'etapa2b_celdas.csv', index=False); pd.DataFrame(Dr).to_csv(HERE / 'etapa2b_deriva.csv', index=False)
    print('listo', round(time.time() - t0))


if __name__ == '__main__':
    main()
