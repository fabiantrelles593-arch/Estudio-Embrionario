"""Pruebas de H37 (real2d en HC18). Solo con cortes sintéticos: nunca abren imágenes humanas."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from geovida import biometry as bio
from geovida import h37

FROZEN = Path(__file__).resolve().parents[1] / "results" / "summary" / "h14_frozen.json"


@pytest.fixture(scope="module")
def models():
    return bio.models_from_json(FROZEN.read_text())


def test_reference_major_axis():
    _, out = h37.phantom(60.0, 48.0, 0.15)
    ref = h37.reference(out, 0.15)
    assert ref["ref_len_mm"] == pytest.approx(60.0, rel=0.01)


def test_roi_contains_ellipse_and_clips():
    e = {"cx": 100.0, "cy": 100.0, "a": 50.0, "b": 20.0, "angle": 0.0}
    box = h37.roi_from_ellipse(e, (540, 800), margin=0.1)
    x0, y0, x1, y1 = box["roi"]
    assert x0 <= 40 and x1 >= 160 and y0 <= 76 and y1 >= 124 and not box["clipped"]
    rot = h37.roi_from_ellipse({**e, "angle": 90.0}, (540, 800), margin=0.0)["roi"]
    assert rot[3] - rot[1] == pytest.approx(100, abs=2)
    assert h37.roi_from_ellipse({**e, "cx": 10.0}, (540, 800))["clipped"]


def test_phantom_chain(models):
    img, out = h37.phantom(60.0, 48.0, 0.15, seed=3)
    c = h37.measure_case(img, out, 0.15, models)
    assert abs(c["rel_err"]) <= 0.05 and c["n_rows_in_box"] > 0


def test_statistics_and_bootstrap_by_group():
    rng = np.random.default_rng(0)
    cases = [{"group": i // 2, "rel_err": float(e)} for i, e in enumerate(rng.normal(0, 0.03, 200))]
    st = h37.statistics(cases, n_boot=300)
    assert st["n"] == 200 and st["n_groups"] == 100
    assert st["ci95"][0] <= st["median_abs"] <= st["ci95"][1]
    assert st["median_abs"] == pytest.approx(0.03 * 0.6745, abs=0.006)


def test_verdict():
    assert h37.verdict(0.02, 0.04) == "apoyada"
    assert h37.verdict(0.06, 0.09) == "rechazada"
    assert h37.verdict(0.03, 0.07) == "no concluyente"


def test_gates():
    ok = [{"group": i, "hc_csv_mm": 100.0, "hc_fit_mm": 100.5} for i in range(600)]
    assert h37.gate_reference(ok)["passed"] and h37.gate_counts(ok)["passed"]
    bad = [{**c, "hc_fit_mm": 110.0} for c in ok]
    assert not h37.gate_reference(bad)["passed"]
    assert not h37.gate_counts(ok[:100])["passed"]


def test_g1(models):
    assert h37.gate_g1(models)["passed"]
