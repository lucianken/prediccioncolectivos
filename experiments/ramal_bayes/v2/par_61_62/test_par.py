"""Comportamiento observable: el estado del coche (con la detencion en cabecera) a la hora t no cambia si se sacan los pings
posteriores a t; la probabilidad de salida es no decreciente en N y queda en [0, 1].
  python -m experiments.ramal_bayes.v2.par_61_62.test_par"""
from __future__ import annotations

import numpy as np
import pandas as pd

from experiments.ramal_bayes.v2.par_61_62 import features as FE
from experiments.ramal_bayes.v2.par_61_62.salida import Salida


def _igual(a, b):
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and isinstance(y, float) and np.isnan(x) and np.isnan(y):
            continue
        if k == "j":
            continue
        assert x == y, (k, x, y)


def test_estado_causal(day="2026-09-15", n=40, seed=0):
    from experiments.ramal_bayes.capa1 import fuente_f as F
    from experiments.ramal_bayes.v2 import vivo as V
    geo = FE.pseudo_linea()
    ruido, _ = F.cargar_ajuste()
    vehs, coches = FE._coches(day, geo, ruido)
    rng = np.random.default_rng(seed)
    pls = sorted(coches, key=lambda p: -len(coches[p].ts))[:4]
    hechos = 0
    for pl in pls:
        v = vehs[pl]
        for t in rng.uniform(v.ts[10], v.ts[-1], n // len(pls)):
            m = v.ts <= t
            co_t = V.Coche(geo, v.ts[m], v.lat[m], v.lon[m], ruido)
            _igual(FE.estado_par(coches[pl], t), FE.estado_par(co_t, t))
            hechos += 1
    assert hechos > 0


def test_salida_monotona():
    rng = np.random.default_rng(1)
    n = 3000
    esp = pd.DataFrame({"cab": rng.choice(["X", "Y"], n), "parado_s": rng.uniform(0, 3600, n), "hora": rng.uniform(5, 24, n),
                        "prev": rng.choice(["a", "b", "sin"], n), "W": np.where(rng.random(n) < 0.2, np.inf, rng.exponential(900, n))})
    s = Salida().fit(esp)
    q = esp.sample(200, random_state=0).reset_index(drop=True)
    q.loc[0, "cab"] = "nueva"                       # cabecera sin datos: respaldo
    ps = np.column_stack([s.p(q, N) for N in (0, 300, 900, 2400, 1e9)])
    assert np.all(np.diff(ps, axis=1) >= -1e-12)
    assert np.all((ps >= 0) & (ps <= 1))
    assert np.all(ps[:, -1] < 1)                     # los que no salen nunca dejan masa en "todavia no sale"


if __name__ == "__main__":
    test_salida_monotona()
    test_estado_causal()
    print("ok")
