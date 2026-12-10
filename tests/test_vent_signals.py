"""Señales candidatas de ventrículos (geovida.vent_signals), sin datos reales.

Qué haría fallar cada prueba: una señal mal calculada desde la fila; una AUROC que no coincida con la de Mann-Whitney;
un bootstrap que mezcle embriones o no detecte una señal informativa; un modelo con validación cruzada que deje que un
embrión esté en ajuste y evaluación a la vez.
"""
import math

import numpy as np
import pytest
from scipy.stats import mannwhitneyu

from geovida import vent_signals as vs


def row(**kw):
    base = {"volumes": [100, 104, 98, 101, 99, 103, 100, 102], "v_identity": 100.0, "area_m": 80.0,
            "b_flip": 0.075, "b_stage": 0.2, "snr_hat": 0.6, "edge_width": 1.1, "contrast": -12.0}
    base.update(kw)
    return base


def test_signals_from_row():
    s = vs.signals(row())
    assert s["S1_s_flip"] == pytest.approx(0.06)
    assert s["S2_s_stage"] == pytest.approx(0.2 * 80 / 100)
    assert s["S3_geom"] == pytest.approx(0.8)
    assert s["S4_geom_flip"] == pytest.approx(0.8 * (0.5 + 0.075))
    assert s["S5_pequeno"] == pytest.approx(-math.log(100))
    assert s["S6_snr"] == -0.6 and s["S7_borde"] == 1.1 and s["S8_contraste"] == -12.0
    assert set(s) == set(vs.SIGNALS)


def test_missing_fields_give_nan_not_errors():
    s = vs.signals(row(area_m=None, snr_hat=None, volumes=[]))
    assert math.isnan(s["S3_geom"]) and math.isnan(s["S6_snr"]) and math.isnan(s["S1_s_flip"])


def test_relative_floor_sphere():
    # Esfera de radio r vóxeles: A/V = 3/r; medio vóxel de borde → 1,5/r. Con r = 10: 15 % > tolerancia del 10 %.
    r = 10.0
    a, v = 4 * math.pi * r ** 2, 4 / 3 * math.pi * r ** 3
    assert vs.relative_floor(a, v) == pytest.approx(0.15)
    assert vs.relative_floor(a * 4, v * 8) == pytest.approx(0.075)        # el doble de radio, la mitad de suelo
    with pytest.raises(ValueError):
        vs.relative_floor(0, v)


def test_auroc_matches_mann_whitney():
    rng = np.random.default_rng(0)
    risk = rng.normal(size=60)
    fails = risk + rng.normal(size=60) > 0.5
    u = mannwhitneyu(risk[fails], risk[~fails]).statistic
    assert vs.auroc(risk, fails) == pytest.approx(u / (fails.sum() * (~fails).sum()))
    assert math.isnan(vs.auroc(risk, np.zeros(60, bool)))


def test_bootstrap_detects_informative_signal():
    rng = np.random.default_rng(1)
    n = 120
    z = rng.normal(size=n)
    fails = z > 0.3
    risks = {"ref": rng.normal(size=n), "buena": z + rng.normal(0, 0.3, n)}
    out = vs.bootstrap_by_embryo([f"E{i // 2}" for i in range(n)], risks, fails, "ref", n_boot=400)
    assert out["buena"]["ic95_dif_vs_ref"][1] < 0                     # AURC menor que la referencia
    assert out["buena"]["ic95_dif_vs_azar"][1] < 0
    assert out["ref"]["ic95_dif_vs_azar"][0] < 0 < out["ref"]["ic95_dif_vs_azar"][1]
    assert out["ref"]["dif_aurc_vs_ref"] == 0


def test_cv_logistic_out_of_fold_and_informative():
    rng = np.random.default_rng(2)
    cases = [{"embryo": f"E{i}", "a": rng.normal(), "b": rng.normal()} for i in range(150)]
    fails = np.array([c["a"] + 0.3 * rng.normal() > 0.5 for c in cases])
    risk = vs.cv_logistic_risk(cases, ["a", "b"], fails)
    assert np.isfinite(risk).all()
    assert vs.auroc(risk, fails) > 0.85
