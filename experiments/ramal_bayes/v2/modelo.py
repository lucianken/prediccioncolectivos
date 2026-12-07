"""F2: p por candidato a partir de las features en vivo (extraer.py). Todo se ajusta y se elige en dias fit. Ver INFORME.md.

- Memoria del coche: P(ramal | ficha) por cabecera (forma de `../historial/memoria.py`: ficha = ramal del viaje anterior o
  "fuera", mismo/otro sentido, franja <= 30 / 30-120 / > 120 min, o "sin anterior"; suavizada hacia freq de la cabecera con alfa
  leave-one-out). Viaje anterior en vivo: visible si la salida que lo empezo esta dentro del historial H. Se ajusta con las salidas
  de dias fit (salidas `*.sal.parquet`); para las consultas de dias fit se usa cross-fitting por grupo de dias (la tabla de una
  consulta nunca contiene su propio dia).
- Prior por consulta (como v1): revelado (ramal revelado por la regla dura desde la salida, etapa 1) > causal token de la salida
  (visible en el historial) > freq del recorrido (fit). Evidencia: suma de log L (ruido de `../ajuste.json`) desde la salida si
  esta dentro de la ventana de evidencia Hev, si no los pings de [t - Hev, t]; coche esperando en una cabecera: sin evidencia.
- F2-cal: z = log prior + mem + 0,2 * S (tau de ../ajuste.json, peso 1 de la memoria como en historial/), p = (1 - pi) *
  softmax(z / T_g), T por grupo (revelado / causal / freq x con / sin memoria) y pi (masa de "ningun candidato") ajustados en fit.
- F2-ml: logit condicional con opcion externa ("ningun candidato"), objetivo logloss; (a) features generales; (b) + descriptores
  de linea/cabecera calculados en fit; (c) + coeficientes por linea con penalizacion L2 hacia 0 (lambda elegido en fit-valid).
Etiqueta: recorrido ex post del viaje en curso (G1), indice entre los candidatos, -1 = ninguno (opcion externa); sin viaje ex
post: fuera del ajuste.
"""
from __future__ import annotations

import glob
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/ml/ramal_bayes/v2"
FEAT = DATA / "feat"
EXPORT = ROOT / "data/ml/export/path_v4_l1_s1/lines"
ETAPA0 = ROOT / "experiments/prior_ramal_cabecera/etapa0_lineas.csv"
HS = (1800, 3600, 7200, 14400)
GRID = [(H, He) for H in HS for He in HS if He <= H]
TAU, W_MEM = 0.2, 1.0
FRANJAS = (1800.0, 7200.0)
ALFAS = [1, 3, 10, 30, 100, 300, 1000]
VALID_DESDE = "2026-09-01"
DEV = "cuda" if torch.cuda.is_available() else "cpu"
EPS = 1e-6


# ---------------------------------------------------------------- datos
def cargar(dias):
    Q, C, S = [], [], []
    base = 0
    for d in dias:
        q = pd.read_parquet(FEAT / f"{d}.q.parquet")
        c = pd.read_parquet(FEAT / f"{d}.c.parquet")
        if not len(q):
            continue
        c["qid"] += base
        q["qid"] = np.arange(len(q)) + base
        base += len(q)
        Q.append(q); C.append(c)
        f = FEAT / f"{d}.sal.parquet"
        if f.exists():
            S.append(pd.read_parquet(f))
    return pd.concat(Q, ignore_index=True), pd.concat(C, ignore_index=True), (pd.concat(S, ignore_index=True) if S else None)


def ramales_cab(lineas):
    out = {}
    for ln in lineas:
        d = json.load(open(EXPORT / f"{ln}.json", encoding="utf8"))
        for s in d["shapes"]:
            cab = re.split(r"\s*→", s["name"].split(":", 1)[1].strip())[0].strip()
            out.setdefault((ln, cab), set()).add(s["short_name"].replace(" ", ""))
    return {k: sorted(v) for k, v in out.items() if len(v) >= 2}


# ---------------------------------------------------------------- memoria
def _franja(gap):
    return np.searchsorted(FRANJAS, np.maximum(np.nan_to_num(gap, nan=0.0), 0), side="left")


def fichas(ram, ant_ramal, ant_origen, cab, gap, visible):
    """ficha (int) y grupo (0-5 sentido x franja, 6 sin anterior) con la codificacion de historial/memoria.py."""
    K = len(ram)
    m = {r: i for i, r in enumerate(ram)}
    tok = np.array([m.get(r, K) for r in ant_ramal])
    sen = (np.asarray(ant_origen, object) != cab).astype(int)
    fr = _franja(np.asarray(gap, float))
    vis = np.asarray(visible, bool)
    ficha = np.where(vis, tok * 6 + sen * 3 + fr, (K + 1) * 6)
    grupo = np.where(vis, sen * 3 + fr, 6)
    return ficha, grupo


def visible_sal(sal, H, fuente):
    if fuente == "xp":
        return sal.xp_ramal.notna().to_numpy() & ((sal.det_ts - sal.xp_fin) <= 36 * 3600).to_numpy()
    return sal.ant_ramal.notna().to_numpy() & (sal.ant_cerca_ts >= sal.det_ts - H).to_numpy()


def tablas_memoria(sal, H, rc, fuente="vivo"):
    """{(line, cab): (P [nfichas, K], freq [K])} ajustadas en `sal` (salidas con etiqueta ex post)."""
    out = {}
    pre = "xp_" if fuente == "xp" else "ant_"
    vis = visible_sal(sal, H, fuente)
    gap = (sal.det_ts - sal[pre + "fin"]).to_numpy()
    for (ln, cab), ix in sal.groupby(["line", "cab"]).indices.items():
        ram = rc.get((ln, cab))
        if ram is None:
            continue
        K = len(ram)
        m = {r: i for i, r in enumerate(ram)}
        y = np.array([m.get(r, -1) for r in sal.label.to_numpy()[ix]])
        ok = y >= 0
        ix, y = ix[ok], y[ok]
        f = (np.bincount(y, minlength=K) + 1.0) / (len(y) + K)
        fi, _ = fichas(ram, sal[pre + "ramal"].to_numpy()[ix], sal[pre + "origen"].to_numpy()[ix], cab, gap[ix], vis[ix])
        nf = (K + 2) * 6
        Cn = np.zeros((nf, K))
        np.add.at(Cn, (fi, y), 1)
        best, ba = np.inf, ALFAS[0]
        for a in ALFAS:
            c = Cn[fi, y] - 1; s = Cn[fi].sum(1) - 1
            l = -np.log((c + a * f[y]) / (s + a)).mean() if len(y) else 0
            if l < best:
                best, ba = l, a
        out[(ln, cab)] = ((Cn + ba * f) / (Cn.sum(1, keepdims=True) + ba), f)
    return out


def logloss_memoria(sal, tablas, H, rc, fuente="vivo"):
    """logloss de P_mem y de freq sobre las salidas `sal` (tablas ajustadas en otras)."""
    pre = "xp_" if fuente == "xp" else "ant_"
    vis = visible_sal(sal, H, fuente)
    gap = (sal.det_ts - sal[pre + "fin"]).to_numpy()
    lm, lf, n, nvis = 0.0, 0.0, 0, 0
    for (ln, cab), ix in sal.groupby(["line", "cab"]).indices.items():
        if (ln, cab) not in tablas:
            continue
        ram = rc[(ln, cab)]
        P, f = tablas[(ln, cab)]
        m = {r: i for i, r in enumerate(ram)}
        y = np.array([m.get(r, -1) for r in sal.label.to_numpy()[ix]])
        ok = y >= 0
        ix, y = ix[ok], y[ok]
        fi, _ = fichas(ram, sal[pre + "ramal"].to_numpy()[ix], sal[pre + "origen"].to_numpy()[ix], cab, gap[ix], vis[ix])
        lm += -np.log(P[fi, y]).sum(); lf += -np.log(f[y]).sum(); n += len(y); nvis += vis[ix].sum()
    return dict(n=n, logloss_mem=lm / n, logloss_freq=lf / n, frac_con_anterior=nvis / n)


# ---------------------------------------------------------------- matrices
def descriptores(rc, tablas):
    """Descriptores por linea (fit): n ramales, solapamiento maximo del tronco, divergencia maxima (km), entropia de freq por
    cabecera (media) y fuerza de la memoria (media de max_r P_mem - max_r freq sobre fichas con anterior)."""
    e0 = pd.read_csv(ETAPA0, dtype={"line": str}).set_index("line")
    ent, mem = {}, {}
    for (ln, cab), (P, f) in tablas.items():
        ent.setdefault(ln, []).append(float(-(f * np.log(f)).sum()))
        K = len(f)
        mem.setdefault(ln, []).append(float((P[: (K + 1) * 6].max(1) - f.max()).mean()))
    d = {}
    for ln in e0.index:
        r = e0.loc[ln]
        d[ln] = np.array([r.n_ramales, np.nan_to_num(r.ovl_max), np.nan_to_num(r.div_max_m) / 1e4,
                          np.mean(ent.get(ln, [0.0])), np.mean(mem.get(ln, [0.0]))], np.float32)
    return d


def armar(q, c, H, He, tablas, rc):
    """Matrices padded por consulta. Devuelve dict con mask, y, logprior, mem, S, tipo (0 rev / 1 tok / 2 freq), tiene_mem,
    X (features por candidato), Z (features de la opcion externa), linea."""
    N = len(q)
    t = q.t.to_numpy(float)
    c = c.sort_values(["qid", "k"])
    K = int(c.groupby("qid").size().max())
    qi, ki = c.qid.to_numpy(), c.k.to_numpy()

    def pad(v, fill=0.0, dt=np.float64):
        A = np.full((N, K), fill, dt); A[qi, ki] = v; return A
    mask = pad(np.ones(len(c)), 0.0) > 0
    ram = pad(c.ramal.to_numpy(object), "", object)
    sal_vis = q.sal_ts.notna().to_numpy() & (q.sal_cerca_ts.to_numpy(float) >= t - H)
    esp_vis = q.esp_cab.notna().to_numpy() & (q.ant_cerca_ts.to_numpy(float) >= t - H)
    todos = q.todos_origen.to_numpy(object)
    tokq = sal_vis & (q.tok_D.to_numpy() >= 0) & (todos == q.sal_cab.to_numpy(object))
    rev1 = q.rev1_ramal.to_numpy(object)
    is_rev = tokq[:, None] & (ram == rev1[:, None]) & (rev1[:, None] != "") & mask
    revq = is_rev.any(1)
    # freq
    fr = pad(c.freq.to_numpy() + 1.0, 0.0)
    lfreq = np.where(mask, np.log(np.where(mask, fr, 1) / fr.sum(1, keepdims=True)), 0)
    tk = pad(np.nan_to_num(c.tok_p.to_numpy(), nan=EPS), EPS)
    tk = np.where(mask, np.maximum(tk, EPS), 1)
    ltok = np.where(mask & tokq[:, None], np.log(tk / np.where(mask, tk, 0).sum(1, keepdims=True)), 0)
    cnt = np.where(mask, is_rev.sum(1, keepdims=True), 1)
    lrev = np.where(mask, np.log(np.where(is_rev, 1.0 / np.maximum(cnt, 1), EPS)), 0)
    tipo = np.where(revq, 0, np.where(tokq, 1, 2))
    logprior = np.where(revq[:, None], lrev, np.where(tokq[:, None], ltok, lfreq))
    # evidencia
    sal_ts = q.sal_ts.to_numpy(float)
    usa_dep = sal_vis & (sal_ts >= t - He)
    S = np.where(usa_dep[:, None], pad(c.S_dep.to_numpy(), 0.0), pad(c[f"S_{He}"].to_numpy(), 0.0))
    n = np.where(usa_dep, q.n_dep.to_numpy(), q[f"n_{He}"].to_numpy()).astype(float)
    rev = np.where(usa_dep, q.rev_dep.to_numpy(object), q[f"rev_{He}"].to_numpy(object))
    S = np.where(esp_vis[:, None], 0.0, S); n = np.where(esp_vis, 0.0, n); rev = np.where(esp_vis, "", rev)
    S = np.where(mask, np.nan_to_num(S), 0)
    Smax = np.where(mask, S, -np.inf).max(1)
    Srel = np.where(mask, np.maximum(S - Smax[:, None], -300), 0)
    hard = np.where(mask & (rev[:, None] != ""), np.where(ram == rev[:, None], 1.0, -1.0), 0.0)
    # memoria
    mem = np.zeros((N, K)); grupo = np.full(N, 7); tiene_mem = np.zeros(N, bool)
    cab = q.cab.to_numpy(object)
    aplica = (sal_vis | esp_vis) & (todos == cab)
    ant_vis = q.ant_ramal.notna().to_numpy() & (q.ant_cerca_ts.to_numpy(float) >= t - H)
    gap = np.where(sal_vis, sal_ts, t) - q.ant_fin.to_numpy(float)
    ln_arr = q.line.to_numpy(object)
    df = pd.DataFrame({"line": ln_arr, "cab": cab, "ok": aplica})
    for (ln, cb), ix in df[df.ok].groupby(["line", "cab"]).indices.items():
        ix = np.flatnonzero(aplica)[ix]
        if (ln, cb) not in tablas:
            continue
        rams = rc[(ln, cb)]
        P, f = tablas[(ln, cb)]
        fi, g = fichas(rams, q.ant_ramal.to_numpy(object)[ix], q.ant_origen.to_numpy(object)[ix], cb, gap[ix], ant_vis[ix])
        m = {r: i for i, r in enumerate(rams)}
        ri = np.vectorize(lambda r: m.get(r, -1), otypes=[int])(ram[ix])
        ok = (ri >= 0) & mask[ix]
        val = np.log(P[fi[:, None], np.maximum(ri, 0)]) - np.log(f[np.maximum(ri, 0)])
        mem[ix] = np.where(ok, val, 0)
        grupo[ix] = g; tiene_mem[ix] = True
    ant_r = q.ant_ramal.to_numpy(object)
    ant_same = (mask & ant_vis[:, None] & (ram == ant_r[:, None])).astype(float)
    sen_m = (q.ant_origen.to_numpy(object) == cab).astype(float)
    tdep = np.where(sal_vis, np.log1p(np.maximum(t - sal_ts, 0) / 600.0), 0.0)
    X = [is_rev.astype(float), ltok, ltok * tdep[:, None], lfreq]
    for g in range(7):
        X.append(mem * (grupo == g)[:, None])
    X += [TAU * Srel, TAU * Srel / np.sqrt(1 + n)[:, None], hard, ant_same, ant_same * sen_m[:, None]]
    X = np.stack(X, -1).astype(np.float32)
    best = np.where(n > 0, Smax / np.maximum(n, 1), 0.0)
    Z = np.column_stack([np.ones(N), np.log1p(n), sal_vis, esp_vis, tokq, tdep,
                         (t - q.ts_j.to_numpy(float)) / 60.0, q.ncand.to_numpy(float), np.clip(best, -10, 5), n == 0,
                         rev != ""]).astype(np.float32)
    y = q.label.to_numpy()
    zcal = logprior + W_MEM * mem + TAU * S
    gcal = tipo * 2 + tiene_mem.astype(int)
    return dict(zcal=zcal.astype(np.float32), gcal=gcal, mask=mask, y=y, logprior=logprior, mem=mem, S=S, tipo=tipo, tiene_mem=tiene_mem, X=X, Z=Z, linea=ln_arr,
                K=K, cand_ramal=ram)


# ---------------------------------------------------------------- modelos
def _t(a, dt=torch.float32):
    if isinstance(a, torch.Tensor):
        return a.to(dt)
    return torch.as_tensor(np.asarray(a), dtype=dt, device=DEV)


class Cal:
    """F2-cal: (1 - pi) softmax((logprior + W_MEM mem + TAU S) / T_g)."""
    nombre = "F2-cal"

    def __init__(self):
        self.logT = np.zeros(6); self.lpi = -4.0

    def logp(self, M, params=None):
        z, g = M["zcal"], M["gcal"]
        logT, lpi = params if params is not None else (_t(self.logT), _t(self.lpi))
        mask = _t(M["mask"], torch.bool)
        zz = _t(z) / torch.exp(logT)[_t(g, torch.long)][:, None]
        zz = zz.masked_fill(~mask, -1e9)
        lc = torch.log_softmax(zz, 1) + torch.nn.functional.logsigmoid(-lpi)
        l0 = torch.nn.functional.logsigmoid(lpi).expand(len(z))
        return l0, lc

    def fit(self, M, sel):
        p = [torch.zeros(6, device=DEV, requires_grad=True), torch.tensor(-4.0, device=DEV, requires_grad=True)]
        Ms = a_dev(sub(M, sel))
        y = Ms["y"]
        opt = torch.optim.LBFGS(p, max_iter=200, line_search_fn="strong_wolfe")

        def clos():
            opt.zero_grad()
            l = nll(*self.logp(Ms, p), y).mean()
            l.backward()
            return l
        opt.step(clos)
        self.logT, self.lpi = p[0].detach().cpu().numpy(), float(p[1].detach().cpu())
        return self


class ML:
    """F2-ml: logit condicional con opcion externa. variante 'a' | 'b' (descriptores) | 'c' (coeficientes por linea)."""
    SEL = [0, 1, 3, 11, 13, 14]           # features que interactuan con descriptores / linea: rev, tok, freq, S, duro, ant_same

    def __init__(self, variante="a", lam=1.0, desc=None, lineas=None, l2=1e-4):
        self.v, self.lam, self.desc, self.l2 = variante, lam, desc, l2
        self.lineas = list(lineas or [])
        self.nombre = f"F2-ml{variante}"
        self.par = None

    def _extra(self, M):
        if self.v == "b":
            D = np.stack([self.desc.get(ln, np.zeros(5, np.float32)) for ln in M["linea"]])
            return _t((D - self.dmu) / self.dsd)
        if self.v == "c":
            li = {l: i for i, l in enumerate(self.lineas)}
            return _t(np.array([li.get(l, -1) for l in M["linea"]]), torch.long)
        return None

    def logp(self, M, par=None):
        par = par if par is not None else self.par
        X, Z = _t(M["X"]), _t(M["Z"])
        mask = _t(M["mask"], torch.bool)
        s = X @ par["w"]
        s0 = Z @ par["v"]
        e = M["_e"] if "_e" in M else self._extra(M)
        if self.v == "b":
            s = s + torch.einsum("nkf,fd,nd->nk", X[:, :, self.SEL], par["W"], e)
            s0 = s0 + e @ par["vd"]
        elif self.v == "c":
            ok = (e >= 0)
            ee = e.clamp(min=0)
            s = s + torch.where(ok[:, None], (X[:, :, self.SEL] * par["U"][ee][:, None, :]).sum(-1), torch.zeros_like(s))
            s0 = s0 + torch.where(ok, par["u0"][ee], torch.zeros_like(s0))
        s = s.masked_fill(~mask, -1e9)
        full = torch.cat([s0[:, None], s], 1)
        lz = torch.logsumexp(full, 1)
        return s0 - lz, s - lz[:, None]

    def fit(self, M, sel):
        Ms = sub(M, sel)
        F, G = Ms["X"].shape[-1], Ms["Z"].shape[-1]
        par = {"w": torch.zeros(F, device=DEV), "v": torch.zeros(G, device=DEV)}
        par["v"][0] = -4.0
        par["w"][[1, 3]] = 1.0; par["w"][11] = 1.0
        if self.v == "b":
            D = np.stack([self.desc.get(ln, np.zeros(5, np.float32)) for ln in Ms["linea"]])
            self.dmu, self.dsd = D.mean(0), D.std(0) + 1e-6
            par["W"] = torch.zeros(len(self.SEL), 5, device=DEV); par["vd"] = torch.zeros(5, device=DEV)
        if self.v == "c":
            par["U"] = torch.zeros(len(self.lineas), len(self.SEL), device=DEV); par["u0"] = torch.zeros(len(self.lineas), device=DEV)
        for p in par.values():
            p.requires_grad_(True)
        Ms = a_dev(Ms)
        if self.v in ("b", "c"):
            Ms["_e"] = self._extra(Ms)
        y = Ms["y"]
        n = len(y)
        opt = torch.optim.LBFGS(list(par.values()), max_iter=500, line_search_fn="strong_wolfe", tolerance_change=1e-10)

        def clos():
            opt.zero_grad()
            l = nll(*self.logp(Ms, par), y).mean() + self.l2 * (par["w"][4:].pow(2).sum())
            if self.v == "b":
                l = l + self.l2 * (par["W"].pow(2).sum() + par["vd"].pow(2).sum())
            if self.v == "c":
                l = l + self.lam / n * (par["U"].pow(2).sum() + par["u0"].pow(2).sum())
            l.backward()
            return l
        opt.step(clos)
        self.par = {k: v.detach() for k, v in par.items()}
        return self

    def guardar(self):
        d = {k: v.cpu().numpy().tolist() for k, v in self.par.items()}
        if self.v == "b":
            d["dmu"], d["dsd"] = self.dmu.tolist(), self.dsd.tolist()
        return d


def nll(l0, lc, y):
    lab = torch.where(y >= 0, lc.gather(1, y.clamp(min=0)[:, None])[:, 0], l0)
    return -lab.clamp(min=np.log(1e-9))


def a_dev(M):
    """Copia de M con los arreglos numericos ya en el dispositivo (una sola transferencia por ajuste)."""
    out = {}
    for k, v in M.items():
        if isinstance(v, np.ndarray) and v.dtype != object:
            dt = torch.bool if v.dtype == bool else (torch.long if v.dtype.kind in "iu" else torch.float32)
            out[k] = torch.as_tensor(v, dtype=dt, device=DEV)
        else:
            out[k] = v
    return out


def sub(M, sel):
    return {k: (v[sel] if isinstance(v, np.ndarray) and len(v) == len(M["y"]) else v) for k, v in M.items()}


def probs(model, M, lote=400_000):
    """(p0, p por candidato) en numpy, por lotes."""
    P0, PC = [], []
    with torch.no_grad():
        for i in range(0, len(M["y"]), lote):
            Ms = a_dev(sub(M, slice(i, i + lote)))
            l0, lc = model.logp(Ms)
            P0.append(torch.exp(l0).cpu().numpy()); PC.append(torch.exp(lc).cpu().numpy())
    return np.concatenate(P0), np.concatenate(PC)


def evaluar(model, M, sel=None):
    """logloss completo (con opcion externa) y condicional (etiqueta entre candidatos, p renormalizada), acc, Brier por candidato."""
    Ms = sub(M, sel) if sel is not None else M
    p0, pc = probs(model, Ms)
    y = Ms["y"]
    ok = y >= 0
    py = np.where(ok, pc[np.arange(len(y)), np.maximum(y, 0)], p0)
    full = -np.log(np.clip(py, 1e-9, 1)).mean()
    pr = pc[ok] / np.maximum(pc[ok].sum(1, keepdims=True), 1e-12)
    cond = -np.log(np.clip(pr[np.arange(ok.sum()), y[ok]], 1e-9, 1)).mean()
    acc = (pr.argmax(1) == y[ok]).mean()
    oh = np.zeros_like(pc); oh[np.arange(len(y))[ok], y[ok]] = 1
    brier = (((pc - oh) ** 2) * Ms["mask"]).sum() / Ms["mask"].sum()
    return dict(n=int(len(y)), logloss=float(full), logloss_cond=float(cond), acc=float(acc), brier_cand=float(brier),
                frac_ninguno=float((y == -1).mean()), p0_media=float(p0.mean()))


def v0_logloss(M, sel):
    Ms = sub(M, sel)
    y = Ms["y"]; ok = y >= 0
    k = Ms["mask"].sum(1)
    return float(np.log(k[ok]).mean())
