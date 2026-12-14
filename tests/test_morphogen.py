"""Laboratorio 5 (GEOVIDA 2.0): los modelos sintéticos frente a sus verdades analíticas.

Estas pruebas validan el método, como las de los fantomas: no deciden ninguna hipótesis. Cada modelo se comprueba con
una verdad que no depende de la implementación (r² = r0² − 2t, el cierre del agujero en ri²/2, Grayson, la
conservación de la masa, det A).
"""
import json
import math

import numpy as np
import pytest

from geovida import morphogen as mg
from geovida import weblab


# --- flujo por curvatura ---------------------------------------------------------------------------------------

def test_a_circle_shrinks_as_r_squared_equals_r0_squared_minus_2t():
    phi, truth = mg.flow_initial("circulo", 96, r0=30)
    run = mg.curvature_flow(phi, 0.4 * 30**2)
    chk = mg.flow_check(truth, run)
    assert chk["r2_error_relativo_max"] < 0.01
    assert run["eventos_topologicos"] == []          # sigue siendo un disco: (1, 0)


def test_the_ring_closes_its_hole_at_ri_squared_over_two_and_keeps_its_area_until_then():
    phi, truth = mg.flow_initial("anillo", 96, r0=30, ri=12)
    run = mg.curvature_flow(phi, 100.0)
    chk = mg.flow_check(truth, run)
    lo, hi = chk["t_cierre_intervalo"]
    assert lo <= truth["t_cierre_agujero"] <= hi + 1.0   # dentro del intervalo de muestreo (más un paso de holgura)
    assert chk["area_deriva_relativa_max"] < 0.01
    assert run["eventos_topologicos"][0]["de"] == [1, 1] and run["eventos_topologicos"][0]["a"] == [1, 0]


def test_a_dumbbell_with_a_resolved_neck_never_splits_as_grayson_says():
    phi, truth = mg.flow_initial("pesa", 96, r0=28, neck=6)
    run = mg.curvature_flow(phi, 400.0)
    assert mg.flow_check(truth, run)["division_espuria"] is False


@pytest.mark.parametrize("dt", [0.0, 0.3, -1])
def test_the_flow_refuses_to_run_outside_its_stability_condition(dt):
    phi, _ = mg.flow_initial("circulo", 64, r0=20)
    with pytest.raises(mg.ModelError, match="estabilidad"):
        mg.curvature_flow(phi, 10.0, dt=dt)


def test_shapes_that_do_not_fit_are_refused_with_the_reason():
    with pytest.raises(mg.ModelError, match="quepa"):
        mg.flow_initial("circulo", 64, r0=40)
    with pytest.raises(mg.ModelError, match="ri < r0"):
        mg.flow_initial("anillo", 96, r0=20, ri=19)
    with pytest.raises(mg.ModelError, match="rejilla"):
        mg.flow_initial("circulo", 1000)


# --- Gray-Scott ------------------------------------------------------------------------------------------------

def test_without_reaction_diffusion_conserves_the_mass_of_both_species():
    u, v = mg.gray_scott_initial(48, seed=5)
    run = mg.gray_scott(u, v, 0.0, 0.0, 300, react=False)
    for key in ("masa_u", "masa_v"):
        m = np.asarray(run["historia"][key])
        assert np.abs(m - m[0]).max() < 1e-9 * m[0]


def test_the_homogeneous_state_is_a_fixed_point():
    u, v = np.ones((40, 40)), np.zeros((40, 40))
    run = mg.gray_scott(u, v, 0.037, 0.06, 200)
    assert np.array_equal(run["u"], u) and np.array_equal(run["v"], v)


def test_the_same_seed_gives_the_same_pattern_and_another_seed_does_not():
    a = mg.gray_scott(*mg.gray_scott_initial(40, 1), 0.037, 0.06, 300)["v"]
    b = mg.gray_scott(*mg.gray_scott_initial(40, 1), 0.037, 0.06, 300)["v"]
    c = mg.gray_scott(*mg.gray_scott_initial(40, 2), 0.037, 0.06, 300)["v"]
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_gray_scott_refuses_an_unstable_step_and_parameters_outside_the_studied_range():
    u, v = mg.gray_scott_initial(40, 1)
    with pytest.raises(mg.ModelError, match="inestable"):
        mg.gray_scott(u, v, 0.03, 0.06, 10, dt=2.0)
    with pytest.raises(mg.ModelError, match="Pearson"):
        mg.gray_scott(u, v, 0.3, 0.06, 10)


def test_the_pattern_topology_is_reported_at_three_thresholds():
    run = mg.gray_scott(*mg.gray_scott_initial(48, 1), 0.037, 0.06, 800)
    assert set(run["topologia_final"]) == {"0.2", "0.25", "0.3"}
    stable = len({(t["b0"], t["b1"]) for t in run["topologia_final"].values()}) == 1
    assert run["topologia_estable_frente_al_umbral"] is stable


# --- deformación -----------------------------------------------------------------------------------------------

def test_an_affine_map_multiplies_every_area_by_det_a():
    d = mg.deformation("elipse", 96, 20, sx=1.3, sy=0.8, shear=0.4, angle_deg=30)
    expected = d["det_A"] * d["area_inicial"]
    assert d["det_A"] == pytest.approx(1.3 * 0.8)
    assert d["area_campo"] == pytest.approx(expected, rel=0.01)
    assert d["area_contorno"] == pytest.approx(expected, rel=1e-4)
    assert d["area_imagen"] == pytest.approx(expected, rel=0.01)
    assert not d["pliega"]


def test_field_and_contour_areas_agree_by_green_and_the_image_follows_them_until_the_field_folds():
    smooth = mg.deformation("circulo", 96, 22, amp=1.5, wavelength=24)
    assert not smooth["pliega"]
    assert smooth["area_campo"] == pytest.approx(smooth["area_contorno"], rel=2e-3)
    assert smooth["area_imagen"] == pytest.approx(smooth["area_campo"], rel=0.01)
    folded = mg.deformation("circulo", 96, 22, amp=6, wavelength=24)    # (2π·6/24)² > 1: det J < 0 en parte
    assert folded["pliega"] and folded["det_J_min"] < 0
    assert folded["area_campo"] == pytest.approx(folded["area_contorno"], rel=2e-3)
    assert folded["area_imagen"] > folded["area_campo"] * 1.02


def test_the_ring_keeps_its_hole_under_a_smooth_deformation():
    d = mg.deformation("anillo", 96, 22, sx=1.2, sy=0.9, amp=1)
    assert (d["medidas_antes"]["b0"], d["medidas_antes"]["b1"]) == (1, 1)
    assert (d["medidas_despues"]["b0"], d["medidas_despues"]["b1"]) == (1, 1)


# --- en el navegador -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("op,params", [
    ("sint.flujo", {"forma": "circulo", "n": 48, "r0": 14, "t_final": 30}),
    ("sint.rd", {"n": 40, "pasos": 200}),
    ("sint.deformacion", {"n": 64, "radio": 14, "amplitud": 1}),
])
def test_every_synthetic_record_is_labelled_and_never_speaks_in_millimetres(op, params):
    out = weblab.execute(op, params)
    rec = out["record"]
    assert rec["status"] == "ok", rec.get("errors")
    assert rec["input"]["origen"] == mg.LABEL == rec["result"]["etiqueta"]
    assert "milímetros" in rec["input"]["unidades"]
    text = json.dumps(rec, ensure_ascii=False)
    assert "_mm" not in text and "mm²" not in text
    assert out["view"]


def test_out_of_domain_parameters_come_back_as_a_rejected_input_with_the_reason():
    rec = weblab.execute("sint.flujo", {"forma": "circulo", "n": 48, "r0": 30})["record"]
    assert rec["status"] == "entrada_rechazada" and "quepa" in rec["errors"][0]
    rec = weblab.execute("sint.flujo", {"forma": "circulo", "n": 48, "r0": 10, "dt": 0.5})["record"]
    assert rec["status"] == "entrada_rechazada" and "estabilidad" in rec["errors"][0]
    assert weblab.SYNTH_OPS <= set(weblab.OPS) and "morphogen" in weblab.BROWSER_MODULES


def test_the_flow_runs_to_just_past_extinction_by_default():
    rec = weblab.execute("sint.flujo", {"forma": "circulo", "n": 48, "r0": 10})["record"]
    assert rec["params"]["t_final"] == pytest.approx(1.05 * 10**2 / 2)
    area = rec["result"]["historia"]["area"]
    assert area[-1] < 0.01 * area[0]     # queda menos de un píxel de borde: el suelo de la discretización
    assert math.isclose(rec["result"]["historia"]["t"][-1], rec["params"]["t_final"])
