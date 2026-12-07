"""Tarea 1: verificar con los datos el mapeo por fecha de verdad_39 (CALENDARIO de bloques, fotos, ordenes inferidos).
Lee el cache de pings de verdad_39/extraer.py y verdad_39.parquet. Correr desde 'prediccion colectivos' (Python313, PYTHONPATH=.):
  python experiments/ramal_bayes/verdad39/verificar_mapeo.py <cache>   -> verificar_mapeo_out.txt aca.
1. Transiciones: por dia de cambio de bloque, cuando aparecen y desaparecen los route_id exclusivos de cada bloque (hora local),
   y cuantos pings/viajes quedan sin bloque (fuera del CALENDARIO o ambiguos). Bloques que aparecen un dia sin estar en el CALENDARIO.
2. Fotos: fecha del commit del ROUTE_AGENCY_MAP contra los dias del bloque.
3. Ordenes: firma geometrica por (bloque, tramo de dias contiguo) solo en dias sanos, con el orden elegido y el alternativo."""
import sys, subprocess, json
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from experiments.prior_ramal_cabecera.verdad_39 import construir as C

OUT = []


def P(*a):
    s = ' '.join(str(i) for i in a)
    OUT.append(s)
    print(s, flush=True)


def hora(ts):
    return pd.to_datetime(ts, unit='s', utc=True).tz_convert('America/Argentina/Buenos_Aires').strftime('%H:%M')


def tramos(cal):
    """(base, primer dia, ultimo dia) por aparicion contigua del bloque en el CALENDARIO."""
    return [(b, a, z) for a, z, b in cal]


def main(cache):
    x = C.load(Path(cache))
    x['base'] = C.asignar_bloque(x)
    V = pd.read_parquet(C.HERE / 'verdad_39.parquet')
    defect = set(V[V.dia_defectuoso].day.unique())
    bases = sorted(set(b for _, _, b in C.CALENDARIO))

    P('## 1. Bloques por dia contra el CALENDARIO')
    rid = x.rid.to_numpy()
    for day, g in x[x.rid > 0].groupby('day'):
        cal = [b for a, z, b in C.CALENDARIO if a <= day <= z]
        pres = {}
        for b in bases:
            m = (g.rid >= b) & (g.rid <= b + 11)
            # exclusivo: no cae en ningun otro bloque del calendario ese dia
            excl = m.copy()
            for o in cal:
                if o != b:
                    excl &= ~((g.rid >= o) & (g.rid <= o + 11))
            if excl.sum() >= 20:
                pres[b] = g[excl]
        raros = [b for b in pres if b not in cal and not any((b <= o + 11) and (o <= b + 11) for o in cal)]
        faltan = [b for b in cal if b not in pres]
        if len(cal) > 1 or raros or faltan:
            P(f'\n{day} calendario {cal} | presentes (>=20 pings exclusivos) {list(pres)} | fuera del calendario {raros} | sin pings {faltan}'
              + (' | DIA DEFECTUOSO' if day in defect else ''))
            for b, h in pres.items():
                veh = h.vehicle_id.nunique()
                P(f'   bloque {b}: {len(h)} pings exclusivos, {veh} coches, de {hora(h.ts.min())} a {hora(h.ts.max())}')
            sin = g[g.base < 0]
            if len(sin):
                tk = sin[sin.trip_k >= 0].trip_k.unique()
                P(f'   pings sin bloque: {len(sin)} ({hora(sin.ts.min())}-{hora(sin.ts.max())}), viajes tocados {len(tk)}')
                v = V[(V.day == day)]
                # viajes del parquet que empiezan en la franja de esos pings
                P(f'   viajes del dia {len(v)}, usables {int(v.usable.sum())}')
            if len(cal) == 2:
                old, new = pres.get(cal[0]), pres.get(cal[1])
                if old is not None and new is not None:
                    solap = old[old.ts > new.ts.min()]
                    P(f'   pings exclusivos del viejo despues del primero del nuevo: {len(solap)} '
                      f'({solap.vehicle_id.nunique()} coches)')

    P('\n## 2. Fotos: commit del ROUTE_AGENCY_MAP contra los dias del bloque')
    for b, h in C.FOTOS.items():
        fecha = subprocess.run(['git', 'log', '-1', '--format=%ad', '--date=short', h], cwd=C.CONSOLA,
                               capture_output=True, text=True).stdout.strip()
        for bb, a, z in tramos(C.CALENDARIO):
            if bb == b:
                dentro = a <= fecha <= z
                P(f'bloque {b}: foto {h} del {fecha}; bloque vigente {a} a {z} -> {"dentro" if dentro else "FUERA"}')

    P('\n## 3. Firma geometrica por tramo de dias del bloque, solo dias sanos (no defectuosos)')
    x = C.exclusivos(x)
    fotos = C.mapas_foto()
    ordenes = {n: [fotos[n]['mapa'][n + k] for k in range(12)] for n in (1932, 1329)}
    mapas = json.load(open(C.HERE / 'mapas_39.json', encoding='utf8'))
    for b, a, z in tramos(C.CALENDARIO):
        y = x[(x.day >= a) & (x.day <= z) & ~x.day.isin(defect) & (x.base == b)]
        if not len(y):
            P(f'bloque {b} {a}..{z}: sin dias sanos'); continue
        f = C.firma_por_rid(y)
        elegido = [mapas[str(b)]['mapa'][str(b + k)] for k in range(12)]
        res = {}
        for nom, ternas in [('elegido', elegido)] + [(f'orden {n}', o) for n, o in ordenes.items()]:
            ok_c, ok_t, nv = 0, 0, 0
            for k in range(12):
                if (b, b + k) not in f.index:
                    continue
                r = f.loc[(b, b + k)]
                short, R, sen = C.attr(ternas[k])
                coincide = bool(((r.hacia_ch > 0.5) == (sen == 'a_chacarita')) and (r.pisa_B > 0.5) == (R == 'B')
                                and (r.pisa_C > 0.5) == (R == 'C'))
                ok_t += coincide
                if short in ('39A', '39B', '39C'):
                    ok_c += coincide and r.n >= 3
                nv += int(r.n)
            res[nom] = f'{ok_c}/6 completos, {ok_t}/{len([k for k in range(12) if (b, b + k) in f.index])} ids'
        dias = sorted(y.day.unique())
        P(f'bloque {b} {a}..{z} ({mapas[str(b)]["fuente"]}), dias sanos {len(dias)}, viajes firma {nv}: ' + ' | '.join(f'{k} {v}' for k, v in res.items()))
    open(HERE / 'verificar_mapeo_out.txt', 'w', encoding='utf8').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
