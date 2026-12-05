"""Señales de fiabilidad candidatas para la medida de volumen de los ventrículos
(``docs/trace/PROTOCOLO_SENALES_VENTRICULOS.md``, exploratorio).

Hipótesis física: si el borde se desplaza δ vóxeles, el error relativo de volumen es ≈ δ·A/V. En un objeto pequeño
con mucha superficie, un desplazamiento por debajo del vóxel ya supera la tolerancia, aunque la red no dude.

* ``signals(row)``: las 8 señales del protocolo (mayor = más riesgo) a partir de una fila de H25.
* ``auroc``: probabilidad de que un fallo tenga más riesgo que un acierto (empates a la mitad).
* ``bootstrap_by_embryo``: IC de AURC, AUROC y de la diferencia de AURC frente a una referencia, remuestreando
  embriones.
* ``cv_logistic_risk``: riesgo fuera de pliegue de un modelo logístico, con pliegues por embrión.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import rankdata

from .trace_b import aurc, folds_by_embryo

SIGNALS = ("S1_s_flip", "S2_s_stage", "S3_geom", "S4_geom_flip", "S5_pequeno", "S6_snr", "S7_borde", "S8_contraste")
DELTA0 = 0.5  # medio vóxel: límite de discretización (H24 §5.1), no elegido con datos


def _num(x) -> float:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return math.nan
    return x if math.isfinite(x) else math.nan


def signals(row: dict) -> dict:
    v = [_num(x) for x in row.get("volumes") or []]
    v0, am = _num(row.get("v_identity")), _num(row.get("area_m"))
    bflip, bstage = _num(row.get("b_flip")), _num(row.get("b_stage"))
    ok = v0 > 0 and am > 0
    g = am / v0 if ok else math.nan
    return {
        "S1_s_flip": (max(v) - min(v)) / v0 if v and v0 > 0 and all(map(math.isfinite, v)) else math.nan,
        "S2_s_stage": bstage * am / v0 if ok else math.nan,
        "S3_geom": g,
        "S4_geom_flip": g * (DELTA0 + bflip) if ok else math.nan,
        "S5_pequeno": -math.log(v0) if v0 > 0 else math.nan,
        "S6_snr": -_num(row.get("snr_hat")),
        "S7_borde": _num(row.get("edge_width")),
        "S8_contraste": -abs(_num(row.get("contrast"))),
    }


def relative_floor(area_vox: float, volume_vox: float, delta: float = DELTA0) -> float:
    """Error relativo de volumen que produce desplazar todo el borde ``delta`` vóxeles: ≈ δ·A/V.

    Una tolerancia relativa por debajo de este suelo pide más exactitud que la discretización
    (``RESULTADOS_SENALES_VENTRICULOS.md`` §4): compruébese antes de usarla como definición de fallo."""
    if area_vox <= 0 or volume_vox <= 0:
        raise ValueError("superficie y volumen deben ser positivos")
    return delta * area_vox / volume_vox


def auroc(risk, fails) -> float:
    risk, fails = np.asarray(risk, float), np.asarray(fails, bool)
    n1, n0 = int(fails.sum()), int((~fails).sum())
    if n1 == 0 or n0 == 0:
        return math.nan
    r = rankdata(risk)
    return float((r[fails].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def bootstrap_by_embryo(embryos, risks: dict, fails, ref: str, n_boot=2000, seed=20261203) -> dict:
    """Para cada señal: AURC, AUROC, IC 95 % de ambas y de AURC(señal) − AURC(ref), remuestreando embriones."""
    emb = np.asarray(embryos)
    fails = np.asarray(fails, bool)
    ids = np.unique(emb)
    idx = [np.flatnonzero(emb == e) for e in ids]
    rng = np.random.default_rng(seed)
    picks = [np.concatenate([idx[i] for i in rng.integers(0, len(ids), len(ids))]) for _ in range(n_boot)]
    out = {}
    ref_b = np.array([aurc(np.asarray(risks[ref])[p], fails[p]) for p in picks])
    base_b = np.array([fails[p].mean() for p in picks])
    for name, r in risks.items():
        r = np.asarray(r, float)
        a_b = np.array([aurc(r[p], fails[p]) for p in picks])
        u_b = np.array([auroc(r[p], fails[p]) for p in picks])
        d_b = a_b - ref_b
        g_b = a_b - base_b
        q = lambda x: [float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5))]
        out[name] = {"aurc": aurc(r, fails), "ic95_aurc": q(a_b), "auroc": auroc(r, fails), "ic95_auroc": q(u_b),
                     "dif_aurc_vs_ref": aurc(r, fails) - aurc(np.asarray(risks[ref]), fails), "ic95_dif_vs_ref": q(d_b),
                     "dif_aurc_vs_azar": aurc(r, fails) - float(fails.mean()), "ic95_dif_vs_azar": q(g_b)}
    return out


def _standardize(train, test):
    mu, sd = train.mean(0), train.std(0)
    sd[sd == 0] = 1
    return (train - mu) / sd, (test - mu) / sd


def _fit_logistic(X, y, l2=1.0, iters=200):
    """Regresión logística con penalización L2 suave (Newton). Sin dependencias nuevas."""
    Xb = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xb.shape[1])
    P = np.eye(Xb.shape[1]) * l2
    P[0, 0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Xb @ w))
        H = Xb.T @ (Xb * (p * (1 - p))[:, None]) + P
        step = np.linalg.solve(H, Xb.T @ (p - y) + P @ w)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def cv_logistic_risk(cases: list[dict], features: list[str], fails, k=5, seed=20261203) -> np.ndarray:
    """Riesgo fuera de pliegue; un embrión nunca está a la vez en ajuste y en evaluación."""
    X = np.array([[c[f] for f in features] for c in cases], float)
    y = np.asarray(fails, float)
    out = np.full(len(cases), np.nan)
    for fold in folds_by_embryo(cases, k, seed):
        test = np.array(fold)
        train = np.setdiff1d(np.arange(len(cases)), test)
        Xtr, Xte = _standardize(X[train], X[test])
        w = _fit_logistic(Xtr, y[train])
        out[test] = 1 / (1 + np.exp(-(np.column_stack([np.ones(len(test)), Xte]) @ w)))
    return out
