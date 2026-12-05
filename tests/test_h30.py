"""H30 (docs/h30/PREREGISTRO_H30.md): índice de estructura para la guardia. Solo datos sintéticos.

Qué haría fallar cada prueba:
* si un anillo brillante (cráneo) no da rim_ratio > 1 y un disco uniforme no da ≈ 1;
* si la proporción de ejes no es semieje menor / mayor;
* si un índice no calculable deja pasar el caso;
* si la luz nueva no es la de H27 con la guardia de estructura añadida (mismos umbrales);
* si H30a no exige a la vez estimación ≤ 5 % y límite superior ≤ 10 %, o H30b la retención ≥ 90 % y H27b apoyada.
"""
import math

import numpy as np
import pytest

from geovida import h27, h30


def _ellipse(shape, a, b, fill=1):
    import cv2
    img = np.zeros(shape, np.uint8)
    cv2.ellipse(img, ((shape[1] // 2, shape[0] // 2), (2 * a, 2 * b), 0), fill, -1)
    return img


def test_bright_rim_gives_ratio_above_one_and_uniform_disc_about_one():
    mask = _ellipse((300, 400), 120, 90).astype(bool)
    head = np.full(mask.shape, 40.0)
    from scipy import ndimage as ndi
    rim = mask & ~ndi.binary_erosion(mask, iterations=6)
    head[rim] = 200.0
    disc = np.where(mask, 80.0, 30.0)
    r_head = h30.struct_indices(head, mask, 0.25)["rim_ratio"]
    r_disc = h30.struct_indices(disc, mask, 0.25)["rim_ratio"]
    assert r_head > 1.5
    assert 0.6 < r_disc <= 1.0


def test_axis_ratio_is_minor_over_major():
    mask = _ellipse((300, 400), 120, 60).astype(bool)
    assert h30.struct_indices(np.ones(mask.shape), mask, 0.2)["axis_ratio"] == pytest.approx(0.5, abs=0.02)


def test_missing_mask_gives_nan_and_is_outside():
    ind = h30.struct_indices(np.ones((10, 10)), None, 0.2)
    assert all(math.isnan(v) for v in ind.values())
    env = {"rim_ratio": [1.0, 3.0], "axis_ratio": [0.6, 0.95]}
    assert not h30.inside(ind, env)
    assert h30.inside({"rim_ratio": 1.5, "axis_ratio": 0.8}, env)
    assert not h30.inside({"rim_ratio": 0.9, "axis_ratio": 0.8}, env)


def test_envelope_is_1_99_percentiles_of_finite_values():
    rows = [{"rim_ratio": float(i), "axis_ratio": 0.5 + i / 200} for i in range(101)] + \
           [{"rim_ratio": float("nan"), "axis_ratio": float("nan")}]
    env = h30.fit_envelope(rows)
    assert env["rim_ratio"] == pytest.approx([1.0, 99.0])


def test_new_light_only_adds_the_structure_guard():
    assert h30.lights(0.01, 0.02, True, True) == {"light": "verde", "light_h27": "verde"}
    assert h30.lights(0.01, 0.02, True, False) == {"light": "amarilla", "light_h27": "verde"}
    assert h30.lights(0.5, 0.02, True, True)["light"] == h27.light(0.5, 0.02, True) == "roja"


def _c(light, old, group, err=0.01):
    return {"light": light, "light_h27": old, "group": group, "rel_err": err}


def test_femur_verdict_needs_low_estimate_and_low_upper_bound():
    few = [_c("verde", "verde", f"g{i}") for i in range(2)] + [_c("amarilla", "verde", f"g{i}") for i in range(2, 100)]
    assert h30.femur_verdict(few)["verdict"] == "apoyada"
    many = [_c("verde", "verde", f"g{i}") for i in range(10)] + [_c("roja", "roja", f"g{i}") for i in range(10, 100)]
    assert h30.femur_verdict(many)["verdict"] == "no apoyada"


def test_retention_needs_90_percent_and_supported_green_failure():
    ok = [_c("verde", "verde", f"g{i}") for i in range(30)] + [_c("amarilla", "verde", "g99")]
    r = h30.retention(ok)
    assert r["retencion"] == pytest.approx(30 / 31) and r["verdict"] == "apoyada"
    bad = [_c("verde", "verde", f"g{i}") for i in range(20)] + [_c("amarilla", "verde", f"h{i}") for i in range(10)]
    assert h30.retention(bad)["verdict"] == "no apoyada"


def test_anatomy_rows_reference_for_abdomen_only(tmp_path):
    p = tmp_path / "Abdomen.csv"
    p.write_text("image_name,px_to_mm_rate,SubjectID,Split,tad_1_x,tad_1_y,tad_2_x,tad_2_y,apad_1_x,apad_1_y,apad_2_x,apad_2_y\n"
                 "a.png,0.5,3,Train,0,0,100,0,50,-40,50,40\n", encoding="utf-8")
    r = h30.anatomy_rows(p, "FP", "Abdomen")[0]
    assert r["ref_mm"] == pytest.approx(h27.ramanujan(25.0, 20.0)) and r["group"] == "FP:3"
    q = tmp_path / "Femur.csv"
    q.write_text("image_name,px_to_mm_rate,Patient,Split,fl_1_x,fl_1_y,fl_2_x,fl_2_y\n007_FL.png,0.3,,Test,0,0,10,0\n",
                 encoding="utf-8")
    f = h30.anatomy_rows(q, "UCL", "Femur")[0]
    assert math.isnan(f["ref_mm"]) and f["group"] == "UCL:007" and f["split"] == "test"
