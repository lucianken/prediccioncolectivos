import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_json(os.path.join(HERE, "datos", "lista_con_prueba.json"), dtype=False)
doc = df[df["Fuentes"].str.contains("CNRT|GCBA")]
print("en documento oficial", len(doc), "| solo epok/CS", len(df) - len(doc), "| total", len(df))
print(doc.groupby(["Cargado", "Tipo probable"]).size())
print(df.groupby(["Cargado", "Tipo probable"]).size())
print(df[df["Cargado"] == "no"].groupby("Tipo probable").size())
print(df["¿Se hace?"].value_counts())
