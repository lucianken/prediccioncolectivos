import json, os, sys, glob, re, collections
sys.stdout.reconfigure(encoding="utf-8")
FO = "arreglar OSM/fuentes_oficiales"
for ln in ["39", "8", "21"]:
    f = glob.glob(f"{FO}/{ln}/GCBA_shape_epok*.json")[0]
    d = json.load(open(f, encoding="utf-8"))
    print(ln, d.keys() if isinstance(d, dict) else type(d))
    fs = d["features"]
    print(len(fs))
    for ft in fs[:12]:
        p = ft["properties"]
        g = ft["geometry"]
        print({k: v for k, v in p.items()}, g["type"], len(g["coordinates"]))
