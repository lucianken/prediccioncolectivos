"""Línea 152: ramales oficiales (CNRT / GCBA) contra recorridos OSM (G1) y lo que hacen los coches.

1. Geometría: largo, extremos y separación de cada trazado oficial (GeoJSON epok de GCBA) contra los recorridos OSM de G1
   (muestreo cada 50 m, distancia al otro trazado; separación = primer punto a > 45 m sostenido 200 m).
2. Separaciones entre recorridos OSM del mismo sentido (común 2499214/2499200 contra semirrápido 13945386/13945387).
3. Viajes (salidas/dias/, de viajes_dia.py: pings completos, segmentador de la vara) clasificados por lo que se ve:
   dónde termina (ida) o arranca (vuelta) y por qué tramo separado común / semirrápido pasa.
Salidas en salidas/.
  python experiments/fraccionados/152/fraccionados_152.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "salidas"
PC = AQUI.parents[2]
G1 = PC / "data/ml/recorridos/89bdc9c/line_shapes/152.json"
OF = PC.parent / "arreglar OSM/fuentes_oficiales/152/GCBA_shape_epok_geojson_2026-11-26.json"
UMBRAL, PASO, SOSTEN = 45.0, 50.0, 200.0

# sentido: ida = La Boca -> Olivos
OSM_SENTIDO = {"2499214": "ida", "13945386": "ida", "2499200": "vuelta", "13945387": "vuelta"}
OSM_NOMBRE = {"2499214": "común", "2499200": "común", "13945386": "semirrápido", "13945387": "semirrápido"}
COMUN = {"ida": "2499214", "vuelta": "2499200"}
SEMI = {"ida": "13945386", "vuelta": "13945387"}


def xy(latlon: np.ndarray, lat0: float = -34.58) -> np.ndarray:
    return np.c_[latlon[:, 1] * 111_320 * np.cos(np.radians(lat0)), latlon[:, 0] * 110_540]


def cum(p: np.ndarray) -> np.ndarray:
    return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def muestrear(p: np.ndarray, paso: float = PASO) -> tuple[np.ndarray, np.ndarray]:
    c = cum(p)
    s = np.arange(0, c[-1], paso)
    return s, np.c_[np.interp(s, c, p[:, 0]), np.interp(s, c, p[:, 1])]


def dist_a(q: np.ndarray, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Distancia de cada punto q a la polilínea p y km a lo largo de p de la proyección."""
    a, b = p[:-1], p[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
    c = cum(p)
    dmin = np.full(len(q), np.inf)
    km = np.zeros(len(q))
    for i in range(0, len(q), 200):
        qq = q[i:i + 200, None, :]
        t = np.clip(((qq - a) * ab).sum(2) / L2, 0, 1)
        pr = a + t[..., None] * ab
        d = np.hypot(*(qq - pr).transpose(2, 0, 1))
        j = d.argmin(1)
        dmin[i:i + 200] = d[np.arange(len(j)), j]
        km[i:i + 200] = c[j] + t[np.arange(len(j)), j] * np.sqrt(L2[j])
    return dmin, km


def tramos_fuera(s: np.ndarray, d: np.ndarray) -> list[tuple[float, float, float]]:
    """Tramos sostenidos (>= SOSTEN m) a > UMBRAL: (km desde, km hasta, distancia máxima)."""
    fuera = d > UMBRAL
    res, i = [], 0
    while i < len(s):
        if fuera[i]:
            j = i
            while j + 1 < len(s) and fuera[j + 1]:
                j += 1
            if s[j] - s[i] >= SOSTEN:
                res.append((s[i] / 1000, s[j] / 1000, float(d[i:j + 1].max())))
            i = j + 1
        else:
            i += 1
    return res


def cargar_geom():
    osm = {}
    for r in json.load(open(G1, encoding="utf-8"))["ramales"]:
        ll = np.array(r["points"], float)
        osm[r["shapeId"]] = {"name": r["name"], "ll": ll, "p": xy(ll), "stops": r["stops"]}
    of = {}
    for f in json.load(open(OF, encoding="utf-8"))["features"]:
        pr = f["properties"]
        ll = np.array(f["geometry"]["coordinates"], float)[:, ::-1]
        sentido = "ida" if pr["sentido"] == "IDA" else "vuelta"
        of[pr["l_r_s"]] = {"ramal": pr["Recorrido"], "sentido": sentido, "modalidad": pr["modalidad"],
                           "desde": pr["desde"], "hasta": pr["hasta"], "ll": ll, "p": xy(ll)}
    return osm, of


def geometria(osm, of):
    filas = []
    for k, o in sorted(of.items()):
        s, q = muestrear(o["p"])
        L = cum(o["p"])[-1] / 1000
        mejor = None
        for sid, r in osm.items():
            if OSM_SENTIDO[sid] != o["sentido"]:
                continue
            d, km = dist_a(q, r["p"])
            fr = float((d > UMBRAL).mean())
            if mejor is None or fr < mejor[1]:
                mejor = (sid, fr, d, km)
        sid, fr, d, km = mejor
        r = osm[sid]
        Lo = cum(r["p"])[-1] / 1000
        fin_o, ini_o = o["ll"][-1], o["ll"][0]
        dfin = float(np.hypot(*(xy(fin_o[None])[0] - r["p"][-1])))
        dini = float(np.hypot(*(xy(ini_o[None])[0] - r["p"][0])))
        filas.append({"oficial": k, "ramal": o["ramal"], "sentido": o["sentido"], "modalidad": o["modalidad"],
                      "largo_km": round(L, 1), "inicio": f"{ini_o[0]:.5f}, {ini_o[1]:.5f}",
                      "fin": f"{fin_o[0]:.5f}, {fin_o[1]:.5f}", "osm_mas_parecido": sid, "osm_largo_km": round(Lo, 1),
                      "fuera_45m_%": round(100 * fr, 1),
                      "tramos_fuera": "; ".join(f"{a:.2f}-{b:.2f} km (max {m:.0f} m)" for a, b, m in tramos_fuera(s, d)),
                      "inicio_a_inicio_osm_m": round(dini), "fin_a_fin_osm_m": round(dfin),
                      "inicio_en_km_osm": round(float(km[0]) / 1000, 2), "fin_en_km_osm": round(float(km[-1]) / 1000, 2)})
    G = pd.DataFrame(filas)
    G.to_csv(OUT / "oficial_vs_osm.csv", index=False)
    print(G.to_string())
    return G


def separaciones(osm):
    filas = {}
    for sentido in ("ida", "vuelta"):
        for a, b in ((COMUN[sentido], SEMI[sentido]), (SEMI[sentido], COMUN[sentido])):
            s, q = muestrear(osm[a]["p"])
            d, _ = dist_a(q, osm[b]["p"])
            t = tramos_fuera(s, d)
            filas[a] = t
            print(sentido, a, "vs", b, "largo", round(cum(osm[a]["p"])[-1] / 1000, 2), "tramos > 45 m:", t)
    pd.DataFrame([{"shape": k, "desde_km": round(x, 2), "hasta_km": round(y, 2), "max_m": round(m)}
                  for k, v in filas.items() for x, y, m in v]).to_csv(OUT / "separaciones_osm.csv", index=False)
    return filas


B_FIN = (-34.51061, -58.49089)   # cabecera oficial del 152B (GCBA epok): Juan B. Alberdi y Av. Maipú, Vicente López
FERIADOS = {"2026-10-12"}        # lunes feriado (357 viajes contra ~950 de un hábil)
R_CAB = 400.0                    # radio para «termina / arranca en la cabecera»


def dm(la, lo, p):
    return np.hypot((la - p[0]) * 110_540, (lo - p[1]) * 111_320 * np.cos(np.radians(p[0])))


def clasificar(V: pd.DataFrame, sep) -> pd.DataFrame:
    V = V.copy()
    V["sentido"] = V.shape_id.map(OSM_SENTIDO)
    V["etiqueta"] = V.shape_id.map(OSM_NOMBRE)
    wd = pd.to_datetime(V.dia).dt.dayofweek
    V["tipo_dia"] = np.where(V.dia.isin(FERIADOS) | (wd == 6), "domingo / feriado",
                             np.where(wd == 5, "sábado", "hábil"))
    V["hora"] = pd.to_datetime(V.t0 - 3 * 3600, unit="s").dt.hour
    s0 = V.shape_id.map(lambda s: sep[s][0][0])       # km de la separación común / semirrápido sobre el propio recorrido
    # lo que se ve en el tramo separado (no la etiqueta)
    via = np.select([V.solo_comun >= 3, V.solo_semi >= 3], ["común", "semirrápido"], "")
    ida = V.sentido == "ida"
    a_b_fin = dm(V.lat1, V.lon1, B_FIN) <= R_CAB
    a_b_ini = dm(V.lat0, V.lon0, B_FIN) <= R_CAB
    cab_ini = V.km0 <= 1.5
    cab_fin = V.km1 >= V.L_km - 0.8
    # ida (La Boca -> Olivos): importa dónde termina; vuelta (Olivos -> La Boca): dónde arranca
    ext_ok = np.where(ida, cab_ini, cab_fin)                       # el otro extremo es la cabecera común
    serv = np.full(len(V), "otro", dtype=object)
    serv[(ida & cab_fin) | (~ida & cab_ini)] = "hasta Terminal Olivos"
    serv[(ida & ~cab_fin & a_b_fin) | (~ida & ~cab_ini & a_b_ini)] = "B: Est. Bartolomé Mitre"
    corto_antes = np.where(ida, V.km1 < s0, V.km1 < s0)            # no llega a ver la separación
    V["via"] = np.where(via != "", via, np.where(corto_antes, "termina antes de la separación", "sin pings en el tramo"))
    V["servicio"] = serv
    V["otro_extremo_ok"] = ext_ok
    return V


def tabla(V: pd.DataFrame) -> pd.DataFrame:
    def cat(r):
        if r.servicio == "otro":
            return "5 se pierde / cortado"
        if r.servicio == "B: Est. Bartolomé Mitre":
            return "3 B corto Est. Bartolomé Mitre"
        if r.via == "común":
            return "1 A común a Terminal Olivos"
        if r.via == "semirrápido":
            return "2 C semirrápido (Illia) a Terminal Olivos"
        return "4 a Terminal Olivos, sin ver vía"
    V = V.assign(obs=V.apply(cat, axis=1))
    T = V.groupby(["obs", "sentido", "tipo_dia"]).size().unstack(["sentido", "tipo_dia"], fill_value=0)
    T = T[[(s, d) for s in ("ida", "vuelta") for d in ("hábil", "sábado", "domingo / feriado")]]
    return V, T


def main():
    OUT.mkdir(exist_ok=True)
    osm, of = cargar_geom()
    geometria(osm, of)
    sep = separaciones(osm)
    fs = sorted((OUT / "dias").glob("2026-*.parquet"))
    V = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    V = clasificar(V, sep)
    V, T = tabla(V)
    dias = V.groupby("tipo_dia").dia.nunique()
    print("días:", dias.to_dict())
    T.columns = [f"{a} {b}" for a, b in T.columns]
    T.to_csv(OUT / "salidas_por_servicio.csv")
    print(T)
    P = (T / T.sum()).mul(100).round(1)
    P.to_csv(OUT / "salidas_por_servicio_pct.csv")
    print(P)
    # concentraciones de fin (ida) o inicio (vuelta) lejos de la cabecera OSM: celdas de ~400 m
    ida = V.sentido == "ida"
    x = pd.concat([V[ida & (V.km1 < V.L_km - 1.5)].assign(lat=lambda d: d.lat1, lon=lambda d: d.lon1, km=lambda d: d.km1,
                                                            que="fin ida"),
                   V[~ida & (V.km0 > 1.5)].assign(lat=lambda d: d.lat0, lon=lambda d: d.lon0, km=lambda d: d.km0,
                                                  que="inicio vuelta")])
    x["celda"] = list(zip((x.lat / 0.004).round() * 0.004, (x.lon / 0.004).round() * 0.004))
    C = x.groupby(["que", "celda"]).agg(viajes=("t0", "size"), km_mediano=("km", "median"), lat=("lat", "median"),
                                        lon=("lon", "median")).reset_index()
    C["a_cabecera_B_m"] = dm(C.lat, C.lon, B_FIN).round()
    C["de_los_que_no_llegan_%"] = (100 * C.viajes / C.que.map(x.que.value_counts())).round(1)
    C = C.sort_values("viajes", ascending=False)
    C.to_csv(OUT / "concentraciones.csv", index=False)
    print(C.head(10).to_string())
    H = (V[V.servicio == "B: Est. Bartolomé Mitre"].groupby(["sentido", "hora"]).size().unstack(0, fill_value=0)
         .reindex(range(24), fill_value=0))
    H["todas_ida"] = V[ida].groupby("hora").size()
    H["todas_vuelta"] = V[~ida].groupby("hora").size()
    H.fillna(0).astype(int).to_csv(OUT / "B_por_hora.csv")
    V.to_parquet(OUT / "dias" / "viajes_clasificados.parquet", index=False)   # fuera de git (regenerable)
    return V


if __name__ == "__main__":
    main()
