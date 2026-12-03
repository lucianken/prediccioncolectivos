"""Etapa 0: clasificacion de las lineas por cabecera (shapes del export path_v4_l1_s1). Salida: etapa0_lineas.csv.
Cabecera = origen del shape; ramal = short_name. Para cada par de ramales distintos de la misma cabecera (todas las
combinaciones de shapes): solapamiento = fraccion del largo del shape A a <= 45 m del shape B (A = el mas corto);
divergencia = distancia a lo largo de A desde el origen hasta el primer tramo de >= 100 m a > 45 m de B.
Nivel por cabecera: unico (1 ramal) / separable (el peor par diverge a <= DIV_M) / compartido (si no).
Nivel de linea = el peor nivel de sus cabeceras. Correr desde 'prediccion colectivos' con Python313."""
import glob, json, re, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1/lines"
TOL, DIV_M, SUST = 45.0, 5000.0, 100.0
M = 111_320.0

def origin_of(name): return re.split(r"\s*\u2192", name.split(":", 1)[1].strip())[0].strip()

def dens(xy, step=5.0):
    seg = np.hypot(*np.diff(xy, axis=0).T); n = np.maximum(np.ceil(seg / step).astype(int), 1)
    d = [xy[:1]] + [xy[i] + (xy[i + 1] - xy[i]) * (np.arange(1, k + 1) / k)[:, None] for i, k in enumerate(n)]
    return np.vstack(d)

def pair(A, tb):
    """A (n,2) densificado a 5 m; tb = KDTree de B. -> (overlap, distancia a la primera divergencia en m)."""
    far = tb.query(A)[0] > TOL
    along = np.arange(len(A)) * 5.0
    ov = 1 - far.mean()
    k = int(SUST / 5)
    # primer indice i con far[i:i+k] todo True (o far hasta el final si queda < k)
    cs = np.concatenate([[0], np.cumsum(far)])
    run = np.flatnonzero((cs[k:] - cs[:-k]) == k) if len(A) >= k else np.array([], int)
    div = along[run[0]] if len(run) else (along[-1] if len(A) else 0.0)
    nunca = len(run) == 0
    return ov, float(div), nunca

rows = []
for f in sorted(glob.glob(str(EXPORT / "*.json")), key=lambda p: int(Path(p).stem) if Path(p).stem.isdigit() else 0):
    d = json.load(open(f, encoding="utf8")); L = Path(f).stem
    sh = d["shapes"]; pts = [np.asarray(s["points"], float).reshape(-1, 2) for s in sh]
    lat0 = np.mean([p[:, 0].mean() for p in pts]); lon0 = np.mean([p[:, 1].mean() for p in pts])
    xy = [np.column_stack([(p[:, 1] - lon0) * M * np.cos(np.radians(lat0)), (p[:, 0] - lat0) * M]) for p in pts]
    dn = [dens(x) for x in xy]; tr = [cKDTree(x) for x in dn]
    ram = [s["short_name"].replace(" ", "") for s in sh]; org = [origin_of(s["name"]) for s in sh]
    cabs = {}
    for i, o in enumerate(org): cabs.setdefault(o, []).append(i)
    info = []
    for o, idx in cabs.items():
        rs = sorted({ram[i] for i in idx})
        if len(rs) < 2:
            info.append(dict(cab=o, n=1, ovl=np.nan, div=0.0, nunca=False, nivel="unico", ramales=rs)); continue
        pr = {}
        for a in range(len(idx)):
            for b in range(len(idx)):
                ia, ib = idx[a], idx[b]
                if ram[ia] == ram[ib] or len(dn[ia]) > len(dn[ib]) or (len(dn[ia]) == len(dn[ib]) and ia > ib): continue
                r = pair(dn[ia], tr[ib]); key = tuple(sorted((ram[ia], ram[ib])))
                if key not in pr or r[1] < pr[key][1]: pr[key] = r    # por par de ramales: la variante de shape mas separable
        vals = list(pr.values())
        ovs = [v[0] for v in vals]; divs = [v[1] for v in vals]; nun = [v[2] for v in vals]
        # cabecera: el peor par de ramales (el que mas tarda en divergir)
        info.append(dict(cab=o, n=len(rs), ovl=float(np.max(ovs)), div=float(np.max(divs)), nunca=bool(any(nun)), ramales=rs,
                         nivel="separable" if np.max(divs) <= DIV_M else "compartido"))
    multi = [c for c in info if c["n"] >= 2]
    ordr = {"unico": 0, "separable": 1, "compartido": 2}
    nivel = max((c["nivel"] for c in info), key=lambda x: ordr[x]) if info else "unico"
    rows.append(dict(line=L, n_shapes=len(sh), n_ramales=len({r for r in ram}), n_cabeceras=len(info), n_cab_multi=len(multi),
        max_ramales_cab=max(c["n"] for c in info), nivel=nivel, multi=bool(multi),
        ovl_max=round(max([c["ovl"] for c in multi], default=np.nan), 3), div_max_m=round(max([c["div"] for c in multi], default=np.nan), 0),
        div_min_m=round(min([c["div"] for c in multi], default=np.nan), 0),
        cabeceras_multi="; ".join(f"{c['cab']} ({c['n']}: {','.join(c['ramales'])}; ovl {c['ovl']:.2f}, div {c['div']:.0f} m, {c['nivel']})" for c in multi)))
df = pd.DataFrame(rows); df.to_csv(HERE / "etapa0_lineas.csv", index=False, encoding="utf-8")
print(df.nivel.value_counts()); print("multi:", df.multi.sum()); print(",".join(df[df.multi].line.astype(str)))
print(df[df.multi][["line","n_ramales","n_cab_multi","ovl_max","div_max_m","nivel"]].to_string())
