"""Efecto de unir por patente el historial de 61 y 62 en F2 (modelos ya ajustados de ../salidas/ajuste.json, sin re-ajustar).

Solo cambian las features del viaje anterior (ant_ramal, ant_origen, ant_fin, ant_cerca_ts) de las consultas de 61 y 62 de los 4 dias de
medicion: el Coche (vivo.py) de una consulta pasa a ser la union de los pings de todos los vehicle id con la misma patente en 61 y 62
(antes: solo los pings de su vehicle id). El viaje anterior se etiqueta contra los recorridos de la linea de la consulta (geo3), como en vivo.py.
Se usa el viaje anterior unido solo si coincide con la misma salida en curso (o la misma cabecera de espera) del coche sin unir.
Salidas: salidas/efecto_*.csv y data/ml/ramal_bayes/v2/patente_61_62/pF_{antes,despues}/.
  python -m experiments.ramal_bayes.v2.patente_61_62.efecto
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, torch

from experiments.ramal_bayes.capa1 import calcular as CA, fuente_f as F
from experiments.ramal_bayes.v2 import modelo as MO, vivo as V, vara as VA
from experiments.ramal_bayes.v2.correr import MEDICION, NOMBRES, filtrar
from experiments.ramal_bayes.v2.patente_61_62.leer import pings, CACHE
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

HERE = Path(__file__).resolve().parent
OUT = HERE / "salidas"
LINEAS = ("61", "62")
ANT = ["ant_ramal", "ant_origen", "ant_fin", "ant_cerca_ts"]


def modelos():
    aj = json.loads((MO.HERE_V2 / "salidas/ajuste.json").read_text(encoding="utf-8")) if hasattr(MO, "HERE_V2") else \
        json.loads((HERE.parent / "salidas/ajuste.json").read_text(encoding="utf-8"))
    fit = sorted(Path(f).name[:10] for f in MO.FEAT.glob("*.q.parquet") if Path(f).name[:10] not in MEDICION)
    q = pd.concat([pd.read_parquet(MO.FEAT / f"{d}.q.parquet", columns=["line", "label"]) for d in fit])
    lineas = sorted(q[q.label >= -1].line.unique())
    rc = MO.ramales_cab(lineas)
    sal = pd.concat([pd.read_parquet(MO.FEAT / f"{d}.sal.parquet") for d in fit], ignore_index=True)
    H = aj["ventanas"]["F2-cal"]["H"]
    assert all(v["H"] == H for v in aj["ventanas"].values())
    Tall = MO.tablas_memoria(sal, H, rc)
    desc = MO.descriptores(rc, Tall)
    out = {}
    for n in NOMBRES:
        p = aj["parametros"][n]
        if n == "F2-cal":
            m = MO.Cal(); m.logT = np.array(p["logT"]); m.lpi = p["lpi"]
        else:
            m = MO.ML(n[-1], desc=desc, lineas=lineas)
            m.par = {k: torch.tensor(np.array(v), dtype=torch.float32, device=MO.DEV) for k, v in p.items() if k not in ("dmu", "dsd")}
            if n[-1] == "b":
                m.dmu, m.dsd = np.array(p["dmu"]), np.array(p["dsd"])
        out[n] = (m, H, aj["ventanas"][n]["Hev"], Tall)
    return out, rc


def estado_ant(geo, serie, t):
    co = V.Coche(geo, *serie) if not isinstance(serie, V.Coche) else serie
    return co, co.estado(t)


def unir(q, day, idxs):
    """q con ant_* unidos por patente. Devuelve (q2, diagnostico)."""
    d = pings(day)
    ruido, _ = F.cargar_ajuste()
    plate_de = d.drop_duplicates("vid").set_index("vid").plate.to_dict()
    ser = {}
    for (v), g in d.groupby("vid"):
        g = g.sort_values("ts").drop_duplicates("ts")
        ser[("b", v)] = (g.ts.to_numpy(float), g.lat.to_numpy(float), g.lon.to_numpy(float))
    for p, g in d.groupby("plate"):
        g = g.sort_values("ts", kind="stable").drop_duplicates("ts")
        ser[("u", p)] = (g.ts.to_numpy(float), g.lat.to_numpy(float), g.lon.to_numpy(float))
    geos, cache = {}, {}
    q2 = q.copy()
    diag = dict(n=0, base_igual_guardado=0, unido_distinto=0, usado=0, inconsistente=0, cambia_ramal=0, aparece_ant=0, otra_linea=0)
    for i, r in enumerate(q.itertuples()):
        ln, vid, t = r.line, str(r.vid), r.t
        if ln not in geos:
            geos[ln] = V.Linea(json.load(open(CA.EXPORT / f"{ln}.json", encoding="utf8")), idxs[ln])
        def co(k):
            if (ln, k) not in cache:
                cache[(ln, k)] = V.Coche(geos[ln], *ser[k], ruido)
            return cache[(ln, k)]
        eb = co(("b", vid)).estado(t)
        diag["n"] += 1
        g_ = lambda e: tuple(None if (isinstance(x, float) and np.isnan(x)) else x for x in (e["ant_ramal"], e["ant_origen"], e["ant_fin"]))
        ok_b = g_(eb) == tuple(None if (isinstance(x, float) and np.isnan(x)) else x for x in (r.ant_ramal, r.ant_origen, r.ant_fin))
        diag["base_igual_guardado"] += ok_b
        eu = co(("u", plate_de[vid])).estado(t)
        mismo = (np.isfinite(eb["sal_ts"]) and np.isfinite(eu["sal_ts"]) and abs(eb["sal_ts"] - eu["sal_ts"]) < 1) or \
                (eb["esp_cab"] is not None and eb["esp_cab"] == eu["esp_cab"])
        if g_(eu) != g_(eb) or eu["ant_cerca_ts"] != eb["ant_cerca_ts"] and not (np.isnan(eu["ant_cerca_ts"]) and np.isnan(eb["ant_cerca_ts"])):
            diag["unido_distinto"] += 1
            if not mismo:
                diag["inconsistente"] += 1
                diag["inc_base_sin_salida"] = diag.get("inc_base_sin_salida", 0) + int(not np.isfinite(eb["sal_ts"]) and eb["esp_cab"] is None)
                diag["inc_unido_con_salida"] = diag.get("inc_unido_con_salida", 0) + int(np.isfinite(eu["sal_ts"]) or eu["esp_cab"] is not None)
                continue
            diag["usado"] += 1
            diag["cambia_ramal"] += eu["ant_ramal"] != eb["ant_ramal"]
            diag["aparece_ant"] += (eb["ant_ramal"] is None) and (eu["ant_ramal"] is not None)
            for k in ANT:
                q2.iat[i, q2.columns.get_loc(k)] = eu[k]
    return q2, diag


def pf_dia(day, q, c, mods, rc, destino):
    """Replica correr.aplicar para las consultas q/c dadas (solo 61 y 62) y escribe pF en destino."""
    pcs = {}
    for nombre, (m, H, He, T) in mods.items():
        _, pc = MO.probs(m, MO.armar(q, c, H, He, T, rc))
        pcs[nombre] = pc
    cq = c[["qid", "k", "sid"]].copy()
    nc = c.groupby("qid").size()
    qk = q[["line", "vid", "t"]].copy(); qk["qid"] = np.arange(len(q)); qk["ncq"] = nc.reindex(qk.qid).to_numpy()
    destino.mkdir(parents=True, exist_ok=True)
    for ln in LINEAS:
        f = CA.E1 / f"{day}_{ln}.parquet"
        df = pd.read_parquet(f, columns=["vehicle", "t", "in_v", "pA", "n_comp", "sirven"])
        iv = df.in_v.to_numpy(bool)
        out = {n: np.where(iv, df.pA.to_numpy(float), np.nan) for n in mods}
        tipo = np.where(iv, "v0", "").astype(object)
        r = pd.DataFrame({"r": np.arange(len(df)), "vid": df.vehicle.astype(str).to_numpy(), "t": df.t.astype(np.int64).to_numpy(),
                          "n_comp": df.n_comp.to_numpy(), "sirven": df.sirven.to_numpy()})
        r = r[iv & (df.n_comp.to_numpy() > 1)]
        r = r.merge(qk[qk.line == ln][["vid", "t", "qid", "ncq"]], on=["vid", "t"], how="inner")
        if len(r):
            e = r[["r", "qid", "sirven"]].assign(sid=r.sirven.str.split(",")).explode("sid")
            e = e[e.sid.notna() & (e.sid != "")]
            e = e.merge(cq, on=["qid", "sid"], how="left")
            falta = e.groupby("r").k.apply(lambda x: x.isna().any())
            malo = set(r.r[r.ncq != r.n_comp]) | set(falta.index[falta.to_numpy()])
            tipo[r.r.to_numpy()] = "f2"
            tipo[list(malo)] = "sin_cand"
            e = e[e.k.notna() & ~e.r.isin(malo)]
            ok = r.r[~r.r.isin(malo)].to_numpy()
            for n in out:
                out[n][ok] = 0.0
                np.add.at(out[n], e.r.to_numpy(), pcs[n][e.qid.to_numpy(), e.k.to_numpy().astype(int)])
        pd.DataFrame({"fila": np.arange(len(df), dtype=np.int32), "tipo": tipo, **{n: out[n].astype(np.float32) for n in out}}
                     ).to_parquet(destino / f"{day}_{ln}.parquet")


def main():
    OUT.mkdir(exist_ok=True)
    mods, rc = modelos()
    from prediccion.replay import geometria
    from prediccion.v2.shapes import LineShapes
    shapes = LineShapes(geometria.G1_DIR)
    idxs = {ln: shapes.indices(ln) for ln in LINEAS}
    diags = []
    for day in MEDICION:
        q, c, _ = MO.cargar([day])
        q, c = filtrar(q, c, q.line.isin(LINEAS).to_numpy())
        q2, dg = unir(q, day, idxs)
        dg["dia"] = day; diags.append(dg)
        print(day, dg, flush=True)
        pf_dia(day, q, c, mods, rc, CACHE / "pF_antes")
        pf_dia(day, q2, c, mods, rc, CACHE / "pF_despues")
        # control: pF_antes contra el pF guardado de la corrida original
        for ln in LINEAS:
            a = pd.read_parquet(CACHE / "pF_antes" / f"{day}_{ln}.parquet"); b = pd.read_parquet(VA.PF / f"{day}_{ln}.parquet")
            print("  control", ln, {n: float(np.nanmax(np.abs(a[n].to_numpy(float) - b[n].to_numpy(float)))) for n in NOMBRES}, flush=True)
    pd.DataFrame(diags).to_csv(OUT / "efecto_features.csv", index=False)


if __name__ == "__main__":
    sys.exit(main())
