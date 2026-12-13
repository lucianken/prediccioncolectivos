"""Comportamiento de la réplica del parche de ramal CuandoSubo (regla.py)."""
import numpy as np

from experiments.cs_app_capa1 import regla as R
from red.recorrido import Evaluado, RecorridoCoche

ROUTES = {
    "10": {"longName": "JCCABA039", "shortName": "39A", "description": "Barracas - Chacarita: R1 a Chacarita"},
    "11": {"longName": "JCCABA039", "shortName": "39B", "description": "Barracas - Chacarita x  Colegiales: R2 a Chacarita "},
    "12": {"longName": "JCCABA039", "shortName": "39D", "description": "R1 hasta Constitución"},
    "13": {"longName": "JCCABA132", "shortName": "132A", "description": "a Retiro"},
    "14": {"longName": "JCCABA099", "shortName": "99A", "description": "a Correo Central"},
}
T_A = "JCCABA039|39A|Barracas - Chacarita: R1 a Chacarita"
T_B = "JCCABA039|39B|Barracas - Chacarita x Colegiales: R2 a Chacarita"
TABLA = {T_A: {"shape_ids": ["A_ida"]}, T_B: {"shape_ids": ["B_ida"]},
         "JCCABA099|99A|a Correo Central": {"shape_ids": ["R_ida"]}}


def rc(*ev):
    return RecorridoCoche("39", {"lat": 0, "lon": 0, "ts": 0}, True, False, list(ev), 3)


def ok(s, d=100.0):
    return Evaluado(s, 5.0, d, True, None)


def sin(s, d=100.0):
    return Evaluado(s, 5.0, d, False, "sin_sentido")


def incoh(s, d=100.0):
    return Evaluado(s, 5.0, d, False, "sentido_incoherente")


def fuera(s):
    return Evaluado(s, 300.0, None, False, "coche_fuera_del_recorrido")


TS = np.array([100.0, 200.0, 300.0])
PASA = {"A_ida", "B_ida"}               # la parada está adelante en A y B de ida


def p(r):
    return R.p_parada(r, lambda e: e.shape_id in PASA)[0]


def test_terna_con_espacios_colapsados_y_solo_de_la_linea_del_coche():
    assert R.terna(ROUTES, "11", "39") == T_B
    assert R.terna(ROUTES, "13", "39") is None          # ruta de la 132 en un coche de la 39
    assert R.terna(ROUTES, "14", "106") == "JCCABA099|99A|a Correo Central"   # 99A es la 106
    assert R.terna(ROUTES, "99", "39") is None and R.terna(ROUTES, "", "39") is None


def test_sin_dato_igual_a_v0():
    base = rc(ok("A_ida"), ok("C_ida"))
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["", "", ""], 250.0)
    assert r["only"] is None and p(r["rc"]) == p(base) == 0.5


def test_terna_fuera_de_la_tabla_igual_a_v0():
    base = rc(ok("A_ida"), ok("C_ida"))
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["12", "12", "12"], 250.0)   # 39D: no está en la tabla
    assert r["terna"] is not None and not r["en_tabla"] and r["only"] is None and p(r["rc"]) == 0.5


def test_interseccion_vacia_igual_a_v0():
    base = rc(ok("A_ida"), ok("C_ida"), fuera("B_ida"))     # la terna dice B, pero B no es compatible con la posición
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["11", "11", "11"], 250.0)
    assert r["only"] is None and p(r["rc"]) == 0.5


def test_restringe_a_la_terna():
    base = rc(ok("A_ida"), ok("C_ida"))
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["10", "10", "10"], 250.0)
    assert r["only"] == ["A_ida"] and p(r["rc"]) == 1.0


def test_sin_sentido_se_fuerza_hacia_adelante():
    # v0 tiene un candidato de sentido conocido (C) y A sin sentido: v0 no usa A; con la terna A, A pasa a candidato
    base = rc(ok("C_ida"), sin("A_ida"))
    assert p(base) == 0.0
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["10", "10", "10"], 250.0)
    assert [e.shape_id for e in r["rc"].candidatos] == ["A_ida"] and r["rc"].candidatos[0].sentido_conocido
    assert p(r["rc"]) == 1.0


def test_incoherente_no_se_fuerza_y_el_coche_queda_sin_candidatos():
    base = rc(ok("C_ida"), incoh("A_ida"))
    r = R.identificar(base, ROUTES, TABLA, "39", TS, ["10", "10", "10"], 250.0)
    assert r["only"] == ["A_ida"] and r["rc"].candidatos == [] and p(r["rc"]) == 0.0


def test_route_id_posterior_a_t_se_ignora():
    base = rc(ok("A_ida"), ok("B_ida"), ok("C_ida"))
    rids = ["10", "10", "11"]                           # el ping de las 300 trae B
    r = R.identificar(base, ROUTES, TABLA, "39", TS, rids, 250.0)
    assert r["rid"] == "10" and r["only"] == ["A_ida"]
    assert R.identificar(base, ROUTES, TABLA, "39", TS, rids, 300.0)["only"] == ["B_ida"]
    assert R.identificar(base, ROUTES, TABLA, "39", TS, rids, 50.0)["only"] is None    # antes del primer ping
