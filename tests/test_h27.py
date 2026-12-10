"""H27: partición por exploración, medida de la elipse y guardia (con datos sintéticos; no lee HC18)."""
import math

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from geovida import h27  # noqa: E402


def test_group_of():
    assert h27.group_of("010_HC.png") == 10
    assert h27.group_of("training_set/010_2HC.png") == 10
    with pytest.raises(ValueError):
        h27.group_of("010_HC_Annotation.png")


def test_ramanujan_circle_and_ellipse():
    assert h27.ramanujan(10, 10) == pytest.approx(2 * math.pi * 10, rel=1e-12)
    # valor de referencia de la integral elíptica para a=10, b=5: 48.4422411...
    assert h27.ramanujan(10, 5) == pytest.approx(48.44224110, rel=1e-6)


def _outline(a, b, angle=30.0, shape=(540, 800), center=(400.0, 270.0)):
    img = np.zeros(shape, np.uint8)
    cv2.ellipse(img, (center, (2 * a, 2 * b), angle), 255, 1)
    return img


def test_hc_from_outline_uses_semiaxes():
    a, b, px = 150.0, 110.0, 0.1
    r = h27.hc_from_outline(_outline(a, b), px)
    assert r["hc_mm"] == pytest.approx(h27.ramanujan(a, b) * px, rel=0.01)


def test_hc_from_mask_matches_outline():
    a, b, px = 150.0, 110.0, 0.1
    filled = h27.filled_from_outline(_outline(a, b))
    r = h27.hc_from_mask(filled, px)
    assert r["hc_mm"] == pytest.approx(h27.ramanujan(a, b) * px, rel=0.015)
    assert h27.s_fit(r["mask"], r) < 0.02


def test_s_fit_detects_non_elliptical_mask():
    filled = h27.filled_from_outline(_outline(150, 110))
    filled[:, 400:] = False                      # media cabeza
    filled[200:340, 380:560] = True              # y un bloque pegado
    r = h27.hc_from_mask(filled, 0.1)
    assert h27.s_fit(r["mask"], r) > 0.05


def test_partition_by_group_disjoint_and_proportions():
    rows = []
    for g in range(300):
        rows.append({"filename": f"{g:03d}_HC.png", "pixel_mm": 0.1, "hc_mm": 50 + g, "group": g})
        if g % 5 == 0:
            rows.append({"filename": f"{g:03d}_2HC.png", "pixel_mm": 0.1, "hc_mm": 51 + g, "group": g})
    part = h27.partition(rows)
    assert set(part) == set(range(300))
    counts = {k: sum(v == k for v in part.values()) for k in ("ajuste", "calibracion", "prueba")}
    assert counts["ajuste"] == 180 and counts["calibracion"] == 60 and counts["prueba"] == 60
    assert h27.partition(rows) == part           # determinista con la semilla


def test_guard_indices_polarity_free():
    rng = np.random.default_rng(0)
    g = rng.normal(100, 10, (200, 200)).clip(6, 255)
    m = np.zeros((200, 200), bool)
    m[70:130, 70:130] = True
    bright = g.copy(); bright[m] += 60
    dark = g.copy(); dark[m] -= 60
    ib = h27.guard_indices(bright, m, 0.5)
    idk = h27.guard_indices(dark, m, 0.5)
    assert ib["contrast_abs"] > 3 and idk["contrast_abs"] > 3


def test_light_rule_derived_from_tau():
    t = h27.TAU
    assert h27.light(t / 2, t, True) == "verde"
    assert h27.light(t / 2, t, False) == "amarilla"          # fuera del dominio nunca es verde
    assert h27.light(t / 2 + 1e-9, t, True) == "amarilla"
    assert h27.light(2 * t + 1e-9, 0.0, True) == "roja"
    assert h27.light(0.0, 3 * t + 1e-9, True) == "roja"
    assert h27.light(float("nan"), 0.0, True) == "roja"      # no calculable: nunca verde


def test_unet_shape_and_flip_roundtrip():
    torch = pytest.importorskip("torch")
    torch.manual_seed(0)
    net = h27.UNet2D(c=4)
    x = torch.zeros(2, 1, h27.NET_H, h27.NET_W)
    assert tuple(net(x).shape) == (2, 1, h27.NET_H, h27.NET_W)
    g = (np.random.default_rng(0).random((540, 800)) * 255).astype(np.uint8)
    probs = h27.predict_flips(net, g)
    assert len(probs) == 4 and all(p.shape == (540, 800) for p in probs)


def _cases(spec):
    """spec: lista de (grupo, luz, error relativo)."""
    return [{"group": g, "light": l, "rel_err": e} for g, l, e in spec]


def test_fails_counts_nan_as_failure():
    assert list(h27.fails([0.0, 0.05, 0.051, float("nan"), -0.06])) == [False, False, True, True, True]


def test_envelope_and_inside():
    rows = [{"pixel_mm": 0.1 + i / 1000, "contrast_abs": 2 + i / 100, "fan_mean": 80 + i / 10} for i in range(101)]
    env = h27.fit_envelope(rows)
    assert h27.inside({"pixel_mm": 0.15, "contrast_abs": 2.5, "fan_mean": 85}, env)
    assert not h27.inside({"pixel_mm": 0.5, "contrast_abs": 2.5, "fan_mean": 85}, env)
    assert not h27.inside({"pixel_mm": 0.15, "contrast_abs": float("nan"), "fan_mean": 85}, env)


def test_gate_c():
    ok = _cases([(i, "verde", 0.01) for i in range(10)])
    assert h27.gate_c(ok)["passed"]
    assert not h27.gate_c(ok[:9])["passed"]                       # menos de 10 verdes
    bad = _cases([(i, "verde", 0.2 if i < 2 else 0.01) for i in range(10)])
    assert not h27.gate_c(bad)["passed"]                          # 20 % de verdes fallan


def test_green_failure_evaluability_and_verdict():
    few = _cases([(i, "verde", 0.0) for i in range(19)])
    assert h27.green_failure(few)["verdict"] == "no evaluable"
    good = _cases([(i, "verde", 0.0) for i in range(30)])
    assert h27.green_failure(good, n_boot=200)["verdict"] == "apoyada"
    worse = _cases([(i, "verde", 0.2 if i % 2 else 0.0) for i in range(40)])
    assert h27.green_failure(worse, n_boot=200)["verdict"] == "no apoyada"


def test_separation_rule_s1():
    # 9 fallos en total: no evaluable aunque haya verdes y no verdes de sobra
    spec = [(i, "verde", 0.0) for i in range(30)] + [(100 + i, "amarilla", 0.2 if i < 9 else 0.0) for i in range(30)]
    assert h27.separation(_cases(spec), n_boot=200)["verdict"] == "no evaluable"
    # ningún fallo entre verdes: no evaluable (el defecto de E31)
    spec = [(i, "verde", 0.0) for i in range(30)] + [(100 + i, "amarilla", 0.2 if i < 15 else 0.0) for i in range(30)]
    assert h27.separation(_cases(spec), n_boot=200)["verdict"] == "no evaluable"
    # separación clara y evaluable
    spec = ([(i, "verde", 0.2 if i < 1 else 0.0) for i in range(40)]
            + [(100 + i, "amarilla", 0.2 if i < 20 else 0.0) for i in range(40)])
    r = h27.separation(_cases(spec), n_boot=500)
    assert r["verdict"] == "separa" and r["difference"] > 0.4
