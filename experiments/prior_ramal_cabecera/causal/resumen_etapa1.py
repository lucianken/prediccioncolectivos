"""Resumen de la etapa 1: por linea freq / techo / causal(token), % del techo recuperado, revelacion propia, nivel de etapa0.
Lee res_P.pkl / res_A.pkl / meta.json de --out; escribe etapa1_resumen.csv (por linea y D) y etapa1_resumen.txt. Python313, desde 'prediccion colectivos'."""
import argparse, json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from prior import TEST   # noqa
from modelo import DGRID   # noqa
ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "data/ml/replay/prior/etapa1")); a = ap.parse_args()
OUT = Path(a.out)
P = pickle.load(open(OUT / "res_P.pkl", "rb")); A = pickle.load(open(OUT / "res_A.pkl", "rb")); meta = json.load(open(OUT / "meta.json"))
e0 = pd.read_csv(HERE.parent / "etapa0_lineas.csv", dtype={"line": str}).set_index("line")
rows = []
for D in DGRID:
    acc = {}
    for gk in meta:
        L = gk.split("|")[0]; A_ = A[gk]; te = (A_["day"] >= TEST[0]) & (A_["day"] <= TEST[1]) & A_["tgt"]; y = A_["y"][te]
        for m, k in (("freq", ("freq", 0)), ("techo", ("techo", 0)), ("causal", ("token", D))):
            Pm = P[(gk,) + k][te]
            r = acc.setdefault((L, m), [0, 0, 0.0]); r[0] += len(y); r[1] += int((Pm.argmax(1) == y).sum()); r[2] += float(-np.log(np.clip(Pm[np.arange(len(y)), y], 1e-9, 1)).sum())
        rt = A_["rvts"][te]; ts = A_["ts"][te]
        r = acc.setdefault((L, "rev"), [0, 0, 0]); r[0] += len(y); r[1] += int((rt <= ts + D).sum()); r[2] += int(np.isfinite(rt).sum())
    for L in sorted({k[0] for k in acc}, key=int):
        n = acc[(L, "freq")][0]
        f, t, c = [(acc[(L, m)][1] / n, acc[(L, m)][2] / n) for m in ("freq", "techo", "causal")]
        rv = acc[(L, "rev")]
        rows.append(dict(line=L, D=D, n=n, nivel=e0.loc[L, "nivel"], div_max_m=e0.loc[L, "div_max_m"], n_ramales=e0.loc[L, "max_ramales_cab"],
                         acc_freq=f[0], ll_freq=f[1], acc_techo=t[0], ll_techo=t[1], acc_causal=c[0], ll_causal=c[1],
                         gan_techo_ll=f[1] - t[1], gan_causal_ll=f[1] - c[1],
                         rec_ll=(f[1] - c[1]) / (f[1] - t[1]) if f[1] - t[1] > 1e-3 else np.nan,
                         rec_acc=(c[0] - f[0]) / (t[0] - f[0]) if t[0] - f[0] > 1e-3 else np.nan,
                         rev_D_pct=100 * rv[1] / rv[0], rev_alguna_pct=100 * rv[2] / rv[0]))
R = pd.DataFrame(rows); R.to_csv(HERE / "etapa1_resumen.csv", index=False)
out = []; w = lambda *x: out.append(" ".join(str(i) for i in x))
for D in DGRID:
    r = R[R.D == D]; mejora = r[r.gan_causal_ll >= 0.05]
    w(f"D={D}s: causal gana a freq por >= 0.05 de logloss en {len(mejora)} de {len(r)} lineas; por nivel: " +
      "; ".join(f"{nv} {int((g.gan_causal_ll >= .05).sum())}/{len(g)}" for nv, g in r.groupby("nivel")))
r = R[R.D == 300].sort_values("gan_causal_ll", ascending=False)
w("\nD=300 (acc / logloss)\nlinea | nivel | n | ramales | div_max_m | freq | techo | causal | rec_ll | rec_acc | rev300 % | rev alguna vez %")
for _, x in r.iterrows():
    w(f"{x.line} | {x.nivel} | {x.n} | {x.n_ramales} | {x.div_max_m:.0f} | {x.acc_freq:.3f} / {x.ll_freq:.3f} | {x.acc_techo:.3f} / {x.ll_techo:.3f} | {x.acc_causal:.3f} / {x.ll_causal:.3f} | {x.rec_ll:.2f} | {x.rec_acc:.2f} | {x.rev_D_pct:.0f} | {x.rev_alguna_pct:.0f}")
open(HERE / "etapa1_resumen.txt", "w", encoding="utf8").write("\n".join(out)); print("\n".join(out))
