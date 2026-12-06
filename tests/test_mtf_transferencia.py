"""Pruebas de MT-F (PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md §10.3), con datos sintéticos: no toca los atlas."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from geovida import atlas_effect as ae
from geovida import auto_transfer as at
from geovida import auto_transfer_v2 as at2

ROOT = Path(__file__).resolve().parents[1]


def _script():
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("mtf_transferencia", ROOT / "scripts" / "mtf_transferencia.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_seeds_are_new_and_candidates_fixed():
    assert at2.SEEDS == (20261210, 20261211, 20261212, 20261213, 20261214)
    assert not set(at2.SEEDS) & set(at.SEEDS)
    assert at2.CANDIDATES == {"K1": ("base", 4), "K2": ("base", 8), "K3": ("converge", 4), "K4": ("converge", 8)}
    assert at2.CONFIGS["base"] == {"affine_iterations": 200, "bspline_iterations": 50, "bspline_levels": (2, 1),
                                   "bspline_sigmas": (1, 0)}
    assert at2.CONFIGS["converge"]["affine_iterations"] == 1000
    assert at2.CONFIGS["converge"]["bspline_iterations"] == 300
    assert at2.CONFIGS["converge"]["bspline_levels"] == (4, 2, 1)
    assert at2.FACTORS == {"E15.5": 4, "E18.5": 2}


def test_configs_and_candidates_mapping():
    assert at2.candidates_of("base") == {4: "K1", 8: "K2"}
    assert at2.candidates_of("converge") == {4: "K3", 8: "K4"}
    assert at2.configs_for(["K4"]) == ["converge"]
    assert at2.configs_for(["K2", "K3"]) == ["base", "converge"]
    assert at2.configs_for([]) == []


def test_memory_gate_and_spacing():
    assert at2.gate_memory(2.0 * 1024 ** 3)["passed"]
    assert not at2.gate_memory(2.6 * 1024 ** 3)["passed"]
    assert at2.check_spacing([0.108, 0.108, 0.1081])
    assert not at2.check_spacing([0.216, 0.216, 0.216])
    assert at2.peak_memory_bytes() > 0


def test_stage_s_failure_stops_before_real_pair():
    bad = {k: {"E15.5": [0.9] * 5, "E18.5": [0.1] * 5} for k in at2.CANDIDATES}
    g = at2.gate_synthetic(bad)
    assert not g["passed"] and at2.stage_r_candidates(g) == []
    good = dict(bad, K3={"E15.5": [1.0] * 5, "E18.5": [0.8, 0.9, 0.85, 1.0, 0.7]})
    g = at2.gate_synthetic(good)
    assert g["passed"] and at2.stage_r_candidates(g) == ["K3"]


def test_verdicts_renamed():
    assert at2.verdicts([0.8] * 10, [0.1] * 10) == {"MT-F1": "reproducida", "MT-F2": "apoyada"}


def test_need_refuses_missing_or_failed_stage(tmp_path):
    mtf = _script()
    with pytest.raises(SystemExit):
        mtf.need(tmp_path / "no.json", "la etapa S")
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"passed": False}), encoding="utf-8")
    with pytest.raises(SystemExit):
        mtf.need(p, "la etapa S")
    p.write_text(json.dumps({"passed": True, "x": 1}), encoding="utf-8")
    assert mtf.need(p, "la etapa S")["x"] == 1


def test_same_orientation():
    mtf = _script()
    a4 = np.diag([0.216, 0.216, 0.216, 1.0])
    a2 = np.diag([0.108, 0.108, 0.108, 1.0])
    a2[:3, 3] = 0.05
    assert mtf.same_orientation(a2, a4)
    flipped = a2.copy()
    flipped[0, 0] = -0.108
    assert not mtf.same_orientation(flipped, a4)


def test_stream_volume_factor_two_spacing():
    """La reducción ×2 de stream_volume da el doble de rejilla fina: vóxel de 0,054 mm → 0,108 mm."""
    shape = (8, 6, 4)
    affine = np.diag([0.054, 0.054, 0.054, 1.0])
    vol = np.arange(np.prod(shape), dtype=np.float32).reshape(shape)

    def slabs():
        for s in range(0, shape[0], 2):
            yield s, vol[s:s + 2]

    r = ae.stream_volume(slabs, shape, affine, factor=2)
    assert r["downsampled"].shape == (4, 3, 2)
    assert at2.check_spacing(np.linalg.norm(r["affine_ds"][:3, :3], axis=0))


def test_register_head_defaults_are_mta_v3_values():
    """Con los argumentos por defecto, register_head hace lo mismo que con la pirámide de MT-A v3 escrita a mano."""
    sitk = pytest.importorskip("SimpleITK")
    shape = (24, 24, 24)
    affine = np.diag([0.5, 0.5, 0.5, 1.0])
    idx = np.indices(shape).reshape(3, -1).T * 0.5
    c = idx.mean(axis=0)
    arr = np.exp(-((idx - c) ** 2 / np.array([6.0, 10.0, 14.0])).sum(axis=1)).reshape(shape).astype(np.float32)
    f = ae.to_sitk(arr, affine)
    m = ae.to_sitk(np.roll(arr, 1, axis=0), affine)
    mask = sitk.GetImageFromArray(np.ones(shape, np.uint8))
    mask.CopyInformation(f)
    kw = dict(fixed_mask=mask, initial=ae.affine_to_sitk(np.eye(4)), meshes=(4,), seed=7, affine_iterations=20,
              bspline_iterations=5)
    prev = sitk.ProcessObject.GetGlobalDefaultNumberOfThreads()
    sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)
    try:
        r1 = ae.register_head(f, m, **kw)
        r2 = ae.register_head(f, m, bspline_levels=(2, 1), bspline_sigmas=(1, 0), **kw)
    finally:
        sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(prev)
    p = [(3.0, 5.0, 6.0), (6.0, 6.0, 6.0)]
    t1 = [r1[4][0].TransformPoint(x) for x in p]
    t2 = [r2[4][0].TransformPoint(x) for x in p]
    np.testing.assert_allclose(t1, t2, atol=1e-9)
    assert r1[4][1]["bspline_metric"] == pytest.approx(r2[4][1]["bspline_metric"])
