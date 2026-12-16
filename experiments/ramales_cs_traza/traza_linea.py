"""¿Los ramales que informa CuandoSubo hacen recorridos distintos en la calle?

Para una línea: separa los viajes ex post de los 7 días de octubre según el ramal de CuandoSubo
(shortName de la terna del viaje), mide cuánto se apartan sus pings de los recorridos cargados
(proyectoconsola/data/line_shapes, base OSM + capa propia) y dibuja las trazas de cada grupo.

Uso: python traza_linea.py <línea> [<línea> ...]
Entradas (fuera de git): data/ml/expost_extremos/pings/oct7/*.pkl y data/ml/expost_extremos/oct7_terna.parquet.
Salida: experiments/ramales_cs_traza/<línea>/ (mapa PNG y resumen.txt).
"""
import glob
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "ml" / "expost_extremos"
SHAPES = ROOT.parent / "proyectoconsola" / "data" / "line_shapes"
OUT = Path(__file__).resolve().parent
FUERA_M = 100.0          # ping "fuera" de todos los recorridos cargados
MAX_TRAZAS = 120         # trazas dibujadas por grupo
R = 6371000.0


def puntos(r):
    pts = []
    for p in r["points"]:
        if isinstance(p, dict):
            pts.append((p["lat"], p.get("lng", p.get("lon"))))
        else:
            pts.append((p[0], p[1]))
    return np.array(pts, dtype=float)


def xy(lat, lon, lat0):
    return np.radians(lon) * R * np.cos(np.radians(lat0)), np.radians(lat) * R


def dist_min(px, py, segs):
    """Distancia mínima (m) de cada punto a un conjunto de segmentos [(ax, ay, bx, by)]."""
    ax, ay, bx, by = segs.T
    dx, dy = bx - ax, by - ay
    L2 = np.where(dx * dx + dy * dy == 0, 1e-9, dx * dx + dy * dy)
    out = np.full(px.shape, np.inf)
    for i in range(0, len(px), 2000):
        X, Y = px[i:i + 2000, None], py[i:i + 2000, None]
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
        d = np.hypot(ax + t * dx - X, ay + t * dy - Y)
        out[i:i + 2000] = d.min(axis=1)
    return out


def ramal_cs(t_post, t_all):
    t = t_post if t_post and t_post != "SIN_DATO" and not t_post.startswith("OTRA_LINEA") else t_all
    if not t or t == "SIN_DATO" or t.startswith("OTRA_LINEA"):
        return None
    p = t.split("|")
    return p[1].strip() if len(p) > 2 else None


def analizar(linea):
    with open(SHAPES / f"{linea}.json", encoding="utf-8") as f:
        ramales = json.load(f)["ramales"]
    shapes = [(str(r["shapeId"]), r.get("officialRef") or r.get("shortName") or "", puntos(r)) for r in ramales]
    lat0 = float(np.mean(np.concatenate([s[2][:, 0] for s in shapes])))
    segs = []
    for _, _, p in shapes:
        x, y = xy(p[:, 0], p[:, 1], lat0)
        segs.append(np.column_stack([x[:-1], y[:-1], x[1:], y[1:]]))
    segs = np.concatenate(segs)

    ter = pd.read_parquet(DATA / "oct7_terna.parquet", columns=["line", "vehicle_id", "t_ini", "T_post", "T_all"])
    ter = ter[ter.line == str(linea)]
    etiqueta = {(r.vehicle_id, int(r.t_ini)): ramal_cs(r.T_post, r.T_all) for r in ter.itertuples()}

    grupos = defaultdict(list)
    for f in sorted(glob.glob(str(DATA / "pings" / "oct7" / "*.pkl"))):
        with open(f, "rb") as fh:
            for v in pickle.load(fh):
                if str(v["line"]) != str(linea):
                    continue
                g = etiqueta.get((v["vehicle_id"], int(v["t_ini"])))
                lats, lons = np.asarray(v["lats"], float), np.asarray(v["lons"], float)
                if len(lats) < 5:
                    continue
                px, py = xy(lats, lons, lat0)
                d = dist_min(px, py, segs)
                grupos[g or "sin dato"].append((lats, lons, d))

    out = OUT / str(linea)
    out.mkdir(parents=True, exist_ok=True)
    lineas_txt = [f"Línea {linea}: recorridos cargados " + ", ".join(f"{s[0]} ({s[1]})" for s in shapes),
                  f"Ping fuera = a más de {FUERA_M:.0f} m de todos los recorridos cargados.", ""]
    orden = sorted(grupos, key=lambda g: (g == "sin dato", -len(grupos[g])))
    for g in orden:
        vs = grupos[g]
        frac = np.array([np.mean(d > FUERA_M) for _, _, d in vs])
        allp = np.concatenate([d for _, _, d in vs])
        lineas_txt.append(
            f"{g}: {len(vs)} viajes; pings fuera {100 * np.mean(allp > FUERA_M):.1f} %; "
            f"viajes con ≥ 20 % de pings fuera {100 * np.mean(frac >= 0.2):.1f} %; "
            f"mediana de distancia {np.median(allp):.0f} m, p90 {np.percentile(allp, 90):.0f} m")
    (out / "resumen.txt").write_text("\n".join(lineas_txt) + "\n", encoding="utf-8")
    print("\n".join(lineas_txt))

    # mapa: un panel por grupo con trazas + pings fuera resaltados
    principales = [g for g in orden if g != "sin dato"][:4]
    n = len(principales)
    fig, axes = plt.subplots(1, n, figsize=(7 * n, 8), squeeze=False)
    colores = ["#1f6fd1", "#e8710a", "#2a9d3a", "#9b30d9"]
    allx = np.concatenate([s[2][:, 1] for s in shapes])
    ally = np.concatenate([s[2][:, 0] for s in shapes])
    for k, g in enumerate(principales):
        ax = axes[0][k]
        for _, _, p in shapes:
            ax.plot(p[:, 1], p[:, 0], color="#888", lw=5, alpha=0.5, zorder=1)
        rng = np.random.default_rng(0)
        vs = grupos[g]
        idx = rng.choice(len(vs), size=min(MAX_TRAZAS, len(vs)), replace=False)
        for i in idx:
            lats, lons, d = vs[i]
            ax.plot(lons, lats, color=colores[k], lw=0.6, alpha=0.25, zorder=2)
            m = d > FUERA_M
            ax.scatter(lons[m], lats[m], s=3, color="#d62728", alpha=0.5, zorder=3, linewidths=0)
            allx = np.concatenate([allx, lons]); ally = np.concatenate([ally, lats])
        frac = 100 * np.mean(np.concatenate([d for _, _, d in vs]) > FUERA_M)
        ax.set_title(f"CuandoSubo dice {g}: {len(vs)} viajes, {frac:.1f} % de pings fuera", fontsize=11)
        ax.set_aspect(1 / np.cos(np.radians(lat0)))
        ax.tick_params(labelsize=7)
    for k in range(n):
        ax = axes[0][k]
        ax.set_xlim(np.percentile(allx, 0.5) - 0.01, np.percentile(allx, 99.5) + 0.01)
        ax.set_ylim(np.percentile(ally, 0.5) - 0.01, np.percentile(ally, 99.5) + 0.01)
    fig.suptitle(f"Línea {linea}: trazas GPS por ramal de CuandoSubo (gris = recorridos cargados; rojo = pings a más de {FUERA_M:.0f} m)",
                 fontsize=13)
    fig.tight_layout()
    fig.savefig(out / f"mapa_{linea}.png", dpi=150)
    print("mapa:", out / f"mapa_{linea}.png")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        analizar(a)
