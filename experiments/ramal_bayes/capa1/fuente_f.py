"""Fuente F de la capa 1: p por candidato = posterior del filtro de ramal de `ramal_bayes` (prior x evidencia blanda de los pings).

Una sola funcion para todas las lineas (sin reglas por linea, sin paradas, sin expresos). Por (coche, t):
- Candidatos: los mismos de v0 (comp = compatibles con sentido conocido o, si no hay, provisionales).
- Regla dura: si todos los candidatos son de un mismo ramal (short_name), manda v0 (F = pA).
- Prior (`prior_candidatos`):
    * coche con salida de cabecera detectada (etapa 1, det_ts <= t, a <= EVENTO_MAX_S = 40 min) y todos sus candidatos con origen en
      esa cabecera: si la etapa 1 ya revelo su ramal (reveal_ts <= t, regla dura sobre los pings desde la salida) y ese ramal
      esta entre los candidatos, toda la masa a ese ramal; si no, el prior causal `token` de la etapa 1 a la mayor
      D <= t - det_ts (P por ramal, repartida en partes iguales entre los candidatos de ese ramal);
    * si no: freq del recorrido en los dias de ajuste (viajes ex post de v4, 2026-07-20 a 09-14), (cuenta + 1), restringida a
      los candidatos (= freq de la linea/sentido).
- Evidencia: suma de log L de los pings del coche en [max(det_ts, t - VENTANA_S), t] (sin salida aplicable: [t - VENTANA_S, t]),
  con `bayes.dist_shape` (sentido de marcha) y `bayes.Ruido` / tau de `ramal_bayes/ajuste.json` (ajustados en dias fit).
- p = softmax(log prior + tau * S) sobre los candidatos (suma 1, como v0); P(parada) = suma de p de los candidatos que la tienen
  por delante (los mismos que suman en pA).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from experiments.ramal_bayes import bayes as B

AJUSTE = Path(__file__).resolve().parents[1] / "ajuste.json"
D_TOKEN = (0, 120, 300, 600, 1200, 2400)
VENTANA_S = 2400.0      # evidencia: pings de los ultimos 40 min (el rango de D en que se ajusto tau)
EVENTO_MAX_S = 2400.0     # la salida vale como prior 40 min (rango de D de la etapa 1); despues, freq
M_GRADO = 111_320.0


def cargar_ajuste(path=AJUSTE):
    a = json.load(open(path, encoding="utf8"))
    r = a["ruido"]
    return B.Ruido(w=r["w"], s=r["s"], rmax=r["rmax"]), float(a["tau"])


def ramal_norm(short_name: str) -> str:
    """short_name del export sin espacios (como la etapa 1: '118 C' -> '118C')."""
    return short_name.replace(" ", "")


def origen(name: str) -> str:
    """Cabecera de origen del shape (nombre entre ':' y la flecha), igual que la etapa 1."""
    return re.split(r"\s*→", name.split(":", 1)[1].strip())[0].strip()


class GeoLinea:
    """Shapes de una linea del export, en xy local (m), con rumbo (`bayes.ShapeDir`), ramal y cabecera de origen."""

    def __init__(self, export_line_json: dict):
        sh = export_line_json["shapes"]
        pts = [np.asarray(s["points"], float).reshape(-1, 2) for s in sh]
        self.lat0 = float(np.mean([p[:, 0].mean() for p in pts]))
        self.lon0 = float(np.mean([p[:, 1].mean() for p in pts]))
        self.ids = [str(s["id"]) for s in sh]
        self.col = {s: i for i, s in enumerate(self.ids)}
        self.ramal = {str(s["id"]): ramal_norm(s["short_name"]) for s in sh}
        self.origen = {str(s["id"]): origen(s["name"]) for s in sh}
        self.dir = [B.ShapeDir(self.xy(p[:, 0], p[:, 1])) for p in pts]

    def xy(self, lat, lon):
        return np.column_stack([(np.asarray(lon) - self.lon0) * M_GRADO * np.cos(np.radians(self.lat0)),
                                (np.asarray(lat) - self.lat0) * M_GRADO])

    def logl_acumulada(self, ts, lat, lon, ruido) -> np.ndarray:
        """(n_pings + 1, n_shapes): suma acumulada de log L(ping | shape) (fila 0 = 0). La evidencia de los pings [i0, j] es
        cum[j + 1] - cum[i0]."""
        xy = self.xy(lat, lon)
        rb = B.rumbos(ts, xy)
        L = np.column_stack([ruido.logpdf(B.dist_shape(s, xy, rb)) for s in self.dir])
        return np.vstack([np.zeros((1, L.shape[1])), np.cumsum(L, axis=0)])


def un_solo_ramal(comp, ramal_de) -> bool:
    return len({ramal_de[s] for s in comp}) <= 1


def prior_candidatos(comp, ramal_de, origen_de, freq, evento, t):
    """(log prior por candidato [len(comp)], tipo, inicio de la ventana de evidencia o None).
    evento: None o dict(cab, det_ts, ramales [orden de P_token], token {D: [P por ramal]}, reveal_ts, reveal_ramal).
    tipo: 'revelado' | 'causal' | 'freq'."""
    comp = list(comp)
    if evento is not None and t - evento["det_ts"] <= EVENTO_MAX_S and all(origen_de[s] == evento["cab"] for s in comp):
        rams = [ramal_de[s] for s in comp]
        cuenta = {r: rams.count(r) for r in rams}
        rr = evento.get("reveal_ramal") or ""
        rts = evento.get("reveal_ts")
        if rr and rts is not None and np.isfinite(rts) and rts <= t and rr in cuenta:
            p = np.array([1.0 / cuenta[r] if r == rr else 0.0 for r in rams])
            tipo = "revelado"
        else:
            D = max(d for d in D_TOKEN if evento["det_ts"] + d <= t) if t >= evento["det_ts"] else 0
            tok = evento["token"].get(D)
            if tok is None:
                tok = np.full(len(evento["ramales"]), 1.0 / len(evento["ramales"]))
            pr = dict(zip(evento["ramales"], np.asarray(tok, float)))
            p = np.array([max(pr.get(r, 0.0), 1e-6) / cuenta[r] for r in rams])
            tipo = "causal"
        with np.errstate(divide="ignore"):
            return np.log(p / p.sum()), tipo, float(evento["det_ts"])
    f = np.array([float(freq.get(s, 0)) + 1.0 for s in comp])
    return np.log(f / f.sum()), "freq", None


def posterior_candidatos(log_prior, S, tau):
    """p por candidato: softmax(log prior + tau * S); suma 1."""
    return B.posterior(np.asarray(log_prior, float)[None, :], np.asarray(S, float)[None, :], tau)[0]


def p_parada(comp, p, sirven) -> float:
    """P de pasar por la parada: suma de p de los candidatos que la tienen por delante."""
    s = set(sirven)
    return float(sum(pi for c, pi in zip(comp, p) if c in s))
