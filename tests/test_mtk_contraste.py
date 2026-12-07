"""MT-K: contraste local (docs/morpho_trace/PREREGISTRO_CONTRASTE_LOCAL.md). Incluye la puerta G1 del §4."""
import numpy as np
import pytest

from geovida import local_contrast as lc


def test_constants_match_preregistration():
    assert lc.TARGETS == (17, 18, 19, 20, 21, 22)
    assert lc.COMPARISON == tuple(range(1, 17))
    assert lc.RADII_MM == (0.3, 0.5, 0.8) and lc.PRIMARY_RADIUS_MM == 0.5
    assert lc.SIGMA_MM == 0.108 and lc.N_RANDOM == 500 and lc.SEED == 20261206
    assert lc.MEMORY_LIMIT_BYTES == int(2.5e9) and lc.MAX_EXCLUDED_TARGETS == 1


def test_gate_g1_phantom_passes():
    g = lc.gate_phantom()
    assert g["a_passed"] and g["b_passed"] and g["passed"]
    assert g["G_edge"] >= 2 * g["G_interior"]


def test_classify_thresholds():
    assert lc.classify(0.67) == "menos contraste"
    assert lc.classify(0.70) == "intermedio"
    assert lc.classify(0.80) == lc.classify(1.25) == "similar"
    assert lc.classify(1.40) == "intermedio"
    assert lc.classify(1.50) == "más contraste"
    assert lc.classify(float("nan")) == "intermedio"


def test_robust_class_needs_all_radii_and_not_intermediate():
    assert lc.robust_class({"0.3": 0.5, "0.5": 0.6, "0.8": 0.66}) == "menos contraste"
    assert lc.robust_class({"0.3": 0.5, "0.5": 0.9, "0.8": 0.6}) is None
    assert lc.robust_class({"0.3": 0.7, "0.5": 0.72, "0.8": 0.75}) is None


def test_sphere_physical_radius_with_permuted_anisotropic_axes():
    aff = np.array([[0, 0, 0.2, 1.0], [0.1, 0, 0, -2.0], [0, 0.05, 0, 3.0], [0, 0, 0, 1]])
    shape = (60, 80, 40)
    center = aff[:3, :3] @ np.array([30, 40, 20]) + aff[:3, 3]
    sl, m = lc.sphere_index(shape, aff, center, 1.0)
    vol = m.sum() * abs(np.linalg.det(aff[:3, :3]))
    assert vol == pytest.approx(4 / 3 * np.pi, rel=0.1)
    assert lc.sphere_fits(shape, aff, center, 1.0)
    corner = aff[:3, :3] @ np.array([1, 1, 1]) + aff[:3, 3]
    assert not lc.sphere_fits(shape, aff, corner, 1.0)


def test_gradient_units_are_per_mm():
    aff = np.diag([0.1, 0.1, 0.1, 1.0])
    x = np.arange(40) * 0.1
    arr = np.broadcast_to(2.0 * x[:, None, None], (40, 20, 20)).astype(np.float32)   # pendiente 2 / mm
    g = lc.gradient_magnitude(arr, aff, 0.108)
    assert np.median(g[10:30, 5:15, 5:15]) == pytest.approx(2.0, rel=1e-3)


def _stats_with_points():
    arr, aff, c = lc.phantom(shape=(48, 48, 48), radius_mm=1.5)
    st = lc.ImageStats(arr, aff)
    pts = {k: c + np.array([1.5, 0, 0]) for k in lc.TARGETS}          # 17–22 en el borde
    pts.update({k: c.copy() for k in lc.COMPARISON})                # 1–16 en el interior uniforme
    return st, pts


def test_measure_and_summarize_on_phantom():
    st, pts = _stats_with_points()
    m = lc.measure(st, pts, n_random=50)
    assert m["excluded"] == [] and len(m["landmarks"]) == 22
    assert len(m["random"]["0.5"]["G"]) == 50
    s = lc.summarize({"E15.5": m, "E18.5": m})
    assert s["G"]["Q1_robust"]["E18.5"] == "más contraste"           # borde frente a interior
    assert s["G"]["Q2"]["0.5"] == pytest.approx(1.0)
    assert s["verdicts"] == {"MT-K1": False, "MT-K2": False, "MT-K3": False}


def test_low_contrast_targets_give_k1():
    st, pts = _stats_with_points()
    swapped = {k: pts[1] if k in lc.TARGETS else pts[17] for k in pts}  # 17–22 en el interior, 1–16 en el borde
    m = lc.measure(st, swapped, n_random=20)
    s = lc.summarize({"E15.5": lc.measure(st, pts, n_random=20), "E18.5": m})
    assert s["verdicts"]["MT-K1"] and s["verdicts"]["MT-K2"] and not s["verdicts"]["MT-K3"]


def test_gate_spheres_excludes_at_most_one_target():
    assert lc.gate_spheres({"E15.5": {"excluded": [3, 17]}, "E18.5": {"excluded": []}})["passed"]
    assert not lc.gate_spheres({"E15.5": {"excluded": [17, 18]}, "E18.5": {"excluded": []}})["passed"]


def test_excluded_landmark_out_of_medians():
    st, pts = _stats_with_points()
    pts[2] = np.array([0.0, 0.0, 0.0])                               # esquina: la esfera de 0,8 mm no cabe
    m = lc.measure(st, pts, n_random=10)
    assert m["excluded"] == [2] and "2" not in m["landmarks"]


def test_points_of_maps_rows_to_landmark_numbers():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    mtk = pytest.importorskip("mtk_contraste")
    p = mtk.points_of(np.arange(66, dtype=float).reshape(22, 3))
    assert sorted(p) == list(range(1, 23)) and np.allclose(p[17], [48, 49, 50])
