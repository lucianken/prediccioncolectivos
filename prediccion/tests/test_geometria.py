"""prediccion/replay/geometria.py: extracción de recorridos de un commit y huella, sobre un repo git temporal."""
import json
import shutil
import subprocess

import pytest

from prediccion.replay import geometria as G

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="sin git")


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "consola"
    (r / "data/line_shapes").mkdir(parents=True)
    git(r, "init", "-q")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    (r / "data/line_shapes/39.json").write_text(json.dumps({"ramales": [{"shapeId": "a"}]}), encoding="utf-8")
    (r / "data/line_shapes/index.json").write_text("{}", encoding="utf-8")
    git(r, "add", ".")
    git(r, "commit", "-qm", "viejo")
    viejo = git(r, "rev-parse", "HEAD")
    (r / "data/line_shapes/39.json").write_text(json.dumps({"ramales": [{"shapeId": "b"}]}), encoding="utf-8")
    git(r, "commit", "-qam", "nuevo")
    return r, viejo


def test_extrae_el_contenido_del_commit_pedido_no_el_del_arbol(repo, tmp_path):
    r, viejo = repo
    d = G.extraer(viejo, tmp_path / "g" / "line_shapes", repo=r)
    assert json.loads((d / "39.json").read_text(encoding="utf-8"))["ramales"][0]["shapeId"] == "a"
    meta = G.describir_recorridos(d)
    assert meta["commit"] == viejo and meta["repo"] == "proyectoconsola"


def test_huella_no_depende_de_la_ubicacion_y_cambia_con_el_contenido(repo, tmp_path):
    r, viejo = repo
    d = G.extraer(viejo, tmp_path / "g" / "line_shapes", repo=r)
    copia = tmp_path / "copia"
    shutil.copytree(d, copia)
    (copia / G.MARCA).unlink()
    assert G.huella_dir(copia) == G.huella_dir(d)
    assert G.huella_dir(copia) != G.huella_dir(r / "data/line_shapes")


def test_extraer_de_nuevo_no_pisa_y_rechaza_otro_commit(repo, tmp_path):
    r, viejo = repo
    destino = tmp_path / "g" / "line_shapes"
    G.extraer(viejo, destino, repo=r)
    assert G.extraer(viejo, destino, repo=r) == destino
    with pytest.raises(ValueError):
        G.extraer(git(r, "rev-parse", "HEAD"), destino, repo=r)


def test_describir_detecta_recorridos_tocados_despues_de_extraer(repo, tmp_path):
    r, viejo = repo
    d = G.extraer(viejo, tmp_path / "g" / "line_shapes", repo=r)
    (d / "39.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        G.describir_recorridos(d)


def test_carpeta_en_repo_registra_commit_y_si_tiene_cambios(repo):
    r, _ = repo
    d = r / "data/line_shapes"
    assert G.describir_recorridos(d)["commit"] == git(r, "rev-parse", "HEAD")
    (d / "39.json").write_text("{}", encoding="utf-8")
    assert "sin commitear" in G.describir_recorridos(d)["commit"]
