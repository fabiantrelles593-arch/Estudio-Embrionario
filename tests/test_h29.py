"""H29 (docs/h29/PREREGISTRO_H29.md): prueba de estrés de la guardia con ACOUSLIC-AI. Solo datos sintéticos.

Qué haría fallar cada prueba:
* si el lector de .mha confunde el orden de los ejes o acepta datos incompletos;
* si la imagen elegida de un barrido no es la mediana de las óptimas (o de las subóptimas si no hay óptimas);
* si la referencia no es la circunferencia de la elipse de la máscara con 0,28 mm por píxel;
* si la muestra de casos no es reproducible con la semilla;
* si los verdes falsos sobre el total no cuentan solo verdes que fallan.
"""
import math
import zlib

import numpy as np
import pytest

from geovida import h27, h29


def _mha(vol: np.ndarray, compressed=False) -> bytes:
    z, y, x = vol.shape
    data = vol.astype(np.uint8).tobytes()
    if compressed:
        data = zlib.compress(data)
    head = (f"ObjectType = Image\nNDims = 3\nDimSize = {x} {y} {z}\nElementSpacing = 0.28 0.28 1\n"
            f"CompressedData = {'True' if compressed else 'False'}\nElementType = MET_UCHAR\nElementDataFile = LOCAL\n")
    return head.encode() + data


@pytest.mark.parametrize("compressed", [False, True])
def test_read_mha_keeps_axis_order(compressed):
    vol = np.arange(2 * 3 * 4, dtype=np.uint8).reshape(2, 3, 4)
    head, out = h29.read_mha(_mha(vol, compressed))
    assert out.shape == (2, 3, 4) and np.array_equal(out, vol)
    assert head["DimSize"] == "4 3 2"


def test_read_mha_rejects_truncated_and_other_types():
    raw = _mha(np.zeros((2, 3, 4)))
    with pytest.raises(ValueError):
        h29.read_mha(raw[:-5])
    with pytest.raises(ValueError):
        h29.read_mha(raw.replace(b"MET_UCHAR", b"MET_FLOAT"))


def test_deflate_member_and_header_only(tmp_path):
    raw = _mha(np.ones((2, 3, 4)))
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    p = tmp_path / "x.mha.deflate"
    p.write_bytes(c.compress(raw) + c.flush())
    assert h29.inflate(p) == raw
    assert h29.header_only(p)["ElementType"] == "MET_UCHAR"


def test_frame_selection_prefers_optimal_median():
    labels = np.zeros(840, np.int8)
    labels[10:13] = 2               # barrido 1: solo subóptimas → mediana 11
    labels[150:160] = 2             # barrido 2: subóptimas y óptimas → óptimas
    labels[170:175] = 1             # → mediana de 170..174 = 172
    assert h29.annotated_frame(labels, 1) == 11
    assert h29.annotated_frame(labels, 2) == 172
    assert h29.annotated_frame(labels, 3) is None
    assert h29.sweep_of(0) == 1 and h29.sweep_of(139) == 1 and h29.sweep_of(140) == 2 and h29.sweep_of(839) == 6


def test_frame_labels_and_unannotated_frames_are_one_per_sweep():
    mask = np.zeros((840, 4, 4), np.uint8)
    mask[5, 1, 1] = 2
    mask[5, 2, 2] = 1
    mask[300, 0, 0] = 2
    lab = h29.frame_labels(mask)
    assert lab[5] == 1 and lab[300] == 2 and lab.sum() == 3
    rng = np.random.default_rng(0)
    un = h29.unannotated_frames(lab, rng)
    assert len(un) == 6 and all(lab[i] == 0 for i in un)
    assert sorted(h29.sweep_of(i) for i in un) == [1, 2, 3, 4, 5, 6]


def test_reference_is_the_ellipse_circumference_in_mm():
    import cv2
    img = np.zeros((300, 400), np.uint8)
    cv2.ellipse(img, ((200, 150), (200, 120), 0), 1, -1)
    ref = h29.reference_circumference(img)
    assert ref == pytest.approx(h27.ramanujan(100, 60) * 0.28, rel=0.01)


def test_sample_is_reproducible_and_order_free():
    ids = [f"c{i:03d}" for i in range(300)]
    a = h29.sample_cases(ids)
    b = h29.sample_cases(list(reversed(ids)))
    assert a == b and len(a) == h29.N_CASES and len(set(a)) == h29.N_CASES


def test_false_green_share_counts_only_failing_greens():
    cases = [{"light": "verde", "rel_err": 0.2, "group": "a"}, {"light": "verde", "rel_err": 0.01, "group": "b"},
             {"light": "amarilla", "rel_err": 0.5, "group": "c"}, {"light": "roja", "rel_err": float("nan"), "group": "d"}]
    r = h29.false_green_share(cases, n_boot=50)
    assert r["n_false_green"] == 1 and r["estimate"] == pytest.approx(0.25)


def test_guard_breakdown_counts_nan_as_outside():
    env = {"pixel_mm": [0.1, 0.3], "contrast_abs": [0.0, 1.0], "fan_mean": [20, 80]}
    cases = [{"in_domain": False, "g_pixel_mm": 0.28, "g_contrast_abs": float("nan"), "g_fan_mean": 90},
             {"in_domain": True, "g_pixel_mm": 0.28, "g_contrast_abs": 0.5, "g_fan_mean": 50}]
    g = h29.guard_breakdown(cases, env)
    assert g == {"n": 2, "fuera_de_dominio": 1, "pixel_mm": 0, "contrast_abs": 1, "fan_mean": 1}
    assert not math.isnan(h29.PIXEL_MM)
