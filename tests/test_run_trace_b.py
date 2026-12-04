"""scripts/run_trace_b.py: las señales de cuerpo (H20) y ventrículos (H25) se llevan a la misma escala."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("run_trace_b", ROOT / "scripts" / "run_trace_b.py")
rt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rt)


def test_body_row_uses_h20_definitions():
    c = rt.body_case({"embryo_id": "e1", "image": "x", "volumes": [100.0, 90.0, 110.0], "v_identity": 100.0,
                      "s_stage": 0.04, "rel_error_identity": 0.12})
    assert c["s_flip"] == pytest.approx(0.2) and c["drift"] == 0.04 and c["rel_err"] == 0.12 and c["structure"] == "cuerpo"


def test_ventricle_stage_signal_is_rescaled_to_volume():
    # b_stage = |V1 − V0| / A_M  →  |V1 − V0| / V0 = b_stage · A_M / V0
    c = rt.bv_case({"embryo_id": "e1", "image": "x", "volumes": [50.0, 55.0], "v_identity": 50.0, "b_stage": 0.1,
                    "area_m": 20.0, "rel_error_volume": -0.3})
    assert c["drift"] == pytest.approx(0.1 * 20 / 50) and c["s_flip"] == pytest.approx(0.1) and c["rel_err"] == -0.3


def test_test_rows_prefer_rel_error_volume():
    c = rt.body_case({"embryo_id": "e", "image": "x", "volumes": [1.0, 1.0], "v_identity": 1.0, "s_stage": 0.0,
                      "rel_error_identity": 0.5, "rel_error_volume": 0.1})
    assert c["rel_err"] == 0.1
