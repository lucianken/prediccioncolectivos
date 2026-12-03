"""Comportamiento observable de la clasificacion de pasos fuera de V y de la ventana de historial."""
import numpy as np
import pandas as pd

from experiments.vara_capa1.fuera_de_v import clasificar as K
from experiments.vara_capa1.fuera_de_v import historial as H
from prediccion.replay import core
from red import geo_assign as G

DIRS = {"ida_a": 0, "ida_b": 0, "vuelta_a": 1, "vuelta_b": 1}
TODOS_OK = {s: None for s in DIRS}


def caso(**k):
    base = dict(k_ping=0, k_cruce=0, a_cruce=0.0, ts_ping=100.0, candidatos=["ida_a"], sentido="adelante",
                fuente="historial", dir_de=DIRS, motivo_de=TODOS_OK, sid_cruce="ida_a", rem_lista={})
    base.update(k)
    return K.clasificar(**base)


def test_paso_de_un_viaje_que_arranca_despues_del_ultimo_ping_es_cabecera_aunque_falten_candidatos():
    assert caso(k_ping=0, k_cruce=1, a_cruce=500.0, candidatos=[], sid_cruce="vuelta_a") == ("cabecera", "fin_viaje_anterior")
    assert caso(k_ping=None, k_cruce=1, a_cruce=500.0, sid_cruce="vuelta_a") == ("cabecera", "entre_viajes")


def test_mismo_viaje_sin_candidatos_da_el_motivo_del_servicio():
    fuera = {s: "coche_fuera_del_recorrido" for s in DIRS}
    assert caso(candidatos=[], motivo_de=fuera) == ("sin_cand", "coche_fuera_del_recorrido")
    mezcla = {**fuera, "ida_a": "sentido_incoherente"}
    assert caso(candidatos=[], motivo_de=mezcla) == ("sin_cand", "sentido_incoherente")


def test_sentido_confirmado_al_reves_del_viaje_real_es_sentido_equivocado():
    assert caso(candidatos=["vuelta_a", "vuelta_b"], sid_cruce="ida_b", fuente="geometria") == ("sentido", "geometria")


def test_sentido_sin_confirmar_no_es_sentido_equivocado():
    m = {**TODOS_OK, "ida_a": "sentido_incoherente"}
    assert caso(candidatos=["vuelta_a"], sentido="sin_confirmar", sid_cruce="ida_a", motivo_de=m) == \
        ("real_fuera", "sentido_incoherente")


def test_candidato_con_la_parada_detras_es_parada_atras():
    assert caso(rem_lista={"ida_a": -12.0}) == ("atras", "real_candidato")
    assert caso(candidatos=["ida_b"], rem_lista={"ida_b": -3.0}, sid_cruce="ida_a") == ("atras", "real_no_candidato")


def test_recorrido_real_descartado_por_perpendicular_es_real_fuera():
    m = {**TODOS_OK, "ida_b": "coche_fuera_del_recorrido"}
    assert caso(candidatos=["ida_a"], sid_cruce="ida_b", motivo_de=m) == ("real_fuera", "coche_fuera_del_recorrido")
    assert caso(sid_cruce="otro_shape") == ("real_fuera", "fuera_del_modelo")


def test_viaje_de_contiene_o_el_mas_cercano():
    trips = [(0.0, 100.0, "a"), (200.0, 300.0, "b")]
    assert K.viaje_de(trips, 50.0) == 0
    assert K.viaje_de(trips, 150.0) is None
    assert K.viaje_de(trips, 180.0, cercano=True) == 1
    assert K.viaje_de([], 1.0, cercano=True) is None


def test_ventana_cambia_las_dos_constantes_y_las_restaura():
    h0, g0 = core.HISTORY_S, G.HISTORY_WINDOW_S
    with H.ventana(3600.0):
        assert core.HISTORY_S == 3600.0 and G.HISTORY_WINDOW_S == 3600.0
    assert (core.HISTORY_S, G.HISTORY_WINDOW_S) == (h0, g0)


def test_ventana_larga_da_sentido_a_un_coche_que_avanzo_hace_mas_de_15_min():
    """Coche que avanzo 1 km por el recorrido hace 20 min y despues quedo quieto: con 15 min no hay sentido; con 30, si."""
    class Recta:
        def project(self, lat, lon):
            return lat * 1000.0, 0.0
    pings = [(0.0, 0.0, 0.0), (60.0, 0.5, 0.0), (120.0, 1.0, 0.0)] + [(t, 1.0, 0.0) for t in range(300, 1500, 60)]
    assert G.direction_from_history(pings, Recta()) == (False, G.REASON_NO_DIRECTION)
    with H.ventana(1800.0):
        assert G.direction_from_history(pings, Recta()) == (True, None)


def test_transiciones_cuenta_los_pasos_fuera_que_entran_a_v():
    ctrl = pd.DataFrame({"stop_id": ["s", "s", "s"], "t": [1, 1, 1], "vehicle": ["a", "b", "c"],
                         "tp": [100.0, 200.0, 2000.0], "in_v": [False, True, False], "visible": [True, True, True]})
    otra = ctrl.assign(in_v=[True, True, False])
    x = H.transiciones(ctrl, otra, None)
    assert len(x) == 2   # el paso a 2000 s queda fuera del conjunto <= 15 min
    assert x.set_index("vehicle").en_V_otra.to_dict() == {"a": True, "b": True}
    assert x.set_index("vehicle").estado_ctrl.to_dict() == {"a": "fuera", "b": "en_V"}


def test_resumen_separa_pasos_en_v_fuera_con_ping_y_sin_ping():
    df = pd.DataFrame({"tp": [100.0, 200.0, 300.0, np.nan], "in_v": [True, False, False, True],
                       "visible": [True, True, False, True], "pA": [0.5, np.nan, np.nan, 1.0],
                       "eta0": [120.0, np.nan, np.nan, 300.0], "unv_s": [np.nan] * 4, "past": [False] * 4})
    r = H.resumen(df)
    assert (r["pasos"], r["pasos_en_V"], r["pasos_fuera_ping"], r["pasos_sin_ping"]) == (3, 1, 1, 1)
    assert r["noan_todos"] == 2.5        # 1 - 0,5 del paso en V + 1 por cada paso fuera
    assert r["fantasma|n"] / r["fantasma|d"] == 1.0 / 1.5   # el coche con P = 1 no pasa
