"""H34 (línea A): ¿anticipa el desacuerdo topológico entre escalas el error topológico de una máscara experta engrosada?

Preregistro: ``docs/h34/PREREGISTRO_H34_BORRADOR.md`` (aprobado el 7 dic 2026). Mismos datos, ventanas y engrosamiento
que H33 (se reutilizan ``h33.coarsen``, ``h33.crop_box`` y ``h33.load_crop`` sin cambiarlos).

* error topológico: triple de Betti (26, 6) de la ventana a k₀ ≠ triple nativo;
* señal S: triple a k₀ ≠ triple a 2k₀;
* comparador: m = min(tau_ero, tau_dil) de ``topomargin.topological_margin`` de la ventana a k₀ (vóxel unidad; 0 si la
  ventana está vacía a k₀); menos margen, más riesgo;
* H34a: ΔR = P(error | S) − P(error | no S); H34b: AUC(S) − AUC(−m); H34c: sensibilidad y especificidad de S;
* IC por bootstrap de especímenes (2000 réplicas, semilla 20261208).
"""
from __future__ import annotations

import math

import numpy as np

from . import h33
from .topology import betti_numbers
from .topomargin import topological_margin

K0_PRIMARY, K0_SECONDARY = h33.K0_PRIMARY, h33.K0_SECONDARY
WINDOW = h33.WINDOW
N_BOOT = 2000
SEED = 20261208
MIN_PER_CLASS = 30            # G0-n
MIN_HEADS_PER_CLASS = 4       # G0-n
MIN_SIGNAL = 10               # G0-s
MEMORY_LIMIT_BYTES = h33.MEMORY_LIMIT_BYTES
G1_DELTA_MIN = 0.2
HEADS = ("E145", "E155", "E165", "E175", "E185")   # las 5 válidas de H33 (G0-f)


def margin(mask: np.ndarray) -> float:
    if not mask.any():
        return 0.0
    t = topological_margin(mask, (1.0, 1.0, 1.0))
    return float(min(t["tau_ero"], t["tau_dil"]))


def window_rows(native: np.ndarray, head: str, k0s=(K0_PRIMARY, K0_SECONDARY), window: int = WINDOW) -> list[dict]:
    levels = {1: native}
    for k in sorted({k for k0 in k0s for k in (k0, 2 * k0)}):
        levels[k] = h33.coarsen(native, k)
    rows = []
    n = [s // window for s in native.shape]
    for i in range(n[0]):
        for j in range(n[1]):
            for l in range(n[2]):
                w = native[i * window:(i + 1) * window, j * window:(j + 1) * window, l * window:(l + 1) * window]
                frac = float(w.mean())
                if not h33.FRAC_MIN <= frac <= h33.FRAC_MAX:
                    continue
                b1 = betti_numbers(w, 26).as_tuple()
                for k0 in k0s:
                    def sub(k):
                        s = window // k
                        return levels[k][i * s:(i + 1) * s, j * s:(j + 1) * s, l * s:(l + 1) * s]
                    wk, w2 = sub(k0), sub(2 * k0)
                    bk, b2 = betti_numbers(wk, 26).as_tuple(), betti_numbers(w2, 26).as_tuple()
                    rows.append({"head": head, "k0": k0, "window": [i, j, l], "betti_1": list(b1),
                                 "betti_k0": list(bk), "betti_2k0": list(b2), "error": bk != b1, "S": bk != b2,
                                 "m": margin(wk)})
    return rows


def delta_r(err, s) -> float:
    e = np.asarray(err, bool)
    s = np.asarray(s, bool)
    if not s.any() or s.all():
        return math.nan
    return float(e[s].mean() - e[~s].mean())


def sens_spec(err, s) -> tuple[float, float]:
    e = np.asarray(err, bool)
    s = np.asarray(s, bool)
    sens = float(s[e].mean()) if e.any() else math.nan
    spec = float((~s[~e]).mean()) if (~e).any() else math.nan
    return sens, spec


def statistics(rows: list[dict], k0: int) -> dict:
    rs = [r for r in rows if r["k0"] == k0]
    heads = sorted({r["head"] for r in rs})
    by = {h: [r for r in rs if r["head"] == h] for h in heads}

    def stats(sel):
        e = [r["error"] for r in sel]
        s = [r["S"] for r in sel]
        a_s = h33.auc([float(x) for x in s], e)
        a_m = h33.auc([-r["m"] for r in sel], e)
        sens, spec = sens_spec(e, s)
        return delta_r(e, s), a_s, a_m, a_s - a_m, sens, spec

    point = stats(rs)
    rng = np.random.default_rng(SEED)
    b = np.array([stats([r for p in rng.choice(len(heads), size=len(heads), replace=True) for r in by[heads[p]]])
                  for _ in range(N_BOOT)], float)

    def ci(col):
        v = b[:, col][np.isfinite(b[:, col])]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [math.nan, math.nan]

    names = ("delta_R", "auc_S", "auc_minus_m", "auc_S_minus_m", "sensitivity", "specificity")
    out = {n: {"value": point[i], "ci95": ci(i), "finite_replicates": int(np.isfinite(b[:, i]).sum())}
           for i, n in enumerate(names)}
    out.update(n_windows=len(rs), n_error=int(sum(r["error"] for r in rs)), n_S=int(sum(r["S"] for r in rs)),
               heads=heads)
    out["verdicts"] = {"H34a": out["delta_R"]["ci95"][0] > 0, "H34b": out["auc_S_minus_m"]["ci95"][0] > 0}
    return out


def gate_counts(rows: list[dict], k0: int) -> dict:
    """G0-n: ventanas con y sin error topológico y en cuántas cabezas (sin mirar S ni m)."""
    rs = [r for r in rows if r["k0"] == k0]
    e = [r for r in rs if r["error"]]
    ne = [r for r in rs if not r["error"]]
    he, hn = len({r["head"] for r in e}), len({r["head"] for r in ne})
    return {"k0": k0, "error": len(e), "no_error": len(ne), "heads_error": he, "heads_no_error": hn,
            "passed": len(e) >= MIN_PER_CLASS and len(ne) >= MIN_PER_CLASS
            and he >= MIN_HEADS_PER_CLASS and hn >= MIN_HEADS_PER_CLASS}


def gate_signal(rows: list[dict], k0: int) -> dict:
    """G0-s: ventanas con y sin S (sin mirar el error)."""
    rs = [r for r in rows if r["k0"] == k0]
    n_s = sum(r["S"] for r in rs)
    return {"k0": k0, "S": n_s, "no_S": len(rs) - n_s, "passed": n_s >= MIN_SIGNAL and len(rs) - n_s >= MIN_SIGNAL}


# --- G1: control sintético ---------------------------------------------------------------------------------------------

def _unit(rng) -> np.ndarray:
    v = rng.normal(size=3)
    return v / np.linalg.norm(v)


def phantom(seed: int = 0, n_side: int = 4, window: int = WINDOW) -> np.ndarray:
    """64 ventanas; cada una con un tubo (radio 0,5–6 vóxeles) o una lámina perforada (grosor 1–8, agujero de radio
    1–8), en posición y orientación al azar."""
    rng = np.random.default_rng(seed)
    out = np.zeros((window * n_side,) * 3, dtype=bool)
    g = np.indices((window,) * 3).astype(np.float32).reshape(3, -1).T
    for i in range(n_side):
        for j in range(n_side):
            for l in range(n_side):
                c = window / 2 + rng.uniform(-6, 6, size=3)
                u = _unit(rng)
                d = g - c
                along = d @ u
                if rng.random() < 0.5:
                    r = rng.uniform(0.5, 6.0)
                    perp = np.linalg.norm(d - np.outer(along, u), axis=1)
                    w = perp <= r
                else:
                    t, hole = rng.uniform(1.0, 8.0), rng.uniform(1.0, 8.0)
                    inplane = np.linalg.norm(d - np.outer(along, u), axis=1)
                    w = (np.abs(along) <= t / 2) & (inplane > hole)
                out[i * window:(i + 1) * window, j * window:(j + 1) * window, l * window:(l + 1) * window] = \
                    w.reshape((window,) * 3)
    return out


def gate_phantom(seed: int = 0) -> dict:
    rows = window_rows(phantom(seed), "fantoma", k0s=(K0_PRIMARY,))
    e = [r["error"] for r in rows]
    s = [r["S"] for r in rows]
    dr = delta_r(e, s)
    return {"delta_R": dr, "n": len(rows), "n_error": int(sum(e)), "n_S": int(sum(s)),
            "passed": bool(math.isfinite(dr) and dr >= G1_DELTA_MIN)}
