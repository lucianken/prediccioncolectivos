"""Relevamiento de ramales faltantes, paso 2: giros y tramos fuera agrupados, clasificados por patrón temporal y por coches,
y reparto de los viajes que no encajan. Lee `data/ml/relevamiento/dias/` (de `extraer.py`); escribe `salidas/`.

Definiciones (umbrales en las constantes de abajo; INFORME.md §Método):
- Giro: fin de un viaje ex post seguido por el viaje siguiente del mismo coche que arranca a <= GIRO_D_M, dentro de
  GIRO_DT_S, sin hueco de pings > GIRO_HUECO_S en el medio, con el rumbo invertido (> GIRO_ANG grados entre el rumbo de los
  últimos ~300 m y el de los primeros ~300 m). Giro anticipado = a > LEJOS_M de los extremos de todos los recorridos de la
  línea (G1 + 34A).
- Tramo fuera: de `extraer.py` (>= 2 pings consecutivos a > 45 m de todos los recorridos, >= 200 m). Se agrupan solo los
  «fuertes» (>= FUERTE_LEN_M recorridos y >= FUERTE_PERP_M del recorrido más cercano) que no son garaje (antes del primer
  viaje o después del último del coche en el día) ni maniobra de cabecera (los dos extremos a <= 1 km de un extremo de
  recorrido). Escala del grupo: «trazado» (mediana >= ESCALA_LEN_M o perp >= ESCALA_PERP_M; ramal efectivo) o
  «variante_local» (calle paralela, rodeo corto).
- Grupo: celdas de CELDA_GIRO grados (giros) o CELDA_FUERA grados (tramos, rasterizados cada 100 m) con >= MIN_CELDA eventos
  en >= MIN_DIAS_CELDA días, unidas por vecindad (8 vecinos); cada evento va al grupo que contiene más de sus celdas.
- Parte del servicio (por día, mediana): eventos / (eventos + viajes del recorrido madre que ese día pasan el punto sin el
  evento). Coches afectados: coches con el evento / coches de la línea con viajes ese día.
- Clase del grupo, la primera que vale:
  1. cambio_set: tramo cubierto en promedio >= CUB_MIN por G2 o por el set actual (giro: a <= 400 m de un extremo de un
     recorrido OSM de G2 / actual que no está en G1 + 34A; los recorridos `propio_*` del set actual no cuentan: van en la
     columna en_capa_propia_actual).
  2. ruido: < MIN_EV eventos o < MIN_DIAS días.
  3. desvio_obra: >= VENTANA_MIN de los eventos en 3 días corridos, o mediana de coches afectados >= TODOS_MIN del día en
     <= 5 días.
  4. feria_recurrente: >= DOW_MIN de los eventos en un mismo día de la semana.
  5. cambio_temporal: aparece desde un día (>= 3 días con datos antes sin eventos) y está en >= 80 % de los días siguientes,
     o desaparece desde un día con el mismo criterio (desvío largo o cambio: el método no los distingue).
  6. cabecera: tramos fuera con todas sus celdas a <= 1 km de un extremo de recorrido (maniobras y playas).
  6b. correccion_trazado: parte del servicio >= TODOS_MIN en >= la mitad de los días de la línea (todos o casi todos los
     coches lo hacen siempre: el recorrido cargado no coincide con la calle en todo el período; set desactualizado de antes
     del período u OSM distinto de la calle, el método no lo distingue).
  7. candidato: en >= HAB_MIN de los días hábiles con datos, ningún día de la semana con > DOW_CAND de los eventos hábiles,
     mediana de coches afectados < TODOS_MIN, convive con viajes por el recorrido cargado en >= 80 % de sus días, y >= 2
     eventos por día hábil (mediana sobre los días en que aparece).
  8. esporadico: el resto (se repite pero no cumple 7).
  python -m experiments.fraccionados.relevamiento.analizar
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.fraccionados.relevamiento.extraer import OUT as DIAS, SETS, dist_m

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "salidas"
GIRO_D_M, GIRO_DT_S, GIRO_HUECO_S, GIRO_ANG = 800.0, 2700.0, 600.0, 120.0
LEJOS_M = 1000.0
CELDA_GIRO, CELDA_FUERA = 0.004, 0.0025
MIN_CELDA = 3
MIN_DIAS_CELDA = 3
FUERTE_LEN_M, FUERTE_PERP_M = 500.0, 150.0
ESCALA_LEN_M, ESCALA_PERP_M = 2000.0, 500.0  # grupo fuera de escala «trazado» (ramal); el resto, «variante_local»   # tramo fuera «fuerte»: el resto (calle paralela, GPS) no se agrupa
CUB_MIN = 0.6
MIN_EV, MIN_DIAS = 10, 3
VENTANA_MIN, TODOS_MIN, DOW_MIN, DOW_CAND, HAB_MIN = 0.7, 0.7, 0.6, 0.4, 0.5
MIN_N = 3
FERIADOS = {"2026-10-12"}
TZ = 3 * 3600


def tipo_dia(d: str) -> str:
    wd = pd.Timestamp(d).dayofweek
    return "domingo/feriado" if d in FERIADOS or wd == 6 else ("sabado" if wd == 5 else "habil")


def cargar():
    dias = sorted(f.name.split("_")[0] for f in DIAS.glob("*_viajes.parquet"))   # día completo: viajes se escribe último

    def lee(suf):
        return pd.concat([pd.read_parquet(DIAS / f"{d}_{suf}.parquet") for d in dias], ignore_index=True)
    V, F, C = lee("viajes"), lee("fuera"), lee("coches")
    V = V[V.n >= MIN_N].reset_index(drop=True)
    for X in (V, F, C):
        X["line"] = X["line"].astype(str)
    return V, F, C


def extremos(conj: str) -> dict:
    """{línea: {shape_id: (lat0, lon0, lat1, lon1)}}"""
    out = {}
    for f in SETS[conj].glob("*.json"):
        if not f.stem.isdigit():
            continue
        rs = json.loads(f.read_text(encoding="utf-8")).get("ramales", [])
        out[f.stem] = {str(r["shapeId"]): (*r["points"][0], *r["points"][-1]) for r in rs if r.get("points")}
    return out


def d_extremo(la, lo, ext: dict) -> np.ndarray:
    if not ext:
        return np.full(len(la), np.inf)
    E = np.array([[a, b] for v in ext.values() for a, b in ((v[0], v[1]), (v[2], v[3]))])
    return np.min(dist_m(np.asarray(la)[:, None], np.asarray(lo)[:, None], E[None, :, 0], E[None, :, 1]), 1)


def ang(a, b):
    d = np.abs((np.asarray(a) - np.asarray(b) + 180) % 360 - 180)
    return d


# ------------------------------------------------------------------ eventos
def giros(V: pd.DataFrame, EXT: dict) -> pd.DataFrame:
    g = V[V.sig_shape.notna() & (V.sig_d_m <= GIRO_D_M) & (V.sig_dt_s <= GIRO_DT_S) & (V.sig_hueco_max_s <= GIRO_HUECO_S)
          & (ang(V.rumbo_fin, V.sig_rumbo_ini) > GIRO_ANG)].copy()
    sig = V.set_index(["dia", "line", "vehicle", "k"])
    key = list(zip(g.dia, g.line, g.vehicle, g.k + 1))
    nx = sig.reindex(key)
    g["sig_km0"] = nx.km0.to_numpy()
    g["sig_L"] = nx.L_km.to_numpy()
    g["sig_t1"] = nx.t1.to_numpy()
    g["lat"], g["lon"] = g.lat1, g.lon1
    dd = np.full(len(g), np.inf)
    for ln, ix in g.groupby("line").groups.items():
        dd[g.index.get_indexer(ix)] = d_extremo(g.loc[ix, "lat"], g.loc[ix, "lon"], EXT["g1p"].get(ln, {}))
    g["d_extremo_m"] = dd
    return g


def nuevos_extremos(EXT) -> dict:
    """Extremos de recorridos de G2 / actual que no están en G1 + 34A (por shape_id)."""
    out = {}
    for ln in set(EXT["g2"]) | set(EXT["actual"]):
        base = EXT["g1p"].get(ln, {})
        e = {}
        for c in ("g2", "actual"):
            for s, v in EXT[c].get(ln, {}).items():
                if s.startswith("propio_"):   # la capa propia no es un set OSM posterior: va aparte (en_capa_propia)
                    continue
                if s not in base or base[s] != v:
                    e[f"{c}:{s}"] = v
        out[ln] = e
    return out


def celdas_puntos(lats, lons, paso=100.0):
    la, lo = np.asarray(lats, float), np.asarray(lons, float)
    if len(la) < 2:
        return la, lo
    d = np.r_[0, np.cumsum(dist_m(la[:-1], lo[:-1], la[1:], lo[1:]))]
    s = np.arange(0, d[-1] + 1e-9, paso)
    return np.interp(s, d, la), np.interp(s, d, lo)


def agrupar(cel_ev: list[set], dias_ev) -> tuple[np.ndarray, dict]:
    """cel_ev[i] = celdas del evento i, dias_ev[i] su día. Celda activa: >= MIN_CELDA eventos en >= MIN_DIAS_CELDA días
    distintos. Devuelve grupo por evento (-1 sin grupo) y {grupo: celdas}."""
    cnt, dd = {}, {}
    for cs, d in zip(cel_ev, dias_ev):
        for c in cs:
            cnt[c] = cnt.get(c, 0) + 1
            dd.setdefault(c, set()).add(d)
    hot = {c for c, n in cnt.items() if n >= MIN_CELDA and len(dd[c]) >= MIN_DIAS_CELDA}
    comp, gid = {}, 0
    for c in sorted(hot, key=lambda c: -cnt[c]):
        if c in comp:
            continue
        pila = [c]
        comp[c] = gid
        while pila:
            x = pila.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    y = (x[0] + dx, x[1] + dy)
                    if y in hot and y not in comp:
                        comp[y] = gid
                        pila.append(y)
        gid += 1
    asign = np.full(len(cel_ev), -1)
    for i, cs in enumerate(cel_ev):
        gs = [comp[c] for c in cs if c in comp]
        if gs:
            asign[i] = max(set(gs), key=gs.count)
    grupos = {}
    for c, g in comp.items():
        grupos.setdefault(g, set()).add(c)
    return asign, grupos


# ------------------------------------------------------------------ clasificación temporal
def patron(ev: pd.DataFrame, dias_linea: list[str], coches_dia: pd.Series, pasan_dia: pd.Series) -> dict:
    """ev: eventos del grupo con columnas dia, vehicle, hora. dias_linea: días con datos de la línea (ordenados)."""
    por_dia = ev.groupby("dia").size()
    presentes = sorted(por_dia.index)
    n = len(ev)
    todos = sorted(dias_linea)
    hab = [d for d in todos if tipo_dia(d) == "habil"]
    hab_pres = [d for d in presentes if tipo_dia(d) == "habil"]
    # ventana de 3 días corridos
    fechas = pd.to_datetime(pd.Series(presentes))
    v3 = max((por_dia[[p for p, f in zip(presentes, fechas) if 0 <= (f - f0).days <= 2]].sum() for f0 in fechas), default=0)
    dow = pd.to_datetime(ev.dia).dt.dayofweek
    dow_sh = dow.value_counts(normalize=True)
    evh = ev[ev.dia.isin(hab)]
    dowh = pd.to_datetime(evh.dia).dt.dayofweek.value_counts(normalize=True) if len(evh) else pd.Series(dtype=float)
    veh = ev.groupby("dia").vehicle.nunique()
    sh_veh = (veh / coches_dia.reindex(veh.index)).median() if len(veh) else np.nan
    # aparición / desaparición
    on = off = False
    if presentes:
        i0 = todos.index(presentes[0])
        i1 = todos.index(presentes[-1])
        desp = todos[i0:]
        ant = todos[:i1 + 1]
        on = i0 >= 3 and np.mean([d in por_dia.index for d in desp]) >= 0.8
        off = (len(todos) - 1 - i1) >= 3 and np.mean([d in por_dia.index for d in ant]) >= 0.8
    ev_hab = por_dia.reindex(hab_pres)
    pas = pasan_dia.reindex(presentes).fillna(0)
    share = (por_dia.reindex(presentes) / (por_dia.reindex(presentes) + pas)).median() if presentes else np.nan
    tipos = {t: [d for d in todos if tipo_dia(d) == t] for t in ("habil", "sabado", "domingo/feriado")}
    return {"eventos": n, "dias": len(presentes), "dias_linea": len(todos), "habiles": len(hab_pres), "habiles_linea": len(hab),
            "ventana3_%": round(100 * v3 / n, 1) if n else 0, "dow_max_%": round(100 * dow_sh.max(), 1) if n else 0,
            "dow_max": int(dow_sh.idxmax()) if n else -1, "dow_hab_max_%": round(100 * dowh.max(), 1) if len(dowh) else 0,
            "coches_%_mediana": round(100 * sh_veh, 1) if sh_veh == sh_veh else np.nan,
            "convive_%": round(100 * float((pas > 0).mean()), 1) if presentes else 0,
            "pasan_de_largo_por_dia": round(float(pas.mean()), 1) if presentes else 0,
            "parte_del_servicio_%": round(100 * float(share), 1) if share == share else np.nan,
            "ev_por_habil_mediana": float(ev_hab.median()) if len(ev_hab) else 0.0,
            "aparece": on, "desaparece": off, "primer_dia": presentes[0] if presentes else "",
            "ultimo_dia": presentes[-1] if presentes else "",
            **{f"por_dia_{t.split('/')[0]}": round(por_dia.reindex(ds).fillna(0).mean(), 1) if ds else np.nan
               for t, ds in tipos.items()},
            "hora_p10": float(np.percentile(ev.hora, 10)) if n else np.nan,
            "hora_p50": float(np.percentile(ev.hora, 50)) if n else np.nan,
            "hora_p90": float(np.percentile(ev.hora, 90)) if n else np.nan,
            "dias_lista": ",".join(d[5:] for d in presentes)}


def clase(p: dict, cubierto: bool, cabecera: bool = False) -> str:
    if cubierto:
        return "cambio_set"
    if p["eventos"] < MIN_EV or p["dias"] < MIN_DIAS:
        return "ruido"
    if p["ventana3_%"] >= 100 * VENTANA_MIN or (p["coches_%_mediana"] >= 100 * TODOS_MIN and p["dias"] <= 5):
        return "desvio_obra"
    if p["dow_max_%"] >= 100 * DOW_MIN:
        return "feria_recurrente"
    if p["aparece"] or p["desaparece"]:
        return "cambio_temporal"
    if cabecera:
        return "cabecera"
    if p["parte_del_servicio_%"] >= 100 * TODOS_MIN and p["dias"] >= 0.5 * p["dias_linea"]:
        return "correccion_trazado"
    if (p["habiles"] >= HAB_MIN * p["habiles_linea"] and p["dow_hab_max_%"] <= 100 * DOW_CAND
            and p["coches_%_mediana"] < 100 * TODOS_MIN and p["convive_%"] >= 80 and p["ev_por_habil_mediana"] >= 2):
        return "candidato"
    return "esporadico"


# ------------------------------------------------------------------ evidencia oficial y coincidencia entre líneas
FUENTES = AQUI.parents[3] / "arreglar OSM/fuentes_oficiales"


def oficiales(ln: str) -> list:
    fs = sorted((FUENTES / ln).glob("GCBA_shape_epok_geojson_*.json"))
    out = []
    if not fs:
        return out
    for f in json.loads(fs[-1].read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        cs = g["coordinates"] if g["type"] == "LineString" else [c for parte in g["coordinates"] for c in parte]
        ll = np.array(cs, float)[:, ::-1]
        if len(ll) >= 2:
            out.append((f["properties"].get("l_r_s"), f["properties"].get("modalidad"), ll))
    return out


def evidencia(T: pd.DataFrame, F: pd.DataFrame) -> pd.DataFrame:
    """Columnas: oficial más cercano (extremo de un trazado GCBA para giros; trazado que cubre los tramos para fuera) y
    cantidad de otras líneas con un grupo del mismo tipo (>= 50 eventos) a <= 500 m."""
    from red.geometria import ShapeIndex
    T = T.copy()
    T["oficial"] = None
    T["oficial_d_m"] = np.nan
    T["oficial_cubre_%"] = np.nan
    for ln, ix in T.groupby("line").groups.items():
        of = oficiales(ln)
        if not of:
            continue
        E = [(n, m, ll[k]) for n, m, ll in of for k in (0, -1)]
        sidx = {n: ShapeIndex([tuple(p) for p in ll], fast=True) for n, _, ll in of}
        for i in ix:
            r = T.loc[i]
            if r.tipo == "fraccionado":
                d = [float(dist_m(r.lat, r.lon, e[2][0], e[2][1])) for e in E]
                j = int(np.argmin(d))
                T.at[i, "oficial"] = f"{E[j][0]} ({E[j][1]})"
                T.at[i, "oficial_d_m"] = round(d[j])
            else:
                sub = F[(F.line == ln) & (F.grupo == r.grupo)]
                sub = sub.sample(min(60, len(sub)), random_state=0)
                la = np.concatenate([np.asarray(x, float) for x in sub.lats]) if len(sub) else np.array([])
                lo = np.concatenate([np.asarray(x, float) for x in sub.lons]) if len(sub) else np.array([])
                if not len(la):
                    continue
                cub = {n: float((q.project_many(la, lo)[1] <= TOL_OF).mean()) for n, q in sidx.items()}
                n = max(cub, key=cub.get)
                T.at[i, "oficial"] = f"{n} ({dict((a, b) for a, b, _ in of)[n]})"
                T.at[i, "oficial_cubre_%"] = round(100 * cub[n], 1)
    big = T[T.eventos >= 50]
    T["otras_lineas_500m"] = 0
    for i in big.index:
        r = T.loc[i]
        o = big[(big.tipo == r.tipo) & (big.line != r.line)]
        d = dist_m(r.lat, r.lon, o.lat.to_numpy(), o.lon.to_numpy())
        T.at[i, "otras_lineas_500m"] = int(o.line[d <= 500].nunique())
    return T


TOL_OF = 60.0   # tolerancia contra el trazado oficial (el GeoJSON tiene pocos vértices)


# ------------------------------------------------------------------ main
def main():
    OUT.mkdir(exist_ok=True)
    V, F, C = cargar()
    EXT = {c: extremos(c) for c in SETS}
    NUEVOS = nuevos_extremos(EXT)
    C = C[C.viajes > 0]
    coches_dia = C.groupby(["line", "dia"]).vehicle.nunique()
    dias_linea = C.groupby("line").dia.apply(lambda s: sorted(set(s))).to_dict()
    V["hora"] = ((V.t1 - TZ) % 86400) // 3600

    # ---------------- giros anticipados
    G = giros(V, EXT)
    G["anticipado"] = G.d_extremo_m > LEJOS_M
    G.to_parquet(DIAS.parent / "giros.parquet", index=False)
    Ga = G[G.anticipado].reset_index(drop=True)
    filas_g = []
    Ga["grupo"] = -1
    for ln, ix in Ga.groupby("line").groups.items():
        sub = Ga.loc[ix]
        cel = [{(int(round(a / CELDA_GIRO)), int(round(b / CELDA_GIRO)))} for a, b in zip(sub.lat, sub.lon)]
        asign, grupos = agrupar(cel, sub.dia.tolist())
        Ga.loc[ix, "grupo"] = asign
        for gid in grupos:
            ev = sub[asign == gid]
            if not len(ev):
                continue
            # convive: ese día hay viajes del recorrido del viaje que termina que pasan el km del giro y siguen > 1 km
            madre = ev.shape_id.mode().iat[0]
            kmg = ev[ev.shape_id == madre].km1.median()
            vm = V[(V.line == ln) & (V.shape_id == madre) & (V.km0 <= kmg) & (V.km1 >= kmg + 1.0)]
            p = patron(ev, dias_linea.get(ln, []), coches_dia.loc[ln], vm.groupby("dia").size())
            la, lo = float(ev.lat.median()), float(ev.lon.median())
            dn = d_extremo([la], [lo], NUEVOS.get(ln, {}))[0]
            dp = d_extremo([la], [lo], {k: v for k, v in EXT["actual"].get(ln, {}).items()
                                        if k.startswith("propio_") and k not in EXT["g1p"].get(ln, {})})[0]
            madre2 = ev.sig_shape.mode().iat[0]
            filas_g.append({"line": ln, "grupo": int(gid), "tipo": "fraccionado", "lat": round(la, 5), "lon": round(lo, 5),
                            "d_extremo_m": round(float(ev.d_extremo_m.median())), "madre_fin": madre,
                            "madre_fin_%": round(100 * (ev.shape_id == madre).mean()), "km_fin": round(kmg, 2),
                            "L_madre_fin": round(float(ev[ev.shape_id == madre].L_km.median()), 2),
                            "madre_ini": madre2, "km_ini": round(float(ev[ev.sig_shape == madre2].sig_km0.median()), 2),
                            "L_madre_ini": round(float(ev[ev.sig_shape == madre2].sig_L.median()), 2),
                            "coches": ev.vehicle.nunique(),
                            "d_extremo_set_posterior_m": round(dn) if np.isfinite(dn) else None,
                            "en_capa_propia_actual": bool(np.isfinite(dp) and dp <= 400),
                            **p, "clase": clase(p, bool(np.isfinite(dn) and dn <= 400))})
    TG = pd.DataFrame(filas_g)
    Ga.to_parquet(DIAS.parent / "giros_anticipados.parquet", index=False)

    # ---------------- tramos fuera
    F = F.reset_index(drop=True)
    F["hora"] = ((F.ta - TZ) % 86400) // 3600
    F["garaje"] = F.antes_primer_viaje | F.despues_ultimo_viaje
    da = np.full(len(F), np.inf)
    db = np.full(len(F), np.inf)
    for ln, ix in F.groupby("line").groups.items():
        ii = F.index.get_indexer(ix)
        ext = EXT["g1p"].get(ln, {})
        da[ii] = d_extremo(F.loc[ix, "lat_a"], F.loc[ix, "lon_a"], ext)
        db[ii] = d_extremo(F.loc[ix, "lat_b"], F.loc[ix, "lon_b"], ext)
    F["cabecera"] = (da <= 1000) & (db <= 1000)
    F["fuerte"] = (F.len_m >= FUERTE_LEN_M) & (F.perp_max >= FUERTE_PERP_M)
    F["excluido"] = F.garaje | F.cabecera | ~F.fuerte
    # viaje que contiene el inicio del tramo (k), si hay
    F["_i"] = np.arange(len(F))
    M = pd.merge_asof(F[["_i", "dia", "line", "vehicle", "ta"]].sort_values("ta"),
                      V[["dia", "line", "vehicle", "t0", "t1", "k"]].sort_values("t0"),
                      left_on="ta", right_on="t0", by=["dia", "line", "vehicle"], direction="backward")
    M = M[M.ta <= M.t1]
    kv_ = np.full(len(F), -1)
    kv_[M._i.to_numpy()] = M.k.to_numpy()
    F["k_viaje"] = kv_
    F["grupo"] = -1
    filas_f = []
    for ln, ix in F[~F.excluido].groupby("line").groups.items():
        sub = F.loc[ix]
        cel = []
        for a, b in zip(sub.lats, sub.lons):
            pa, pb = celdas_puntos(a, b)
            cel.append({(int(round(x / CELDA_FUERA)), int(round(y / CELDA_FUERA))) for x, y in zip(pa, pb)})
        asign, grupos = agrupar(cel, sub.dia.tolist())
        F.loc[ix, "grupo"] = asign
        ext = EXT["g1p"].get(ln, {})
        for gid, cs in grupos.items():
            ev = sub[asign == gid]
            if not len(ev):
                continue
            cla = np.array([c[0] * CELDA_FUERA for c in cs])
            clo = np.array([c[1] * CELDA_FUERA for c in cs])
            cab = bool((d_extremo(cla, clo, ext) <= 1000).all())
            madre = ev.prev_shape.dropna().mode()
            madre = madre.iat[0] if len(madre) else None
            ks = ev[ev.prev_shape == madre].km_sale.median() if madre else np.nan
            kv = ev[ev.sig_shape == madre].km_vuelve.median() if madre else np.nan
            pasan = pd.Series(dtype=float)
            if madre and ks == ks:
                hasta = kv if (kv == kv and kv > ks) else ks + 0.5
                vm = V[(V.line == ln) & (V.shape_id == madre) & (V.km0 <= ks) & (V.km1 >= hasta)]
                con = set(zip(ev.dia, ev.vehicle, ev.k_viaje))
                vm = vm[np.array([t not in con for t in zip(vm.dia, vm.vehicle, vm.k)], dtype=bool)]
                pasan = vm.groupby("dia").size()
            p = patron(ev, dias_linea.get(ln, []), coches_dia.loc[ln], pasan)
            cub = max(np.nanmean(ev.cub_g2), np.nanmean(ev.cub_actual)) if len(ev) else 0
            # extremos del corredor: celdas más alejadas entre sí
            P = np.c_[cla, clo]
            if len(P) > 1:
                Dm = dist_m(P[:, None, 0], P[:, None, 1], P[None, :, 0], P[None, :, 1])
                i, j = np.unravel_index(Dm.argmax(), Dm.shape)
            else:
                i = j = 0
            filas_f.append({"line": ln, "grupo": int(gid), "tipo": "fuera", "lat": round(float(np.median(cla)), 5),
                            "lon": round(float(np.median(clo)), 5), "extremo_a": f"{cla[i]:.4f},{clo[i]:.4f}",
                            "extremo_b": f"{cla[j]:.4f},{clo[j]:.4f}", "celdas": len(cs),
                            "largo_med_m": round(float(ev.len_m.median())), "perp_max_med_m": round(float(ev.perp_max.median())),
                            "madre": madre, "km_sale": round(ks, 2) if ks == ks else None,
                            "km_vuelve": round(kv, 2) if kv == kv else None, "en_viaje_%": round(100 * ev.en_viaje.notna().mean()),
                            "coches": ev.vehicle.nunique(), "cub_g2_%": round(100 * float(np.nanmean(ev.cub_g2)), 1),
                            "cub_actual_%": round(100 * float(np.nanmean(ev.cub_actual)), 1), "cabecera": cab,
                            "escala": ("trazado" if ev.len_m.median() >= ESCALA_LEN_M or ev.perp_max.median() >= ESCALA_PERP_M
                                       else "variante_local"),
                            **p, "clase": clase(p, bool(cub >= CUB_MIN), cab)})
    TF = pd.DataFrame(filas_f)
    F.drop(columns=["lats", "lons"]).to_parquet(DIAS.parent / "fuera_grupos.parquet", index=False)

    T = pd.concat([TG, TF], ignore_index=True)
    T = evidencia(T, F)
    T.to_csv(OUT / "grupos.csv", index=False)

    # ---------------- reparto de viajes que no encajan
    V["clase"] = ""
    V["motivo"] = ""
    clase_g = {(r.line, r.grupo): r.clase for r in TG.itertuples()}
    clase_f = {(r.line, r.grupo): r.clase for r in TF.itertuples()}
    escala_f = {(r.line, r.grupo): r.escala for r in TF.itertuples()}
    key = V.set_index(["dia", "line", "vehicle", "k"]).index
    pos = pd.Series(np.arange(len(V)), index=key)

    def marcar(dia, ln, veh, k, cl, motivo, prioridad):
        i = pos.get((dia, ln, veh, k))
        if i is None:
            return
        actual = V.at[i, "clase"]
        if not actual or PRIOR[cl] < PRIOR[actual]:
            V.at[i, "clase"] = cl
            V.at[i, "motivo"] = motivo

    for r in Ga.itertuples():
        cl = clase_g.get((r.line, r.grupo), "ruido") if r.grupo >= 0 else "ruido"
        marcar(r.dia, r.line, r.vehicle, r.k, cl, "giro", 0)
        marcar(r.dia, r.line, r.vehicle, r.k + 1, cl, "giro", 0)
    # tramo fuera: el viaje que lo contiene, el anterior (termina <= 10 min antes) y el siguiente (empieza <= 10 min después)
    Vi = V.reset_index()
    by = {k: g for k, g in Vi.groupby(["dia", "line", "vehicle"])}
    for r in F[~F.excluido].itertuples():
        cl = clase_f.get((r.line, r.grupo), "ruido") if r.grupo >= 0 else "ruido"
        g = by.get((r.dia, r.line, r.vehicle))
        if g is None:
            continue
        m = ((g.t0 <= r.tb) & (g.t1 >= r.ta)) | ((g.t1 <= r.ta) & (r.ta - g.t1 <= 600)) | ((g.t0 >= r.tb) & (g.t0 - r.tb <= 600))
        for k in g[m].k:
            marcar(r.dia, r.line, r.vehicle, k, cl, "fuera_" + escala_f.get((r.line, r.grupo), "variante_local"), 0)
    # mal ajuste sin evento agrupado
    mal = (V.clase == "") & ((V.shape_id == "") | (V.frac_compat < 0.8))
    V.loc[mal, "clase"] = "ruido"
    V.loc[mal, "motivo"] = "mal_ajuste"
    V[["dia", "line", "vehicle", "k", "t0", "t1", "shape_id", "clase", "motivo"]].to_parquet(DIAS.parent / "viajes_clase.parquet",
                                                                                           index=False)
    cat = V.clase.map(CAT).fillna("encaja")
    lab = np.where(cat.eq("candidato"), np.select([V.motivo.eq("giro"), V.motivo.eq("fuera_trazado")],
                                                  ["fraccionado", "ramal_efectivo"], "variante_local"), cat)
    tab = pd.crosstab(V.line, lab)
    for c in ("encaja", "fraccionado", "ramal_efectivo", "variante_local", "correccion_trazado", "cambio_recorrido",
              "desvio_feria", "ruido_otros"):
        if c not in tab:
            tab[c] = 0
    tab["viajes"] = tab.sum(1)
    out = pd.DataFrame({"viajes": tab.viajes})
    out["no_encaja_%"] = (100 * (tab.viajes - tab.encaja) / tab.viajes).round(2)
    for c in ("fraccionado", "ramal_efectivo", "variante_local", "correccion_trazado", "cambio_recorrido", "desvio_feria",
              "ruido_otros"):
        out[f"{c}_%"] = (100 * tab[c] / tab.viajes).round(2)
    out = out.sort_values("no_encaja_%", ascending=False)
    out.to_csv(OUT / "por_linea.csv")
    tot = tab.sum()
    print("total viajes", int(tot.viajes), {c: round(100 * tot[c] / tot.viajes, 2) for c in tab.columns if c != "viajes"})
    print(T.groupby(["tipo", "clase"]).size())
    return V, G, F, T


PRIOR = {"candidato": 0, "correccion_trazado": 1, "cambio_set": 1, "cambio_temporal": 2, "desvio_obra": 3,
         "feria_recurrente": 4, "cabecera": 5, "esporadico": 6, "ruido": 7}
CAT = {"candidato": "candidato", "correccion_trazado": "correccion_trazado", "cambio_set": "cambio_recorrido", "cambio_temporal": "cambio_recorrido",
       "desvio_obra": "desvio_feria", "feria_recurrente": "desvio_feria", "cabecera": "ruido_otros",
       "esporadico": "ruido_otros", "ruido": "ruido_otros"}


if __name__ == "__main__":
    main()
