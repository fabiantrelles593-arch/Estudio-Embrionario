"""Análisis TRACE-B (geovida.trace_b) con datos sintéticos de verdad conocida: detecta una ventaja real de calibrar
por estructura, no la inventa cuando no existe, y nunca mezcla un embrión entre ajuste y evaluación."""
import math

import numpy as np
import pytest

from geovida import trace_b

TAU = 0.10


def synth(n_emb=120, scale_b=4.0, seed=0):
    """Dos estructuras. El error crece con s_flip, pero en «ventriculos» la señal está en otra escala: un umbral global
    sirve mal a las dos; uno por estructura, bien."""
    rng = np.random.default_rng(seed)
    cases = []
    for e in range(n_emb):
        for s, scale in (("cuerpo", 1.0), ("ventriculos", scale_b)):
            sf = rng.uniform(0, 0.1) * scale
            err = (sf / scale) * 1.6 + rng.normal(0, 0.02)        # fallo (|err| > 0,10) cuando s_flip/scale > ~0,06
            cases.append({"embryo": f"E{e}", "structure": s, "s_flip": sf, "drift": rng.uniform(0, 0.02),
                          "in_domain": True, "rel_err": err})
    return cases


def test_folds_never_split_an_embryo():
    cases = synth(30)
    folds = trace_b.folds_by_embryo(cases, 5, 1)
    seen = {}
    for k, fold in enumerate(folds):
        for i in fold:
            assert seen.setdefault(cases[i]["embryo"], k) == k
    assert sorted(i for f in folds for i in f) == list(range(len(cases)))


def test_fitted_thresholds_respect_the_target_on_fit_data():
    cases = synth(80)
    thr = trace_b.fit_per_structure(cases, TAU, target=0.05)
    g = trace_b.lights(cases, thr)
    f = trace_b._fails(cases, TAU)
    assert g.any() and f[g].mean() <= 0.05


def test_per_structure_wins_when_structures_differ():
    cases = synth(150, scale_b=4.0)
    cv = trace_b.cross_validate(cases, TAU)
    r = trace_b.compare(cases, cv["global"], cv["por_estructura"], TAU, n_boot=400)
    assert r["verdes_por_estructura"] > r["verdes_global"]          # más cobertura con igual o menor riesgo
    assert r["fallo_entre_verdes_por_estructura"] <= 0.10


def test_no_invented_advantage_when_structures_are_identical():
    cases = synth(150, scale_b=1.0, seed=3)
    cv = trace_b.cross_validate(cases, TAU)
    r = trace_b.compare(cases, cv["global"], cv["por_estructura"], TAU, n_boot=400)
    lo, hi = r["ic95_diferencia"]
    # Sin diferencia real, no debe aparecer ventaja de calibrar por estructura (lo > 0). Puede salir algo peor: cada
    # estructura se ajusta con la mitad de los casos (observado: IC −3,3 a −0,02 puntos con 150 embriones, semilla 3).
    assert not (math.isfinite(lo) and lo > 0)


def test_no_solution_means_never_green():
    cases = [{"embryo": "a", "structure": "x", "s_flip": 0.0, "drift": 0.0, "in_domain": True, "rel_err": 0.5}]
    thr = trace_b.fit_global(cases, TAU)
    assert not trace_b.lights(cases, thr).any()


def test_out_of_domain_is_never_green():
    cases = synth(40)
    for c in cases:
        c["in_domain"] = False
    assert not trace_b.lights(cases, trace_b.fit_global(synth(40), TAU)).any()


def test_aurc_orders_perfect_and_random_scores():
    fails = np.array([0] * 80 + [1] * 20, dtype=bool)
    perfect = trace_b.aurc(fails.astype(float), fails)
    reverse = trace_b.aurc(-fails.astype(float), fails)
    assert perfect < reverse and perfect == pytest.approx(np.mean([max(0, i - 79) / (i + 1) for i in range(100)]))
