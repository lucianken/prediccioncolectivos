"""Comportamiento observable de la vara de la capa 1: entradas conocidas, salidas conocidas."""
import numpy as np
import pandas as pd
import pytest

from experiments.servicio_recorrido.metricas_v2 import metricas as M
from experiments.vara_capa1 import capa1 as C

NAN, INF = np.nan, np.inf


def test_p_perfecta_da_brier_0_fantasma_0_y_no_anunciado_0():
    y = np.array([1.0, 0.0, 1.0, 0.0, 1.0])
    t = C.terminos(y, y)
    assert C.tasa(t["brier"]) == 0.0 and C.tasa(t["fantasma"]) == 0.0 and C.tasa(t["no_anunciado"]) == 0.0


def test_p_constante_un_medio_da_brier_un_cuarto_y_fantasma_la_fraccion_que_no_pasa():
    y = np.array([1.0, 0.0, 0.0, 0.0])
    t = C.terminos(np.full(4, 0.5), y)
    assert C.tasa(t["brier"]) == pytest.approx(0.25)
    assert C.tasa(t["fantasma"]) == pytest.approx(0.75)
    assert C.tasa(t["no_anunciado"]) == pytest.approx(0.5)


def test_con_p_0_o_1_son_las_tasas_clasicas_de_contar_coches():
    P = np.array([1, 1, 1, 0, 0, 1], float)
    y = np.array([1, 0, 0, 1, 0, 1], float)
    t = C.terminos(P, y)
    anunciados_que_no_pasan = ((P == 1) & (y == 0)).sum() / (P == 1).sum()
    pasos_no_anunciados = ((P == 0) & (y == 1)).sum() / (y == 1).sum()
    assert C.tasa(t["fantasma"]) == pytest.approx(anunciados_que_no_pasan)
    assert C.tasa(t["no_anunciado"]) == pytest.approx(pasos_no_anunciados)


def test_no_verificables_y_mascara_quedan_fuera():
    P = np.array([0.2, 0.9, 0.7])
    y = np.array([NAN, 1.0, 0.0])
    t = C.terminos(P, y, mask=[True, True, False])
    assert C.tasa(t["fantasma"]) == 0.0 and t["brier"][1].sum() == 1.0


def test_calibracion_de_p_bien_calibrada():
    P = np.array([0.1] * 10 + [0.9] * 10)
    y = np.array([1] + [0] * 9 + [1] * 9 + [0], float)
    cal = C.calibracion(P, y)
    assert cal.n.tolist() == [10, 10]
    assert cal.y_media.tolist() == pytest.approx([0.1, 0.9])


def test_causas_del_fantasma():
    pD = np.array([NAN, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0])
    past = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1], bool)
    espera = np.array([0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0], bool)
    alc = np.array([NAN, NAN, NAN, 300, 100, INF, 3000, 600, NAN, NAN, NAN])
    sok = np.array([NAN, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1])
    c = C.causa_fantasma(pD, past, espera, alc, sok)
    assert c.tolist() == ["sin_ex_post", "ramal", "sentido", "atras", "espera", "se_corta", "despues_40",
                          "sin_cruce_firme", "no_ramal_otro", "no_ramal_otro", "ya_paso"]
    assert {x[0] for x in C.CAUSAS_FANTASMA} >= set(c)


def _sumas(df, P):
    t = C.terminos(P, df.y.to_numpy(float))
    return M.sumas(df, t)


def test_micro_boot_da_la_tasa_agregada_y_un_intervalo_que_la_contiene():
    rng = np.random.default_rng(0)
    n = 400
    df = pd.DataFrame({"line": rng.choice(["1", "2", "3"], n), "day": rng.choice(["a", "b"], n),
                       "stop_id": rng.choice(list("pqrs"), n), "y": rng.integers(0, 2, n).astype(float)})
    P = rng.uniform(0, 1, n)
    s = _sumas(df, P)
    b = M.Boot(s.index, B=200)
    punto, draws = C.micro_boot(b, s, "fantasma")
    assert punto == pytest.approx(C.tasa(C.terminos(P, df.y)["fantasma"]))
    lo, hi = M.ic(draws)
    assert lo <= punto <= hi


def test_cada_eta_cae_en_un_solo_conjunto_y_el_eta_consumido_va_a_la_franja_llegando():
    eta = [0.0, 60.0, 120.0, 121.0, 900.0, 901.0, 2400.0, 2401.0, NAN, -5.0]
    assert C.asignar_conjunto(eta).tolist() == ["<2", "<2", "<2", "2-15", "2-15", "15-40", "15-40", "", "", ""]
