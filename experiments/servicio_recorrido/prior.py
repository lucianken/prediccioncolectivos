"""Adaptador del prior causal de cabecera al enchufe de `red` (`red.ramal.IdentificadorRamal`). Etapa 5a: medicion, no produccion.

Pone la `p` de cada candidato de un coche con las P causales por salida de cabecera que dejaron `experiments/prior_ramal_cabecera/causal`
(`P_eventos.parquet` + `meta.json`, calculados con el dia entero: sirven para medir, no para servir en linea). Reusa `PriorCtx` de
`prediccion/replay/prior_ramal.py` (el que usa la variante `prior` del replay): salida de cabecera vigente del coche a `snapshot_ts`,
columna P de la grilla D (0, 120, 300, 600, 1200, 2400 s) mas cercana por debajo de `snapshot_ts - det_ts`, y peso solo para los
candidatos que salen de esa cabecera. Contexto del modelo: 3 despachos previos en 90 min (+ 6 para las cuotas), modo `token`.

Reglas del enchufe que importan aca: un coche sin salida de cabecera vigente, o sin ningun candidato de esa cabecera, no figura en
la respuesta y `red` lo deja con la regla v0 (1/n); un candidato que no sale de la cabecera pesa 0 (no se publica).

Uso (desde la raiz de `prediccion colectivos`):
    python -m red.grabacion ... --identificador "experiments.servicio_recorrido.prior:PriorCabecera=2026-09-15|data/ml/replay/prior/etapa1|token"
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from prediccion.replay.prior_ramal import MODES, PriorCtx

_COLS_BASE = ["day", "line", "cab", "vid", "det_ts", "reveal_ts", "reveal_ramal", "gkey"]


class PriorCabecera:
    """`arg` = "AAAA-MM-DD|<carpeta con P_eventos.parquet y meta.json>|token" (o `cadena` si la carpeta tiene esas columnas)."""

    historial_s = 1200.0   # el prior sale de archivos precalculados: el historial no se usa para decidir

    def __init__(self, arg: str):
        try:
            self.dia, self.dir, self.modo = arg.split("|")
        except ValueError as e:
            raise ValueError(f"PriorCabecera: argumento 'dia|carpeta|modo', recibido {arg!r}") from e
        if self.modo not in MODES:
            raise ValueError(f"PriorCabecera: modo {self.modo!r} no esta en {MODES}")
        self.nombre = f"prior_{self.modo}"
        self.ctx: dict[str, PriorCtx] = {}   # por linea; se llena a demanda (un test puede precargarlo)
        self._ev: pd.DataFrame | None = None
        self._meta: dict | None = None

    def _eventos_del_dia(self) -> pd.DataFrame:
        if self._ev is None:
            cols = _COLS_BASE + [f"P_{self.modo}_{d}" for d in (0, 120, 300, 600, 1200, 2400)]
            self._ev = pd.read_parquet(Path(self.dir) / "P_eventos.parquet", columns=cols, filters=[("day", "=", self.dia)])
            self._meta = json.loads((Path(self.dir) / "meta.json").read_text(encoding="utf-8"))
        return self._ev

    def _ctx_linea(self, linea: str, shapes: dict) -> PriorCtx:
        if linea not in self.ctx:
            ev = self._eventos_del_dia()
            self.ctx[linea] = PriorCtx(ev[ev.line == linea], shapes, self._meta)
        return self.ctx[linea]

    def asignar(self, ctx) -> dict[str, dict[str, float]]:
        out: dict[str, dict[str, float]] = {}
        for vid, rc in ctx.recorridos.items():
            pc = self._ctx_linea(rc.line, ctx.paquete.lines[rc.line])
            e = pc.event(vid, ctx.snapshot_ts)
            if e is None:
                continue
            comp = [{"shape_id": c.shape_id} for c in rc.candidatos]
            w = pc.weights(e, ctx.snapshot_ts, "prior", self.modo, comp)
            if w is not None and float(w.sum()) > 0.0:
                out[vid] = {k["shape_id"]: float(x) for k, x in zip(comp, w)}
        return out
