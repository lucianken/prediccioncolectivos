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
