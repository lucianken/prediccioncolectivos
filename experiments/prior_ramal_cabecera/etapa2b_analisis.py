"""Agrega etapa2b_*.csv -> etapa2b_lineas.csv y etapa2b_out.txt. Correr: python experiments/prior_ramal_cabecera/etapa2b_analisis.py"""
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).parent
d = pd.read_csv(HERE / 'etapa2b_grupos.csv'); d['line'] = d.gkey.str.split('|').str[0]
cel = pd.read_csv(HERE / 'etapa2b_celdas.csv'); cel['line'] = cel.gkey.str.split('|').str[0]
der = pd.read_csv(HERE / 'etapa2b_deriva.csv'); der['line'] = der.gkey.str.split('|').str[0]
out = []; P = lambda *a: out.append(' '.join(str(i) for i in a))
pd.set_option('display.width', 300); pd.set_option('display.max_columns', 60)
g = d.groupby(['line', 'model']).agg(n=('n', 'sum'), s=('llsum', 'sum'), c=('correct', 'sum')); g['ll'] = g.s / g.n; g['acc'] = g.c / g.n
G = d.groupby('model').agg(n=('n', 'sum'), s=('llsum', 'sum'), c=('correct', 'sum')); G['ll'] = G.s / G.n; G['acc'] = G.c / G.n
mixes = ['x:mixW7', 'x:mixW14', 'x:mixW28', 'x:mixW56', 'x:mixE7', 'x:mixE14', 'x:mixE28']
dows = ['x:dowfix', 'x:dowprev1', 'x:dowprev2', 'x:dowprev4']
P('## Agregado (todas las cabeceras multi-ramal de las 48 lineas, test 09-15 a 10-14; n=%d)' % G.loc['freq'].n)
rows = ['freq', 'roll:freq'] + mixes + ['a', 'roll:a'] + dows + ['cq', 'roll:cq'] + ['cq+' + k[2:] for k in mixes + dows] + ['cq+feriado']
T = G.loc[rows][['acc', 'll']]; T['dll_vs_freq'] = G.loc['freq'].ll - T.ll; T['dll_vs_a'] = G.loc['a'].ll - T.ll; T['dll_vs_cq'] = G.loc['cq'].ll - T.ll
P(T.round(4).to_string())
P('\n## Feriados en test (12 de octubre) y dias no feriados: logloss por modelo')
for sfx in ('@fer', '@nofer'):
    h = d[d.model.str.endswith(sfx)].groupby('model').agg(n=('n', 'sum'), s=('llsum', 'sum'), c=('correct', 'sum')); h['ll'] = h.s / h.n; h['acc'] = h.c / h.n
    P(sfx, 'n=', int(h.n.iloc[0])); P(h[['acc', 'll']].round(4).to_string())
# por linea: mejor granularidad
L = []
for line in sorted(g.index.get_level_values(0).unique(), key=int):
    z = g.loc[line]; f = z.loc['freq'].ll; a = z.loc['a'].ll; cq = z.loc['cq'].ll
    bm = min(mixes, key=lambda m: z.loc[m].ll); bd = min(dows, key=lambda m: z.loc[m].ll)
    ba = min(['cq+' + k[2:] for k in mixes + dows], key=lambda m: z.loc[m].ll)
    L.append(dict(line=line, n=int(z.loc['freq'].n), freq=f, roll_freq=z.loc['roll:freq'].ll, mejor_mezcla=bm[2:], mezcla_ll=z.loc[bm].ll, d_mezcla_vs_freq=f - z.loc[bm].ll,
                  a=a, mejor_dow=bd[2:], dow_ll=z.loc[bd].ll, d_dow_vs_a=a - z.loc[bd].ll, cq=cq, roll_cq=z.loc['roll:cq'].ll, d_roll_vs_cq=cq - z.loc['roll:cq'].ll,
                  mejor_sobre_cq=ba[3:], d_sobre_cq=cq - z.loc[ba].ll, d_mixW28_sobre_cq=cq - z.loc['cq+mixW28'].ll, d_dowprev2_sobre_cq=cq - z.loc['cq+dowprev2'].ll))
L = pd.DataFrame(L); L.to_csv(HERE / 'etapa2b_lineas.csv', index=False)
P('\n## Por linea (logloss; d_* = mejora, positivo = mejor)'); P(L.round(4).to_string(index=False))
P('\nlineas donde la mejor mezcla temporal gana >=0.01 a freq:', (L.d_mezcla_vs_freq >= .01).sum(), '| >=0.03:', (L.d_mezcla_vs_freq >= .03).sum(), 'de', len(L))
P('lineas donde el origen movil mejora a cq en >=0.005:', (L.d_roll_vs_cq >= .005).sum(), '| empeora >=0.005:', (L.d_roll_vs_cq <= -.005).sum())
P('lineas donde la mejor adicion temporal sube sobre cq >=0.005:', (L.d_sobre_cq >= .005).sum(), '| >=0.01:', (L.d_sobre_cq >= .01).sum())
P('mejor mezcla (cuenta):', L.mejor_mezcla.value_counts().to_dict()); P('mejor dow (cuenta):', L.mejor_dow.value_counts().to_dict()); P('mejor adicion sobre cq (cuenta):', L.mejor_sobre_cq.value_counts().to_dict())
P('\n## Observaciones por celda (train, por cabecera), mediana entre cabeceras')
P(cel[['ntrain', 'dias_train', 'cel_dow_med', 'cel_dow_lt10', 'cel_tipo_med', 'cel_tipo_lt10']].describe().loc[['25%', '50%', '75%']].round(2).to_string())
P('cel_dow = celdas (dia de la semana, hora) con servicio; cel_tipo = (tipo de dia, hora). lt10 = fraccion de celdas con < 10 despachos.')
P('\n## Deriva train->test y saltos de mezcla por cabecera (TV = distancia de variacion total entre mezclas; salto = max cambio de medias diarias de un ramal con >=7 dias a cada lado)')
P(der.sort_values('tv_train_test', ascending=False)[['gkey', 'K', 'tv_train_test', 'salto_max', 'salto_dia', 'salto_ramal', 'sh_tr', 'sh_te']].head(20).round(3).to_string(index=False))
P('cabeceras con TV>=0.05:', (der.tv_train_test >= .05).sum(), 'TV>=0.10:', (der.tv_train_test >= .10).sum(), 'salto>=0.10:', (der.salto_max >= .10).sum(), 'salto>=0.20:', (der.salto_max >= .20).sum(), 'de', len(der))
open(HERE / 'etapa2b_out.txt', 'w', encoding='utf8').write('\n'.join(out)); print('\n'.join(out))
