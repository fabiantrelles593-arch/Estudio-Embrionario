"""topomargin frente a la persistencia cúbica de GUDHI (versión corta de scripts/contraste_gudhi_topomargin.py)."""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("gudhi")

_spec = importlib.util.spec_from_file_location(
    "contraste_gudhi_topomargin", Path(__file__).resolve().parents[1] / "scripts" / "contraste_gudhi_topomargin.py")
cg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cg)


def test_betti_y_margenes_coinciden_con_gudhi():
    r = cg.run(n=30)
    assert r["mascaras"] == 32           # 30 aleatorias + toro + esfera hueca
    assert r["cumple_G1"], r
    assert r["cumple_G2"], r


def test_casos_conocidos():
    import numpy as np
    masks = list(cg._masks(0))           # solo el toro y la esfera hueca
    torus, shell = masks[0][0], masks[1][0]
    p_t = cg._pairs(cg.tm._signed_distance(torus, np.ones(3)))
    p_s = cg._pairs(cg.tm._signed_distance(shell, np.ones(3)))
    t0 = float(np.nextafter(-0.0, -np.inf))
    assert cg._betti_at(p_t, t0) == (1, 1, 0)
    assert cg._betti_at(p_s, t0) == (1, 0, 1)
