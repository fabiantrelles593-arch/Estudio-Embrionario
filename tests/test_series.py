"""Series 4D con identidad del espécimen (geovida.series): no se puede presentar lo transversal como seguimiento."""
import math

import pytest

from geovida.series import Observation, SeriesError, TemporalSeries, growth_rates, observed_structure, validate


def obs(sid, t, v=None, **kw):
    base = dict(time_basis="dias_post_coito", organism="Mus musculus", modality="micro-TC", measures={"volume": v} if v else {})
    base.update(kw)
    return Observation(sid, t, **base)


def test_longitudinal_requires_repeated_specimens():
    s = TemporalSeries("longitudinal", [obs("a", 10.5, 1), obs("b", 11.5, 2)])
    with pytest.raises(SeriesError, match="cada espécimen debe observarse al menos dos veces"):
        validate(s)


def test_transversal_with_repeats_is_rejected():
    with pytest.raises(SeriesError, match="hay especímenes repetidos"):
        validate(TemporalSeries("transversal", [obs("a", 1, 1), obs("a", 2, 2)]))


def test_mixed_structure_is_detected():
    assert observed_structure([obs("a", 1), obs("a", 2), obs("b", 1)]) == "mixta"


def test_stage_system_must_match_organism():
    with pytest.raises(SeriesError, match="Carnegie es de Homo sapiens"):
        obs("a", 1, stage="CS12", stage_system="Carnegie")
    assert obs("a", 1, stage="TS20", stage_system="Theiler").stage == "TS20"


def test_mixed_organisms_or_time_bases_are_rejected():
    with pytest.raises(SeriesError, match="organismos mezclados"):
        validate(TemporalSeries("transversal", [obs("a", 1), obs("b", 2, organism="Danio rerio")]))
    with pytest.raises(SeriesError, match="bases temporales mezcladas"):
        validate(TemporalSeries("transversal", [obs("a", 1), obs("b", 2, time_basis="etapa_ordinal")]))


def test_simulated_data_cannot_pass_as_observed():
    sim = obs("s1", 1, time_basis="tiempo_simulado", source="simulación H8")
    with pytest.raises(SeriesError, match="no se declara simulada"):
        validate(TemporalSeries("transversal", [sim]))
    assert validate(TemporalSeries("simulacion", [sim]))["etiqueta"].startswith("Simulación")


def test_observation_requires_identity_and_finite_time():
    with pytest.raises(SeriesError):
        obs("", 1)
    with pytest.raises(SeriesError):
        obs("a", float("nan"))


def test_longitudinal_growth_rates_per_specimen_recover_truth():
    rate = 0.3
    data = [obs(sid, t, v0 * math.exp(rate * t)) for sid, v0 in (("a", 1.0), ("b", 2.0), ("c", 0.5)) for t in (0, 1, 2, 3)]
    r = growth_rates(TemporalSeries("longitudinal", data))
    assert set(r["tasas_por_especimen"]) == {"a", "b", "c"}
    assert all(abs(v - rate) < 1e-9 for v in r["tasas_por_especimen"].values())
    assert r["tasa_mediana"] == pytest.approx(rate)


def test_transversal_gives_a_labelled_cohort_trend_not_individual_rates():
    data = [obs(f"s{i}", t, math.exp(0.2 * t)) for i, t in enumerate((0, 1, 2, 3))]
    r = growth_rates(TemporalSeries("transversal", data))
    assert "tasas_por_especimen" not in r and r["tendencia_cohorte"] == pytest.approx(0.2)
    assert "no tasa individual" in r["aviso"] and "no es seguimiento" in r["etiqueta"]


def test_duplicate_time_for_same_specimen_is_rejected():
    with pytest.raises(SeriesError, match="mismo tiempo"):
        validate(TemporalSeries("longitudinal", [obs("a", 1, 1), obs("a", 1, 2)]))
