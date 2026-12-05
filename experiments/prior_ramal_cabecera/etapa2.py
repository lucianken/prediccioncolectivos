"""Etapa 2 del PLAN_EXPERIMENTOS: cuanto sube el techo (contexto con ramal ex post conocido) al dar mas contexto al prior de cabecera.
Usa prior.py tal cual (Tabs, pred_a, sm, comb, ll, TRAIN/TEST, FERIADOS) y trips48.parquet (no importa ronda2.py: corre al importarse).
Correr desde 'prediccion colectivos' (Python313), max 2 workers:
  python experiments/prior_ramal_cabecera/etapa2.py [m48|all] [--limit N] [--shapes-dir <line_shapes>]
  (m48 lee trips48.parquet de ronda2.py; `all` nombra ramales con los recorridos G1 por defecto)
Salidas: etapa2_grupos.csv (por cabecera y modelo), etapa2_lineas.csv, etapa2_curvas.csv, etapa2_out.txt.
Contextos variados (todos con etiquetas ex post de los despachos previos de la cabecera):
  L = largo de secuencia (despachos previos), W = ventana de tiempo (un previo solo vale si salio a <= W), cuotas = conteos de ramales en W,
  A = tabla hora x dia: estatica (train), por dia de la semana, o con los N dias previos del mismo tipo de dia (N=1,2,4) sobre la estatica.
Experto de secuencia: regresion softmax multinomial con one-hot de los L lags (+ interaccion lag1 x lag2), L2 elegido por CV por bloques de dias.
"""
import sys, json, re, glob, time
from pathlib import Path
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import minimize
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import prior
from prior import Tabs, sm, pred_a, pred_b, pred_q, comb, ll, TRAIN, TEST, EPS, GRID

MIN = 60
WINS = [30 * MIN, 90 * MIN, 180 * MIN, 360 * MIN, 1440 * MIN]
WN = {30 * MIN: '30m', 90 * MIN: '90m', 180 * MIN: '3h', 360 * MIN: '6h', 1440 * MIN: '24h'}
LS = [1, 2, 3, 4, 6, 8, 12]
LAMS = [1.0, 10.0, 100.0]
QA = [1, 3, 8, 20, 60, 150]
GA = GRID['a']

def _shapes_dir():
    """Recorridos para nombrar ramal y cabecera de los viajes de data/ml/v4/daily: `--shapes-dir <carpeta>`; por defecto G1
    (proyectoconsola 89bdc9c, la geometria con que se segmentaron esos dias; prediccion/replay/geometria.py)."""
    if '--shapes-dir' in sys.argv:
        return Path(sys.argv[sys.argv.index('--shapes-dir') + 1])
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from prediccion.replay import geometria
    return geometria.g1_dir()



# ---------------- codificacion ----------------
def lags(y, ts, K, W, Lmax=12):
    n = len(y); out = np.full((n, Lmax), K)
    for j in range(1, Lmax + 1):
        pj = np.full(n, K); pj[j:] = y[:-j]
        gap = np.full(n, 1e12); gap[j:] = ts[j:] - ts[:-j]; pj[gap > W] = K; out[:, j - 1] = pj
    return out


def design(lag, K, L):
    n = len(lag); D = L * (K + 1) + ((K + 1) ** 2 if L >= 2 else 0); X = np.zeros((n, D)); ar = np.arange(n)
    for j in range(L): X[ar, j * (K + 1) + lag[:, j]] = 1
    if L >= 2: X[ar, L * (K + 1) + lag[:, 0] * (K + 1) + lag[:, 1]] = 1
    return X


def quota(y, ts, K, W, cap):
    n = len(y); rec = np.zeros((n, K))
    if cap is not None:
        for j in range(1, cap + 1):
            idx = np.arange(j, n); ok = (ts[idx] - ts[idx - j]) <= W; rec[idx[ok], y[idx[ok] - j]] += 1
        return rec
    cum = np.zeros((n + 1, K)); np.add.at(cum[1:], (np.arange(n), y), 1); cum = np.cumsum(cum, 0)
    st = np.searchsorted(ts, ts - W, side='left'); i = np.arange(n)
    return cum[i] - cum[np.minimum(st, i)]


def fit_lr(X, y, K, lam):
    D = X.shape[1]; Y = np.zeros((len(y), K)); Y[np.arange(len(y)), y] = 1
    def f(p):
        W = p[:D * K].reshape(D, K); b = p[D * K:]; z = X @ W + b; z -= z.max(1, keepdims=True); e = np.exp(z); s = e.sum(1, keepdims=True); P = e / s
        loss = -np.log(np.clip(P[np.arange(len(y)), y], EPS, 1)).sum() + lam * (W ** 2).sum(); G = P - Y
        return loss, np.concatenate([(X.T @ G + 2 * lam * W).ravel(), G.sum(0)])
    r = minimize(f, np.zeros(D * K + K), jac=True, method='L-BFGS-B', options=dict(maxiter=150))
    return r.x[:D * K].reshape(D, K), r.x[D * K:]


def lr_pred(Wb, X):
    z = X @ Wb[0] + Wb[1]; z -= z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)


def roll_counts(g_day, hour, tipo, y, K, N):
    """conteos (hora, K) de los N dias previos del mismo tipo (del propio grupo), por fila."""
    days = sorted(set(g_day)); di = {d: i for i, d in enumerate(days)}; nd = len(days)
    dayi = np.array([di[d] for d in g_day]); out = np.zeros((len(y), K))
    for t in range(3):
        m = tipo == t
        if not m.any(): continue
        C = np.zeros((nd, 24, K)); np.add.at(C, (dayi[m], hour[m], y[m]), 1)
        sel = np.where(C.sum((1, 2)) > 0)[0]; S = np.concatenate([np.zeros((1, 24, K)), np.cumsum(C[sel], 0)])
        rows = np.where(m)[0]; p = np.searchsorted(sel, dayi[rows])
        out[rows] = (S[p] - S[np.maximum(0, p - N)])[np.arange(len(rows)), hour[rows]]
    return out


# ---------------- grupo ----------------
def spec_name(s): return 'a=%s|b=%s|q=%s' % (s['a'], s['b'], s['q'])


def specs():
    out = []; A0 = 'est'; B0 = ('ng', 90); Q0 = ('c6', 90)
    out.append(dict(a=A0, b=B0, q=Q0, axis='ref'))  # = cq original
    for L in LS: out.append(dict(a=A0, b=(L, 90), q=Q0, axis='L'))
    for W in WINS:
        out.append(dict(a=A0, b=(3, W // MIN), q=Q0, axis='Wseq_L3')); out.append(dict(a=A0, b=(12, W // MIN), q=Q0, axis='Wseq_L12'))
        out.append(dict(a=A0, b=(3, 90), q=('all', W // MIN), axis='Wq'))
        out.append(dict(a=A0, b=(3, W // MIN), q=('all', W // MIN), axis='Wboth_L3')); out.append(dict(a=A0, b=(12, W // MIN), q=('all', W // MIN), axis='Wboth_L12'))
    for a in ('dow', 'r1', 'r2', 'r4'): out.append(dict(a=a, b=(3, 90), q=Q0, axis='A'))
    for a in ('est', 'dow', 'r4'): out.append(dict(a=a, b=(12, 1440), q=('all', 1440), axis='Atodo_largo'))
    return out


def run_group(args):
    gk, g, ram = args; t0 = time.time()
    K = len(ram); y = g.ramal.map({r: i for i, r in enumerate(ram)}).values; ts = g.start_ts.values; hour = g.hour.values; tipo = g.tipo.values; day = g.day.values
    n = len(y); tr = (day >= TRAIN[0]) & (day <= TRAIN[1]); te = (day >= TEST[0]) & (day <= TEST[1])
    tr_days = sorted(set(day[tr])); fold = {d: i % 6 for i, d in enumerate(tr_days)}; fo = np.array([fold.get(d, -1) for d in day])
    pairs = [((tr & (fo != f)), (tr & (fo == f))) for f in range(6)]; pairs = [(a, b) for a, b in pairs if b.sum() > 0]
    Tf = [Tabs(K, y, hour, tipo, np.full((n, 3), K), a) for a, _ in pairs]; Tall = Tabs(K, y, hour, tipo, np.full((n, 3), K), tr)
    ar = np.arange(n); yt = y[tr]
    dts = pd.to_datetime(pd.Series(day)); dow = dts.dt.weekday.values.copy(); dow[np.isin(day, list(prior.FERIADOS))] = 6
    # expertos: nombre -> (oof sobre train, P test, hp)
    E = {}

    def cv(grid, predf):
        """predf(hp, trmask, rows) -> P. devuelve (oof_train, ptest, hp)."""
        sc = []
        for hp in grid:
            tot = 0; m = 0
            for (a, b) in pairs:
                P = predf(hp, a, b); tot += -np.log(np.clip(P[np.arange(b.sum()), y[b]], EPS, 1)).sum(); m += b.sum()
            sc.append(tot / m)
        hp = grid[int(np.argmin(sc))]; oof = np.zeros((n, K))
        for (a, b) in pairs: oof[b] = predf(hp, a, b)
        return oof, predf(hp, tr, te), hp

    fidx = {id(a): i for i, (a, _) in enumerate(pairs)}
    def Tof(trm):
        for i, (a, _) in enumerate(pairs):
            if a is trm: return Tf[i]
        return Tall
    # a estatica (como prior.pred_a)
    E['a:est'] = cv(GA, lambda hp, trm, rows: pred_a(Tof(trm), hour[rows], tipo[rows], *hp))
    pa_est_hp = E['a:est'][2]
    # a por dia de la semana (backoff a tipo)
    def pa_dow(hp, trm, rows):
        T = Tof(trm); h2 = np.zeros((7, 24, K)); np.add.at(h2, (dow[trm], hour[trm], y[trm]), 1)
        pt = sm(T.t[tipo[rows]], T.pg, 20); return sm(h2[dow[rows], hour[rows]], pt, hp)
    E['a:dow'] = cv([2, 5, 10, 25, 60], pa_dow)
    for N in (1, 2, 4):
        rc = roll_counts(day, hour, tipo, y, K, N)
        def pa_r(hp, trm, rows, rc=rc):
            T = Tof(trm); return sm(rc[rows], pred_a(T, hour[rows], tipo[rows], *pa_est_hp), hp)
        E['a:r%d' % N] = cv([2, 5, 10, 25, 60], pa_r)
    # b n-grama (original, W 90)
    lag90 = lags(y, ts, K, 90 * MIN, 3); prev = lag90[:, :3]
    def pb_ng(hp, trm, rows):
        T = Tabs(K, y, hour, tipo, prev, trm); return pred_b(T, prev[rows], *hp)
    E['b:ng90'] = cv(GRID['b'], pb_ng)
    # b regresion con L lags y ventana W
    needed = {(L, 90) for L in LS} | {(3, W // MIN) for W in WINS} | {(12, W // MIN) for W in WINS}
    for (L, Wm) in sorted(needed):
        X = design(lags(y, ts, K, Wm * MIN, L), K, L); cache = {}
        def pb_lr(lam, trm, rows, X=X, cache=cache):
            key = (lam, id(trm))
            if key not in cache: cache[key] = fit_lr(X[trm], y[trm], K, lam)
            return lr_pred(cache[key], X[rows])
        E['b:%d,%d' % (L, Wm)] = cv(LAMS, pb_lr)
    # q
    qdefs = {('c6', 90): (90 * MIN, 6)} | {('all', W // MIN): (W, None) for W in WINS}
    for qk, (W, cap) in qdefs.items():
        rec = quota(y, ts, K, W, cap)
        E['q:%s,%d' % qk] = cv(QA, lambda hp, trm, rows, rec=rec: (lambda T: pred_q(rec[rows], T, hp))(Tof(trm)))
    # composites
    rows = []
    nte = int(te.sum()); yte = y[te]
    def emit(name, P, axis):
        rows.append(dict(gkey=gk, model=name, axis=axis, n=nte, llsum=ll(P, yte) * nte, correct=int((P.argmax(1) == yte).sum())))
    emit('freq', np.tile(Tall.pg, (nte, 1)), 'base')
    for k, v in E.items(): emit('exp|' + k, v[1], 'exp')
    for s in specs():
        ks = ['a:' + s['a'], 'b:ng90' if s['b'][0] == 'ng' else 'b:%d,%d' % s['b'], 'q:%s,%d' % s['q']]
        f = lambda w: ll(comb(w, [E[k][0][tr] for k in ks]), yt)
        w = minimize(f, np.ones(3) * 0.5, method='Nelder-Mead').x
        emit(spec_name(s), comb(w, [E[k][1] for k in ks]), s['axis'])
    return gk, rows, time.time() - t0


def prep(x):
    x = x[~x.start_unknown].copy()
    t = pd.to_datetime(x.start_ts, unit='s', utc=True).dt.tz_convert('America/Argentina/Buenos_Aires')
    x['hour'] = t.dt.hour; wd = t.dt.weekday
    x['tipo'] = np.where(wd < 5, 0, np.where(wd == 5, 1, 2)); x.loc[x.day.isin(prior.FERIADOS), 'tipo'] = 2
    x['gkey'] = x.line + '|' + x.origin
    k = x.groupby('gkey').ramal.nunique(); x = x[x.gkey.isin(k[k >= 2].index)]
    return x.sort_values(['gkey', 'start_ts']).reset_index(drop=True)


def load_all():
    """129 lineas: ramal = shortName del shape (proyectoconsola/data/line_shapes), como ronda2.py."""
    SH = _shapes_dir(); fr = []; rows = []
    for f in sorted(SH.glob('*.json')):
        d = json.load(open(f, encoding='utf8'))
        for r in d['ramales']:
            tail = r['name'].split(':', 1)[1].strip(); rows.append(dict(line=f.stem, shape_id=str(r['shapeId']), ramal=r['shortName'].replace(' ', ''), origin=re.split(r'\s*→', tail)[0].strip()))
    st = pd.DataFrame(rows); lines = set(st.line)
    for f in sorted(glob.glob(str(ROOT / 'data/ml/v4/daily/*.trips.parquet'))):
        x = pd.read_parquet(f, columns=['line', 'vehicle_id', 'start_ts', 'route_id_diag', 'shape_id', 'start_unknown']); x = x[x.line.isin(lines)].copy(); x['day'] = Path(f).name[:10]; fr.append(x)
    x = pd.concat(fr); x['shape_id'] = x.shape_id.astype(str); return x.merge(st, on=['line', 'shape_id'], how='inner')


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'm48'
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    x = prep(pd.read_parquet(HERE / 'trips48.parquet') if mode == 'm48' else load_all()); jobs = []
    for gk, g in x.groupby('gkey', sort=False):
        g = g.reset_index(drop=True); ntr = ((g.day >= TRAIN[0]) & (g.day <= TRAIN[1])).sum(); nte = ((g.day >= TEST[0]) & (g.day <= TEST[1])).sum()
        if ntr < 150 or nte < 100: continue
        jobs.append((gk, g, sorted(g.ramal.unique())))
    jobs.sort(key=lambda j: -len(j[1]))
    if lim: jobs = jobs[:lim]
    print(mode, 'grupos', len(jobs), flush=True); allrows = []; t0 = time.time()
    tag = '' if mode == 'm48' else '_all'
    with Pool(2) as p:
        for i, (gk, rows, dt) in enumerate(p.imap_unordered(run_group, jobs)):
            allrows += rows; print(i + 1, len(jobs), gk, round(dt), 's', round(time.time() - t0), flush=True)
            if (i + 1) % 10 == 0: pd.DataFrame(allrows).to_csv(HERE / f'etapa2_grupos{tag}.csv', index=False)
    d = pd.DataFrame(allrows); d['line'] = d.gkey.str.split('|').str[0]; d.to_csv(HERE / f'etapa2_grupos{tag}.csv', index=False)
    print('listo', round(time.time() - t0))


if __name__ == '__main__':
    main()
