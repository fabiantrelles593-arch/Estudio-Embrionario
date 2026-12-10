"""Ejecuciones de demostración (geovida.demo_runs): verdad analítica, registro trazable y fallos registrados."""
import json
import math

import numpy as np
import pytest

from geovida import demo_runs


def _disk(r, n=400):
    yy, xx = np.mgrid[:n, :n]
    return (yy - n / 2) ** 2 + (xx - n / 2) ** 2 <= r * r


def _ellipse(a, b, n=400):
    yy, xx = np.mgrid[:n, :n]
    return ((xx - n / 2) / a) ** 2 + ((yy - n / 2) / b) ** 2 <= 1


@pytest.mark.parametrize("r", [20, 60, 150])
def test_disk_morphometry_matches_analytic_truth(r):
    m = demo_runs.morphometry_2d(_disk(r), 0.1)
    assert m["area_mm2"] == pytest.approx(math.pi * (r * 0.1) ** 2, rel=0.01)
    assert m["perimetro_mm"] == pytest.approx(2 * math.pi * r * 0.1, rel=0.02)
    assert m["circularidad"] == pytest.approx(1.0, abs=0.04)
    # La solidez digital de un disco queda por debajo de 1 (envolvente convexa de píxeles): 0,963 con r = 20 px.
    assert m["solidez"] > (0.95 if r < 50 else 0.98) and m["b0"] == 1 and m["b1"] == 0


def test_ellipse_axes_aspect_and_orientation():
    m = demo_runs.morphometry_2d(_ellipse(120, 60), 1.0)
    assert m["eje_mayor_mm"] == pytest.approx(240, rel=0.02)
    assert m["eje_menor_mm"] == pytest.approx(120, rel=0.02)
    assert m["relacion_aspecto"] == pytest.approx(2.0, rel=0.03)
    assert abs(abs(m["orientacion_grados"]) - 90) < 1          # eje mayor horizontal (convención de skimage)
    ramanujan = math.pi * (3 * (120 + 60) - math.sqrt((3 * 120 + 60) * (120 + 3 * 60)))
    assert m["hc_elipse_mm"] == pytest.approx(ramanujan, rel=0.02)


def test_ring_topology_and_low_solidity():
    m = demo_runs.morphometry_2d(_disk(80) & ~_disk(50), 1.0)
    assert (m["b0"], m["b1"]) == (1, 1) and m["solidez"] < 0.7


def test_hu_moments_are_rotation_invariant():
    a = demo_runs.morphometry_2d(_ellipse(120, 50), 1.0)["hu"]
    b = demo_runs.morphometry_2d(_ellipse(50, 120), 1.0)["hu"]
    assert np.allclose(a[:2], b[:2], rtol=0.02)


def test_run_record_has_every_traceability_field():
    rec, _ = demo_runs.run("prueba", {"archivo": "x"}, {"p": 1}, ("twod",), lambda: ({"v": 1.5}, {}))
    for k in ("id", "module", "input", "version", "params", "result", "status", "errors", "started", "elapsed_s", "provenance"):
        assert k in rec
    assert rec["status"] == "ok" and rec["version"]["geovida"] and len(rec["version"]["twod"]) == 40
    json.dumps(rec)


def test_failures_are_recorded_not_hidden():
    def boom():
        raise ValueError("sin unidades")
    rec, arts = demo_runs.run("prueba", {}, {}, (), boom)
    assert rec["status"] == "error" and "sin unidades" in rec["errors"][0] and arts == {}


def test_record_id_is_deterministic_and_nan_becomes_null():
    r1, _ = demo_runs.run("m", {"a": 1}, {"b": 2}, (), lambda: ({"x": float("nan")}, {}))
    r2, _ = demo_runs.run("m", {"a": 1}, {"b": 2}, (), lambda: ({"x": 1.0}, {}))
    assert r1["id"] == r2["id"] and r1["result"]["x"] is None


def test_scale_axis_on_a_ball_keeps_volume_and_reports_drift():
    n = 64
    z, y, x = np.mgrid[:n, :n, :n]
    ball = (x - 32) ** 2 + (y - 32) ** 2 + (z - 32) ** 2 <= 20 ** 2
    rec, _ = demo_runs.run_scale(ball, (0.05, 0.05, 0.05), {"archivo": "esfera sintética"})
    rows = rec["result"]["niveles"]
    assert [r["k"] for r in rows] == [1, 2, 4]
    truth = 4 / 3 * math.pi * (20 * 0.05) ** 3
    assert rows[0]["volumen_mm3"] == pytest.approx(truth, rel=0.02)
    assert all(r["deriva_volumen"] < 0.05 for r in rows)
    assert all(r["betti_26_6"] == [1, 0, 0] for r in rows) and all(r["betti_igual_nativo"] for r in rows)


FROZEN = {"envelope": {"pixel_mm": [0.05, 0.3]}, "umbrales": {"verde_flip": 0.025, "verde_fit": 0.05, "roja_flip": 0.1, "roja_fit": 0.15}}
FIELDS = ("medida", "resultado", "incertidumbre", "dominio_de_calibracion", "condiciones_de_entrada",
          "senales_de_inestabilidad", "semaforo", "motivo_de_abstencion")


def test_certificate_report_has_the_eight_fields_and_no_abstention_when_green():
    res = {"hc_mm": 170.0, "hc_volteos_mm": [170.0, 171.0, 170.5, 169.8], "s_flip": 0.007, "s_fit": 0.02,
           "guardia": {"pixel_mm": 0.12, "contrast_abs": 0.5, "fan_mean": 50}, "en_dominio": True, "luz": "verde", "motivo": "x"}
    c = demo_runs.certificate_report(res, FROZEN, 0.12)
    assert all(k in c for k in FIELDS)
    assert c["motivo_de_abstencion"] is None and c["senales_de_inestabilidad"]["por_encima_del_umbral_verde"] == []
    assert c["incertidumbre"]["dispersion_volteos_mm"] == pytest.approx(1.2)
    assert "no indica si el feto es normal" in c["alcance"].lower()


def test_certificate_report_names_the_unstable_signal_and_reason():
    res = {"hc_mm": 60.0, "hc_volteos_mm": [60, 61], "s_flip": 0.04, "s_fit": 0.03, "guardia": {}, "en_dominio": True,
           "luz": "amarilla", "motivo": "No alcanza la verde"}
    c = demo_runs.certificate_report(res, FROZEN, 0.07)
    assert c["senales_de_inestabilidad"]["por_encima_del_umbral_verde"] == ["s_flip"]
    assert c["motivo_de_abstencion"] == "No alcanza la verde" and c["semaforo"] == "amarilla"


def test_central_slices_and_mesh_on_a_ball():
    n = 40
    z, y, x = np.mgrid[:n, :n, :n]
    ball = (x - 20) ** 2 + (y - 20) ** 2 + (z - 20) ** 2 <= 12 ** 2
    sl = demo_runs.central_slices(ball.astype(float), ball)
    assert sl["centro_ijk"] == [20, 20, 20] and sl["axial"][1].sum() > 0
    v, f, step = demo_runs.surface_mesh(ball, (1.0, 1.0, 1.0), max_faces=800)
    assert len(f) <= 800 and step >= 1
    r = np.linalg.norm(v - 20, axis=1)
    assert abs(np.median(r) - 12) < 1.5


def test_slice_stack_covers_the_mask_and_includes_the_centroid_slice():
    n = 40
    z, y, x = np.mgrid[:n, :n, :n]
    ball = (x - 22) ** 2 + (y - 18) ** 2 + (z - 20) ** 2 <= 9 ** 2
    vol = np.random.default_rng(0).random(ball.shape)
    st = demo_runs.slice_stack(vol, ball, n=7)
    sl = demo_runs.central_slices(vol, ball)
    assert st["centro_ijk"] == sl["centro_ijk"] and st["forma"] == [n, n, n]
    for name, ax in demo_runs.SLICE_AXES:
        ks = [k for k, _, _ in st[name]]
        assert ks == sorted(set(ks)) and len(ks) <= 8
        assert ks[0] == np.argwhere(ball)[:, ax].min() and ks[-1] == np.argwhere(ball)[:, ax].max()
        assert all(m.any() for _, _, m in st[name])
        k0 = sl["centro_ijk"][ax]
        _, im0, m0 = next(e for e in st[name] if e[0] == k0)
        assert np.array_equal(im0, sl[name][0]) and np.array_equal(m0, sl[name][1])
