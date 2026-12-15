"""Barrido de TERMINAL_M y EXT_TIE_M (red.geo_assign): 39 contra verdad_39 (1 de cada 6 días) y 3 días de octubre (10-04, 10-08, 10-12, todas las líneas)
contra CuandoSubo (validar_cs). Escribe salidas/barrido.txt. Reusa los pings de data/ml/expost_extremos/pings.
  python -m experiments.expost_extremos.barrido  (PYTHONPATH=.; Python313)"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONF = [(1000, 100), (1500, 100), (2500, 100)]


def run(*a):
    return subprocess.run([sys.executable, "-u", "-m", *a], cwd=ROOT, capture_output=True, text=True, env={**__import__("os").environ, "PYTHONPATH": "."}).stdout


def main():
    out = []
    for term, tie in CONF:
        tag = f"t{term}_i{tie}"
        run("experiments.expost_extremos.evaluar", "--tag", "v39", "--out", f"v39_{tag}", "--terminal", str(term), "--tie", str(tie), "--stride", "6", "--workers", "10")
        a = run("experiments.expost_extremos.medir_39", f"v39_{tag}")
        run("experiments.expost_extremos.evaluar", "--tag", "oct7", "--out", f"oct3_{tag}", "--terminal", str(term), "--tie", str(tie), "--stride", "3", "--workers", "3")
        b = run("experiments.expost_extremos.validar_cs", f"oct3_{tag}")
        out.append(f"##### TERMINAL_M {term} EXT_TIE_M {tie}\n{a}\n{b}\n")
        (HERE / "salidas/barrido.txt").write_text("\n".join(out), encoding="utf-8")
        print(tag, "listo", flush=True)


if __name__ == "__main__":
    main()
