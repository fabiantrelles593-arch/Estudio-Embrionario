"""Diccionario de variables (fase 2): cada variable se comprueba contra un valor conocido y el documento no se separa
del código."""
import importlib
import math
import sys
from pathlib import Path

import pytest

from geovida import variables as gv

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("var", gv.VARIABLES, ids=lambda v: v.key)
def test_variable_check_passes(var):
    c = var.check()
    assert c.passed, f"{var.key}: obtenido {c.obtained!r}, esperado {c.expected!r}"


@pytest.mark.parametrize("var", gv.VARIABLES, ids=lambda v: v.key)
def test_function_exists_and_fields_filled(var):
    mod, func = var.function.split(":")
    assert callable(getattr(importlib.import_module(mod), func))
    for field in ("definition", "units", "assumptions", "limits", "check_text"):
        assert getattr(var, field).strip(), f"{var.key}: campo vacío {field}"
    assert (ROOT / var.evidence).is_file(), f"{var.key}: no existe {var.evidence}"


def test_keys_are_unique():
    keys = [v.key for v in gv.VARIABLES]
    assert len(keys) == len(set(keys))


def test_measure_mask_keys_all_documented():
    """Toda clave que devuelve ``measure_mask`` está en el diccionario (las de la adyacencia 6 van juntas en b0_6)."""
    import numpy as np
    from geovida.measure import measure_mask
    out = measure_mask(np.ones((3, 3, 3), dtype=bool), (1, 1, 1))
    documented = {v.key for v in gv.VARIABLES if v.function == "geovida.measure:measure_mask"}
    grouped = {"b1_6", "b2_6", "chi_6"}
    assert set(out) - grouped == documented


def test_check_fails_when_values_differ():
    assert not gv.Check(1.0, 1.2, rel_tol=0.1).passed
    assert gv.Check(1.0, 1.05, rel_tol=0.1).passed
    assert not gv.Check(math.nan, 0.0).passed


def test_document_matches_code():
    sys.path.insert(0, str(ROOT / "scripts"))
    vd = importlib.import_module("variables_doc")
    assert (ROOT / "docs" / "DICCIONARIO_VARIABLES.md").read_text(encoding="utf-8") == vd.markdown()
