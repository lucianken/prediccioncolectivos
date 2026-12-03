"""Comportamiento observable de las metricas v2: entradas y salidas conocidas, e identidad con la vara vieja en delta = inf."""
import numpy as np
import pandas as pd
import pytest

from experiments.servicio_recorrido.metricas_v2 import fuentes as F
from experiments.servicio_recorrido.metricas_v2 import metricas as M
from prediccion.replay import metrics as VIEJA

NAN = np.nan


def filas(*f):
    base = {"line": "1", "day": "d", "stop_id": "s", "t": 0, "listed": True, "visible": True, "eta0": 300.0, "tp": NAN,
            "unv": False, "past": False}
    return pd.DataFrame([{**base, **x} for x in f])


def tasa(terms):
    n, d = terms
    return n.sum() / d.sum()


def test_p_perfecta_da_brier_0_y_p_constante_un_medio_da_un_cuarto():
    df = filas({"tp": 100.0}, {}, {"tp": 2000.0}, {})
    y = M.verdad(df)
    assert tasa(M.brier_terms(y, y)) == 0.0
    assert tasa(M.brier_terms(np.full(len(df), 0.5), y)) == pytest.approx(0.25)


def test_verdad_horizonte_no_verificable_y_ya_paso():
    df = filas({"tp": 2000.0}, {"unv": True}, {"past": True})
    assert M.verdad(df)[[0, 2]].tolist() == [1.0, 0.0] and np.isnan(M.verdad(df)[1])
    assert M.verdad(df, H=1200.0)[0] == 0.0                      # pasa despues del horizonte corto
    assert M.verdad(df, nv="1")[1] == 1.0 and M.verdad(df, nv="0")[1] == 0.0
    assert np.isnan(M.verdad(df, past="fuera")[2])


def test_lista_que_repite_el_paso_con_error_menor_que_delta_tiene_precision_y_cobertura_1():
    df = filas({"t": 0, "eta0": 200.0, "tp": 250.0}, {"t": 600, "eta0": 400.0, "tp": 330.0})
    A = df.listed.to_numpy()
    assert tasa(M.prec_terms(df, A, 120.0)) == 1.0 and tasa(M.cob_terms(df, A, 120.0)) == 1.0
    assert tasa(M.prec_terms(df, A, 60.0)) == 0.5 and tasa(M.cob_terms(df, A, 60.0)) == 0.5


def test_en_delta_infinito_coincide_con_fantasma_y_no_anunciado_de_la_vara_vieja():
    rng = np.random.default_rng(1)
    n = 5000
    tp = np.where(rng.random(n) < 0.6, rng.uniform(0, 2400, n), NAN)
    veh = pd.DataFrame({"line": "1", "day": "d", "stop_id": "s", "t": rng.integers(0, 50, n), "listed": rng.random(n) < 0.7,
                        "visible": rng.random(n) < 0.95, "eta0_s": rng.uniform(0, 3000, n), "tp2_s": tp,
                        "unv": np.isnan(tp) & (rng.random(n) < 0.2), "past": rng.random(n) < 0.1,
                        "group": rng.choice(["seguro", "puede_venir", "provisional"], n)})
    df = M.legado(veh)
    A = df.listed.to_numpy()
    assert 100 * (1 - tasa(M.prec_terms(df, A))) == pytest.approx(VIEJA.false_alarms(veh, corrected=True)["falsa_alarma_pct"])
    assert M.prec_terms(df, A)[1].sum() == VIEJA.false_alarms(veh, corrected=True)["n_evaluados"]
    assert 100 * (1 - tasa(M.cob_terms(df, A))) == pytest.approx(VIEJA.omissions(veh, corrected=True)["omision_pct"])


def test_el_que_ya_paso_es_error_de_p_pero_no_falla_en_la_vara_de_hoy():
    df = filas({"past": True})
    A = df.listed.to_numpy()
    assert tasa(M.prec_terms(df, A)) == 1.0
    assert tasa(M.prec_terms(df, A, past="error")) == 0.0
    assert M.prec_terms(df, A, 120.0)[1].sum() == 0


def test_precision_ponderada_sube_al_bajar_la_p_del_coche_que_no_pasa():
    df = filas({"eta0": 200.0, "tp": 200.0}, {"eta0": 500.0})
    A = df.listed.to_numpy()
    mala = tasa(M.soft_prec_terms(df, [0.5, 0.5], A))
    buena = tasa(M.soft_prec_terms(df, [0.9, 0.1], A))
    assert mala == pytest.approx(0.5) and buena == pytest.approx(0.9)
    assert tasa(M.soft_cob_terms(df, [0.9, 0.1], A)) == pytest.approx(0.9)


def test_chamfer_sin_identidad():
    # dos coches que se intercambian los ETA: en tiempo la lista es perfecta aunque por identidad no
    df = filas({"eta0": 400.0, "tp": 200.0}, {"eta0": 200.0, "tp": 400.0})
    A = df.listed.to_numpy()
    anun, real = M.chamfer_terms(df, A)
    assert tasa(anun) == 0.0 and tasa(real) == 0.0
    assert tasa(M.prec_terms(df, A, 60.0)) == 0.0
    # un fantasma solo y un paso sin anunciar valen el tope
    anun, real = M.chamfer_terms(filas({"eta0": 200.0}), np.array([True]))
    assert tasa(anun) == M.CHAMFER_C
    anun, real = M.chamfer_terms(filas({"listed": False, "tp": 100.0}), np.array([False]))
    assert tasa(real) == M.CHAMFER_C


def test_chamfer_no_mezcla_consultas():
    df = filas({"t": 0, "eta0": 100.0}, {"t": 600, "listed": False, "tp": 100.0})
    anun, real = M.chamfer_terms(df, df.listed.to_numpy())
    assert tasa(anun) == M.CHAMFER_C and tasa(real) == M.CHAMFER_C


def test_macro_pesa_igual_las_lineas_y_las_paradas():
    df = pd.DataFrame({"line": ["1"] * 101 + ["2"], "day": "d", "stop_id": ["a"] * 100 + ["b"] + ["a"]})
    v = np.r_[np.zeros(100), 1.0, 0.0]
    s = M.sumas(df, {"m": (v, np.ones(102))})
    b = M.Boot(s.index, B=200)
    punto, draws = b.macro(s, "m")
    assert punto == pytest.approx(0.25)      # linea 1 = media de sus dos paradas (0 y 1); linea 2 = 0
    assert draws.min() >= 0.0 and draws.max() <= 1.0
    assert b.macro(s, "m", {"2"})[0] == 0.0


def test_diferencias_pareadas_de_una_metrica_consigo_misma_son_cero():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"line": rng.choice(["1", "2", "3"], 500), "day": rng.choice(["a", "b"], 500), "stop_id": rng.choice(list("xyz"), 500)})
    v = rng.random(500)
    s = M.sumas(df, {"m": (v, np.ones(500)), "k": (v + 0.1, np.ones(500))})
    b = M.Boot(s.index, B=100)
    assert np.allclose(b.macro(s, "k")[1] - b.macro(s, "m")[1], 0.1)


def test_mezcla_usa_el_prior_cuando_informa_y_no_cuando_es_ruido():
    rng = np.random.default_rng(2)
    n = 20000
    p_real = rng.choice([0.1, 0.9], n)
    y = (rng.random(n) < p_real).astype(float)
    pa = np.full(n, 0.5)
    m = np.ones(n, bool)
    bueno, _ = F.lambdas({"1": F.terminos_lambda(pa, p_real, y, m)})
    ruido, _ = F.lambdas({"1": F.terminos_lambda(pa, rng.choice([0.1, 0.9], n), y, m)})
    assert bueno["1"] > 0.95 and ruido["1"] < 0.05


def test_calibracion_corrige_una_p_sesgada():
    rng = np.random.default_rng(3)
    p = rng.choice([0.2, 0.5, 0.8], 30000)
    y = (rng.random(30000) < p / 2).astype(float)
    celda = np.zeros(30000, int)
    q = F.calibrar(F.tabla_isotonica(F.cuentas_iso(celda, p, y)), celda, p)
    assert np.allclose([q[p == v][0] for v in (0.2, 0.5, 0.8)], [0.1, 0.25, 0.4], atol=0.02)


def test_verdad_39_solo_cambia_viajes_usables_que_coinciden_en_el_tiempo():
    from experiments.servicio_recorrido.metricas_v2.verdad39 import reemplazar
    verdad = pd.DataFrame({"t_ini": [0, 1000, 5000], "t_fin": [900, 1900, 5900], "shape_id": ["b", "c", ""],
                           "ramal": ["B", "C", "B"], "sentido_cs": ["ida", "ida", "ida"], "usable": [True, False, True]})
    trips, n, dif = reemplazar([(0, 900, "a"), (1000, 1900, "a"), (3000, 3900, "a"), (5000, 5900, "b")], verdad, {("B", "ida"): "b"})
    assert [x[2] for x in trips] == ["b", "a", "a", "b"]   # usable cambia; no usable y sin pareja quedan; fraccionado usa el de su ramal
    assert (n, dif) == (2, 1)
