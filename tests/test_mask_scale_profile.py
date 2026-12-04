"""scaleaxis.mask_scale_profile: estable en una bola grande, pierde la topología en una cáscara fina (verdad conocida)."""
import math

import numpy as np
import pytest

from geovida.scaleaxis import mask_scale_profile


def ball(n, r, c=None):
    c = n / 2 if c is None else c
    z, y, x = np.mgrid[:n, :n, :n]
    return (x - c) ** 2 + (y - c) ** 2 + (z - c) ** 2 <= r * r


def test_large_ball_converges_in_volume_and_keeps_topology():
    rows = mask_scale_profile(ball(64, 24), (0.05, 0.05, 0.05))["niveles"]
    assert [r["k"] for r in rows] == [1, 2, 4]
    assert rows[0]["volumen_mm3"] == pytest.approx(4 / 3 * math.pi * (24 * 0.05) ** 3, rel=0.02)
    assert all(r["deriva_volumen"] < 0.03 for r in rows)
    assert all(r["betti_igual_nativo"] for r in rows)


def test_thin_shell_loses_its_cavity_when_coarsened():
    shell = ball(64, 24) & ~ball(64, 22)             # pared de 2 vóxeles: a ×4 queda por debajo del vóxel
    rows = mask_scale_profile(shell, (1, 1, 1))["niveles"]
    assert rows[0]["betti_26_6"] == [1, 0, 1]
    assert not rows[-1]["betti_igual_nativo"]
    # La lección del eje de escala: la topología se rompe aunque el volumen apenas cambie (deriva observada 5,7 %).
    # Un volumen estable no garantiza una topología estable.
    assert rows[-1]["deriva_volumen"] < 0.10


def test_vanishing_object_gives_nan_drift_not_a_number():
    tiny = np.zeros((16, 16, 16), bool)
    tiny[5, 5, 5] = True
    rows = mask_scale_profile(tiny, (1, 1, 1))["niveles"]
    assert rows[-1]["volumen_mm3"] == 0 and math.isnan(rows[-1]["deriva_volumen"])
