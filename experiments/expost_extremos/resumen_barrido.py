"""Resumen del barrido (lee salidas/barrido.txt): por configuración, acuerdo 39D/E/F y 39A/B/C del ex post nuevo y cambios en el resto de líneas por clase."""
import re
from pathlib import Path

s = (Path(__file__).resolve().parent / "salidas/barrido.txt").read_text(encoding="utf-8")
for blk in s.split("##### ")[1:]:
    head = blk.split("\n")[0]
    todos = blk[blk.index("## todos"):blk.index("## mapa de foto")]
    ac = {m.group(1): float(m.group(2)) for m in re.finditer(r"CS=(39[A-F]) \(n \d+\): ex post acierta old [\d.]+ \| noext [\d.]+ \| new ([\d.]+)", todos)}
    base = re.search(r"\[new\] ramal base .*?: ([\d.]+); ramal A-F: ([\d.]+)", todos)
    resto = blk[blk.index("## resto"):]
    tabla = resto[:resto.index("\nresto por")]
    fila = [l for l in tabla.split("\n") if l.startswith("All")][0].split()
    cols = tabla.split("\n")[1].split()[1:]
    print(head, "| acuerdo", ac, "| base", base.groups(), "| resto: ", dict(zip(cols + ["All"], fila[1:])))
