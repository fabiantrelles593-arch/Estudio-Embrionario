"""Tamaño muestral para volúmenes (geovida.samplesize), con valores calculados a mano y por simulación.

Qué haría fallar cada prueba: un σ logarítmico mal derivado del CV, una fórmula que no sea la inversa de la otra, un
Bonferroni que no endurezca el umbral, o una potencia real lejos de la nominal.
"""
import math

import numpy as np
import pytest
from scipy import stats

from geovida import samplesize as ss


def test_log_sd_and_hand_value():
    assert ss.log_sd(0.3) == pytest.approx(math.sqrt(math.log(1.09)))
    # CV 0,3; 20 frente a 80; z = 1,95996 + 0,84162 = 2,80158
    expect = math.exp(2.80158 * math.sqrt(math.log(1.09)) * math.sqrt(1 / 20 + 1 / 80))
    assert ss.detectable_ratio(0.3, 20, 80) == pytest.approx(expect, rel=1e-4)


def test_n_required_inverts_detectable_ratio():
    r = ss.detectable_ratio(0.25, 30, 80)
    assert ss.n_required(0.25, r, 80) == 30
    assert ss.n_required(0.25, 1 / r, 80) == 30                       # simétrico en escala logarítmica
    assert ss.n_required(0.25, 1.01, 80) is None                      # con 80 controles no basta nunca


def test_bonferroni_is_stricter():
    assert ss.detectable_ratio(0.3, 20, 80, n_tests=10) > ss.detectable_ratio(0.3, 20, 80)


def test_simulated_power_close_to_nominal():
    cv, nm, nc = 0.3, 25, 80
    r = ss.detectable_ratio(cv, nm, nc)
    s = ss.log_sd(cv)
    rng = np.random.default_rng(0)
    hits = 0
    for _ in range(2000):
        a = rng.normal(math.log(r), s, nm)
        b = rng.normal(0, s, nc)
        hits += stats.ttest_ind(a, b).pvalue < 0.05
    assert hits / 2000 == pytest.approx(0.80, abs=0.03)


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        ss.log_sd(0)
    with pytest.raises(ValueError):
        ss.detectable_ratio(0.3, 1, 80)
    with pytest.raises(ValueError):
        ss.n_required(0.3, 1.0, 80)
