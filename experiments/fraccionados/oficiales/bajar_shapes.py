"""Baja data/line_shapes/*.json de origin/main de proyectoconsola (solo lectura) a datos/line_shapes."""
import subprocess, sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "datos", "line_shapes")
os.makedirs(OUT, exist_ok=True)
names = subprocess.run(["git", "-C", "proyectoconsola", "ls-tree", "--name-only", "origin/main", "data/line_shapes/"],
                       capture_output=True, text=True, encoding="utf-8").stdout.split()
n = 0
for p in names:
    if not p.endswith(".json"):
        continue
    raw = subprocess.run(["git", "-C", "proyectoconsola", "show", "origin/main:" + p], capture_output=True).stdout
    with open(os.path.join(OUT, os.path.basename(p)), "wb") as f:
        f.write(raw)
    n += 1
print(n, "archivos")
d = json.load(open(os.path.join(OUT, "39.json"), encoding="utf-8"))
print([k for k in d if k != "ramales"])
for r in d["ramales"]:
    print({k: (v if k != "points" else len(v)) for k, v in r.items()})
