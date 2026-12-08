"""Aplica los modelos de F2 YA ajustados (`../v2/salidas/ajuste.json`, sin re-ajustar nada) a las consultas de otros dias.

Reconstruye cada modelo con sus parametros guardados; lo que no esta en ajuste.json se recalcula igual que en `../v2/correr.py`
desde los mismos datos de ajuste (dias fit de `data/ml/ramal_bayes/v2/feat/`): tablas de memoria por cabecera (todas las salidas
fit, ventana H del modelo), descriptores de linea (F2-mlb) y la lista de lineas de los coeficientes por linea (F2-mlc). Las
cabeceras y ramales de la memoria salen del export G1 (con el que se ajusto): un recorrido nuevo (el 34A) no tiene memoria ni
prior token propio (queda con la masa minima del prior token y con freq + 1 en el prior freq).
`--verificar` aplica a los 4 dias de `../v2` y compara con `data/ml/ramal_bayes/v2/pF` (tienen que coincidir).
  python -m experiments.ramal_bayes.v2_10d.aplicar --days ... --feat ... --e1 ... --pf ...
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from experiments.ramal_bayes.capa1 import calcular as CA
from experiments.ramal_bayes.v2 import correr as CO
from experiments.ramal_bayes.v2 import modelo as MO

ROOT = Path(__file__).resolve().parents[3]
AJUSTE = ROOT / "experiments/ramal_bayes/v2/salidas/ajuste.json"
FEAT_FIT = MO.FEAT


def modelos():
    info = json.load(open(AJUSTE, encoding="utf8"))
    fit = info["dias_fit_train"] + info["dias_fit_valid"]
    q, c, sal = MO.cargar(fit)
    q, _ = CO.filtrar(q, c, (q.label >= -1).to_numpy())
    lineas = sorted(q.line.unique())
    rc = MO.ramales_cab(lineas)
    out, tablas = {}, {}
    for nombre in CO.NOMBRES:
        v = info["ventanas"][nombre]
        H, He = int(v["H"]), int(v["Hev"])
        if H not in tablas:
            T = MO.tablas_memoria(sal, H, rc)
            tablas[H] = (T, MO.descriptores(rc, T))
        T, desc = tablas[H]
        p = info["parametros"][nombre]
        m = CO.nuevo(nombre, desc, lineas, info["lambda_mlc"])
        if nombre == "F2-cal":
            m.logT, m.lpi = np.asarray(p["logT"], float), float(p["lpi"])
        else:
            m.par = {k: torch.as_tensor(np.asarray(x, np.float32), device=MO.DEV) for k, x in p.items() if k not in ("dmu", "dsd")}
            if "dmu" in p:
                m.dmu, m.dsd = np.asarray(p["dmu"], np.float32), np.asarray(p["dsd"], np.float32)
        out[nombre] = (m, H, He, T)
    return out, rc, dict(dias_fit=fit, consultas_fit=int(len(q)), salidas_fit=int(len(sal)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--feat", required=True, help="features en vivo de los dias (extraer.py --medicion)")
    ap.add_argument("--e1", required=True, help="filas de la capa 1 de esos dias (replay_e1)")
    ap.add_argument("--pf", required=True, help="salida: {dia}_{linea}.parquet con la P de cada candidato de F2")
    ap.add_argument("--verificar", default="", help="carpeta pF de referencia: compara y sale")
    a = ap.parse_args()
    t0 = time.time()
    mods, rc, meta = modelos()
    print(f"modelos reconstruidos {time.time() - t0:.0f}s {meta['consultas_fit']} consultas fit", flush=True)
    # correr.aplicar lee FEAT (MO.FEAT), E1 (CA.E1), los dias (CO.MEDICION) y escribe en CO.PF: se apuntan a esta corrida
    MO.FEAT, CA.E1, CO.MEDICION, CO.PF = Path(a.feat), Path(a.e1), a.days.split(","), Path(a.pf)
    CO.aplicar(mods, rc)
    meta.update(dias=CO.MEDICION, feat=a.feat, e1=a.e1, ajuste=str(AJUSTE), s=time.time() - t0)
    (Path(a.pf) / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    if a.verificar:
        peor = 0.0
        for f in sorted(Path(a.pf).glob("*.parquet")):
            x, y = pd.read_parquet(f), pd.read_parquet(Path(a.verificar) / f.name)
            assert (x.tipo.to_numpy() == y.tipo.to_numpy()).all(), f.name
            for n in CO.NOMBRES:
                d = np.nanmax(np.abs(x[n].to_numpy(float) - y[n].to_numpy(float)), initial=0.0)
                assert np.array_equal(np.isnan(x[n].to_numpy()), np.isnan(y[n].to_numpy())), (f.name, n)
                peor = max(peor, d)
        print(f"verificacion: diferencia maxima {peor:.2e}", flush=True)
    print(f"FIN {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
