"""Pruebas de MT-E (PREREGISTRO_TRANSFERENCIA_ATLAS.md §10.3), con datos sintéticos: no toca los atlas."""
from __future__ import annotations

import math

import numpy as np
import pytest

from geovida import atlas_anchor as aa
from geovida import auto_transfer as at
from geovida import manual_landmarks as ml

T = [i - 1 for i in at.TARGETS]
R = [i - 1 for i in at.REFERENCES]


def _configs(seed=0):
    rng = np.random.default_rng(seed)
    base = rng.normal(size=(22, 3)) * 3.0
    e15 = base + rng.normal(scale=0.05, size=base.shape)
    e18 = 1.3 * base + np.array([5.0, -2.0, 1.0]) + rng.normal(scale=0.05, size=base.shape)
    e18[T] += rng.normal(scale=0.4, size=(6, 3))
    return {"E15.5": e15, "E18.5": e18}


def _space(atlas22):
    m = atlas22["E15.5"]
    mean = (m - m.mean(axis=0)) / np.linalg.norm(m - m.mean(axis=0))
    a = aa.project_to_tangent(atlas22["E18.5"], mean) - aa.project_to_tangent(atlas22["E15.5"], mean)
    return mean, a


def test_init_rows_exclude_targets_and_references():
    rows = at.init_rows(at.REFERENCES)
    assert len(rows) == 12
    assert not set(rows) & set(at.TARGETS) and not set(rows) & set(at.REFERENCES)


def test_initial_affine_ignores_targets_and_references():
    c = _configs()
    m0 = at.initial_affine(c["E15.5"], c["E18.5"], at.REFERENCES)
    f, mv = c["E15.5"].copy(), c["E18.5"].copy()
    f[T + R] += 7.0
    mv[T + R] -= 11.0
    np.testing.assert_allclose(at.initial_affine(f, mv, at.REFERENCES), m0)


def test_synthetic_vectors_zero_when_other_is_affine_copy():
    c = _configs()
    m = np.array([[1.2, 0.1, 0.0, 3.0], [0.0, 0.9, 0.2, -1.0], [0.1, 0.0, 1.1, 2.0], [0, 0, 0, 1.0]])
    other = at.apply_affine(m, c["E15.5"])
    np.testing.assert_allclose(at.synthetic_vectors(c["E15.5"], other, at.REFERENCES), 0.0, atol=1e-9)


def test_q_synthetic_exact_and_half():
    rng = np.random.default_rng(1)
    own, v = rng.normal(size=(6, 3)), rng.normal(size=(6, 3))
    assert at.q_synthetic(own + v, own, v) == pytest.approx(1.0)
    assert at.q_synthetic(own + 0.5 * v, own, v) == pytest.approx(0.5)


def test_q_is_one_when_transferred_points_are_musmorph():
    c = _configs()
    mean, a = _space(c)
    for fixed, moving in at.DIRECTIONS:
        a_aut = at.transferred_difference(c, fixed, c[moving][T], mean)
        np.testing.assert_allclose(a_aut, a, atol=1e-12)
        assert ml.q_value(a_aut, a) == pytest.approx(1.0)


def test_q_drops_when_moving_targets_copy_the_fixed_atlas_shape():
    c = _configs()
    mean, a = _space(c)
    # puntos transferidos = la forma de E15.5 llevada a E18.5 con la afín de §3.2: sin cambio local en 17–22
    m = at.initial_affine(c["E15.5"], c["E18.5"], at.REFERENCES)
    a_aut = at.transferred_difference(c, "E15.5", at.apply_affine(m, c["E15.5"][T]), mean)
    assert abs(ml.q_value(a_aut, a)) < 0.5


def test_tangent_ref_error_zero_for_exact_points():
    c = _configs()
    mean, _ = _space(c)
    e = at.tangent_ref_error(c, "E18.5", at.REFERENCES, c["E18.5"][R], mean)
    np.testing.assert_allclose(e, 0.0, atol=1e-12)


def test_gates_selection_and_verdicts():
    qsim = {"C1": {"E15.5": [0.2] * 5, "E18.5": [0.3] * 5},
            "C2": {"E15.5": [0.9, 1.0, 1.1, 0.95, 1.0], "E18.5": [0.8] * 5},
            "C3": {"E15.5": [1.0] * 5, "E18.5": [1.0, float("nan"), 1, 1, 1]}}
    g_s = at.gate_synthetic(qsim)
    assert [c for c, v in g_s["items"].items() if v["passed"]] == ["C2"]
    a = np.zeros(66)
    a.reshape(-1, 3)[T] = [1.0, 0, 0]
    ref = {"C1": {"x": [0.1] * 5, "y": [0.1] * 5}, "C2": {"x": [0.4] * 5, "y": [0.45] * 5},
           "C3": {"x": [0.1] * 5, "y": [0.1] * 5}}
    g_r = at.gate_references(ref, a)
    assert g_r["limit"] == pytest.approx(0.5)
    sel = at.select_candidate(g_s, g_r)
    assert sel["chosen"] == "C2" and sel["passed"]
    assert at.select_candidate(g_s, at.gate_references({"C2": {"x": [0.9] * 5}}, a))["passed"] is False
    assert at.verdicts([0.8] * 10, [0.1] * 10) == {"MT-E1": "reproducida", "MT-E2": "apoyada"}
    assert at.verdicts([0.1] * 9 + [0.5], [0.6] * 10) == {"MT-E1": "no reproducida", "MT-E2": "refutada"}
    assert at.verdicts([0.8] * 9 + [0.6], [0.3] * 10)["MT-E1"] == "no concluyente"
    assert at.verdicts([math.nan] + [1.0] * 9, [0.1] * 10)["MT-E1"] == "no evaluable"


def test_synthetic_moving_places_targets_where_declared():
    sitk = pytest.importorskip("SimpleITK")
    pytest.importorskip("scipy")
    shape = (40, 40, 40)
    affine = np.diag([0.25, 0.25, 0.25, 1.0])
    affine[:3, 3] = [1.0, 2.0, 3.0]
    idx = np.indices(shape).reshape(3, -1).T
    world = idx @ affine[:3, :3].T + affine[:3, 3]
    arr = np.exp(-((world - world.mean(axis=0)) ** 2).sum(axis=1) / 8.0).reshape(shape).astype(np.float32)
    rng = np.random.default_rng(3)
    own22 = world.mean(axis=0) + rng.uniform(-3, 3, size=(22, 3))
    v = rng.normal(scale=0.15, size=(6, 3))
    syn = at.synthetic_moving(arr, affine, own22, v)
    assert syn["jacobian_min"] > 0
    assert syn["image"].GetSize() == (40, 40, 40)
    # La transformada de ITK (campo en la rejilla, orden de ejes de to_sitk) lleva Mᵢ + vᵢ a Mᵢ; el error que queda
    # es el de interpolar linealmente el campo entre vóxeles, pequeño frente a |vᵢ|.
    tx = syn["transform"]
    back = np.array([tx.TransformPoint(tuple(float(c) for c in p)) for p in own22[T] + v])
    err = np.linalg.norm(back - own22[T], axis=1)
    assert np.all(err < 0.2 * np.linalg.norm(v, axis=1) + 1e-3)
    # y deja quietos los otros 16 landmarks
    others = np.delete(own22, T, axis=0)
    still = np.array([tx.TransformPoint(tuple(float(c) for c in p)) for p in others])
    assert np.max(np.linalg.norm(still - others, axis=1)) < 0.2 * np.linalg.norm(v, axis=1).min() + 1e-3
    del sitk
