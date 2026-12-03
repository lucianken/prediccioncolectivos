"""Comportamiento observable de PriorCabecera a traves del enchufe de red (`repartir`): pesos solo para candidatos del coche,
coche sin salida vigente queda en 1/n, y los pesos del coche con prior suman > 0."""
from types import SimpleNamespace as NS

import pandas as pd
import pytest
from red.ramal import ContextoLote, repartir

from experiments.servicio_recorrido.prior import PriorCabecera
from prediccion.replay.prior_ramal import PriorCtx

T0 = 1_000_000.0


def _shape(sid, short, origen):
    return NS(id=sid, short_name=short, name=f"{short}: {origen} → Destino")


SHAPES = {
    "a": _shape("a", "9A", "Retiro"), "b": _shape("b", "9B", "Retiro"),
    "c": _shape("c", "9A", "Liniers"),   # misma ramal, otra cabecera
}


def _evento(vid, det_ts, pa, pb):
    r = {"day": "2026-09-15", "line": "9", "cab": "Retiro", "vid": vid, "det_ts": det_ts, "reveal_ts": det_ts + 9999.0,
         "reveal_ramal": "", "gkey": "9|Retiro"}
    r.update({f"P_token_{d}": [pa, pb] for d in (0, 120, 300, 600, 1200, 2400)})
    return r


def _identificador(eventos):
    pc = PriorCtx(pd.DataFrame(eventos), SHAPES, {"9|Retiro": {"ramales": ["9A", "9B"]}})
    ident = PriorCabecera("2026-09-15|no_se_lee|token")
    ident.ctx["9"] = pc
    return ident


def _ctx(coches, t):
    rec = {vid: NS(line="9", candidatos=[NS(shape_id=s) for s in cands]) for vid, cands in coches.items()}
    return ContextoLote(paquete=NS(lines={"9": SHAPES}), snapshot_ts=t, server_time=t, coches={}, recorridos=rec)


def test_pesos_solo_de_los_candidatos_del_coche_y_suman_mas_que_cero():
    ident = _identificador([_evento("v1", T0, 0.8, 0.2)])
    ctx = _ctx({"v1": ["a", "b", "c"]}, T0 + 400)
    w = ident.asignar(ctx)["v1"]
    assert set(w) <= {"a", "b", "c"}
    assert sum(w.values()) > 0
    assert w["c"] == 0.0              # otra cabecera: no se publica
    p = repartir(ctx, ident)["v1"]
    assert p["a"] == pytest.approx(0.8) and p["b"] == pytest.approx(0.2)
    assert "c" not in p or p["c"] == 0.0


def test_coche_sin_evento_queda_fuera_y_lleva_regla_v0():
    ident = _identificador([_evento("v1", T0, 0.8, 0.2)])
    ctx = _ctx({"v1": ["a", "b"], "v2": ["a", "b"]}, T0 + 400)
    assert "v2" not in ident.asignar(ctx)
    p = repartir(ctx, ident)
    assert p["v2"] == {"a": 0.5, "b": 0.5}


def test_salida_futura_o_vieja_no_cuenta():
    ident = _identificador([_evento("v1", T0 + 5000, 0.9, 0.1)])
    assert ident.asignar(_ctx({"v1": ["a", "b"]}, T0)) == {}          # todavia no salio
    ident = _identificador([_evento("v1", T0, 0.9, 0.1)])
    assert ident.asignar(_ctx({"v1": ["a", "b"]}, T0 + 10_000)) == {}  # viaje terminado (> 150 min)


def test_sin_candidatos_de_la_cabecera_no_hay_respuesta():
    ident = _identificador([_evento("v1", T0, 0.8, 0.2)])
    assert ident.asignar(_ctx({"v1": ["c"]}, T0 + 400)) == {}


def test_argumento_invalido():
    with pytest.raises(ValueError):
        PriorCabecera("2026-09-15|dir|otro")
