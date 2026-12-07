"""Paso 2: verdad de ramal de la linea 39 desde el route_id (numeracion de CuandoSubo) de cada ping.
route_id -> terna 'longName|shortName|description' con el mapa del bloque de route_id vigente ese dia; terna -> shape_id con
proyectoconsola/public/config/ramal_cuandosubo.json. Es verdad de EVALUACION; la linea sale solo del sufijo del label.
Correr desde 'prediccion colectivos': python experiments/prior_ramal_cabecera/verdad_39/construir.py <cache de extraer.py>
Escribe verdad_39.parquet, mapas_39.json y construir_out.txt en esta carpeta."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from prediccion.v2.shapes import LineShapes

CONSOLA = ROOT.parent / 'proyectoconsola'
RAM = {'382202': 'A', '382203': 'A', '382208': 'B', '382209': 'B', '382210': 'C', '382211': 'C'}
BASE = {'39A': 'A', '39B': 'B', '39C': 'C', '39D': 'A', '39E': 'B', '39F': 'C'}   # D/E/F: fraccionados a Constitucion
EXC_NEAR, EXC_FAR, MINP = 40.0, 100.0, 3
MIN_RID, MIN_FRAC = 3, 0.8
MAX_CAMBIO_DIA = 0.20   # dia con mas viajes que cambian de ramal que esto: route_id defectuoso (normal ~0.05, malo >= 0.5)
# Calendario de bloques de 12 route_id consecutivos de la 39, leido de los datos (primer dia, ultimo dia, base).
# Los dias en que se pisan dos rangos son de transicion.
# Corregido 2026-12-06 (experiments/ramal_bayes/verdad39/verificar_mapeo.py): 1947 sigue en la noche del 06-11 y 2304 en la del
# 06-27 (pings 23:43-01:09 del archivo de ese dia); antes quedaban sin bloque (12 y 24 viajes).
CALENDARIO = [('2026-03-28', '2026-05-08', 1329), ('2026-05-08', '2026-05-23', 1973), ('2026-05-23', '2026-06-11', 1947),
              ('2026-06-11', '2026-06-18', 2021), ('2026-06-19', '2026-06-25', 2274), ('2026-06-25', '2026-06-27', 2304),
              ('2026-06-27', '2026-07-02', 2021), ('2026-07-02', '2026-07-23', 2027), ('2026-07-23', '2026-07-24', 2035),
              ('2026-07-24', '2026-08-13', 1989), ('2026-08-13', '2026-08-14', 2005), ('2026-08-14', '2026-09-16', 1970),
              ('2026-09-16', '2026-09-23', 418), ('2026-09-23', '2026-11-10', 1932)]
# Bloques con una foto real del ROUTE_AGENCY_MAP tomada mientras estaban vigentes (commits de proyectoconsola).
FOTOS = {1329: 'a0591c7', 1947: '84d3a82', 2027: '6969ccd', 1989: '75cd601', 1932: '8b313f3'}
CHACARITA = (-34.5873, -58.4550)

OUT = []


def P(*a):
    s = ' '.join(str(i) for i in a)
    OUT.append(s)
    print(s, flush=True)


def norm(x):
    return re.sub(r'\s+', ' ', str('' if x is None else x)).strip()


def mapas_foto():
    res = {}
    for base, h in FOTOS.items():
        t = subprocess.run(['git', 'show', h + ':ROUTE_AGENCY_MAP.json'], cwd=CONSOLA, capture_output=True, check=True)
        j = json.loads(t.stdout.decode('utf8'))
        m = {}
        for rid, r in j['routes'].items():
            if r.get('longName') == 'JCCABA039' and base <= int(rid) <= base + 11:
                m[int(rid)] = '|'.join(norm(r.get(f)) for f in ('longName', 'shortName', 'description'))
        assert len(m) == 12, (base, h, len(m))
        res[base] = dict(mapa=m, commit=h, build=j['buildTime'])
    return res


def attr(terna):
    _, short, desc = terna.split('|')
    dest = desc.split(': ', 1)[1]
    sentido = 'a_chacarita' if re.match(r'R\d a Chacarita', dest) else 'desde_chacarita'
    return short, BASE[short], sentido


def load(cache):
    fr = []
    for f in sorted(cache.glob('*.pings.parquet')):
        x = pd.read_parquet(f)
        x['day'] = f.name[:10]
        fr.append(x)
    x = pd.concat(fr, ignore_index=True)
    assert x.day.max() <= '2026-11-10'
    x['rid'] = pd.to_numeric(x.route_id, errors='coerce').fillna(0).astype(int)
    return x


def asignar_bloque(x):
    """Base del bloque de cada ping con route_id. Dia de transicion: id exclusivo de un bloque -> ese bloque; id comun ->
    bloque viejo antes del primer ping exclusivo del nuevo, nuevo despues del ultimo exclusivo del viejo, si no ambiguo."""
    base = np.full(len(x), -1)
    rid, ts = x.rid.to_numpy(), x.ts.to_numpy()
    for day, ix in x.groupby('day').indices.items():
        bl = list(dict.fromkeys(b for a, z, b in CALENDARIO if a <= day <= z))
        r, t = rid[ix], ts[ix]
        ins = [(r >= b) & (r <= b + 11) for b in bl]
        out = np.full(len(ix), -1)
        if len(bl) == 1:
            out[ins[0]] = bl[0]
        elif len(bl) == 2:
            old, new = ins
            xo, xn = old & ~new, new & ~old
            t_new = t[xn].min() if xn.any() else np.inf
            t_old = t[xo].max() if xo.any() else -np.inf
            out[xo] = bl[0]
            out[xn] = bl[1]
            com = old & new
            out[com & (t < min(t_new, t_old))] = bl[0]
            out[com & (t > max(t_new, t_old))] = bl[1]
            # id comun entre el ultimo exclusivo del viejo y el primero del nuevo: el cambio de bloque cae en el hueco mas
            # largo entre pings de la 39 en esa franja (la pausa nocturna; corregido 2026-12-06, 07-02 03:01-05:38 quedaba ambiguo)
            if np.isfinite(t_new) and np.isfinite(t_old) and t_old < t_new:
                tt = np.unique(t[(t >= t_old) & (t <= t_new)])
                if len(tt) >= 2:
                    k = int(np.argmax(np.diff(tt)))
                    corte = (tt[k] + tt[k + 1]) / 2
                    amb = com & (t > t_old) & (t < t_new)
                    out[amb & (t < corte)] = bl[0]
                    out[amb & (t > corte)] = bl[1]
        else:
            raise ValueError((day, bl))
        base[ix] = out
    return base


def exclusivos(x):
    idx = LineShapes(CONSOLA / 'data/line_shapes').indices('39')
    lat, lon = x.lat.to_numpy(), x.lon.to_numpy()
    perp = {s: idx[s].project_many(lat, lon)[1].astype(np.float32) for s in RAM}
    for R in 'ABC':
        near = np.min([perp[s] for s in perp if RAM[s] == R], axis=0)
        far = np.min([perp[s] for s in perp if RAM[s] != R], axis=0)
        x['exc_' + R] = (near <= EXC_NEAR) & (far >= EXC_FAR)
    return x


def firma_por_rid(x):
    """Firma geometrica de cada (bloque, route_id) sobre viajes cuyo route_id mayoritario es ese: sentido (acercamiento a
    Chacarita) y fraccion de viajes que pisan >= MINP pings del tramo exclusivo de B o de C."""
    y = x[(x.trip_k >= 0) & (x.base >= 0)]
    d = np.hypot((y.lat - CHACARITA[0]) * 111.2, (y.lon - CHACARITA[1]) * 91.6)
    y = y.assign(dch=d)
    g = y.groupby(['day', 'trip_k'])
    v = g.agg(base=('base', 'first'), rid=('rid', lambda s: s.mode().iat[0]), n=('ts', 'size'), d0=('dch', 'first'),
              d1=('dch', 'last'), eB=('exc_B', 'sum'), eC=('exc_C', 'sum'))
    v = v[(v.n >= 15) & ((v.d0 - v.d1).abs() >= 2.0)]
    v = v.assign(hacia=v.d1 < v.d0, B=v.eB >= MINP, C=v.eC >= MINP)
    return v.groupby(['base', 'rid']).agg(n=('n', 'size'), hacia_ch=('hacia', 'mean'), pisa_B=('B', 'mean'), pisa_C=('C', 'mean'))


def main(cache):
    fotos = mapas_foto()
    canon = [attr(fotos[1932]['mapa'][1932 + k]) for k in range(12)]
    for b, f in fotos.items():
        orden = [attr(f['mapa'][b + k]) for k in range(12)]
        P(f"foto bloque {b} (commit {f['commit']}, build {f['build'][:10]}): mismo orden interno que 1932: {orden == canon}")
    x = load(cache)
    P('dias leidos:', x.day.nunique(), x.day.min(), x.day.max(), '| pings 39:', len(x), '| con route_id:', int((x.rid > 0).sum()))
    x['base'] = asignar_bloque(x)
    fuera = x[(x.rid > 0) & (x.base < 0)]
    P('pings con route_id fuera del bloque del dia o ambiguos en transicion:', len(fuera), 'de', int((x.rid > 0).sum()))
    P('  route_id mas frecuentes ahi:', fuera.rid.value_counts().head(8).to_dict())
    x = exclusivos(x)

    firma = firma_por_rid(x)
    P('\n### Firma geometrica por bloque y route_id (offset 0-5 = ramales completos)')
    ordenes = {n: [fotos[n]['mapa'][n + k] for k in range(12)] for n in (1932, 1329)}   # los dos ordenes vistos en fotos
    mapas = {b: dict(mapa=f['mapa'], fuente='foto', commit=f['commit']) for b, f in fotos.items()}
    for b in sorted(set(c[2] for c in CALENDARIO)):
        cand = {'foto ' + fotos[b]['commit']: [fotos[b]['mapa'][b + k] for k in range(12)]} if b in fotos else \
            {f'sin foto, orden como el bloque {n}': o for n, o in ordenes.items()}
        res = []
        for nombre, ternas in cand.items():
            tabla, n_ok = [], 0
            for k in range(12):
                if (b, b + k) not in firma.index:
                    continue
                f = firma.loc[(b, b + k)]
                short, R, sen = attr(ternas[k])
                coincide = bool(((f.hacia_ch > 0.5) == (sen == 'a_chacarita'))
                                and (f.pisa_B > 0.5) == (R == 'B') and (f.pisa_C > 0.5) == (R == 'C'))
                if short in ('39A', '39B', '39C'):
                    n_ok += coincide and f.n >= 3
                tabla.append((k, b + k, int(f.n), short, sen, round(float(f.hacia_ch), 3), round(float(f.pisa_B), 3),
                              round(float(f.pisa_C), 3), 'ok' if coincide else 'NO'))
            res.append((n_ok, nombre, ternas, tabla))
        n_ok, nombre, ternas, tabla = max(res, key=lambda r: r[0])
        P(f"bloque {b} [{nombre}] ramales completos coherentes {n_ok}/6"
          + (f" (el otro orden: {min(r[0] for r in res)}/6)" if len(res) > 1 else '')
          + " (offset, rid, n viajes, ramal, sentido, frac hacia Chacarita, frac pisa B, frac pisa C, coincide)")
        for t in tabla:
            P('   ', t)
        if b not in fotos and n_ok == 6:
            mapas[b] = dict(mapa={b + k: ternas[k] for k in range(12)}, fuente='inferido', commit='')
    json.dump({str(b): m for b, m in sorted(mapas.items())}, open(HERE / 'mapas_39.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)

    # ping -> terna
    key = {}
    for b, m in mapas.items():
        for r, t in m['mapa'].items():
            key[(b, r)] = (t, m['fuente']) + attr(t)
    k = [key.get(p) for p in zip(x.base.tolist(), x.rid.tolist())]
    for i, c in enumerate(['terna', 'fuente', 'short', 'R', 'sen']):
        x[c] = [v[i] if v else None for v in k]

    tabla_sh = json.load(open(CONSOLA / 'public/config/ramal_cuandosubo.json', encoding='utf8'))['ramales']
    rows = []
    for (day, tk), v in x[x.trip_k >= 0].groupby(['day', 'trip_k'], sort=True):
        m = v[v.R.notna()]
        row = dict(day=day, vehicle_id=v.vehicle_id.iat[0], label=v.label.iat[0], t_ini=int(v.ts.iat[0]),
                   t_fin=int(v.ts.iat[-1]), n_pings=len(v), n_pings_ramal=len(m), pipe_shape_id=v.pipe_shape_id.iat[0],
                   exc_A=int(v.exc_A.sum()), exc_B=int(v.exc_B.sum()), exc_C=int(v.exc_C.sum()),
                   ramal=None, ramal_cs=None, sentido_cs=None, frac_ramal=np.nan, terna=None, shape_id='', route_id=None,
                   mapa_fuente=None, n_ramales=0, cambio='', frac_sentido=np.nan)
        if len(m):
            R = m.R.value_counts()
            top = R.index[0]
            mm = m[m.R == top]
            terna = mm.terna.value_counts().index[0]
            short, _, sen = attr(terna)
            ids = tabla_sh.get(terna, {}).get('shape_ids') or []
            row.update(ramal=top, ramal_cs=short, sentido_cs=sen, frac_ramal=R.iat[0] / len(m), terna=terna,
                       shape_id=ids[0] if len(ids) == 1 else '', route_id=int(mm.rid[mm.terna == terna].iat[0]),
                       mapa_fuente=mm.fuente.iat[0], n_ramales=len(R), frac_sentido=(m.sen == sen).mean())
            # cambio de ramal a mitad de viaje: corridas >= MINP pings de dos ramales distintos
            a = m.R.to_numpy()
            cortes = np.flatnonzero(np.r_[True, a[1:] != a[:-1], True])
            runs = [(a[i], i, j) for i, j in zip(cortes[:-1], cortes[1:]) if j - i >= MINP]
            otras = [(i, j) for r, i, j in runs if r != top]
            if otras and any(r == top for r, _, _ in runs):
                n = len(a)
                pos = {'inicio' if j <= 0.2 * n else 'fin' if i >= 0.8 * n else 'medio' for i, j in otras}
                row['cambio'] = 'medio' if 'medio' in pos else '+'.join(sorted(pos))
        rows.append(row)
    t = pd.DataFrame(rows)
    t['pipe_ramal'] = t.pipe_shape_id.map(RAM)
    c = t[t.n_pings_ramal >= MIN_RID]
    t['dia_defectuoso'] = t.day.map((c.cambio != '').groupby(c.day).mean()).fillna(0) > MAX_CAMBIO_DIA
    t['usable'] = t.ramal.notna() & (t.n_pings_ramal >= MIN_RID) & (t.frac_ramal >= MIN_FRAC) & ~t.dia_defectuoso
    own = np.select([t.ramal == 'B', t.ramal == 'C'], [t.exc_B, t.exc_C], 0)
    other = np.select([t.ramal == 'A', t.ramal == 'B', t.ramal == 'C'],
                      [np.maximum(t.exc_B, t.exc_C), t.exc_C, t.exc_B], 0)
    t['geo_confirma'] = t.ramal.isin(['B', 'C']) & (own >= MINP) & (other < MINP)
    t['geo_contradice'] = t.ramal.notna() & (other >= MINP)
    t = t.sort_values(['day', 'vehicle_id', 't_ini']).reset_index(drop=True)
    t.to_parquet(HERE / 'verdad_39.parquet', index=False)
    informe(t, x)
    open(HERE / 'construir_out.txt', 'w', encoding='utf8').write('\n'.join(OUT) + '\n')


def acuerdo(u, nombre):
    P(f'\n{nombre}: n {len(u)} | acuerdo pipeline-CS {(u.ramal == u.pipe_ramal).mean():.3f}')
    ct = pd.crosstab(u.ramal, u.pipe_ramal)
    P('  filas = CuandoSubo, columnas = pipeline'); P(ct.to_string())
    for R in 'ABC':
        a, b = u[u.ramal == R], u[u.pipe_ramal == R]
        P(f'  {R}: de los CS={R} el pipeline acierta {(a.pipe_ramal == R).mean():.3f} (n {len(a)}); '
          f'de los pipeline={R} CS coincide {(b.ramal == R).mean():.3f} (n {len(b)})')


def informe(t, x):
    P('\n### Cobertura (viajes = viajes del pipeline, geo2)')
    for nom, v in (('todos', t), ('con shape del pipeline', t[t.pipe_ramal.notna()]),
                   ('>= 15 pings y con shape', t[t.pipe_ramal.notna() & (t.n_pings >= 15)])):
        P(f'{nom}: {len(v)} viajes, {v.day.nunique()} dias | con ramal {v.ramal.notna().mean():.3f} | usable {v.usable.mean():.3f} '
          f'(n {int(v.usable.sum())}) | usable con foto {(v.usable & (v.mapa_fuente == "foto")).mean():.3f} '
          f'(n {int((v.usable & (v.mapa_fuente == "foto")).sum())}) | usable inferido n {int((v.usable & (v.mapa_fuente == "inferido")).sum())}')
    d = t.groupby('day').agg(n=('usable', 'size'), usable=('usable', 'mean'), fuente=('mapa_fuente', 'first'))
    P('\ncobertura usable por mes:', t.groupby(t.day.str[:7]).usable.mean().round(3).to_dict())
    P('dias con usable < 0.4:', len(d[d.usable < 0.4]), 'de', len(d))
    P(' '.join(f'{i}:{r.usable:.2f}' for i, r in d[d.usable < 0.4].iterrows()))
    P('2026-11-10:', d.loc['2026-11-10'].to_dict() if '2026-11-10' in d.index else None)
    P('usable por ramal_cs:', t[t.usable].ramal_cs.value_counts().to_dict())
    P('usable por mapa_fuente y dias:', t[t.usable].groupby('mapa_fuente').day.agg(['size', 'nunique']).to_dict('index'))
    s = t[t.n_pings >= 15]
    P('viajes >= 15 pings sin ningun ping con ramal:', round(s.ramal.isna().mean(), 3), 'n', int(s.ramal.isna().sum()))

    P('\n### Consistencia dentro del viaje (viajes con >= 3 pings con ramal)')
    c = t[t.n_pings_ramal >= MIN_RID]
    P(f'n {len(c)} | mas de un ramal en algun ping: {int((c.n_ramales > 1).sum())} ({(c.n_ramales > 1).mean():.4f}) | '
      f'frac_ramal < {MIN_FRAC}: {int((c.frac_ramal < MIN_FRAC).sum())} | cambio con corridas >= 3 pings de dos ramales: '
      f'{int((c.cambio != "").sum())} por posicion {c.cambio[c.cambio != ""].value_counts().to_dict()}')
    P('  cambio de ramal (corridas) por mapa_fuente:', c[c.cambio != ''].mapa_fuente.value_counts().to_dict())
    P('  cambio en el medio por dia (top):', c[c.cambio == 'medio'].day.value_counts().head(6).to_dict())
    P(f'  viajes con >= 20% de pings en sentido contrario al mayoritario: {int((c.frac_sentido < 0.8).sum())} de {len(c)}')
    sh = t[t.usable & (t.shape_id != '') & t.pipe_ramal.notna()]
    ida = {'382202', '382208', '382210'}
    P(f'  sentido CS contra sentido del shape del pipeline (usables A/B/C): distinto '
      f'{(sh.shape_id.isin(ida) != sh.pipe_shape_id.isin(ida)).mean():.4f} (n {len(sh)})')

    P('\n### Dias con route_id defectuoso (> 20% de los viajes cambian de ramal)')
    dd = sorted(t[t.dia_defectuoso].day.unique())
    P('dias:', len(dd), ' '.join(dd))
    todo = t.assign(u0=t.ramal.notna() & (t.n_pings_ramal >= MIN_RID) & (t.frac_ramal >= MIN_FRAC))
    for nom, mal in (('dias sanos', False), ('dias defectuosos', True)):
        v = todo[todo.dia_defectuoso == mal]
        c = v[v.n_pings_ramal >= MIN_RID]
        P(f'{nom}: dias {v.day.nunique()} | viajes {len(v)} | cambio de ramal {int((c.cambio != "").sum())} de {len(c)} '
          f'({(c.cambio != "").mean():.3f}) posicion {c.cambio[c.cambio != ""].value_counts().to_dict()}')
        uu = v[v.u0]
        z = uu[uu.pipe_ramal.notna()]
        P(f'   pasan el filtro de viaje: {len(uu)} | contradicen la geometria {int(uu.geo_contradice.sum())} '
          f'({uu.geo_contradice.mean():.4f}) | acuerdo con el pipeline {(z.ramal == z.pipe_ramal).mean():.3f} (n {len(z)})')
        for k, nm in ((c.cambio != '', 'con cambio'), (c.cambio == '', 'sin cambio')):
            z = c[k & c.pipe_ramal.notna()]
            P(f'   {nm}: acuerdo del ramal mayoritario con el pipeline {(z.ramal == z.pipe_ramal).mean():.3f} (n {len(z)})')

    P('\n### CuandoSubo contra la geometria (viajes usables)')
    u = t[t.usable]
    for R in 'ABC':
        v = u[u.ramal == R]
        P(f'CS={R}: n {len(v)} | pisa >= 3 pings exclusivos de OTRO ramal: {int(v.geo_contradice.sum())} ({v.geo_contradice.mean():.4f})'
          + ('' if R == 'A' else f' | pisa >= 3 exclusivos propios y no ajenos: {v.geo_confirma.mean():.3f}'))
    P('contradicciones por mapa_fuente:', u.groupby('mapa_fuente').geo_contradice.agg(['sum', 'mean']).round(4).to_dict('index'))
    P('contradicciones por dia (top):', u[u.geo_contradice].day.value_counts().head(8).to_dict())
    P('contradicciones por coche (top):', u[u.geo_contradice].vehicle_id.value_counts().head(5).to_dict(),
      '| coches distintos:', u[u.geo_contradice].vehicle_id.nunique())
    # B/C completos que nunca entran a su tramo exclusivo
    largos = u[(u.n_pings >= 40) & u.ramal.isin(['B', 'C'])]
    P(f'CS=B/C, viajes >= 40 pings sin ningun ping exclusivo propio: '
      f'{int((np.where(largos.ramal == "B", largos.exc_B, largos.exc_C) == 0).sum())} de {len(largos)}')

    P('\n### Etiqueta ex post del pipeline (geo2 + geo3) contra CuandoSubo')
    u = t[t.usable & t.pipe_ramal.notna()]
    acuerdo(u, 'usables, todos')
    acuerdo(u[u.mapa_fuente == 'foto'], 'usables, mapa de foto')
    acuerdo(u[u.mapa_fuente == 'inferido'], 'usables, mapa inferido (el mapa se infirio con geometria: no es del todo independiente)')
    acuerdo(u[(u.mapa_fuente == 'foto') & (u.n_pings >= 15)], 'usables, foto, >= 15 pings')
    acuerdo(u[(u.mapa_fuente == 'foto') & u.ramal_cs.isin(['39A', '39B', '39C'])], 'usables, foto, solo ramales completos')
    P('\nacuerdo por ramal_cs (foto):', u[u.mapa_fuente == 'foto'].assign(ok=lambda z: z.ramal == z.pipe_ramal)
      .groupby('ramal_cs').ok.agg(['mean', 'size']).round(3).to_dict('index'))
    acuerdo(u[(u.mapa_fuente == 'foto') & u.geo_confirma], 'usables, foto, B/C confirmados por tramo exclusivo')
    P('\nacuerdo por mes:', u.assign(ok=u.ramal == u.pipe_ramal).groupby(u.day.str[:7]).ok.mean().round(3).to_dict())

    # reproduccion de la etiqueta v4 guardada
    fr = []
    for f in sorted((ROOT / 'data/ml/v4/daily').glob('*.trips.parquet')):
        y = pd.read_parquet(f, columns=['line', 'vehicle_id', 'start_ts', 'shape_id'])
        y = y[y.line == '39']; y['day'] = f.name[:10]; fr.append(y)
    y = pd.concat(fr)
    y['vehicle_id'] = y.vehicle_id.astype(str)
    j = t.assign(vehicle_id=t.vehicle_id.astype(str)).merge(
        y.rename(columns={'shape_id': 'v4_shape'}), left_on=['day', 'vehicle_id', 't_ini'],
        right_on=['day', 'vehicle_id', 'start_ts'])
    j['v4_shape'] = j.v4_shape.astype(str)
    P(f'\nreproduccion de v4: viajes v4 de la 39 {len(y)} | emparejados por (dia, coche, inicio) {len(j)} | '
      f'mismo shape_id que el recalculado aca {(j.pipe_shape_id == j.v4_shape).mean():.4f}')
    j['v4_ramal'] = j.v4_shape.map(RAM)
    ju = j[j.usable & j.v4_ramal.notna()]
    acuerdo(ju.assign(pipe_ramal=ju.v4_ramal), 'usables contra la etiqueta v4 guardada (07-20 a 10-14)')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
