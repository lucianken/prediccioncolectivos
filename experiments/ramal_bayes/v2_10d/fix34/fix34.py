"""La 34 con el 34A en las tablas de datos de F2 (sin re-ajustar los parametros globales). Ver INFORME.md.

Los modelos de `../../v2` (ajuste.json: ruido, tau, T por grupo, pi, pesos de F2-ml) quedan fijos. De la 34 se recalculan con
los recorridos g1p (G1 + 34A), sobre los mismos 14 dias fit de ajuste.json re-segmentados (`fit.ps1`):
- freq: viajes ex post por recorrido (geo2 + geo3, g1p) en los dias fit;
- prior causal token (etapa 1): salidas de cabecera y ramal revelado con la geometria g1p (`causal/eventos.py: detect, reveal`),
  etiqueta = recorrido ex post g1p del viaje que arranca en esa cabecera; tablas de `causal/modelo.py: run_group` entrenadas en
  los dias fit (TRAIN de la etapa 1), aplicadas a fit (dentro de muestra, como el original) y a los 10 dias de medicion;
- memoria del viaje anterior: tablas por cabecera con las salidas de los dias fit extraidas con g1p (`v2/extraer.procesar_linea`);
- descriptores de F2-mlb de la 34 (etapa 0 sobre el export g1p, entropia de freq y fuerza de la memoria de las tablas nuevas).
Luego: features en vivo de la 34 en los 10 dias (cache g1p de v2_10d, candidatos v0 de v2_10d/grab), pF con los modelos de
`../../v2` y las tablas nuevas de la 34, y la vara de `../vara.py` solo para la 34 (los mismos remuestreos que la corrida de 10 dias).
Pasos (cada uno salta lo hecho):
  python -m experiments.ramal_bayes.v2_10d.fix34.fix34 eventos | token | freq | extraer | verificar | aplicar | vara
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
DATA = ROOT / "data/ml/ramal_bayes/v2_10d/fix34"
CACHE_FIT = DATA / "cache"
CACHE_MED = ROOT / "data/ml/cache_dias"
GRAB_FIT = DATA / "grab_fit"
GRAB_MED = ROOT / "data/ml/ramal_bayes/v2_10d/grab"
E1 = ROOT / "data/ml/replay/metricas_v2/e1_g1p_10d"
FEAT_10D = ROOT / "data/ml/ramal_bayes/v2_10d/feat"
PF_10D = ROOT / "data/ml/ramal_bayes/v2_10d/pF"
SUMAS_10D = ROOT / "data/ml/ramal_bayes/v2_10d/sumas_todo.parquet"
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1_g1p/lines"
SHAPES = ROOT / "data/ml/recorridos/g1_mas_propios/line_shapes"
ETAPA1 = DATA / "etapa1"
FEAT = DATA / "feat"
PF = DATA / "pF"
E1_34 = DATA / "e1_34"
FREQ = DATA / "freq34.json"
LN = "34"
AJUSTE = ROOT / "experiments/ramal_bayes/v2/salidas/ajuste.json"
_aj = json.load(open(AJUSTE, encoding="utf8"))
FIT = _aj["dias_fit_train"] + _aj["dias_fit_valid"]
MED = ["2026-09-15", "2026-09-16", "2026-10-08", "2026-10-09", "2026-10-05", "2026-10-07", "2026-09-19", "2026-10-10",
       "2026-10-04", "2026-10-12"]
CAUSAL = ROOT / "experiments/prior_ramal_cabecera/causal"


def _mod(nombre, path):
    sys.path.insert(0, str(path.parent)); sys.path.insert(0, str(path.parent.parent))
    spec = importlib.util.spec_from_file_location(nombre, path)
    m = importlib.util.module_from_spec(spec); sys.modules[nombre] = m; spec.loader.exec_module(m)
    return m


def EVm():
    """causal/eventos.py con la geometria g1p."""
    m = _mod("eventos", CAUSAL / "eventos.py")
    m.EXPORT = EXPORT
    return m


def vehs(day):
    from experiments.ramal_bayes.v2_10d import cache_dias
    cache = CACHE_FIT if day in FIT else CACHE_MED
    return cache_dias.cargar(day, [LN], "g1p", cache).get(LN, {})


# ---------------------------------------------------------------- etapa 1 (salidas, ramal revelado, etiqueta) con g1p
def _eventos_dia(day):
    f = ETAPA1 / "eventos" / f"{day}.eventos.parquet"
    if f.exists():
        return day, -1
    EV = EVm()
    g = EV.LineGeo(LN)
    sid2r, sid2o = dict(zip(g.sid, g.ramal)), dict(zip(g.sid, g.origin))
    rows = []
    for vid, v in vehs(day).items():
        if len(v.ts) < 2:
            continue
        ts = np.asarray(v.ts, float)
        xy = g.xy(v.lat, v.lon)
        ev = sorted(EV.detect(g, ts, xy), key=lambda e: e[1])
        for n, (o, i) in enumerate(ev):
            end_i = ev[n + 1][1] if n + 1 < len(ev) else len(ts)
            (rt, rr), (rta, rra) = EV.reveal(g, o, ts, xy, i, end_i)
            # etiqueta: ultimo viaje ex post (g1p) que arranca en [det - 900, det + 60] desde esa cabecera (como eventos.py)
            m = [sid for (a, b, sid) in v.trips if ts[i] - 900 <= a <= ts[i] + 60 and sid2o.get(str(sid)) == o]
            lab = sid2r.get(str(m[-1]), "") if m else ""
            rows.append(dict(day=day, line=LN, cab=o, vid=str(vid), det_ts=float(ts[i]),
                             reveal_ts=rt if rt is not None else np.nan, reveal_ramal=rr,
                             reveal_ts_all=rta if rta is not None else np.nan, reveal_ramal_all=rra, label=lab,
                             label_start_unknown=False))
    f.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(f)
    return day, len(rows)


def eventos():
    with ProcessPoolExecutor(6) as ex:
        for d, n in ex.map(_eventos_dia, FIT + MED):
            print("eventos", d, n, flush=True)


def token():
    if (ETAPA1 / "P_eventos.parquet").exists():
        return
    EV = EVm()
    MOD = _mod("modelo_causal", CAUSAL / "modelo.py")
    g = EV.LineGeo(LN)
    x = MOD.load_events(ETAPA1)
    meta, filas = {}, []
    for gk, gg in x.groupby("gkey", sort=False):
        ram = g.cab[gk.split("|", 1)[1]]["ramales"]
        _, m, r, row = MOD.run_group((gk, gg, ram, False))
        if m is None:
            print("omitido", gk, r, row, flush=True)
            continue
        meta[gk] = dict(ramales=ram, ntr=m["ntr"], nte=m["nte"])
        filas.append(row)
        print(gk, meta[gk], flush=True)
    pd.concat(filas, ignore_index=True).to_parquet(ETAPA1 / "P_eventos.parquet")
    json.dump(meta, open(ETAPA1 / "meta.json", "w"), indent=1, ensure_ascii=False)


def eventos_dia(day):
    """Como capa1/calcular.eventos_dia, con la etapa 1 de la 34 en g1p: {vid: [evento]}."""
    from experiments.ramal_bayes.capa1 import fuente_f as F
    meta = json.load(open(ETAPA1 / "meta.json", encoding="utf8"))
    e = pd.read_parquet(ETAPA1 / "eventos" / f"{day}.eventos.parquet")
    e["vid"] = e.vid.astype(str)
    e["gkey"] = e.line + "|" + e.cab
    e = e[e.gkey.isin(meta)]
    P = pd.read_parquet(ETAPA1 / "P_eventos.parquet")
    P = P[P.day == day]
    P["vid"] = P.vid.astype(str)
    cols = [f"P_token_{d}" for d in F.D_TOKEN]
    e = e.merge(P[["gkey", "vid", "det_ts"] + cols].drop_duplicates(["gkey", "vid", "det_ts"]), on=["gkey", "vid", "det_ts"],
                how="left")
    out = {}
    for r in e.sort_values("det_ts").itertuples(index=False):
        tok = {}
        for d in F.D_TOKEN:
            v = getattr(r, f"P_token_{d}")
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                tok[d] = np.asarray(v, float)
        out.setdefault(r.vid, []).append(dict(cab=r.cab, det_ts=float(r.det_ts), ramales=meta[r.gkey]["ramales"], token=tok,
                                              reveal_ts=float(r.reveal_ts), reveal_ramal=r.reveal_ramal))
    return out


# ---------------------------------------------------------------- freq
def freq():
    if FREQ.exists():
        return json.load(open(FREQ))
    c = Counter()
    for d in FIT:
        for v in vehs(d).values():
            c.update(str(sid) for (_, _, sid) in v.trips if sid)
    json.dump(dict(c), open(FREQ, "w"), indent=1)
    print("freq", dict(c), flush=True)
    return dict(c)


# ---------------------------------------------------------------- features en vivo
def _consultas_fit(day):
    g = pd.read_parquet(GRAB_FIT / f"{day}_v0.parquet", columns=["lote_ts", "id", "line", "shape_id"])
    g = g[g.shape_id.notna() & (g.line == LN)]
    return [(str(vid), int(ts), list(x.shape_id.astype(str))) for (ts, vid), x in g.groupby(["lote_ts", "id"])]


def _extraer_dia(a):
    day, fz, evs_orig = a
    from experiments.ramal_bayes.capa1 import calcular as CA
    from experiments.ramal_bayes.capa1 import fuente_f as F
    from experiments.ramal_bayes.v2 import extraer as E
    from prediccion.v2.shapes import LineShapes
    out = FEAT if not evs_orig else DATA / "feat_orig"
    if (out / f"{day}.q.parquet").exists():
        return day, 0
    fit = day in FIT
    if fit:
        qs = _consultas_fit(day)
    else:
        qs = E.consultas_medicion(day, [LN], dict(grabs=[GRAB_MED], e1=E1)).get(LN, [])
    if evs_orig:     # verificacion: tablas originales (G1) -> tiene que reproducir v2_10d/feat de la 34
        evs = {vid: x for (L, vid), x in CA.eventos_dia(day).items() if L == LN}
        fr = CA.freq_fit().get(LN, {})
    else:
        evs, fr = eventos_dia(day), fz
    ruido, _ = F.cargar_ajuste()
    idx = LineShapes(str(SHAPES)).indices(LN)
    Q, C, S = E.procesar_linea(day, LN, vehs(day), qs, evs, fr, ruido, fit, idx, str(EXPORT))
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(C).to_parquet(out / f"{day}.c.parquet")
    if fit:
        pd.DataFrame(S).to_parquet(out / f"{day}.sal.parquet")
    pd.DataFrame(Q).to_parquet(out / f"{day}.q.parquet")
    return day, len(Q)


def extraer(orig=False):
    fz = freq()
    dias = (MED[:2] if orig else FIT + MED)
    with ProcessPoolExecutor(6) as ex:
        for d, n in ex.map(_extraer_dia, [(d, fz, orig) for d in dias]):
            print("extraer", d, n, flush=True)


def verificar():
    """Con freq y etapa 1 originales, la extraccion de la 34 tiene que dar lo mismo que v2_10d/feat (filas de la 34)."""
    extraer(orig=True)
    for d in MED[:2]:
        a = pd.read_parquet(DATA / "feat_orig" / f"{d}.q.parquet")
        b = pd.read_parquet(FEAT_10D / f"{d}.q.parquet")
        cb = pd.read_parquet(FEAT_10D / f"{d}.c.parquet")
        ca = pd.read_parquet(DATA / "feat_orig" / f"{d}.c.parquet")
        b = b.reset_index(drop=True); b["qid0"] = np.arange(len(b))
        b34 = b[b.line == LN].reset_index(drop=True)
        assert len(a) == len(b34), (d, len(a), len(b34))
        cb = cb[cb.qid.isin(b34.qid0)].copy()
        cb["qid"] = cb.qid.map(dict(zip(b34.qid0, range(len(b34)))))
        cols = [c for c in ca.columns]
        x, y = ca.sort_values(["qid", "k"]).reset_index(drop=True), cb[cols].sort_values(["qid", "k"]).reset_index(drop=True)
        for c in cols:
            u, v = x[c].to_numpy(), y[c].to_numpy()
            if u.dtype.kind == "f":
                assert np.allclose(u, v, equal_nan=True), (d, c)
            else:
                assert (u == v).all(), (d, c)
        for c in a.columns:
            u, v = a[c].to_numpy(), b34[c].to_numpy()
            if u.dtype.kind == "f":
                assert np.allclose(u, v, equal_nan=True), (d, c)
            else:
                assert (pd.Series(u).fillna("<na>").astype(str).to_numpy() == pd.Series(v).fillna("<na>").astype(str).to_numpy()).all(), (d, c)
        print("verificado", d, len(a), "consultas", len(ca), "candidatos", flush=True)


# ---------------------------------------------------------------- modelos con las tablas nuevas de la 34
def _origen(name):
    return re.split(r"\s*→", name.split(":", 1)[1].strip())[0].strip()


def ramales_cab34():
    d = json.load(open(EXPORT / f"{LN}.json", encoding="utf8"))
    out = {}
    for s in d["shapes"]:
        out.setdefault((LN, _origen(s["name"])), set()).add(s["short_name"].replace(" ", ""))
    return {k: sorted(v) for k, v in out.items() if len(v) >= 2}


def etapa0_34():
    """n_ramales, ovl_max, div_max_m de la 34 con el export g1p (la regla de prior_ramal_cabecera/etapa0.py)."""
    from scipy.spatial import cKDTree
    TOL, SUST, M = 45.0, 100.0, 111_320.0
    d = json.load(open(EXPORT / f"{LN}.json", encoding="utf8"))
    sh = d["shapes"]; pts = [np.asarray(s["points"], float).reshape(-1, 2) for s in sh]
    lat0 = np.mean([p[:, 0].mean() for p in pts]); lon0 = np.mean([p[:, 1].mean() for p in pts])
    xy = [np.column_stack([(p[:, 1] - lon0) * M * np.cos(np.radians(lat0)), (p[:, 0] - lat0) * M]) for p in pts]

    def dens(x, step=5.0):
        seg = np.hypot(*np.diff(x, axis=0).T); n = np.maximum(np.ceil(seg / step).astype(int), 1)
        return np.vstack([x[:1]] + [x[i] + (x[i + 1] - x[i]) * (np.arange(1, k + 1) / k)[:, None] for i, k in enumerate(n)])
    dn = [dens(x) for x in xy]; tr = [cKDTree(x) for x in dn]
    ram = [s["short_name"].replace(" ", "") for s in sh]; org = [_origen(s["name"]) for s in sh]
    ovl, div = [], []
    for o in set(org):
        idx = [i for i in range(len(sh)) if org[i] == o]
        if len({ram[i] for i in idx}) < 2:
            continue
        pr = {}
        for ia in idx:
            for ib in idx:
                if ram[ia] == ram[ib] or len(dn[ia]) > len(dn[ib]) or (len(dn[ia]) == len(dn[ib]) and ia > ib):
                    continue
                A = dn[ia]; far = tr[ib].query(A)[0] > TOL
                k = int(SUST / 5); cs = np.concatenate([[0], np.cumsum(far)])
                run = np.flatnonzero((cs[k:] - cs[:-k]) == k) if len(A) >= k else np.array([], int)
                dv = float(run[0] * 5.0 if len(run) else (len(A) - 1) * 5.0)
                key = tuple(sorted((ram[ia], ram[ib])))
                if key not in pr or dv < pr[key][1]:
                    pr[key] = (1 - far.mean(), dv)
        ovl.append(max(v[0] for v in pr.values())); div.append(max(v[1] for v in pr.values()))
    return dict(n_ramales=len(set(ram)), ovl_max=round(float(max(ovl)), 3), div_max_m=round(float(max(div)), 0))


def modelos(variante="todo"):
    """Modelos de ../../v2 reconstruidos como en ../aplicar.py, con la memoria (y rc, descriptores) de la 34 recalculados en g1p.
    variante: 'todo' (freq + token + memoria nuevos; las features ya traen freq y token) o 'sin_memoria' (memoria de la 34 vacia:
    el 34A sin transiciones; solo para separar el aporte)."""
    from experiments.ramal_bayes.v2 import modelo as MO
    from experiments.ramal_bayes.v2_10d import aplicar as AP
    mods, rc, meta = AP.modelos()
    rc34 = ramales_cab34()
    for k in [k for k in rc if k[0] == LN]:
        del rc[k]
    rc.update(rc34)
    sal = pd.concat([pd.read_parquet(FEAT / f"{d}.sal.parquet") for d in FIT if (FEAT / f"{d}.sal.parquet").exists()],
                    ignore_index=True)
    e0 = etapa0_34()
    vistos, info = set(), {}
    for nombre, (m, H, He, T) in mods.items():
        if id(T) not in vistos:
            vistos.add(id(T))
            for k in [k for k in T if k[0] == LN]:
                del T[k]
            if variante == "todo":
                T.update(MO.tablas_memoria(sal, H, rc34))
            info[f"tablas_H{H}"] = {f"{k[1]}": dict(ramales=rc34[k], freq=np.round(T[k][1], 4).tolist()) for k in rc34 if k in T}
        if nombre == "F2-mlb":
            ent, mem = [], []
            for (ln, cab), (P, f) in T.items():
                if ln == LN:
                    ent.append(float(-(f * np.log(f)).sum())); K = len(f)
                    mem.append(float((P[: (K + 1) * 6].max(1) - f.max()).mean()))
            m.desc = dict(m.desc)
            m.desc[LN] = np.array([e0["n_ramales"], e0["ovl_max"], e0["div_max_m"] / 1e4, np.mean(ent or [0.0]),
                                   np.mean(mem or [0.0])], np.float32)
            info["descriptor_mlb_34"] = m.desc[LN].tolist()
    info.update(etapa0_34=e0, salidas_fit_34=int(len(sal)), salidas_por_ramal=sal.label.value_counts().to_dict())
    return mods, rc, info


def aplicar(variante="todo"):
    import shutil
    from experiments.ramal_bayes.capa1 import calcular as CA
    from experiments.ramal_bayes.v2 import correr as CO
    from experiments.ramal_bayes.v2 import modelo as MO
    pf = PF if variante == "todo" else DATA / f"pF_{variante}"
    if (pf / "meta.json").exists():
        return
    E1_34.mkdir(parents=True, exist_ok=True)
    for d in MED:
        if not (E1_34 / f"{d}_{LN}.parquet").exists():
            shutil.copyfile(E1 / f"{d}_{LN}.parquet", E1_34 / f"{d}_{LN}.parquet")
    mods, rc, info = modelos(variante)
    MO.FEAT, CA.E1, CO.MEDICION, CO.PF = FEAT, E1_34, MED, pf
    CO.aplicar(mods, rc)
    (pf / "meta.json").write_text(json.dumps(info, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


# ---------------------------------------------------------------- vara de la 34
def vara():
    from experiments.ramal_bayes.v2 import vara as V2
    from experiments.ramal_bayes.v2_10d import vara as VA
    from experiments.servicio_recorrido.metricas_v2 import metricas as M
    OUT.mkdir(exist_ok=True)
    S = pd.read_parquet(SUMAS_10D)
    claves = S.index.droplevel([0, 1]).unique()
    filas = S.xs(("2-15", "todo"), level=(0, 1))["n|n"].groupby(level=1).sum()
    corridas = {"antes (v2_10d: tablas G1)": PF_10D, "despues (tablas g1p)": PF}
    if (DATA / "pF_sin_memoria" / "meta.json").exists():
        corridas["despues sin memoria de la 34"] = DATA / "pF_sin_memoria"
    sumas = {}
    for nombre, pf in corridas.items():
        parts = []
        for d in MED:
            df = pd.read_parquet(E1 / f"{d}_{LN}.parquet", columns=V2.COLS)
            g = pd.read_parquet(pf / f"{d}_{LN}.parquet")
            assert len(g) == len(df) and (g.fila.to_numpy() == np.arange(len(df))).all()
            x, _, _ = V2.terminos_archivo(df, g)
            num = [c for c in x.columns if "|" in c]
            parts.append(x.groupby(["conj", "todo", "line", "day", "stop_id"])[num].sum())
        s = pd.concat(parts)
        s = s.xs(("2-15", "todo"), level=(0, 1))
        sumas[nombre] = s
    # la corrida de 10 dias tiene que reproducirse (mismas sumas de la 34)
    s0 = S.xs(("2-15", "todo"), level=(0, 1))
    s0 = s0[s0.index.get_level_values(0) == LN]
    a = sumas["antes (v2_10d: tablas G1)"].reindex(s0.index)
    assert np.allclose(a.to_numpy(), s0[a.columns].to_numpy()), "no reproduce las sumas de v2_10d"
    srcs = ("A", "F2-cal", "F2-mlb", "F2-mla", "F2-mlc", "D")
    filas_out = []
    for agg in ("ponderado", "simple"):
        boot = VA.BootPond(claves, filas, B=1000) if agg == "ponderado" else M.Boot(claves, B=1000)
        for nombre, s in sumas.items():
            i = boot.lineas.index(LN) if isinstance(boot.lineas, list) else list(boot.lineas).index(LN)
            for m in V2.MET:
                v = {src: boot.lineas_valores(s, f"{src}_{m}") for src in srcs}
                fila = {"agregado": agg, "corrida": nombre, "metrica": m}
                for src in srcs:
                    fila[src] = float(v[src][0][i])
                for f in srcs[1:]:
                    d = v[f][1][:, i] - v["A"][1][:, i]
                    fila[f"{f}-A"] = float(v[f][0][i] - v["A"][0][i])
                    fila[f"{f}-A_lo"], fila[f"{f}-A_hi"] = float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))
                filas_out.append(fila)
                print(agg, nombre, m, {k: round(fila[k], 4) for k in srcs}, flush=True)
    r = pd.DataFrame(filas_out)
    r.round(5).to_csv(OUT / "linea_34.csv", index=False)
    print(r.round(4).to_string(), flush=True)


if __name__ == "__main__":
    paso = sys.argv[1]
    t0 = time.time()
    {"eventos": eventos, "token": token, "freq": freq, "extraer": extraer, "verificar": verificar, "aplicar": aplicar,
     "aplicar_sin_memoria": lambda: aplicar("sin_memoria"), "vara": vara}[paso]()
    print(f"FIN {paso} {time.time() - t0:.0f}s", flush=True)
