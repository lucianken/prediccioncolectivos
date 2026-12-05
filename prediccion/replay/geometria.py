"""Geometría (recorridos + paquete del modelo) con que corre una medición del replay, y su huella para el `meta.json`.

Regla (2026-12-05, decisión del usuario): todo día ≤ 2026-11-24 se mide con **G1**: los `line_shapes` de proyectoconsola
en el commit 89bdc9c (el previo a c2bb8ec, OSM 2026-10-20; 652 shapes; idéntico a `backup_line_shapes_2026-11-26/`) y el
export `data/ml/export/path_v4_l1_s1`. G1 no está en el árbol de proyectoconsola: se extrae con `git archive` de ese commit
a `data/ml/recorridos/<commit>/line_shapes/` (fuera de git, se regenera solo) y se verifica su huella.

`huella_dir` = sha256 sobre (nombre relativo, sha256 del contenido) de los `*.json` de la carpeta, en orden: misma huella =
mismos recorridos, sin importar dónde estén.
"""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONSOLA = ROOT.parent / "proyectoconsola"

G1_COMMIT = "89bdc9c886ebe40e44838779b6a083d10c47dd27"
G1_EXPORT = ROOT / "data/ml/export/path_v4_l1_s1"
G1_DIR = ROOT / "data/ml/recorridos" / G1_COMMIT[:7] / "line_shapes"
MARCA = "ORIGEN.json"


def huella_dir(d) -> str:
    d = Path(d)
    h = hashlib.sha256()
    for f in sorted(d.rglob("*.json"), key=lambda p: p.relative_to(d).as_posix()):
        if f.name == MARCA:
            continue
        h.update(f.relative_to(d).as_posix().encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def extraer(commit: str, destino, repo=CONSOLA, ruta: str = "data/line_shapes") -> Path:
    """Extrae `ruta` de `repo` en `commit` a `destino` (lo crea; si ya existe con la marca de ese commit no hace nada)."""
    destino = Path(destino)
    marca = destino / MARCA
    if marca.exists():
        m = json.loads(marca.read_text(encoding="utf-8"))
        if m.get("commit") != commit:
            raise ValueError(f"{destino} es del commit {m.get('commit')}, no de {commit}")
        return destino
    tar = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit, ruta], check=True,
                         capture_output=True).stdout
    tmp = destino.with_name(destino.name + ".tmp")
    tmp.mkdir(parents=True, exist_ok=True)
    pre = ruta.rstrip("/") + "/"
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for m in t.getmembers():
            if not m.isfile() or not m.name.startswith(pre):
                continue
            rel = Path(m.name[len(pre):])
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError(f"ruta inválida en el archivo: {m.name}")
            out = tmp / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(t.extractfile(m).read())
    (tmp / MARCA).write_text(json.dumps({"repo": "proyectoconsola", "commit": commit, "ruta": ruta,
                                         "sha256": huella_dir(tmp)}, indent=1), encoding="utf-8")
    tmp.replace(destino)
    return destino


def g1_dir() -> Path:
    """Carpeta de los recorridos G1, extraída si falta."""
    return extraer(G1_COMMIT, G1_DIR)


def describir_recorridos(d) -> dict:
    """{dir, sha256, commit?}: commit si la carpeta se extrajo de un commit (marca) o si está limpia en un repo git."""
    d = Path(d)
    out = {"dir": str(d), "sha256": huella_dir(d)}
    marca = d / MARCA
    if marca.exists():
        m = json.loads(marca.read_text(encoding="utf-8"))
        if m.get("sha256") != out["sha256"]:
            raise ValueError(f"{d}: la huella no coincide con la de la extracción ({m.get('sha256')})")
        out.update(repo=m.get("repo"), commit=m.get("commit"))
        return out
    try:
        r = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
        sucio = subprocess.run(["git", "-C", str(d), "status", "--porcelain", "--", "."], check=True,
                               capture_output=True, text=True).stdout.strip()
        out["commit"] = r.stdout.strip() + (" (con cambios sin commitear)" if sucio else "")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return out


def describir_export(d) -> dict:
    """{dir, model_version, sha256 de lines/, sha256 del onnx}."""
    d = Path(d)
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    onnx = d / man.get("onnx", {}).get("file", "path_eta.onnx")
    return {"dir": str(d), "model_version": man.get("model_version"), "lines_sha256": huella_dir(d / "lines"),
            "onnx_sha256": hashlib.sha256(onnx.read_bytes()).hexdigest() if onnx.exists() else None,
            "reshaped_from": man.get("reshaped_from")}


def meta(model_dir, shapes_dir) -> dict:
    """Bloque `geometria` del meta.json de una corrida."""
    return {"recorridos": describir_recorridos(shapes_dir), "export": describir_export(model_dir)}
