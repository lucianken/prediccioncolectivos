"""Comportamiento de la verdad con ramal de CuandoSubo: emparejamiento cruce <-> viaje, filtro y y en t."""
import math

from experiments.vara_capa1.verdad_cs_39 import verdad_cs as V

PARADAS = {"382202": {"s1", "s2"}, "382208": {"s1", "s3"}, "propio_39D_ida": {"s2"}}
VIAJES = [(0.0, 1000.0, "382202"), (1500.0, 3000.0, "382208"), (4000.0, 5000.0, V.NO_USABLE)]


def test_cruce_en_viaje_que_sirve_la_parada_cuenta():
    kept, gaps = V.filtrar([(500.0, 480.0, 520.0, True)], [], VIAJES, PARADAS, "s1")
    assert [k[0] for k in kept] == [500.0] and gaps == []


def test_cruce_en_viaje_cuyo_ramal_no_tiene_la_parada_se_descarta():
    kept, gaps = V.filtrar([(2000.0, 1990.0, 2010.0, True)], [], VIAJES, PARADAS, "s2")
    assert kept == [] and gaps == []


def test_cruce_sin_viaje_o_con_viaje_no_usable_es_no_verificable():
    c = {}
    kept, gaps = V.filtrar([(1200.0, 1190.0, 1210.0, True), (4500.0, 4490.0, 4510.0, True)], [], VIAJES, PARADAS, "s1", c)
    assert kept == [] and len(gaps) == 2 and c["sin_viaje"] == 1 and c["no_usable"] == 1


def test_cruce_entre_dos_viajes_va_al_de_mayor_solapamiento():
    # [990, 1600] se solapa 10 s con el primer viaje y 100 s con el segundo (B, que tiene s3)
    assert V.viaje_de(VIAJES, 990.0, 1600.0) == "382208"


def test_fraccionado_usa_su_propia_lista_de_paradas():
    v = [(0.0, 1000.0, "propio_39D_ida")]
    assert V.filtrar([(10.0, 5.0, 15.0, True)], [], v, PARADAS, "s1")[0] == []
    assert len(V.filtrar([(10.0, 5.0, 15.0, True)], [], v, PARADAS, "s2")[0]) == 1


def test_hueco_de_viaje_que_no_sirve_se_descarta_y_el_de_viaje_que_sirve_queda():
    h = [(2000.0, 1800.0, 2500.0, False)]
    assert V.filtrar([], h, VIAJES, PARADAS, "s2")[1] == []
    assert V.filtrar([], h, VIAJES, PARADAS, "s3")[1] == h


def test_verdad_en_t():
    firmes = [(100.0, 90.0, 110.0, True), (5000.0, 4990.0, 5010.0, True)]
    assert V.verdad_en(firmes, [], 0.0) == 1.0
    assert V.verdad_en(firmes, [], 100.0) == 0.0            # el paso en t no cuenta; el siguiente esta a > 40 min
    assert math.isnan(V.verdad_en(firmes, [(0.0, 200.0, 900.0, False)], 150.0))
    assert V.verdad_en(firmes, [(0.0, 200.0, 900.0, False)], 50.0) == 1.0


def test_viaje_en_curso_o_proximo_dentro_de_la_espera():
    assert V.en_curso(VIAJES, 500.0) == "382202"
    assert V.en_curso(VIAJES, 1100.0) == "382208"           # arranca en 400 s
    assert V.en_curso(VIAJES, 3100.0) == V.NO_USABLE        # el proximo (no usable) arranca en 900 s
    assert V.en_curso([(5000.0, 6000.0, "382202")], 3000.0) is None   # arranca en 2000 s > 1200 s de espera
