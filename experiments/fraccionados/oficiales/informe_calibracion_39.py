"""Lee datos/giros_39.pkl y arma calibracion_39.xlsx (tabla por parada fusionada) + imprime resumen.

Métrica: salidas (giros deduplicados por coche y visita) a <= RADIO m de la parada, por día hábil.
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import giros as G  # noqa: E402
import calibracion_39 as C  # noqa: E402

RADIO = 250.0
res = pickle.load(open(os.path.join(HERE, "datos", "giros_39.pkl"), "rb"))
madre = C.construir_madre(C.LINEA, C.MADRES)
dias = sorted(res)
habiles = [d for d in dias if G.es_habil(d)]
print(len(dias), "días,", len(habiles), "hábiles")
eventos = G.dedup([e for d in dias for e in res[d][0]])
indet = [{**e, "x": p[0], "y": p[1]} for d in dias for e in res[d][1] for p in [G.xy([e["lat"]], [e["lon"]])[0]]]
print("eventos crudos", sum(len(res[d][0]) for d in dias), "-> salidas", len(eventos), "; indeterminados", len(indet))
coches_hab = float(np.mean([res[d][2] for d in habiles]))

CONST = G.xy([-34.6273505], [-58.3817621])[0]
ram0 = [s for s in madre.shapes if s[1] == 0]
CAB = {"Barracas": ram0[0][0].P[0], "Chacarita": ram0[0][0].P[-1]}

filas = []
for i, c in enumerate(madre.paradas):
    cn = G.contar_cerca(eventos, c["xy"], RADIO, dias)
    r = G.resumen_conteo(cn, dias)
    ci = G.contar_cerca(indet, c["xy"], 500.0, dias)
    ri = G.resumen_conteo(ci, dias)
    dc = float(np.hypot(*(c["xy"] - CONST)))
    rol = "resto"
    if dc <= 700:
        rol = "Constitución"
    else:
        for nom, p in CAB.items():
            if np.hypot(*(c["xy"] - p)) <= 700:
                rol = "cabecera " + nom
    filas.append({"Sentido": c["dir"], "Parada": c["name"], "Lat": round(c["lat"], 6), "Lon": round(c["lon"], 6),
                  "Ramales que la tienen": "/".join(sorted(x[-1] for x in c["ramales"])), "Rol (verdad del usuario)": rol,
                  "Dist. a Plaza Constitución (m)": round(dc),
                  "Salidas totales": r["total"], "Salidas por día hábil": round(r["giros_hab"], 2),
                  "% días hábiles con giro": round(r["pct_dias_hab"], 1),
                  "Salidas por día fin de semana/feriado": round(r["giros_fin"], 2), "Máx. en un día": r["max_dia"],
                  "Salidas por día hábil cada 100 coches": round(100 * r["giros_hab"] / coches_hab, 2),
                  "Indeterminados por día hábil (≤ 500 m)": round(ri["giros_hab"], 2)})
df = pd.DataFrame(filas).sort_values(["Rol (verdad del usuario)", "Salidas por día hábil"], ascending=[True, False])
pd.set_option("display.width", 250)
print(df.groupby("Rol (verdad del usuario)")["Salidas por día hábil"].describe())
resto = df[df["Rol (verdad del usuario)"] == "resto"].sort_values("Salidas por día hábil", ascending=False)
print(resto.head(15).drop(columns=["Lat", "Lon"]).to_string())
print(df[df["Rol (verdad del usuario)"] != "resto"].drop(columns=["Lat", "Lon"]).sort_values("Salidas por día hábil", ascending=False).head(20).to_string())
print("coches por día hábil", coches_hab)
df.to_pickle(os.path.join(HERE, "datos", "calib_tabla.pkl"))
pd.DataFrame(eventos).to_pickle(os.path.join(HERE, "datos", "salidas_39.pkl"))
param = pd.DataFrame({"parámetro": ["radio parada (m)", "tolerancia a la madre (m)", "cos mínimo rumbo-tangente", "desplazamiento mínimo para rumbo (m)",
                                    "distancia máx. entre anclas (m)", "tiempo máx. entre anclas (s)", "excursión máx. fuera del recorrido (m)",
                                    "dedup misma visita (s)", "días", "días hábiles", "coches por día hábil", "feriados excluidos"],
                      "valor": [RADIO, G.TOL, G.COS_MIN, G.MIN_MOV_M, G.MAX_SALTO_M, G.MAX_ESPERA_S, G.MAX_EXC_M, G.DEDUP_S, len(dias),
                                len(habiles), round(coches_hab, 1), ", ".join(sorted(G.FERIADOS))]})
with pd.ExcelWriter(os.path.join(HERE, "calibracion_39.xlsx"), engine="openpyxl") as xw:
    df.to_excel(xw, sheet_name="por_parada", index=False)
    pd.DataFrame({"día": dias, "hábil": [d in habiles for d in dias], "coches": [res[d][2] for d in dias],
                  "giros crudos": [len(res[d][0]) for d in dias], "indeterminados": [len(res[d][1]) for d in dias],
                  "salidas dedup.": [sum(1 for e in eventos if e["dia"] == d) for d in dias]}).to_excel(xw, sheet_name="por_dia", index=False)
    param.to_excel(xw, sheet_name="parametros", index=False)
    g = df.groupby("Rol (verdad del usuario)")["Salidas por día hábil"].agg(["count", "min", "median", "max"]).reset_index()
    g.columns = ["Rol", "paradas", "mín. salidas/día hábil", "mediana", "máx."]
    g.to_excel(xw, sheet_name="separacion", index=False)
    pd.DataFrame({"regla": ["sí", "no", "dudoso", "nota"],
                  "criterio": ["≥ 8 salidas por día hábil cada 100 coches, ≥ 3 por día hábil y giro en ≥ 70 % de los días hábiles (a ≤ 250 m de la parada de corte)",
                               "< 4 cada 100 coches, o < 1 por día hábil",
                               "entre medio, o «sí» con la cabecera de otro ramal de la línea a ≤ 500 m (no se separa del giro de ese ramal)",
                               "39: Constitución 11,9–33,9 salidas/día hábil (13–37 cada 100 coches), resto de paradas máx. 3,4 (3,7 cada 100); % de días hábiles no separa (el piso de ruido también aparece en 94–100 % de los días)"]}).to_excel(
        xw, sheet_name="umbral", index=False)
