"""Análisis de TRACE-B: certificado calibrado globalmente frente a calibrado por estructura (Mandato V6.0 §6.3).

Independiente del conjunto de datos. Cada caso es una medida de **una estructura de un embrión**:
``{"embryo", "structure", "s_flip", "drift", "in_domain", "rel_err"}``.

* ``fit_thresholds``: umbrales verdes (s_flip ≤ a, deriva ≤ b, dentro del dominio) que dan la **máxima cobertura**
  con una tasa de fallo entre las verdes de ajuste ≤ ``target``. Los candidatos son cuantiles de las propias señales.
* ``fit_global`` y ``fit_per_structure``: el mismo procedimiento, con todos los casos juntos o una estructura cada vez.
* ``cross_validate``: pliegues **por embrión** (un embrión nunca está a la vez en ajuste y en evaluación): es la
  opción B del borrador, exploratoria.
* ``compare``: diferencia de la tasa de fallo entre verdes (global − por estructura) con un IC por bootstrap
  **por embrión**, emparejado.
* ``aurc``: área bajo la curva riesgo-cobertura de una puntuación de riesgo.

Nada aquí abre datos: las funciones reciben casos ya medidos.
"""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np


def _fails(cases, tau):
    return np.array([abs(c["rel_err"]) > tau for c in cases], dtype=bool)


def lights(cases, thr: dict) -> np.ndarray:
    """``True`` = verde. ``thr`` = {estructura o "*": (a, b)}."""
    out = []
    for c in cases:
        a, b = thr.get(c["structure"], thr.get("*", (-math.inf, -math.inf)))
        out.append(bool(c["in_domain"]) and c["s_flip"] <= a and c["drift"] <= b)
    return np.array(out, dtype=bool)


def fit_thresholds(cases, tau: float, target: float = 0.05, n_grid: int = 25) -> tuple[float, float]:
    """Máxima cobertura con fallo entre verdes ≤ ``target`` en los casos de ajuste. Sin solución → nunca verde."""
    if not cases:
        return (-math.inf, -math.inf)
    f = _fails(cases, tau)
    sf = np.array([c["s_flip"] for c in cases])
    dr = np.array([c["drift"] for c in cases])
    dom = np.array([bool(c["in_domain"]) for c in cases])
    qs = np.linspace(0, 1, n_grid)
    best, best_cov = (-math.inf, -math.inf), 0
    for a in np.unique(np.quantile(sf, qs)):
        for b in np.unique(np.quantile(dr, qs)):
            g = dom & (sf <= a) & (dr <= b)
            n = int(g.sum())
            if n == 0:
                continue
            if f[g].mean() <= target and n > best_cov:
                best, best_cov = (float(a), float(b)), n
    return best


def fit_global(cases, tau, target=0.05) -> dict:
    return {"*": fit_thresholds(cases, tau, target)}


def fit_per_structure(cases, tau, target=0.05) -> dict:
    by = defaultdict(list)
    for c in cases:
        by[c["structure"]].append(c)
    return {s: fit_thresholds(cs, tau, target) for s, cs in by.items()}


def folds_by_embryo(cases, k: int, seed: int) -> list[list[int]]:
    embryos = sorted({c["embryo"] for c in cases})
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(embryos))
    assign = {embryos[i]: j % k for j, i in enumerate(order)}
    return [[i for i, c in enumerate(cases) if assign[c["embryo"]] == f] for f in range(k)]


def cross_validate(cases, tau, target=0.05, k=5, seed=20261201) -> dict:
    """Luz fuera de pliegue para cada caso con las dos calibraciones."""
    g_light = np.zeros(len(cases), dtype=bool)
    s_light = np.zeros(len(cases), dtype=bool)
    for fold in folds_by_embryo(cases, k, seed):
        held = set(fold)
        train = [c for i, c in enumerate(cases) if i not in held]
        test = [cases[i] for i in fold]
        gl, sl = lights(test, fit_global(train, tau, target)), lights(test, fit_per_structure(train, tau, target))
        for j, i in enumerate(fold):
            g_light[i], s_light[i] = gl[j], sl[j]
    return {"global": g_light, "por_estructura": s_light}


def false_green(fails: np.ndarray, green: np.ndarray) -> float:
    return float(fails[green].mean()) if green.any() else math.nan


def compare(cases, green_global, green_struct, tau, n_boot=2000, seed=20261201) -> dict:
    """Diferencia de fallo entre verdes (global − por estructura) y de cobertura, con bootstrap emparejado por embrión."""
    f = _fails(cases, tau)
    emb = np.array([c["embryo"] for c in cases])
    ids = np.unique(emb)
    idx = {e: np.flatnonzero(emb == e) for e in ids}
    rng = np.random.default_rng(seed)
    diffs, covd = [], []
    for _ in range(n_boot):
        pick = np.concatenate([idx[e] for e in rng.choice(ids, len(ids), replace=True)])
        a, b = false_green(f[pick], green_global[pick]), false_green(f[pick], green_struct[pick])
        if math.isfinite(a) and math.isfinite(b):
            diffs.append(a - b)
        covd.append(green_struct[pick].mean() - green_global[pick].mean())
    lo, hi = (np.percentile(diffs, [2.5, 97.5]) if diffs else (math.nan, math.nan))
    return {"fallo_entre_verdes_global": false_green(f, green_global), "fallo_entre_verdes_por_estructura": false_green(f, green_struct),
            "verdes_global": int(green_global.sum()), "verdes_por_estructura": int(green_struct.sum()),
            "embriones": int(len(ids)), "diferencia": false_green(f, green_global) - false_green(f, green_struct),
            "ic95_diferencia": [float(lo), float(hi)],
            "diferencia_cobertura": float(green_struct.mean() - green_global.mean()),
            "ic95_cobertura": [float(np.percentile(covd, 2.5)), float(np.percentile(covd, 97.5))]}


def aurc(risk: np.ndarray, fails: np.ndarray) -> float:
    """Área bajo la curva riesgo-cobertura: se aceptan los casos de menor riesgo primero."""
    order = np.argsort(np.asarray(risk), kind="stable")
    f = np.asarray(fails, dtype=float)[order]
    return float(np.mean(np.cumsum(f) / np.arange(1, len(f) + 1)))
