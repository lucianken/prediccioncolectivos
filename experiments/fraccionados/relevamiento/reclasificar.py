"""Relevamiento, paso 2b (desde 2026-12-14): reclasifica la «corrección de trazado» de `analizar.py` separando trazados.

Defecto que corrige (versión del 2026-12-11): en una línea con menos recorridos cargados que ramales reales, si la flota hace
dos o más ramales que no son el recorrido cargado, ningún coche pasa por el recorrido cargado en esa zona, la parte del
servicio da ~100 % y todo cae en `correccion_trazado`, aunque falten ramales. Además, la agrupación por vecindad encadena
trazados distintos en un solo grupo (159, 79, 51, 86).

Método, por línea con grupos `correccion_trazado`:
1. Trazados: los tramos fuera de esos grupos (los mismos tramos fuertes de `analizar.py`) se describen por sus celdas de
   CELDA_FUERA grados (rasterizado cada 100 m, solo celdas con >= 3 tramos en >= 3 días). Sobre una muestra de hasta
   MUESTRA tramos: Jaccard entre tramos, enlace promedio, corte en Jaccard >= J_CLUS. Núcleo de un trazado = celdas en >= la
   mitad de sus tramos. Un trazado cuyo núcleo está >= CONTENIDO dentro del de otro mayor se une a ese (tramo cortado por
   un hueco de pings o tramo de otro). Cada tramo va al trazado con mayor Jaccard entre los que lo solapan >= SOLAPE (coef.
   de solapamiento); si ninguno, queda sin trazado (ruido). Después se unen los trazados con la misma madre y el mismo
   camino fino (celdas de ~50 m por las que pasa >= 25 % de una muestra de 40 tramos; < IGUAL de cada uno lejos del otro).
   Los grupos de giro anticipado `correccion_trazado` entran como un nodo cada uno (madre = recorrido del viaje que termina,
   tramo no hecho = del km del giro al final).
2. Patrón de cada trazado con las mismas funciones y umbrales de `analizar.py` (`patron`, `clase`): desvío / obra, feria,
   cambio temporal (aparece o desaparece desde una fecha), corrección (parte del servicio >= 70 % en >= la mitad de los días),
   candidato, esporádico, ruido; cubierto >= 60 % por G2 o por el set actual = cambio de set.
3. Alternativas: dos trazados con repetición sostenida (clase corrección, candidato o esporádico; >= MIN_EV tramos,
   >= MIN_DIAS días, >= MIN_COCHES coches, en >= la mitad de los hábiles, >= 2 por día hábil, escala trazado: mediana
   >= 2 km o >= 500 m del recorrido) son alternativas si (a) reemplazan la misma parte del mismo recorrido madre (mismo
   sentido): los intervalos [km de salida, km de vuelta] se solapan en >= SOLAPE_KM del más corto; (b) son calles
   distintas: >= SEPARADO del camino fino del menor está a > ~100 m del camino del otro; (c) conviven: >= MIN_DIAS días
   con los dos y >= CONVIVE de los días del menos frecuente. Dos trazados en partes distintas del recorrido no son
   alternativas (pueden ser dos correcciones que hace toda la flota).
4. Decisión por trazado:
   (b) en una componente de >= 2 alternativas: `subcargada_ramal` (tramo fuera) o `subcargada_fraccionado` (giro):
       ramal faltante en línea subcargada; cada trazado es un candidato a ramal efectivo (o fraccionado si es un giro).
   (a) corrección sin alternativa: sigue `correccion_trazado`.
   (c) `cambio_temporal` / `cambio_set`: cambio de recorrido.
   Un trazado con clase `candidato` sin alternativa pasa a `candidato` (ramal efectivo que estaba escondido en la cadena).
   También pasan a `candidato`, con repetición sostenida: una corrección que hace < FLOTA_PARCIAL de los coches que ese
   día recorren su madre (no la hace casi toda la flota; la parte del servicio da 100 % porque el recorrido cargado no
   lleva viajes por ese punto) y un esporádico que lo es solo por coches >= 70 % con parte del servicio < 70 % y
   convivencia >= 80 % (la flota rota entre ramales, caso 177).
   Desvío, feria, esporádico y ruido quedan como tales (no implican ramal faltante).
5. Viajes: los que `analizar.py` marcó `correccion_trazado` toman la clase de los trazados que los marcan (misma ventana:
   contiene el tramo o está a <= 10 min; prioridad de `analizar.PRIOR`, con `subcargada_*` al nivel de `candidato`).
Evidencia oficial de cada trazado: trazado GCBA epok que más lo cubre (pings a <= 60 m), como en `analizar.evidencia`.
Salidas: salidas/trazados.csv, salidas/reclasificacion_lineas.csv, salidas/por_linea.csv (con ramal_subcargada_%),
data/ml/relevamiento/viajes_clase_reclas.parquet (lo lee `peso.py`).
  python "prediccion colectivos/experiments/fraccionados/relevamiento/reclasificar.py"   (desde la raíz del proyecto)
"""
from __future__ import annotations

import sys
from pathlib import Path

_PC = Path(__file__).resolve().parents[3]
if str(_PC) not in sys.path:
    sys.path.insert(0, str(_PC))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import sparse  # noqa: E402
from scipy.cluster.hierarchy import fcluster, linkage  # noqa: E402

from experiments.fraccionados.relevamiento import analizar as A  # noqa: E402
from experiments.fraccionados.relevamiento.extraer import OUT as DIAS  # noqa: E402

OUT = A.OUT
MUESTRA = 2500
J_CLUS = 0.5
CONTENIDO = 0.8
SOLAPE = 0.6
MIN_EV, MIN_DIAS, MIN_COCHES = A.MIN_EV, A.MIN_DIAS, 3
SOLAPE_KM = 0.3
SEPARADO = 0.3
IGUAL = 0.25
CELDA_FINA, FINO_N, FINO_MIN = 0.0005, 40, 0.25
FLOTA_PARCIAL = 50.0   # corrección hecha por < 50 % de los coches que recorren su madre: no la hace casi toda la flota
CONVIVE = 0.5
REPETIDAS = ("correccion_trazado", "candidato", "esporadico")
PRIOR = {**A.PRIOR, "subcargada_ramal": 0, "subcargada_fraccionado": 0}
CAT = {**A.CAT, "subcargada_ramal": "ramal_subcargada", "subcargada_fraccionado": "ramal_subcargada"}


def celdas(lats, lons) -> set:
    pa, pb = A.celdas_puntos(lats, lons)
    return {(int(round(x / A.CELDA_FUERA)), int(round(y / A.CELDA_FUERA))) for x, y in zip(pa, pb)}


def matriz(cel: list[set], idx: dict) -> sparse.csr_matrix:
    filas, cols = [], []
    for i, cs in enumerate(cel):
        for c in cs:
            j = idx.get(c)
            if j is not None:
                filas.append(i)
                cols.append(j)
    return sparse.csr_matrix((np.ones(len(filas), np.float32), (filas, cols)), shape=(len(cel), len(idx)))


def trazados(cel: list[set], dias: list[str]) -> tuple[np.ndarray, list[set]]:
    """Asigna cada tramo a un trazado (-1: ninguno). Devuelve (asignación, núcleos)."""
    cnt, dd = {}, {}
    for cs, d in zip(cel, dias):
        for c in cs:
            cnt[c] = cnt.get(c, 0) + 1
            dd.setdefault(c, set()).add(d)
    hot = sorted(c for c, n in cnt.items() if n >= A.MIN_CELDA and len(dd[c]) >= A.MIN_DIAS_CELDA)
    idx = {c: j for j, c in enumerate(hot)}
    M = matriz(cel, idx)
    sz = np.asarray(M.sum(1)).ravel()
    ok = np.flatnonzero(sz > 0)
    if len(ok) < 2:
        return np.full(len(cel), -1), []
    rng = np.random.default_rng(0)
    mu = np.sort(rng.choice(ok, min(MUESTRA, len(ok)), replace=False))
    Ms = M[mu]
    inter = (Ms @ Ms.T).toarray()
    s = sz[mu]
    J = inter / (s[:, None] + s[None, :] - inter)
    D = 1.0 - J
    np.fill_diagonal(D, 0.0)
    cond = D[np.triu_indices(len(mu), 1)]
    lab = fcluster(linkage(cond, method="average"), t=1.0 - J_CLUS, criterion="distance")
    nuc = []
    for g in np.unique(lab):
        m = np.flatnonzero(lab == g)
        if len(m) < 3:
            continue
        frec = np.asarray(Ms[m].mean(0)).ravel()
        k = set(np.flatnonzero(frec >= 0.5).tolist())
        if k:
            nuc.append((len(m), k))
    nuc.sort(key=lambda x: -x[0])
    finales: list[list] = []
    for n, k in nuc:
        for f in finales:
            if len(k & f[1]) / len(k) >= CONTENIDO:
                f[0] += n
                break
        else:
            finales.append([n, set(k)])
    if not finales:
        return np.full(len(cel), -1), []
    K = sparse.csr_matrix((np.ones(sum(len(f[1]) for f in finales), np.float32),
                           ([i for i, f in enumerate(finales) for _ in f[1]], [j for f in finales for j in sorted(f[1])])),
                          shape=(len(finales), len(idx)))
    ks = np.asarray(K.sum(1)).ravel()
    I = (M @ K.T).toarray()
    coef = I / np.maximum(np.minimum(sz[:, None], ks[None, :]), 1)
    jac = I / np.maximum(sz[:, None] + ks[None, :] - I, 1)
    jac[coef < SOLAPE] = -1
    asign = np.where(jac.max(1) >= 0, jac.argmax(1), -1)
    asign[sz == 0] = -1
    return asign, [{hot[j] for j in f[1]} for f in finales]


def cubre_oficial(ln: str, lats: np.ndarray, lons: np.ndarray, cache: dict) -> tuple[str | None, float]:
    from red.geometria import ShapeIndex
    if ln not in cache:
        cache[ln] = [(f"{n} ({m})", ShapeIndex([tuple(p) for p in ll], fast=True)) for n, m, ll in A.oficiales(ln)]
    if not cache[ln] or not len(lats):
        return None, np.nan
    cub = {n: float((q.project_many(lats, lons)[1] <= A.TOL_OF).mean()) for n, q in cache[ln]}
    n = max(cub, key=cub.get)
    return n, round(100 * cub[n], 1)


def intervalo(a, b) -> tuple[float, float]:
    if a != a:
        return (np.nan, np.nan)
    if b != b or b <= a:
        b = a + 0.5
    return (float(a), float(b))


def nucleo_fino(ev: pd.DataFrame) -> set:
    """Celdas de CELDA_FINA grados (~50 m) por las que pasa >= FINO_MIN de una muestra de los tramos del trazado (pings
    remuestreados cada 25 m): el camino del trazado a escala de calle."""
    sm = ev.sample(min(FINO_N, len(ev)), random_state=0)
    cnt = {}
    for a, b in zip(sm.lats, sm.lons):
        pa, pb = A.celdas_puntos(a, b, paso=25.0)
        for c in {(int(round(x / CELDA_FINA)), int(round(y / CELDA_FINA))) for x, y in zip(pa, pb)}:
            cnt[c] = cnt.get(c, 0) + 1
    return {c for c, n in cnt.items() if n >= FINO_MIN * len(sm)}


def separados(ka: set, kb: set) -> float:
    """Fracción del camino fino del trazado menor sin camino del otro a <= 2 celdas finas (~100–140 m): mide si son
    calles distintas y no pedazos o variantes del mismo corredor."""
    if not ka or not kb:
        return 0.0
    return fuera_de(ka, kb) if len(ka) <= len(kb) else fuera_de(kb, ka)


def fuera_de(a: set, b: set) -> float:
    """Fracción de las celdas finas de a sin celda de b a <= 2 celdas."""
    if not a or not b:
        return 0.0
    r = range(-2, 3)
    return sum(1 for c in a if not any((c[0] + dx, c[1] + dy) in b for dx in r for dy in r)) / len(a)


def unir_iguales(sub: pd.DataFrame, asign: np.ndarray, nucs: list) -> tuple[np.ndarray, list]:
    """Une los trazados con la misma madre (recorrido del viaje anterior, moda) y el mismo camino fino (separados <
    IGUAL): el agrupamiento por celdas de 250 m puede partir un mismo trazado por diferencias de extensión."""
    ids = [t for t in range(len(nucs)) if (asign == t).any()]
    madre = {t: (sub.prev_shape[asign == t].mode().iat[0] if sub.prev_shape[asign == t].notna().any() else None) for t in ids}
    fino = {t: nucleo_fino(sub[asign == t]) for t in ids}
    tam = {t: int((asign == t).sum()) for t in ids}
    padre = {t: t for t in ids}

    def raiz(t):
        while padre[t] != t:
            t = padre[t]
        return t
    for a in sorted(ids, key=lambda t: -tam[t]):
        for b in sorted(ids, key=lambda t: -tam[t]):
            if b == a or madre[a] is None or madre[a] != madre[b] or raiz(a) == raiz(b):
                continue
            if fino[a] and fino[b] and fuera_de(fino[a], fino[b]) < IGUAL and fuera_de(fino[b], fino[a]) < IGUAL:
                ra, rb = raiz(a), raiz(b)
                if tam[ra] >= tam[rb]:
                    padre[rb] = ra
                else:
                    padre[ra] = rb
    nuevo = {r: i for i, r in enumerate(sorted({raiz(t) for t in ids}, key=lambda r: -sum(tam[t] for t in ids if raiz(t) == r)))}
    out = np.array([nuevo[raiz(t)] if t >= 0 and t in padre else -1 for t in asign])
    nn = [set() for _ in nuevo]
    for t in ids:
        nn[nuevo[raiz(t)]] |= nucs[t]
    return out, nn


def coches_madre(ev: pd.DataFrame, V: pd.DataFrame, ln: str, madre) -> float:
    """Mediana entre días de coches con el evento / coches con algún viaje por el recorrido madre ese día (%): una
    corrección la hace casi todo coche que recorre la madre; un ramal, una parte."""
    if madre is None or madre != madre:
        return np.nan
    vm = V[(V.line == ln) & (V.shape_id.astype(str) == str(madre))].groupby("dia").vehicle.nunique()
    ve = ev.groupby("dia").vehicle.nunique()
    r = (ve / vm.reindex(ve.index)).dropna()
    return round(100 * float(r.clip(upper=1).median()), 1) if len(r) else np.nan


def solape(i1, i2) -> float:
    if i1[0] != i1[0] or i2[0] != i2[0]:
        return 0.0
    ov = min(i1[1], i2[1]) - max(i1[0], i2[0])
    return max(ov, 0.0) / max(min(i1[1] - i1[0], i2[1] - i2[0]), 0.5)


def main():
    T = pd.read_csv(OUT / "grupos.csv")
    T["line"] = T.line.astype(str)
    V, F, C = A.cargar()
    F = F.reset_index(drop=True)
    FG = pd.read_parquet(DIAS.parent / "fuera_grupos.parquet")
    assert len(FG) == len(F) and (FG.ta.to_numpy() == F.ta.to_numpy()).all(), "fuera_grupos no coincide con dias/*_fuera"
    for c in ("grupo", "excluido", "k_viaje"):
        F[c] = FG[c].to_numpy()
    F["hora"] = ((F.ta - A.TZ) % 86400) // 3600
    Ga = pd.read_parquet(DIAS.parent / "giros_anticipados.parquet")
    Ga["line"] = Ga.line.astype(str)
    C = C[C.viajes > 0]
    coches_dia = C.groupby(["line", "dia"]).vehicle.nunique()
    dias_linea = C.groupby("line").dia.apply(lambda s: sorted(set(s))).to_dict()
    corr = T[T.clase == "correccion_trazado"]
    nodos, marca_f, marca_g = [], {}, {}
    cache_of = {}
    for ln in sorted(corr.line.unique(), key=int):
        gf = set(corr[(corr.line == ln) & (corr.tipo == "fuera")].grupo.astype(int))
        sub = F[(F.line == ln) & F.grupo.isin(gf) & ~F.excluido]
        nl = []
        if len(sub):
            cel = [celdas(a, b) for a, b in zip(sub.lats, sub.lons)]
            asign, nucs = trazados(cel, sub.dia.tolist())
            asign, nucs = unir_iguales(sub, asign, nucs)
            for t, k in enumerate(nucs):
                ev = sub[asign == t]
                if not len(ev):
                    continue
                madre = ev.prev_shape.dropna().mode()
                madre = madre.iat[0] if len(madre) else None
                ks = ev[ev.prev_shape == madre].km_sale.median() if madre else np.nan
                kv = ev[ev.sig_shape == madre].km_vuelve.median() if madre else np.nan
                pasan = pd.Series(dtype=float)
                if madre and ks == ks:
                    hasta = kv if (kv == kv and kv > ks) else ks + 0.5
                    vm = V[(V.line == ln) & (V.shape_id == madre) & (V.km0 <= ks) & (V.km1 >= hasta)]
                    con = set(zip(ev.dia, ev.vehicle, ev.k_viaje))
                    vm = vm[np.array([x not in con for x in zip(vm.dia, vm.vehicle, vm.k)], dtype=bool)]
                    pasan = vm.groupby("dia").size()
                p = A.patron(ev, dias_linea.get(ln, []), coches_dia.loc[ln], pasan)
                p["coches_madre_%"] = coches_madre(ev, V, ln, madre)
                cub = max(np.nanmean(ev.cub_g2), np.nanmean(ev.cub_actual))
                sm = ev.sample(min(60, len(ev)), random_state=0)
                la = np.concatenate([np.asarray(x, float) for x in sm.lats])
                lo = np.concatenate([np.asarray(x, float) for x in sm.lons])
                of, ofc = cubre_oficial(ln, la, lo, cache_of)
                cla = np.array([c[0] * A.CELDA_FUERA for c in k])
                clo = np.array([c[1] * A.CELDA_FUERA for c in k])
                P = np.c_[cla, clo]
                Dm = A.dist_m(P[:, None, 0], P[:, None, 1], P[None, :, 0], P[None, :, 1])
                i, j = np.unravel_index(Dm.argmax(), Dm.shape)
                grupos_o = ev.grupo.value_counts()
                nl.append({"line": ln, "trazado": f"f{t}", "tipo": "fuera", "grupo_origen": int(grupos_o.index[0]),
                           "tramos": len(ev), "celdas": len(k), "lat": round(float(np.median(cla)), 5),
                           "lon": round(float(np.median(clo)), 5), "extremo_a": f"{cla[i]:.4f},{clo[i]:.4f}",
                           "extremo_b": f"{cla[j]:.4f},{clo[j]:.4f}", "largo_med_m": round(float(ev.len_m.median())),
                           "perp_max_med_m": round(float(ev.perp_max.median())), "madre": madre,
                           "km_sale": round(ks, 2) if ks == ks else None, "km_vuelve": round(kv, 2) if kv == kv else None,
                           "coches": ev.vehicle.nunique(), "cub_g2_%": round(100 * float(np.nanmean(ev.cub_g2)), 1),
                           "cub_actual_%": round(100 * float(np.nanmean(ev.cub_actual)), 1),
                           "escala": ("trazado" if ev.len_m.median() >= A.ESCALA_LEN_M or ev.perp_max.median() >= A.ESCALA_PERP_M
                                      else "variante_local"),
                           "oficial": of, "oficial_cubre_%": ofc, **p, "subclase": A.clase(p, bool(cub >= A.CUB_MIN)),
                           "_nucleo": nucleo_fino(ev), "_iv": intervalo(ks, kv), "_dias": set(ev.dia)})
                for r in ev.itertuples():
                    marca_f[r.Index] = len(nodos) + len(nl) - 1
            for r in sub[asign < 0].itertuples():
                marca_f[r.Index] = -1
        for g in corr[(corr.line == ln) & (corr.tipo == "fraccionado")].itertuples():
            ev = Ga[(Ga.line == ln) & (Ga.grupo == g.grupo)]
            row = T.loc[g.Index].to_dict()
            p = {k: row[k] for k in A.patron(ev, dias_linea.get(ln, []), coches_dia.loc[ln], pd.Series(dtype=float))}
            p["parte_del_servicio_%"] = row["parte_del_servicio_%"]
            p["convive_%"] = row["convive_%"]
            p["pasan_de_largo_por_dia"] = row["pasan_de_largo_por_dia"]
            mf = str(row["madre_fin"]).split(".")[0]
            p["coches_madre_%"] = coches_madre(ev, V, ln, mf)
            nl.append({"line": ln, "trazado": f"g{int(g.grupo)}", "tipo": "fraccionado", "grupo_origen": int(g.grupo),
                       "tramos": len(ev), "lat": row["lat"], "lon": row["lon"], "madre": mf, "km_sale": row["km_fin"],
                       "km_vuelve": row["L_madre_fin"], "coches": ev.vehicle.nunique(), "escala": "giro",
                       "oficial": row["oficial"], "oficial_d_m": row["oficial_d_m"], **p, "subclase": "correccion_trazado",
                       "_nucleo": None, "_iv": intervalo(row["km_fin"], row["L_madre_fin"]), "_dias": set(ev.dia)})
            for r in ev.itertuples():
                marca_g[r.Index] = len(nodos) + len(nl) - 1
        # alternativas
        rep = [i for i, n in enumerate(nl) if n["subclase"] in REPETIDAS and n["eventos"] >= MIN_EV and n["dias"] >= MIN_DIAS
               and n["coches"] >= MIN_COCHES and n["habiles"] >= A.HAB_MIN * n["habiles_linea"]
               and n["ev_por_habil_mediana"] >= 2 and n["escala"] in ("trazado", "giro")]
        ady = {i: set() for i in rep}
        for a in rep:
            for b in rep:
                if b <= a:
                    continue
                na, nb = nl[a], nl[b]
                if str(na["madre"]) != str(nb["madre"]) or solape(na["_iv"], nb["_iv"]) < SOLAPE_KM:
                    continue
                if na["_nucleo"] is not None and nb["_nucleo"] is not None:
                    if separados(na["_nucleo"], nb["_nucleo"]) < SEPARADO:
                        continue
                comun = len(na["_dias"] & nb["_dias"])
                if comun < MIN_DIAS or comun < CONVIVE * min(len(na["_dias"]), len(nb["_dias"])):
                    continue
                ady[a].add(b)
                ady[b].add(a)
        comp, cid = {}, 0
        for i in rep:
            if i in comp or not ady[i]:
                continue
            pila, comp[i] = [i], cid
            while pila:
                x = pila.pop()
                for y in ady[x]:
                    if y not in comp:
                        comp[y] = cid
                        pila.append(y)
            cid += 1
        for i, n in enumerate(nl):
            n["alternativas"] = ",".join(nl[j]["trazado"] for j in sorted(ady.get(i, ())))
            n["componente"] = comp.get(i, -1)
            parcial = n["subclase"] == "correccion_trazado" and n["coches_madre_%"] < FLOTA_PARCIAL
            n["flota_parcial"] = bool(parcial)
            if i in comp:
                n["decision"] = "subcargada_fraccionado" if n["tipo"] == "fraccionado" else "subcargada_ramal"
            elif parcial and i in rep:
                n["decision"] = "candidato"
            elif (i in rep and n["subclase"] == "esporadico" and n["parte_del_servicio_%"] < 100 * A.TODOS_MIN
                  and n["convive_%"] >= 80):
                n["decision"] = "candidato"   # esporádico solo por coches >= 70 %: la flota rota entre ramales
            else:
                n["decision"] = n["subclase"]
        nodos.extend(nl)
    N = pd.DataFrame(nodos)
    N.drop(columns=["_nucleo", "_iv", "_dias"]).to_csv(OUT / "trazados.csv", index=False)

    # ---------------- viajes
    VC = pd.read_parquet(DIAS.parent / "viajes_clase.parquet")
    VC["line"] = VC.line.astype(str)
    VC["clase0"] = VC.clase
    objetivo = VC.clase.eq("correccion_trazado")
    pos = pd.Series(np.arange(len(VC)), index=pd.MultiIndex.from_frame(VC[["dia", "line", "vehicle", "k"]]))
    nueva = {}

    def marcar(i, cl, motivo):
        if i is None or not objetivo.iat[i]:
            return
        act = nueva.get(i)
        if act is None or PRIOR[cl] < PRIOR[act[0]]:
            nueva[i] = (cl, motivo)

    def cl_motivo(nd, es_giro):
        if nd < 0:
            return "ruido", "fuera_variante_local"
        n = nodos[nd]
        d = n["decision"]
        mot = "giro" if es_giro else "fuera_" + ("trazado" if n["escala"] == "trazado" else "variante_local")
        return d, mot

    for ix, nd in marca_g.items():
        r = Ga.loc[ix]
        cl, mot = cl_motivo(nd, True)
        for k in (r.k, r.k + 1):
            marcar(pos.get((r.dia, r.line, r.vehicle, k)), cl, mot)
    VCi = VC.reset_index()
    by = {k: g for k, g in VCi.groupby(["dia", "line", "vehicle"])}
    for ix, nd in marca_f.items():
        r = F.loc[ix]
        g = by.get((r.dia, r.line, r.vehicle))
        if g is None:
            continue
        m = ((g.t0 <= r.tb) & (g.t1 >= r.ta)) | ((g.t1 <= r.ta) & (r.ta - g.t1 <= 600)) | ((g.t0 >= r.tb) & (g.t0 - r.tb <= 600))
        cl, mot = cl_motivo(nd, False)
        for i in g[m]["index"]:
            marcar(int(i), cl, mot)
    for i, (cl, mot) in nueva.items():
        VC.iat[i, VC.columns.get_loc("clase")] = cl
        VC.iat[i, VC.columns.get_loc("motivo")] = mot
    VC.to_parquet(DIAS.parent / "viajes_clase_reclas.parquet", index=False)
    print("viajes correccion antes", int(objetivo.sum()), "reclasificados", len(nueva))

    # ---------------- tabla por línea
    cat = VC.clase.map(CAT).fillna("encaja")
    cat = cat.where(VC.clase.ne(""), "encaja")
    lab = np.where(cat.eq("candidato"), np.select([VC.motivo.eq("giro"), VC.motivo.eq("fuera_trazado")],
                                                  ["fraccionado", "ramal_efectivo"], "variante_local"), cat)
    cols = ["fraccionado", "ramal_efectivo", "variante_local", "ramal_subcargada", "correccion_trazado", "cambio_recorrido",
            "desvio_feria", "ruido_otros"]
    tab = pd.crosstab(VC.line, lab)
    for c in ["encaja"] + cols:
        if c not in tab:
            tab[c] = 0
    tab["viajes"] = tab[["encaja"] + cols].sum(1)
    out = pd.DataFrame({"viajes": tab.viajes})
    out["no_encaja_%"] = (100 * (tab.viajes - tab.encaja) / tab.viajes).round(2)
    for c in cols:
        out[f"{c}_%"] = (100 * tab[c] / tab.viajes).round(2)
    out = out.sort_values("no_encaja_%", ascending=False)
    out.index.name = "line"
    out.to_csv(OUT / "por_linea.csv")
    tot = tab.sum()
    print("total", int(tot.viajes), {c: round(100 * tot[c] / tot.viajes, 2) for c in ["encaja"] + cols})
    mac = out[[f"{c}_%" for c in cols] + ["no_encaja_%"]].mean().round(2)
    print("macro", mac.to_dict())

    # ---------------- resumen por línea de la reclasificación
    VC["cat0"] = VC.clase0.map(A.CAT)
    sel = VC[objetivo]
    lab1 = pd.Series(np.where(sel.clase.map(CAT).eq("candidato"), "candidato_cadena", sel.clase.map(CAT).fillna("correccion_trazado")),
                     index=sel.index)
    R = pd.crosstab(sel.line, lab1)
    R = (100 * R.div(tab.viajes.reindex(R.index), axis=0)).round(2)
    R.insert(0, "correccion_antes_%", R.sum(1).round(2))
    nt = N.groupby("line").agg(trazados=("trazado", "size"),
                               subcargada=("decision", lambda s: int(s.str.startswith("subcargada").sum())),
                               correccion=("decision", lambda s: int(s.eq("correccion_trazado").sum())),
                               cambio=("decision", lambda s: int(s.isin(["cambio_temporal", "cambio_set"]).sum())))
    R = R.join(nt)
    R["categoria_linea"] = np.where(R.subcargada > 0, "b_subcargada", np.where(R.correccion > 0, "a_correccion", "otra"))
    R.sort_values("correccion_antes_%", ascending=False).to_csv(OUT / "reclasificacion_lineas.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 200):
        print(R.sort_values("correccion_antes_%", ascending=False).to_string())
        N = N[N.decision.str.startswith("subcargada") | N.decision.eq("candidato")
              | (N.line.isin(["177", "159", "193", "79", "70", "133"]) & N.tramos.ge(MIN_EV))]
        print(N[["line", "trazado", "tipo", "tramos", "dias", "coches", "coches_%_mediana", "parte_del_servicio_%", "madre",
                 "km_sale", "km_vuelve", "largo_med_m", "primer_dia", "aparece", "desaparece", "oficial", "oficial_cubre_%",
                 "subclase", "alternativas", "decision"]].to_string())


if __name__ == "__main__":
    sys.exit(main())
