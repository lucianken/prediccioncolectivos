"""Comportamiento observable de la evidencia blanda de ramal (bayes.py)."""
import numpy as np
import pytest

from experiments.ramal_bayes import bayes as B


def recta(x0, x1, y=0.0):
    return np.array([[x0, y], [x1, y]], float)


def test_distancia_perpendicular_a_una_recta():
    sh = B.ShapeDir(recta(0, 1000))
    xy = np.array([[500.0, 7.0], [200.0, -30.0]])
    d = B.dist_shape(sh, xy, np.full((2, 2), np.nan))
    assert d == pytest.approx([7.0, 30.0], abs=0.1)


def test_a_contramano_del_shape_es_infinito_y_a_favor_es_la_distancia():
    ida = B.ShapeDir(recta(0, 1000))                      # va hacia +x
    vuelta = B.ShapeDir(recta(1000, 0, y=10.0))           # misma calle, hacia -x
    ts = np.array([0.0, 60.0]); xy = np.array([[300.0, 4.0], [600.0, 4.0]])   # el coche avanza hacia +x
    rb = B.rumbos(ts, xy)
    assert np.isnan(rb[0]).all()                          # primer ping: sin rumbo
    assert B.dist_shape(ida, xy, rb)[1] == pytest.approx(4.0, abs=0.1)
    assert np.isinf(B.dist_shape(vuelta, xy, rb)[1])
    assert B.dist_shape(vuelta, xy, rb)[0] == pytest.approx(6.0, abs=0.1)   # sin rumbo, solo distancia


def test_en_un_shape_que_pasa_dos_veces_por_la_calle_toma_la_pasada_en_el_mismo_sentido():
    lazo = B.ShapeDir(np.array([[0, 0], [1000, 0], [1000, 12], [0, 12]], float))   # ida por y=0, vuelta por y=12
    ts = np.array([0.0, 60.0]); xy = np.array([[700.0, 10.0], [400.0, 10.0]])       # hacia -x, cerca de y=12
    d = B.dist_shape(lazo, xy, B.rumbos(ts, xy))
    assert d[1] == pytest.approx(2.0, abs=0.1)
    xy2 = np.array([[400.0, 10.0], [700.0, 10.0]])                                  # hacia +x: la pasada de y=0
    assert B.dist_shape(lazo, xy2, B.rumbos(ts, xy2))[1] == pytest.approx(10.0, abs=0.1)


def test_sin_movimiento_suficiente_o_con_hueco_no_hay_rumbo():
    ts = np.array([0.0, 60.0, 600.0]); xy = np.array([[0.0, 0.0], [10.0, 0.0], [500.0, 0.0]])
    assert np.isnan(B.rumbos(ts, xy)).all()


def test_el_ajuste_del_ruido_recupera_la_escala_y_la_fraccion_de_outliers():
    rng = np.random.default_rng(0)
    d = np.concatenate([np.abs(rng.normal(0, 5, 90_000)), rng.uniform(0, B.RMAX, 10_000)])
    m = B.Ruido().fit(d)
    assert m.w[2] == pytest.approx(0.10, abs=0.015)
    assert np.exp(m.logpdf(np.array([0.0, 400.0]))).sum() > 0
    # la densidad cerca del shape es la de una semi-normal de escala ~5 m
    assert np.exp(m.logpdf(np.array([0.0])))[0] == pytest.approx(0.9 * np.sqrt(2 / np.pi) / 5, rel=0.1)


def test_un_ping_malo_no_mata_un_ramal():
    m = B.Ruido(w=(0.9, 0.05, 0.05), s=(5.0, 20.0))
    S_bueno = m.logpdf(np.array([3.0, 4.0, 2.0, 3.0, 5.0]))
    S_con_outlier = m.logpdf(np.array([3.0, 4.0, 2.0, 3.0, 400.0]))
    S_otro = m.logpdf(np.array([60.0, 60.0, 60.0, 60.0, 3.0]))
    P = B.posterior(np.log([0.5, 0.5]), np.array([S_con_outlier.sum(), S_otro.sum()]))
    assert P[0] > 0.99
    assert np.isfinite(S_con_outlier).all() and S_con_outlier.sum() < S_bueno.sum()


def test_contramano_y_lejos_valen_lo_mismo_que_el_piso():
    m = B.Ruido()
    assert m.logpdf(np.array([np.inf]))[0] == pytest.approx(m.logpdf(np.array([B.RMAX]))[0])
    assert m.logpdf(np.array([2000.0]))[0] == pytest.approx(m.logpdf(np.array([B.RMAX]))[0])


def test_posterior_sin_evidencia_es_el_prior_y_con_evidencia_igual_tambien():
    pr = np.array([[0.2, 0.3, 0.5]])
    assert B.posterior(np.log(pr), np.zeros((1, 3)))[0] == pytest.approx(pr[0])
    assert B.posterior(np.log(pr), np.full((1, 3), -7.0))[0] == pytest.approx(pr[0])


def test_tau_cero_ignora_la_evidencia():
    pr = np.array([[0.2, 0.8]])
    assert B.posterior(np.log(pr), np.array([[0.0, -50.0]]), tau=0.0)[0] == pytest.approx(pr[0])
