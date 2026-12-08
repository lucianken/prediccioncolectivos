"""Probabilidad de salida de un coche detenido en una cabecera: P(sale en <= N min | cabecera, tiempo que lleva parado, hora,
recorrido del viaje anterior en vivo). General: no tiene nada de una linea; la cabecera es una clave mas con respaldo.

Ajuste (dias fit): por cada (coche detenido, t) cada 2 min (`features.esperas`), W = tiempo hasta la proxima salida detectada
de esa cabecera (inf si no sale en el dia: se retira o deja de pinguear). P(W <= N | clave) = frecuencia empirica con respaldo
jerarquico (cabecera, parado, hora, anterior) -> (cabecera, parado, hora) -> (cabecera, parado) -> (parado) -> (), suavizado con
K_SUAV pseudo-cuentas del nivel de arriba. Las filas de un mismo coche detenido estan correlacionadas (una cada 2 min): el
suavizado cuenta filas, no estadias."""
from __future__ import annotations

import numpy as np
import pandas as pd

PARADO_MIN = (2, 5, 10, 20, 40)
HORAS = (7, 10, 13, 16, 20)
K_SUAV = 20.0
NIVELES = (("cab", "pb", "hb", "prev"), ("cab", "pb", "hb"), ("cab", "pb"), ("pb",), ())


def claves(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"cab": df.cab.astype(str).to_numpy(),
                         "pb": np.searchsorted(np.array(PARADO_MIN) * 60.0, df.parado_s.to_numpy(float), side="right"),
                         "hb": np.searchsorted(np.array(HORAS, float), df.hora.to_numpy(float), side="right"),
                         "prev": df.prev.fillna("sin").astype(str).to_numpy()})


class Salida:
    def fit(self, esp: pd.DataFrame):
        k = claves(esp)
        W = esp.W.to_numpy(float)
        self.tab = []
        for cols in NIVELES:
            d = {}
            if cols:
                for key, ix in k.groupby(list(cols)).indices.items():
                    key = key if isinstance(key, tuple) else (key,)
                    d[key] = (np.sort(W[ix][np.isfinite(W[ix])]), len(ix))
            else:
                d[()] = (np.sort(W[np.isfinite(W)]), len(W))
            self.tab.append(d)
        return self

    def p(self, df: pd.DataFrame, N) -> np.ndarray:
        """P(W <= N) por fila; N en segundos (escalar o array)."""
        k = claves(df)
        N = np.broadcast_to(np.asarray(N, float), (len(df),))
        out = np.empty(len(df))
        recs = k.to_dict("records")
        for i, r in enumerate(recs):
            p = None
            for cols, d in zip(NIVELES[::-1], self.tab[::-1]):
                v = d.get(tuple(r[c] for c in cols))
                if v is None:
                    continue
                w, n = v
                c = float(np.searchsorted(w, N[i], side="right"))
                p = c / n if p is None else (c + K_SUAV * p) / (n + K_SUAV)
            out[i] = p
        return out
