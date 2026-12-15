"""Tabla de confusión CuandoSubo x recorrido real, por línea, 7 días de octubre (2026-10-04, 05, 07, 08, 09, 10, 12).

Recorrido real = ex post nuevo (`sh_new`, `red.geo_assign.best_trip_shape` con extensión; ver experiments/expost_extremos). CuandoSubo = el route_id
de los pings (feed CABA con la numeración de CuandoSubo) traducido a la terna `longName|shortName|description` con el ROUTE_AGENCY_MAP.json de
proyectoconsola del 2026-11-13 (commit 8b313f3), el que rige esos días (`cs_app_capa1/mapeo.py`); regla de la app (`cs_app_capa1/regla.py: terna`).
Categoría de un ping: terna de la línea | SIN_DATO (sin route_id) | OTRA_LINEA:<n> (terna de la línea n) | FUERA_MAPA (route_id fuera del map).
Viaje: categoría modal de sus pings (ternas útiles primero: si algún ping tiene terna de la línea, gana la más frecuente).
Ventana de salida: pings a <= 300 s de t_ini (el route_id puede ser el del viaje anterior). `post` = el resto.
  python -m experiments.cs_confusion.confusion  (PYTHONPATH=.; Python313; entrada data/ml/expost_extremos/oct7)"""
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from experiments.cs_app_capa1 import regla as R  # noqa: E402

PC = ROOT.parent / "proyectoconsola"
FOTO = "8b313f3"
OUT = HERE / "salidas"
SHAPES = PC / "data/line_shapes"
INI_S = 300
MIN_VIAJES_LINEA = 100
VENT = "ini"


def routes():
    return json.loads(subprocess.check_output(["git", "-C", str(PC), "show", f"{FOTO}:ROUTE_AGENCY_MAP.json"]))["routes"]


def tabla_prod():
    return json.loads((PC / "public/config/ramal_cuandosubo.json").read_text(encoding="utf-8"))["ramales"]


def categoria(routes_, rid, line):
    if not rid:
        return "SIN_DATO"
    t = R.terna(routes_, rid, line)
    if t:
        return t
    r = routes_.get(rid)
    if not isinstance(r, dict):
        return "FUERA_MAPA"
    ln = R.linea_de_shortname(r.get("shortName"))
    return f"OTRA_LINEA:{ln}" if ln else "FUERA_MAPA"


def util(c):
    return not (c in ("SIN_DATO", "FUERA_MAPA") or c.startswith("OTRA_LINEA:"))


def moda(cnt):
    """categoría modal: las útiles primero."""
    u = {k: v for k, v in cnt.items() if util(k)}
    p = u or {k: v for k, v in cnt.items() if k != "SIN_DATO"} or cnt
    return max(p.items(), key=lambda kv: (kv[1], kv[0]))[0] if p else "SIN_DATO"


def sentidos(line):
    """{shape_id: 0/1}: sentido aproximado. 0 = el de la salida del recorrido más largo; 1 = el opuesto (por cercanía de su inicio a las puntas)."""
    f = SHAPES / f"{line}.json"
    if not f.exists():
        return {}, {}
    j = json.loads(f.read_text(encoding="utf-8"))
    rs = [r for r in j["ramales"] if r.get("points") and len(r["points"]) > 1]
    if not rs:
        return {}, {}
    def L(r):
        p = np.array(r["points"]); return float(np.hypot(*(np.diff(p, axis=0) * [111320, 111320 * 0.82]).T).sum())
    ref = max(rs, key=L)
    a, b = np.array(ref["points"][0]), np.array(ref["points"][-1])
    d = lambda x, y: float(np.hypot((x[0] - y[0]) * 111320, (x[1] - y[1]) * 111320 * 0.82))
    out, nom = {}, {}
    for r in rs:
        s = np.array(r["points"][0])
        out[str(r["shapeId"])] = 0 if d(s, a) <= d(s, b) else 1
        nom[str(r["shapeId"])] = r.get("shortName") or str(r["shapeId"])
    return out, nom


def cv_gain(df, alpha=2.0):
    """Ganancia de logloss (bits/viaje) de P(R|T,D) sobre P(R|D), validación cruzada dejando un día afuera. df: day, R, D, T."""
    Rs = sorted(df.R.unique())
    K = len(Rs)
    tot, n = 0.0, 0
    for day in sorted(df.day.unique()):
        tr, te = df[df.day != day], df[df.day == day]
        if len(tr) == 0 or len(te) == 0:
            continue
        nD = tr.groupby("D").size().to_dict()
        nRD = tr.groupby(["D", "R"]).size().to_dict()
        nTD = tr.groupby(["T", "D"]).size().to_dict()
        nRTD = tr.groupby(["T", "D", "R"]).size().to_dict()
        for r_, d_, t_ in zip(te.R, te.D, te["T"]):
            base = (nRD.get((d_, r_), 0) + 0.5) / (nD.get(d_, 0) + 0.5 * K)
            mod = (nRTD.get((t_, d_, r_), 0) + alpha * base) / (nTD.get((t_, d_), 0) + alpha)
            tot += np.log2(mod) - np.log2(base)
            n += 1
    return tot / max(n, 1)


def mi_cond(df):
    """I(R;T|D) plug-in, bits; H(R|D)."""
    n = len(df)
    if n == 0:
        return 0.0, 0.0
    mi = h = 0.0
    for d_, g in df.groupby("D"):
        w = len(g) / n
        pr = g.R.value_counts(normalize=True)
        h += w * float(-(pr * np.log2(pr)).sum())
        for t_, gt in g.groupby("T"):
            pt = len(gt) / len(g)
            prt = gt.R.value_counts(normalize=True)
            mi += w * pt * float((prt * np.log2(prt / pr[prt.index])).sum())
    return mi, h


def main():
    OUT.mkdir(exist_ok=True)
    rt = routes()
    prod = tabla_prod()
    v = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/ml/expost_extremos/oct7").glob("*.parquet"))], ignore_index=True)
    rows = []
    for rec in v.itertuples(index=False):
        c_all, c_ini = Counter(), Counter()
        for rid, n in json.loads(rec.rid_counts).items():
            c_all[categoria(rt, rid, rec.line)] += n
        for rid, n in json.loads(rec.rid_ini).items():
            c_ini[categoria(rt, rid, rec.line)] += n
        c_post = c_all - c_ini
        prev = categoria(rt, rec.rid_prev, rec.line) if rec.rid_prev else ""
        ini_raw = json.loads(rec.rid_ini)
        rows.append(dict(
            day=rec.day, line=rec.line, vehicle_id=rec.vehicle_id, t_ini=rec.t_ini, n_pings=rec.n_pings, R=rec.sh_new, R_old=rec.sh_old,
            T_all=moda(c_all), T_post=moda(c_post) if c_post else "SIN_DATO", T_ini=moda(c_ini) if c_ini else "SIN_DATO",
            cnt=json.dumps(dict(c_all)), cnt_ini=json.dumps(dict(c_ini)), cnt_post=json.dumps(dict(c_post)),
            n_ini=sum(c_ini.values()), n_post=sum(c_post.values()),
            rid_prev=rec.rid_prev, prev_cat=prev, gap_prev_s=rec.gap_prev_s,
            ini_es_prev=bool(rec.rid_prev and ini_raw and max(ini_raw, key=ini_raw.get) == rec.rid_prev),
            cob=((rec.d1_new - rec.d0_new) / rec.path_m) if rec.path_m and rec.path_m > 0 else np.nan))
    t = pd.DataFrame(rows)
    t.to_parquet(ROOT / "data/ml/expost_extremos/oct7_terna.parquet", index=False)
    resumen = []
    for line, g in t.groupby("line"):
        npings = g.n_pings.sum()
        cnt = Counter()
        for js in g.cnt:
            cnt.update(json.loads(js))
        ping_util = sum(n for k, n in cnt.items() if util(k))
        ping_sin = cnt.get("SIN_DATO", 0)
        ping_otra = sum(n for k, n in cnt.items() if k.startswith("OTRA_LINEA:"))
        ping_fuera = cnt.get("FUERA_MAPA", 0)
        if ping_util + ping_otra + ping_fuera == 0 and len(g) < MIN_VIAJES_LINEA:
            continue
        sen, nom = sentidos(line)
        h = g[g.R != ""].copy()
        h["D"] = h.R.map(sen).fillna(-1)
        h["T"] = np.where(h.T_all.map(util), h.T_all, "x")
        h["Tp"] = np.where(h.T_post.map(util), h.T_post, "x")
        ntv = len(g)
        util_v = g.T_all.map(util)
        cov_v = float(util_v.mean())
        hu = h[h["T"] != "x"]
        pur = float(hu.groupby("T").R.agg(lambda s: s.value_counts().iloc[0]).sum() / len(hu)) if len(hu) else np.nan
        hp = h[h.Tp != "x"]
        pur_post = float(hp.groupby("Tp").R.agg(lambda s: s.value_counts().iloc[0]).sum() / len(hp)) if len(hp) else np.nan
        gain = cv_gain(h.assign(day=h.day)[["day", "R", "D", "T"]]) if h.R.nunique() > 1 and len(h) > 50 else 0.0
        gain_post = cv_gain(h[["day", "R", "D"]].assign(T=h.Tp)) if h.R.nunique() > 1 and len(h) > 50 else 0.0
        mi, hrd = mi_cond(h[["R", "D", "T"]])
        # viajes con ventana de salida
        gi = g[(g.n_ini > 0) & (g.prev_cat != "")]
        ini_prev = float(gi.ini_es_prev.mean()) if len(gi) else np.nan
        # tabla larga
        filas = []
        for unidad, col in (("viaje", "T_all"), ("viaje_post", "T_post"), ("viaje_ini", "T_ini")):
            for (r_, c_), n in g.groupby(["R", col]).size().items():
                filas.append((unidad, r_ or "(sin recorrido)", c_, n))
        for unidad, col in (("ping", "cnt"), ("ping_post", "cnt_post"), ("ping_ini", "cnt_ini")):
            acc = defaultdict(int)
            for r_, js in zip(g.R, g[col]):
                for c_, n in json.loads(js).items():
                    acc[(r_ or "(sin recorrido)", c_)] += n
            filas += [(unidad, r_, c_, n) for (r_, c_), n in acc.items()]
        pd.DataFrame(filas, columns=["unidad", "recorrido", "categoria", "n"]).sort_values(["unidad", "recorrido", "n"], ascending=[True, True, False]).to_csv(
            OUT / f"{line}.csv", index=False)
        # ternas sin recorrido / recorridos sin terna
        umin = max(30, int(0.01 * len(h)))
        sin_rec, tops = [], {}
        for t_, gt in hu.groupby("T"):
            vc = gt.R.value_counts()
            tops[t_] = vc.index[0]
            if len(gt) >= umin:
                cobm = float(np.nanmedian(gt.cob)) if gt.cob.notna().any() else np.nan
                if vc.iloc[0] / len(gt) < 0.7 or cobm < 0.8:
                    sin_rec.append(f"{t_.split('|')[-1]} (n {len(gt)}, pureza {vc.iloc[0] / len(gt):.2f}, cob {cobm:.2f}; {', '.join(f'{k} {n}' for k, n in vc.head(3).items())})")
        rec_sin = []
        for r_, gr in h.groupby("R"):
            if len(gr) >= umin and r_ not in set(tops[k] for k in tops if (hu["T"] == k).sum() >= 10):
                rec_sin.append(f"{r_} ({nom.get(r_, '')}, n {len(gr)}, con terna {(gr['T'] != 'x').mean():.2f})")
        resumen.append(dict(
            linea=line, viajes=ntv, recorridos=int(h.R.nunique()), ternas=int(hu["T"].nunique()), cob_viajes=cov_v, cob_pings=ping_util / npings if npings else np.nan,
            pings_sin_dato=ping_sin / npings if npings else np.nan, pings_otra_linea=ping_otra / npings if npings else np.nan, pings_fuera_mapa=ping_fuera / npings if npings else np.nan,
            pureza=pur, pureza_post=pur_post, H_R_dado_sentido=hrd, MI_plugin=mi, ganancia_cv_bits=gain, ganancia_cv_post_bits=gain_post,
            ini_igual_prev=ini_prev, ternas_sin_recorrido="; ".join(sin_rec), recorridos_sin_terna="; ".join(rec_sin)))
    ct, _ = control_39(t)
    print("\ncontrol 39\n", ct.round(3).to_string())
    tp = comparar_tabla(t, prod)
    print("\ntabla de producción\n", tp.drop(columns=["top3"]).round(3).to_string())
    r = pd.DataFrame(resumen).sort_values("ganancia_cv_bits", ascending=False)
    r.to_csv(OUT / "resumen_lineas.csv", index=False)
    print(r.drop(columns=["ternas_sin_recorrido", "recorridos_sin_terna"]).round(3).to_string())


SHAPE_VERDAD = {("39A", "a_chacarita"): "382202", ("39A", "desde_chacarita"): "382203", ("39B", "a_chacarita"): "382208",
                ("39B", "desde_chacarita"): "382209", ("39C", "a_chacarita"): "382210", ("39C", "desde_chacarita"): "382211"}
SHAPE_VERDAD.update({(f"39{r}", s_): f"propio_39{r}_{'ida' if s_ == 'a_chacarita' else 'vuelta'}" for r in "DEF" for s_ in ("a_chacarita", "desde_chacarita")})


def _metr(h):
    hu = h[h["T"] != "x"]
    pur = float(hu.groupby("T").R.agg(lambda s: s.value_counts().iloc[0]).sum() / len(hu)) if len(hu) else np.nan
    gain = cv_gain(h[["day", "R", "D", "T"]]) if h.R.nunique() > 1 and len(h) > 50 else 0.0
    mi, hrd = mi_cond(h[["R", "D", "T"]])
    return dict(n=len(h), cob=len(hu) / len(h), pureza=pur, ganancia_cv_bits=gain, MI=mi, H_R_dado_sentido=hrd, recorridos=int(h.R.nunique()))


def control_39(t):
    """La misma tabla de la 39 estimada contra el ex post viejo, el nuevo y verdad_39 (viajes usables que empatan con verdad_39)."""
    sen, _ = sentidos("39")
    V = pd.read_parquet(ROOT / "experiments/prior_ramal_cabecera/verdad_39/verdad_39.parquet")
    V = V[V.usable & V.day.isin(t.day.unique())][["day", "vehicle_id", "t_ini", "ramal_cs", "sentido_cs"]]
    g = t[t.line == "39"].merge(V, on=["day", "vehicle_id", "t_ini"], how="inner")
    g["R_verdad"] = [SHAPE_VERDAD.get((a, b), "") for a, b in zip(g.ramal_cs, g.sentido_cs)]
    g = g[g.R_verdad != ""].copy()
    g["T"] = np.where(g.T_all.map(util), g.T_all, "x")
    out = {}
    for nombre, col in (("ex post anterior", "R_old"), ("ex post nuevo", "R"), ("verdad_39", "R_verdad")):
        h = g[g[col] != ""].assign(R=lambda d: d[col])
        h["D"] = h.R.map(sen).fillna(-1)
        out[nombre] = _metr(h)
    r = pd.DataFrame(out).T
    r.to_csv(OUT / "control_39.csv")
    acu = pd.crosstab(g.R_verdad, g.R)
    acu.to_csv(OUT / "control_39_matriz_verdad_vs_expost_nuevo.csv")
    return r, g


def comparar_tabla(t, tab):
    """Las ternas de la tabla manual de producción (12 líneas) contra el recorrido ex post de sus viajes."""
    filas = []
    for terna, ent in tab.items():
        g = t[(t.line == ent["linea"]) & (t.T_post == terna) & (t.R != "")]
        ids = {str(x) for x in ent["shape_ids"]}
        if len(g) == 0:
            filas.append(dict(linea=ent["linea"], terna=terna, shape_ids_tabla=",".join(sorted(ids)), n=0))
            continue
        vc = g.R.value_counts()
        filas.append(dict(linea=ent["linea"], terna=terna, shape_ids_tabla=",".join(sorted(ids)), n=len(g), ex_post_modal=vc.index[0],
                          frac_modal=vc.iloc[0] / len(g), frac_en_tabla=float(g.R.isin(ids).mean()),
                          frac_en_tabla_ex_post_viejo=float(g.R_old.isin(ids).mean()), top3="; ".join(f"{k} {n}" for k, n in vc.head(3).items())))
    r = pd.DataFrame(filas)
    r.to_csv(OUT / "tabla_produccion.csv", index=False)
    return r


if __name__ == "__main__":
    main()
