"""Métricas de detección de fallos y de calibración (Mandato V6.0 §14.1) que faltaban en el motor.

Lo que ya existía no se duplica:
* ``analysis.auc_score``, ``analysis.wilson_interval``, ``analysis.calibration_error``;
* ``agreement.compare_masks`` (Dice, IoU, HD95, ASSD) y ``agreement.bland_altman``;
* ``measure.surface_distance_stats``;
* ``trace_b.aurc``.
El mapa completo está en ``docs/METRICAS.md``.

Aquí se añaden, para una probabilidad (o puntuación) por caso y un fallo observado:
* ``brier``: error cuadrático medio de una probabilidad;
* ``ece``: error de calibración esperado con contenedores de igual anchura;
* ``auprc``: precisión media (área bajo la curva precisión-sensibilidad, sin interpolar);
* ``confusion``: sensibilidad, especificidad, precisión y valor predictivo negativo de una decisión binaria;
* ``risk_coverage``: la curva completa (cobertura, riesgo) al aceptar primero los casos de menor riesgo.
"""
from __future__ import annotations

import math

import numpy as np


def _arrays(p, y):
    p, y = np.asarray(p, float), np.asarray(y, bool)
    if p.shape != y.shape or p.ndim != 1 or p.size == 0:
        raise ValueError("se esperan dos vectores 1D de igual longitud, no vacíos")
    return p, y


def brier(prob, y) -> float:
    p, y = _arrays(prob, y)
    if np.any((p < 0) | (p > 1)):
        raise ValueError("Brier necesita probabilidades en [0, 1]")
    return float(np.mean((p - y) ** 2))


def ece(prob, y, bins: int = 10) -> float:
    """Σ_b (n_b / n) · |frecuencia observada_b − probabilidad media_b|, contenedores [0, 1/B), …, [1 − 1/B, 1]."""
    p, y = _arrays(prob, y)
    if np.any((p < 0) | (p > 1)):
        raise ValueError("ECE necesita probabilidades en [0, 1]")
    idx = np.minimum((p * bins).astype(int), bins - 1)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def auprc(score, y) -> float:
    """Precisión media: Σ_k (R_k − R_{k−1}) · P_k, recorriendo los casos de mayor a menor puntuación. Los empates se
    tratan en bloque. NaN si no hay positivos."""
    s, y = _arrays(score, y)
    npos = int(y.sum())
    if npos == 0:
        return math.nan
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    ap, tp, fp, prev_r, i = 0.0, 0, 0, 0.0, 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        tp += int(y[i:j].sum())
        fp += int((~y[i:j]).sum())
        r = tp / npos
        ap += (r - prev_r) * (tp / (tp + fp))
        prev_r, i = r, j
    return float(ap)


def confusion(pred, y) -> dict:
    """``pred`` = decisión «es fallo»; ``y`` = fallo observado. Los cocientes sin denominador son NaN."""
    p, y = np.asarray(pred, bool), np.asarray(y, bool)
    if p.shape != y.shape:
        raise ValueError("vectores de distinta longitud")
    tp, tn = int((p & y).sum()), int((~p & ~y).sum())
    fp, fn = int((p & ~y).sum()), int((~p & y).sum())
    div = lambda a, b: a / b if b else math.nan  # noqa: E731
    return {"vp": tp, "vn": tn, "fp": fp, "fn": fn, "sensibilidad": div(tp, tp + fn), "especificidad": div(tn, tn + fp),
            "precision": div(tp, tp + fp), "vpn": div(tn, tn + fn)}


def risk_coverage(risk, failed) -> tuple[np.ndarray, np.ndarray]:
    """Cobertura k/n y riesgo (fallos entre los k aceptados) para k = 1 … n, aceptando primero el menor riesgo."""
    r, f = _arrays(risk, failed)
    order = np.argsort(r, kind="stable")
    k = np.arange(1, len(r) + 1)
    return k / len(r), np.cumsum(f[order]) / k
