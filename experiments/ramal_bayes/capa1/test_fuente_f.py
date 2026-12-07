"""Comportamiento observable de la fuente F (fuente_f.py)."""
import numpy as np
import pytest

from experiments.ramal_bayes import bayes as B
from experiments.ramal_bayes.capa1 import fuente_f as F

RAMAL = {"a1": "XA", "b1": "XB", "a2": "XA"}
ORIGEN = {"a1": "Cab", "b1": "Cab", "a2": "Otra"}


def evento(det=1000.0, reveal_ts=np.nan, reveal_ramal="", token=None):
    return dict(cab="Cab", det_ts=det, ramales=["XA", "XB"], reveal_ts=reveal_ts, reveal_ramal=reveal_ramal,
                token=token or {d: np.array([0.2, 0.8]) for d in F.D_TOKEN})


def probs(lp):
    return np.exp(lp) / np.exp(lp).sum()


def test_ramal_revelado_por_la_salida_se_lleva_toda_la_masa_aunque_la_evidencia_diga_otra_cosa():
    lp, tipo, _ = F.prior_candidatos(["a1", "b1"], RAMAL, ORIGEN, {}, evento(reveal_ts=1100.0, reveal_ramal="XA"), 1500.0)
    assert tipo == "revelado"
    p = F.posterior_candidatos(lp, [-50.0, 0.0], tau=0.2)
    assert p == pytest.approx([1.0, 0.0])
    assert F.p_parada(["a1", "b1"], p, ["b1"]) == pytest.approx(0.0)


def test_revelado_despues_de_t_no_se_usa_y_vale_el_prior_causal_a_la_mayor_D_alcanzada():
    tok = {d: np.array([0.5, 0.5]) for d in F.D_TOKEN}
    tok[300] = np.array([0.1, 0.9])
    lp, tipo, w0 = F.prior_candidatos(["a1", "b1"], RAMAL, ORIGEN, {}, evento(reveal_ts=2000.0, reveal_ramal="XA", token=tok),
                                      1000.0 + 450.0)
    assert tipo == "causal" and w0 == 1000.0
    assert probs(lp) == pytest.approx([0.1, 0.9])


def test_sin_salida_vigente_o_con_candidatos_de_otra_cabecera_usa_freq():
    freq = {"a1": 9, "b1": 0}
    for ev, t, comp in ((None, 5000.0, ["a1", "b1"]), (evento(), 1000.0 + F.EVENTO_MAX_S + 1, ["a1", "b1"]),
                        (evento(), 1500.0, ["a2", "b1"])):
        lp, tipo, w0 = F.prior_candidatos(comp, RAMAL, ORIGEN, freq, ev, t)
        assert tipo == "freq" and w0 is None
    lp, _, _ = F.prior_candidatos(["a1", "b1"], RAMAL, ORIGEN, freq, None, 5000.0)
    assert probs(lp) == pytest.approx([10 / 11, 1 / 11])


def test_un_solo_ramal():
    assert F.un_solo_ramal(["a1", "a2"], RAMAL)
    assert not F.un_solo_ramal(["a1", "b1"], RAMAL)


def test_pings_sobre_un_ramal_lo_favorecen_frente_a_la_calle_paralela_y_la_p_suma_uno():
    g = F.GeoLinea.__new__(F.GeoLinea)            # dos shapes rectos en xy: el ping viaja por el primero
    g.dir = [B.ShapeDir(np.array([[0.0, 0.0], [3000.0, 0.0]])), B.ShapeDir(np.array([[0.0, 120.0], [3000.0, 120.0]]))]
    g.xy = lambda lat, lon: np.column_stack([lon, lat])
    ts = np.arange(10) * 60.0
    x = np.arange(10) * 250.0
    cum = g.logl_acumulada(ts, np.full(10, 3.0), x, B.Ruido(w=(0.83, 0.13, 0.04), s=(4.3, 12.1)))
    S = cum[10] - cum[0]
    assert S[0] > S[1]
    p = F.posterior_candidatos(np.log([0.5, 0.5]), S, tau=0.2)
    assert p.sum() == pytest.approx(1.0) and p[0] > 0.99
    # la ventana: sin pings la evidencia es nula y queda el prior
    assert F.posterior_candidatos(np.log([0.3, 0.7]), cum[3] - cum[3], 0.2) == pytest.approx([0.3, 0.7])
