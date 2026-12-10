"""Simulación de potencia de TRACE-B (geovida.trace_b_power), sin datos reales.

Qué haría fallar cada prueba: si el modelo no diera el fallo base pedido, la potencia correspondería a otro problema;
si la calibración de ρ no reprodujera la AURC del piloto, las señales serían más (o menos) informativas que las
observadas; si el bootstrap vectorizado no estimara lo mismo que ``trace_b.compare``, el veredicto simulado no sería
el del preregistro; si la regla de decisión aceptara brazos con pocos verdes, daría «apoyada» con evidencia escasa.
"""
import numpy as np
import pytest

from geovida import trace_b, trace_b_power as tp


def test_simulated_base_failure_matches_model():
    rng = np.random.default_rng(1)
    m = (tp.StructureModel("cuerpo", 0.085, 0.8), tp.StructureModel("ventriculos", 0.42, 0.3))
    cases = tp.simulate_cases(m, 4000, rng)
    f = trace_b._fails(cases, tp.TAU)
    s = np.array([c["structure"] for c in cases])
    assert f[s == "cuerpo"].mean() == pytest.approx(0.085, abs=0.012)
    assert f[s == "ventriculos"].mean() == pytest.approx(0.42, abs=0.025)
    assert len({c["embryo"] for c in cases}) == 4000


def test_aurc_ratio_monotone_and_calibration_inverts_it():
    assert tp.expected_aurc_ratio(0.2, 0.0, n=50_000) == pytest.approx(1.0, abs=0.03)       # sin señal: azar
    assert tp.expected_aurc_ratio(0.2, 0.9, n=50_000) < tp.expected_aurc_ratio(0.2, 0.4, n=50_000)
    rho = tp.calibrate_rho(0.085, 0.388)
    assert tp.expected_aurc_ratio(0.085, rho) == pytest.approx(0.388, abs=0.01)
    assert tp.calibrate_rho(0.3, 1.5) == 0.0                                                   # peor que azar → ρ = 0


def test_vectorized_bootstrap_matches_trace_b_compare():
    rng = np.random.default_rng(2)
    m = (tp.StructureModel("cuerpo", 0.1, 0.8), tp.StructureModel("ventriculos", 0.4, 0.5))
    cal, test = tp.simulate_cases(m, 150, rng, "C"), tp.simulate_cases(m, 150, rng, "T")
    gg = trace_b.lights(test, trace_b.fit_global(cal, tp.TAU))
    gs = trace_b.lights(test, trace_b.fit_per_structure(cal, tp.TAU))
    a = trace_b.compare(test, gg, gs, tp.TAU, n_boot=3000, seed=5)
    b = tp.bootstrap_compare(test, gg, gs, tp.TAU, n_boot=3000, rng=np.random.default_rng(5))
    assert b["diferencia"] == pytest.approx(a["diferencia"])
    assert b["diferencia_cobertura"] == pytest.approx(a["diferencia_cobertura"])
    for x, y in zip(a["ic95_diferencia"], b["ic95_diferencia"]):
        assert y == pytest.approx(x, abs=0.01)                                                 # mismo estimador, otra muestra


def test_decision_rule():
    base = {"verdes_global": 40, "verdes_por_estructura": 45, "embriones_verde_global": 30,
            "embriones_verde_por_estructura": 32, "ic95_diferencia": [0.01, 0.06], "diferencia_cobertura": 0.02}
    assert tp.decide(base) == "apoyada"
    assert tp.decide({**base, "ic95_diferencia": [-0.01, 0.06]}) == "no apoyada"
    assert tp.decide({**base, "diferencia_cobertura": -0.15}) == "no apoyada"               # gana seguridad perdiendo cobertura
    assert tp.decide({**base, "verdes_global": 19}) == "no evaluable"
    assert tp.decide({**base, "embriones_verde_por_estructura": 14}) == "no evaluable"


def test_plasmode_keeps_calibration_and_test_disjoint(monkeypatch):
    rng = np.random.default_rng(3)
    m = (tp.StructureModel("cuerpo", 0.1, 0.8), tp.StructureModel("ventriculos", 0.4, 0.5))
    pilot = tp.simulate_cases(m, 60, rng, "P")
    seen = {}
    orig = tp._draw_embryos

    def spy(by_emb, ids, n, rng_, prefix):
        seen[prefix] = set(ids)
        return orig(by_emb, ids, n, rng_, prefix)
    monkeypatch.setattr(tp, "_draw_embryos", spy)
    r = tp.plasmode_study(pilot, 50, 70, rng, n_boot=200)
    assert not (seen["C"] & seen["T"]) and len(seen["C"]) + len(seen["T"]) == 60
    assert r["veredicto"] in ("apoyada", "no apoyada", "no evaluable")
    nul = tp.plasmode_study(pilot, 50, 70, np.random.default_rng(4), null=True, n_boot=200)
    assert "diferencia" in nul


def test_null_scenario_rarely_supports():
    """Estructuras idénticas: calibrar por estructura no tiene ventaja real; «apoyada» debe ser rara."""
    m = (tp.StructureModel("cuerpo", 0.2, 0.7), tp.StructureModel("ventriculos", 0.2, 0.7))
    r = tp.power(m, n_cal=80, n_test=80, reps=40, seed=7, n_boot=400)
    assert r["apoyada"] <= 0.10
    assert r["apoyada"] + r["no_apoyada"] + r["no_evaluable"] == pytest.approx(1.0)
