"""Pings de 61 y 62 con patente (`license_plate` de la API CABA) desde las grabaciones. Cache parquet en data/ml/ramal_bayes/v2/patente_61_62/."""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
CACHE = ROOT / "data/ml/ramal_bayes/v2/patente_61_62"


def pings(day: str) -> pd.DataFrame:
    f = CACHE / f"{day}.parquet"
    if f.exists():
        return pd.read_parquet(f)
    from prediccion.pipeline.reader import reconstruct_lines_snapshots
    from red.label_map import load_label_line_data, resolve_label_line_index
    li = resolve_label_line_index(load_label_line_data(str(ROOT / "LABEL_LINE_MAP.json")), on_date=day)
    lm = {s: v["line"] for s, v in li.items()}
    last, rows = {}, []
    for fts, st in reconstruct_lines_snapshots(Path("Z:/grabaciones") / f"{day}.ndjson.gz", lm, {"61", "62"}, interval_s=30):
        for vid, v in st.items():
            t = v.get("ts", fts)
            if last.get(vid, -1) >= t or v.get("lat") is None:
                continue
            last[vid] = t
            rows.append((str(vid), v.get("label", ""), lm.get(v.get("label", "").split("-")[-1]), t, v["lat"], v["lon"],
                         v.get("license_plate") or "", str(v.get("route_id", "") or "")))
    df = pd.DataFrame(rows, columns=["vid", "label", "line", "ts", "lat", "lon", "plate", "route_id"])
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_parquet(f)
    return df


if __name__ == "__main__":
    for d in sys.argv[1:]:
        print(d, len(pings(d)), flush=True)
