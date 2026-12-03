"""ILUSTRATIVO (solo lectura): recalcula sobre el replay de 5a (data/ml/replay/recorrido/run, 121 linea-dias, variante base/ctrl_min)
cuatro argumentos de PLAN_METRICAS.md. No es una vara nueva ni un resultado."""
import glob, sys
import numpy as np, pandas as pd
R = "data/ml/replay/recorrido/run/"
vs, is_ = [], []
for f in sorted(glob.glob(R + "*.veh.parquet")):
    v = pd.read_parquet(f); v = v[v.variant == "base"]; vs.append(v)
    i = pd.read_parquet(f.replace("veh", "inst")); is_.append(i[i.variant.isin(["base", "ctrl_min"])])
veh = pd.concat(vs, ignore_index=True); inst = pd.concat(is_, ignore_index=True)
out = []
def P(*a): 
    s = " ".join(str(x) for x in a); print(s); out.append(s)
P("linea-dias", veh.groupby(["line", "day"]).ngroups, "instantes base", int((inst.variant == "base").sum()))
b = inst[inst.variant == "base"].copy(); c = inst[inst.variant == "ctrl_min"].copy()
# 1. sesgo de seleccion: banda por real vs por anunciado
def unv(d):
    u = d.unv_first_s; r = d.real_next2_s
    return u.notna() & (u < r.fillna(np.inf)) & (u <= 1200)
for name, d in (("base(first_any)", b), ("ctrl_min", c)):
    d = d[~unv(d)]
    ann = d.ann0_any_s; r = d.real_next2_s
    m_real = (r >= 180) & (r <= 420) & ann.notna()
    m_ann = (ann >= 180) & (ann <= 420)
    e_real = (r - ann)[m_real]
    e_ann = (r.fillna(2400) - ann)[m_ann]   # sin paso en 40 min: error = 2400 - ann (cota inferior)
    nopass = (m_ann & r.isna()).sum()
    P(f"[1] {name}: MAE banda por REAL 3-7 = {e_real.abs().mean():.1f} s (n={m_real.sum()}); "
      f"MAE banda por ANUNCIADO 3-7 (sin paso <=40min se cuenta como 2400-ann) = {e_ann.abs().mean():.1f} s (n={m_ann.sum()}), "
      f"de los cuales sin paso en 40 min: {100*nopass/m_ann.sum():.1f} %; |err|>120 s: {100*(e_ann.abs()>120).mean():.1f} % ; sesgo medio {e_ann.mean():.0f} s")
# 2. cuanto difiere el titular de base del menor ETA
m = b.ann0_any_s.notna() & c.set_index(["line","day","stop_id","t"]).ann0_any_s.reindex(pd.MultiIndex.from_frame(b[["line","day","stop_id","t"]])).notna().values
cc = c.set_index(["line","day","stop_id","t"]).ann0_any_s.reindex(pd.MultiIndex.from_frame(b[["line","day","stop_id","t"]])).values
diff = (b.ann0_any_s.values != cc) & b.ann0_any_s.notna().values & ~np.isnan(cc)
P(f"[2] instantes donde el titular de base != menor ETA seguro+puede venir: {100*diff.mean():.2f} % de los instantes con anuncio; "
  f"cuando difiere, el titular de base es en mediana {np.nanmedian((b.ann0_any_s.values-cc)[diff])/60:.1f} min mayor")
# 3. ETA del primer paso real: error del 'menor ETA de lo listado' (cualquier grupo) contra el primer paso real, por banda ANUNCIADA, vs por banda REAL
v = veh[veh.listed & veh.eta0_s.notna()]
g = v.groupby(["line", "day", "stop_id", "t"])
mn = g.eta0_s.min().rename("min_listado")
r = b.set_index(["line", "day", "stop_id", "t"]).real_next2_s
dd = pd.concat([mn, r], axis=1).dropna(subset=["min_listado"])
dd["err"] = dd.real_next2_s.fillna(2400) - dd.min_listado
ba = dd[(dd.min_listado >= 180) & (dd.min_listado <= 420)]
P(f"[3] min ETA de TODA la lista (5 coches, cualquier grupo), banda anunciada 3-7: n={len(ba)}, MAE={ba.err.abs().mean():.1f} s (sin paso=2400), "
  f"|err|>120 s: {100*(ba.err.abs()>120).mean():.1f} %, la espera real es MENOR en >120 s: {100*(ba.err<-120).mean():.1f} %, MAYOR en >120 s: {100*(ba.err>120).mean():.1f} %")
# 4. calibracion por grupo y ETA anunciada: P(pasa en 40 min)
v = veh[veh.listed & (veh.eta0_s <= 2400)].copy()
v = v[~(v.tp2_s.isna() & v.unv)]
v["pasa"] = v.tp2_s.notna() | v.past
v["band"] = pd.cut(v.eta0_s / 60, [-1, 3, 7, 15, 40])
t = v.groupby(["group", "band"], observed=True).pasa.agg(["mean", "size"])
P("[4] frecuencia de que el coche listado SI pasa (o ya pasó), por grupo y ETA anunciada (min); 1-valor = 'fantasma':")
P(t.to_string())
for gname, d in v.groupby("group"):
    p = d.pasa.mean(); P(f"    Brier si se asigna P=frecuencia del grupo ({gname}): {np.mean((d.pasa-p)**2):.3f}  vs Brier P=1 (lo que implica la lista): {np.mean((d.pasa-1.0)**2):.3f}")
open("experiments/prior_ramal_cabecera/metricas_aux/ilustra_metricas_out.txt", "w", encoding="utf-8").write("\n".join(out))

# 5. metricas de conjunto (la lista como conjunto), ILUSTRATIVO: cobertura de pasos reales, precision, y error por coche (bandas por ANUNCIADO)
out2 = []
v = veh.copy()
v = v[~(v.tp2_s.isna() & v.unv)]
pas = v[(v.tp2_s <= 600)]
P("[5a] pasos reales <=10 min de coches con ping vigente: n=%d; listados %.1f %%; listados con |ETA-real|<=120 s: %.1f %%; listados con |err|<=60 s: %.1f %%" % (
    len(pas), 100*pas[pas.visible].listed.mean(), 100*(pas[pas.visible].listed & ((pas[pas.visible].eta0_s-pas[pas.visible].tp2_s).abs() <= 120)).mean(),
    100*(pas[pas.visible].listed & ((pas[pas.visible].eta0_s-pas[pas.visible].tp2_s).abs() <= 60)).mean()))
P("     (no listados entre los que pasan <=10 min: visibles no listados %.1f %% ; sin ping vigente %.1f %%)" % (
    100*(pas.visible & ~pas.listed).mean(), 100*(~pas.visible).mean()))
l = v[v.listed & v.tp2_s.notna()]
for lo, hi in ((0,180),(180,420),(420,900),(900,2400)):
    s = l[(l.eta0_s>=lo)&(l.eta0_s<hi)]
    e = (s.tp2_s - s.eta0_s)
    P(f"[5b] error por coche (solo los que pasan), banda ANUNCIADA {lo//60}-{hi//60} min: n={len(s)} MAE={e.abs().mean():.0f} s  P50={e.abs().median():.0f} P90={e.abs().quantile(.9):.0f} sesgo={e.mean():.0f}")
# 5c: por linea, variacion de la precision (listados) para ver heterogeneidad
pl = v[v.listed & (v.eta0_s<=2400)].assign(pasa=lambda d: d.tp2_s.notna()|d.past).groupby("line").pasa.agg(["mean","size"])
P("[5c] precision (1-fantasma) por linea: min %.2f, p10 %.2f, mediana %.2f, p90 %.2f, max %.2f (n lineas=%d)" % (pl['mean'].min(), pl['mean'].quantile(.1), pl['mean'].median(), pl['mean'].quantile(.9), pl['mean'].max(), len(pl)))
# 5d: instantes por parada autocorrelados: n instantes, coches listados por instante
P("[5d] coches listados por instante: media %.2f ; instantes con 5 listados: %.1f %%" % (b.n_listed.mean(), 100*(b.n_listed>=5).mean()))
open("experiments/prior_ramal_cabecera/metricas_aux/ilustra_metricas_out.txt", "a", encoding="utf-8").write("\n"+"\n".join(out[-6:]))
