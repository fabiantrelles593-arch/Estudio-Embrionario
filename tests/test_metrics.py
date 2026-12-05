"""Métricas de detección de fallos y calibración (geovida.metrics), con valores calculados a mano."""
import math

import numpy as np
import pytest

from geovida import analysis, metrics, trace_b


def test_brier_by_hand():
    assert metrics.brier([0.9, 0.2, 0.6], [1, 0, 0]) == pytest.approx((0.01 + 0.04 + 0.36) / 3)
    with pytest.raises(ValueError):
        metrics.brier([1.2], [1])


def test_ece_perfect_and_by_hand():
    assert metrics.ece([0.25] * 4, [1, 0, 0, 0]) == pytest.approx(0.0)
    # dos contenedores: {0.1, 0.1} con 1 positivo (|0,5 − 0,1|) y {0.9, 0.9} con 2 positivos (|1 − 0,9|)
    assert metrics.ece([0.1, 0.1, 0.9, 0.9], [1, 0, 1, 1]) == pytest.approx(0.5 * 0.4 + 0.5 * 0.1)


def test_auprc_by_hand_and_extremes():
    # puntuaciones 0.9 (+), 0.8 (−), 0.7 (+), 0.1 (−): AP = 0.5·1 + 0.5·(2/3)
    assert metrics.auprc([0.9, 0.8, 0.7, 0.1], [1, 0, 1, 0]) == pytest.approx(0.5 + 1 / 3)
    assert metrics.auprc([3, 2, 1, 0], [1, 1, 0, 0]) == pytest.approx(1.0)
    assert math.isnan(metrics.auprc([1, 2], [0, 0]))
    # empates en bloque: todos iguales → precisión = prevalencia
    assert metrics.auprc([0.5] * 4, [1, 0, 0, 0]) == pytest.approx(0.25)


def test_auc_consistency_with_existing_analysis_module():
    rng = np.random.default_rng(1)
    y = rng.random(200) < 0.3
    s = y + rng.normal(0, 1, 200)
    assert 0.5 < analysis.auc_score(s, y) < 1.0
    assert metrics.auprc(s, y) > y.mean()          # mejor que el azar (la prevalencia)


def test_confusion_and_undefined_ratios():
    c = metrics.confusion([1, 1, 0, 0, 0], [1, 0, 1, 0, 0])
    assert (c["vp"], c["fp"], c["fn"], c["vn"]) == (1, 1, 1, 2)
    assert c["sensibilidad"] == 0.5 and c["especificidad"] == pytest.approx(2 / 3) and c["precision"] == 0.5
    assert math.isnan(metrics.confusion([0, 0], [0, 0])["sensibilidad"])


def test_risk_coverage_curve_matches_aurc():
    risk = np.array([0.1, 0.4, 0.2, 0.9, 0.3])
    fail = np.array([0, 1, 0, 1, 0], bool)
    cov, rk = metrics.risk_coverage(risk, fail)
    assert cov[-1] == 1.0 and rk[0] == 0 and rk[-1] == pytest.approx(0.4)
    assert float(np.mean(rk)) == pytest.approx(trace_b.aurc(risk, fail))
