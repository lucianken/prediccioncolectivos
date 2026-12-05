"""replay_e1: la pC sale de la carpeta de red.grabacion que se le pasa (no de una ruta fija)."""
import pandas as pd

from experiments.servicio_recorrido.metricas_v2 import replay_e1 as E


def _grab(d, nombre, filas):
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas, columns=["lote_ts", "id", "line", "shape_id", "p"]).to_parquet(d / nombre, index=False)


def test_cargar_prior_lee_la_carpeta_pedida(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _grab(a, "2026-09-15_prior.parquet", [(100, "v1", "39", "s1", 0.7), (100, "v1", "39", "s2", 0.3)])
    _grab(b, "2026-09-15_prior.parquet", [(100, "v1", "39", "s1", 0.1), (100, "v1", "39", "s2", 0.9)])
    assert E.cargar_prior("2026-09-15", "39", a) == {(100, "v1"): {"s1": 0.7, "s2": 0.3}}
    assert E.cargar_prior("2026-09-15", "39", b) == {(100, "v1"): {"s1": 0.1, "s2": 0.9}}


def test_cargar_prior_une_partes_y_filtra_linea_y_candidatos_nulos(tmp_path):
    _grab(tmp_path, "2026-09-15_prior.parquet", [(100, "v1", "39", "s1", 1.0), (100, "v9", "42", "x", 1.0)])
    _grab(tmp_path, "2026-09-15_prior_b.parquet", [(160, "v2", "39", "s2", 0.5), (160, "v3", "39", None, None)])
    assert E.cargar_prior("2026-09-15", "39", tmp_path) == {(100, "v1"): {"s1": 1.0}, (160, "v2"): {"s2": 0.5}}


def test_sin_grabacion_no_hay_prior(tmp_path):
    assert E.cargar_prior("2026-09-15", "39", tmp_path) is None
    _grab(tmp_path, "2026-09-15_prior.parquet", [(100, "v9", "42", "x", 1.0)])
    assert E.cargar_prior("2026-09-15", "39", tmp_path) is None
