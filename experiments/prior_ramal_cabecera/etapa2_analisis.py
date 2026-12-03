"""Agrega etapa2_grupos[_all].csv: curvas por eje (agregado y por linea) y contexto minimo al 95 % de la ganancia maxima.
Correr: python experiments/prior_ramal_cabecera/etapa2_analisis.py [m48|all]"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import etapa2 as E
mode = sys.argv[1] if len(sys.argv) > 1 else 'm48'; tag = '' if mode == 'm48' else '_all'
d = pd.read_csv(HERE / f'etapa2_grupos{tag}.csv').drop_duplicates(['gkey', 'model']); d['line'] = d.gkey.str.split('|').str[0]
out = []; P = lambda *a: out.append(' '.join(str(i) for i in a))
N = lambda m: E.spec_name(m)
M = lambda a, b, q: E.spec_name(dict(a=a, b=b, q=q))
Q0 = ('c6', 90)
W = [w // 60 for w in E.WINS]; WL = {30: '30m', 90: '90m', 180: '3h', 360: '6h', 1440: '24h'}
axes = {  # eje -> lista (etiqueta, modelo)
    'L (secuencia, W=90m, cuotas base)': [(str(L), M('est', (L, 90), Q0)) for L in E.LS],
    'L solo experto de secuencia (W=90m)': [(str(L), 'exp|b:%d,90' % L) for L in E.LS],
    'W secuencia L=3 (cuotas base)': [(WL[w], M('est', (3, w), Q0)) for w in W],
    'W secuencia L=12 (cuotas base)': [(WL[w], M('est', (12, w), Q0)) for w in W],
    'W cuotas (todos en W; secuencia L=3 90m)': [(WL[w], M('est', (3, 90), ('all', w))) for w in W],
    'W ambos L=3': [(WL[w], M('est', (3, w), ('all', w))) for w in W],
    'W ambos L=12': [(WL[w], M('est', (12, w), ('all', w))) for w in W],
    'A hora x dia (L=3, 90m)': [(a, M(a, (3, 90), Q0)) for a in ('est', 'dow', 'r1', 'r2', 'r4')],
    'A con contexto largo (L=12, 24h)': [(a, M(a, (12, 1440), ('all', 1440))) for a in ('est', 'dow', 'r4')],
}
base = d[d.model == 'freq'].set_index('gkey'); ref = M('est', ('ng', 90), Q0)


def agg(sel, by=None):
    s = d[d.model.isin(sel)]; g = s.groupby(by + ['model'] if by else ['model']).agg(n=('n', 'sum'), llsum=('llsum', 'sum'), c=('correct', 'sum'))
    g['acc'] = g.c / g.n; g['ll'] = g.llsum / g.n; return g


allm = {m for v in axes.values() for _, m in v} | {'freq', ref}
A = agg(allm); f = A.loc['freq']; P('grupos', d.gkey.nunique(), 'lineas', d.line.nunique(), 'n test', int(f.n))
P('freq: acc %.4f ll %.4f | ref (cq original-like): acc %.4f ll %.4f\n' % (f.acc, f.ll, A.loc[ref].acc, A.loc[ref].ll))
Ls = agg(allm, ['line']); curv = []


def minctx(labels, vals, gain_sign):
    """vals: metrica por etiqueta (acc: mayor mejor; ll: menor mejor) -> ganancia vs freq; menor etiqueta con >=95 % de la ganancia maxima."""
    g = np.array(vals) * gain_sign; mx = g.max()
    if mx <= 0: return None, mx
    for l, x in zip(labels, g):
        if x >= .95 * mx: return l, mx
    return labels[-1], mx


for ax, lst in axes.items():
    P('##', ax); labs = [l for l, _ in lst]
    rows = []
    for l, m in lst: r = A.loc[m]; rows.append(dict(eje=ax, ctx=l, acc=r.acc, ll=r.ll, dacc=r.acc - f.acc, dll=f.ll - r.ll)); curv.append(rows[-1])
    t = pd.DataFrame(rows); P(t[['ctx', 'acc', 'll', 'dacc', 'dll']].round(4).to_string(index=False))
    ga = minctx(labs, t.dacc.values, 1); gl = minctx(labs, t.dll.values, 1)
    P('agregado: contexto minimo 95 %% de la ganancia maxima: acc -> %s (max %.4f), logloss -> %s (max %.4f)' % (ga[0], ga[1], gl[0], gl[1]))
    mins = {'acc': [], 'll': []}; rows2 = []
    for line in sorted(Ls.index.get_level_values(0).unique(), key=int):
        z = Ls.loc[line]; fz = z.loc['freq']
        va = [z.loc[m].acc - fz.acc for _, m in lst]; vl = [fz.ll - z.loc[m].ll for _, m in lst]
        a_ = minctx(labs, va, 1); l_ = minctx(labs, vl, 1)
        rows2.append(dict(eje=ax, line=line, n=int(fz.n), **{'dacc_' + l: x for l, x in zip(labs, va)}, **{'dll_' + l: x for l, x in zip(labs, vl)}, minctx_acc=a_[0], maxdacc=a_[1], minctx_ll=l_[0], maxdll=l_[1]))
        if l_[0] is not None and l_[1] > .01: mins['ll'].append(l_[0])
    pl = pd.DataFrame(rows2); pl.to_csv(HERE / f'etapa2_lineas{tag}.csv', mode='a' if ax != list(axes)[0] else 'w', index=False, header=ax == list(axes)[0])
    vc = pd.Series(mins['ll']).value_counts().reindex(labs).fillna(0).astype(int)
    P('por linea (ganancia max de logloss > 0.01): contexto minimo 95 % logloss -> ' + ', '.join(f'{k}: {v}' for k, v in vc.items()), '| lineas con ganancia:', len(mins['ll']), 'de', len(pl)); P()
pd.DataFrame(curv).to_csv(HERE / f'etapa2_curvas{tag}.csv', index=False)
# mejor contexto por linea sobre todos los modelos compuestos vs 90m base (ref)
rows = []
for line in sorted(Ls.index.get_level_values(0).unique(), key=int):
    z = Ls.loc[line]; r0 = z.loc[M('est', (3, 90), Q0)]; rl = z.loc[M('est', (12, 1440), ('all', 1440))]
    rows.append(dict(line=line, n=int(z.loc['freq'].n), freq_ll=z.loc['freq'].ll, base90_ll=r0.ll, largo24h_ll=rl.ll, d_ll=r0.ll - rl.ll, freq_acc=z.loc['freq'].acc, base90_acc=r0.acc, largo24h_acc=rl.acc, d_acc=rl.acc - r0.acc))
t = pd.DataFrame(rows); P('## 24h (L=12, cuotas 24h) contra 90m (L=3, cuotas 6x90m) por linea'); P(t.round(4).to_string(index=False))
P('lineas donde 24h mejora logloss en >=0.005:', (t.d_ll >= .005).sum(), ' empeora en >=0.005:', (t.d_ll <= -.005).sum(), 'de', len(t))
open(HERE / f'etapa2_out{tag}.txt', 'w', encoding='utf8').write('\n'.join(out)); print('\n'.join(out))
