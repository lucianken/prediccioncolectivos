"""Corrida final con los parámetros de `red` (TERMINAL_M, EXT_TIE_M): 39 (186 días, verdad_39) y los 7 días de octubre (todas las líneas)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for tag, w in (("v39", "8"), ("oct7", "7")):
    subprocess.run([sys.executable, "-u", "-m", "experiments.expost_extremos.evaluar", "--tag", tag, "--workers", w], cwd=ROOT, env={**os.environ, "PYTHONPATH": "."})
