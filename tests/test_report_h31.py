"""Informe de H31 (scripts/report_h31.py) con resultados sintéticos: ningún número real de la prueba.

Qué haría fallar cada prueba: una conclusión que no corresponda a los veredictos; un informe que oculte casos que
faltan o un congelado distinto; un desglose que cuente mal por qué se retira una verde; un informe «no evaluable» que
muestre cifras.
"""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("report_h31", Path(__file__).resolve().parents[1] / "scripts" / "report_h31.py")
rep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rep)


def fake(va="apoyada", vb="apoyada", faltan=(), sha=None):
    share = lambda g, n, e, c: {"n": n, "n_green": g, "estimate": e, "ci": c}
    return {"congelado_sha256": sha or rep.FROZEN_SHA,
            "resultado": {"imagenes_anotadas": 400, "casos": 230, "faltan": list(faltan),
                          "H31a": {"h31": share(8, 400, 0.02, [0.01, 0.035]), "h27": share(40, 400, 0.10, [0.07, 0.13]),
                                   "verdict": va},
                          "H31b": {"cociente": 0.2, "ci": [0.1, 0.32], "verdes_h27": 40, "verdes_h31": 8, "verdict": vb},
                          "H31d_sin_anotacion": {"n": 900, "verdes_h27": 30, "verdes_h31": 5}},
            "anotadas": []}


@pytest.mark.parametrize("va,vb", list(rep.CONCLUSION))
def test_conclusion_matches_verdicts(va, vb):
    md = rep.render(fake(va, vb))
    assert rep.CONCLUSION[(va, vb)] in md
    assert f"**H31a: {va}.**" in md and f"**H31b: {vb}.**" in md
    assert "2,0 %" in md and "1,0 % – 3,5 %" in md and "0,20" in md


def test_missing_cases_and_wrong_sha_are_flagged():
    md = rep.render(fake(faltan=["a", "b"], sha="0" * 64))
    assert "faltaban 2 casos" in md and "NO coincide" in md
    assert "NO coincide" not in rep.render(fake())


def test_not_evaluable_shows_no_figures():
    d = {"congelado_sha256": rep.FROZEN_SHA, "resultado": {"imagenes_anotadas": 90, "casos": 60, "faltan": [],
         "H31a": {"verdict": "no evaluable"}, "H31b": {"verdict": "no evaluable"}}, "anotadas": []}
    md = rep.render(d)
    assert "H31 no evaluable" in md and "## 2. H31a" not in md


def test_removed_by_counts_reasons():
    rows = [{"light_h27": "verde", "light": "verde", "rim_ratio": 2.0, "axis_ratio": 0.8},
            {"light_h27": "verde", "light": "amarillo", "rim_ratio": 1.0, "axis_ratio": 0.8},
            {"light_h27": "verde", "light": "amarillo", "rim_ratio": 2.0, "axis_ratio": 0.5},
            {"light_h27": "verde", "light": "amarillo", "rim_ratio": 12.0, "axis_ratio": 0.8},
            {"light_h27": "verde", "light": "amarillo", "rim_ratio": float("nan"), "axis_ratio": 0.8},
            {"light_h27": "rojo", "light": "rojo", "rim_ratio": 1.0, "axis_ratio": 0.8}]
    assert rep.removed_by(rows) == {"verdes_h27": 5, "siguen": 1, "rim_bajo": 1, "axis_fuera": 1, "rim_alto": 1,
                                    "sin_indice": 1}


def test_constants_match_frozen_preregistration():
    pre = (Path(__file__).resolve().parents[1] / "docs" / "h31" / "PREREGISTRO_H31_BORRADOR.md").read_text(encoding="utf-8")
    assert rep.FROZEN_SHA in pre and "1,1278" in pre and "0,6895–0,9146" in pre
