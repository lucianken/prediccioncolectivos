import numpy as np

from experiments.sentido_route_id import logica as L


def test_fase_ping_en_viaje_y_entre_viajes():
    a, b = [0.0, 4000.0], [3000.0, 7000.0]
    ts = [60, 1500, 2900, 3500, 9000 + 3600 * 2]
    k = [0, 0, 0, -1, -1]
    f = L.fase_ping(ts, k, a, b)
    assert list(f) == ["inicio", "medio", "fin", "entre_viajes", "fuera_de_viaje"]


def test_fase_ping_hueco_largo_no_es_entre_viajes():
    f = L.fase_ping([5000], [-1], [0.0, 9000.0], [1000.0, 9500.0])
    assert f[0] == "fuera_de_viaje"


def test_rid_mayoritario_exige_minimo():
    assert L.rid_mayoritario(["", "7", "7"]) == ""
    assert L.rid_mayoritario(["7", "7", "8", ""]) == "7"


def test_rid_central_ignora_las_puntas():
    ts = np.arange(0, 1000, 50.0)
    rids = ["viejo" if t < 250 else "nuevo" for t in ts]
    assert L.rid_central(ts, rids, 0, 950) == "nuevo"


def test_vuelta_cambia_al_salir():
    # viaje viejo 0-1000 con "A", cabecera 1000-1300 todavia "A", viaje nuevo desde 1300 con "B" desde 1360
    ts = np.arange(0, 2600, 60.0)
    rids = ["A" if t < 1360 else "B" for t in ts]
    v = L.vuelta(ts, rids, (0.0, 1000.0, "A"), (1300.0, 2580.0, "B"))
    assert v["d_nuevo"] == 80.0 and v["d_viejo"] == 20.0
    assert v["momento"] == "al salir (<= 2 min)"


def test_vuelta_cambia_en_la_cabecera_y_vacios():
    ts = np.arange(0, 2600, 60.0)
    rids = ["A" if t <= 1000 else ("" if t < 1200 else "B") for t in ts]
    v = L.vuelta(ts, rids, (0.0, 1000.0, "A"), (1300.0, 2580.0, "B"))
    assert v["momento"] == "en la cabecera (entre viajes)"
    assert v["d_nuevo"] < 0 and 0 < v["vacios"] < 1


def test_vuelta_arrastra_el_viejo():
    ts = np.arange(0, 4000, 60.0)
    rids = ["A" if t < 2200 else "B" for t in ts]
    v = L.vuelta(ts, rids, (0.0, 1000.0, "A"), (1300.0, 3900.0, "B"))
    assert v["momento"] == "> 10 min despues de salir" and v["d_viejo"] > 600


def test_rid_causal_no_mira_el_futuro():
    ts = [0.0, 100.0, 200.0, 300.0]
    rids = ["A", "B", "", "C"]
    assert L.rid_causal(ts, rids, 250.0) == "B"
    assert L.rid_causal(ts, rids, 2000.0, ventana_s=900) == ""


def test_mapa_dia_pureza():
    m = L.mapa_dia(["A", "A", "A", "B", ""], [0, 0, 1, 1, 0])
    assert m["A"][0] == 0 and abs(m["A"][1] - 2 / 3) < 1e-9 and m["A"][2] == 3
    assert m["B"] == (1, 1.0, 1)


def test_mapa_causal_solo_otros_coches_y_pasado():
    ts = [10, 20, 30, 40, 50, 60]
    vids = ["x", "y", "y", "y", "x", "z"]
    rids = ["A"] * 6
    grupos = [1, 0, 0, 0, 1, 1]
    m = L.MapaCausal(ts, vids, rids, grupos)
    # para x en t=45: otros coches antes de 45 -> y,y,y (grupo 0); los pings de x no cuentan
    assert m.grupo("A", 45, "x") == 0
    # para y en t=45: solo x (1 ping) -> menos de 3 -> sin dato
    assert m.grupo("A", 45, "y") == -1
    # t estricto: en t=20 los pings de ts=20 no cuentan
    assert m.grupo("A", 20, "z") == -1
    assert m.grupo("", 100, "z") == -1 and m.grupo("Q", 100, "z") == -1


def test_resultado():
    assert L.resultado(1, 1) == "correcto"
    assert L.resultado(0, 1) == "incorrecto"
    assert L.resultado(-1, 1) == "sin_dato"


def test_r1_sin_arrastre():
    ts, rids = [0.0, 60.0, 120.0], ["A", "A", ""]
    assert L.regla_r0(ts, rids, 130.0) == "A"
    assert L.regla_r1(ts, rids, 130.0) == ""
    assert L.regla_r1(ts, rids, 70.0) == "A"


def test_r2_ventana_y_vacio_posterior():
    ts, rids = [0.0, 60.0, 120.0], ["A", "B", ""]
    assert L.regla_r2(ts, rids, 130.0) == ""          # despues de B vino un vacio
    assert L.regla_r2([0.0, 60.0], ["A", "B"], 100.0) == "B"
    assert L.regla_r2([0.0], ["A"], 500.0) == ""       # ultimo ping fuera de los 3 min


def test_r3_descarta_racha_previa_a_la_cabecera():
    ts = [0.0, 60.0, 120.0, 180.0, 240.0]
    en_cab = [False, False, True, True, False]
    # el viejo "A" sigue despues de pasar por la cabecera: se descarta
    assert L.regla_r3(ts, ["A", "A", "A", "A", "A"], en_cab, 250.0) == ""
    # el nuevo "B" nace en la cabecera: vale
    assert L.regla_r3(ts, ["A", "A", "", "B", "B"], en_cab, 250.0) == "B"
    # sin visita a cabecera: igual que R1
    assert L.regla_r3(ts, ["A"] * 5, [False] * 5, 250.0) == "A"


def test_cerca_de():
    m = L.cerca_de([-34.6, -34.61], [-58.4, -58.4], [(-34.6, -58.4)], 300.0)
    assert list(m) == [True, False]


def test_estado_sentido():
    assert L.estado_sentido(True, [1, 1], 1) == "correcto"
    assert L.estado_sentido(True, [0], 1) == "viejo"
    assert L.estado_sentido(True, [0, 1], 1) == "sin"
    assert L.estado_sentido(False, [1], 1) == "sin"
