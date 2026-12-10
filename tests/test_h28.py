"""H28 (docs/h28/PREREGISTRO_H28.md): réplica del certificado congelado de H27 en otros centros. Solo datos sintéticos.

Qué haría fallar cada prueba:
* si alguien toca ``src/geovida/h27.py``, la réplica ya no usaría el instrumento congelado;
* si la HC de referencia no sale de los puntos de calibre como dice el preregistro;
* si la escala se aplica al revés, o una fila sin escala da una HC;
* si el sesgo de convención o la puerta T se calculan con otra cosa que las verdes de entrenamiento;
* si el AURC no premia una ordenación que pone los fallos al final.
"""
import hashlib
import math
from pathlib import Path

import numpy as np
import pytest

from geovida import h27, h28

ROOT = Path(__file__).resolve().parents[1]


def test_h27_code_is_still_the_frozen_one():
    sha = hashlib.sha256((ROOT / "src" / "geovida" / "h27.py").read_bytes()).hexdigest()
    assert sha == h28.H27_CODE_SHA256


def test_hc18_is_excluded_and_tau_is_h27s():
    assert "HC18" in h28.EXCLUDED and "HC18" not in h28.SUBSETS
    assert h28.TAU == h27.TAU == 0.05


def test_scale_direction():
    assert h28.mm_per_px(0.2, True) == 0.2
    assert h28.mm_per_px(5.0, False) == 0.2
    assert math.isnan(h28.mm_per_px(float("nan"), True))
    assert math.isnan(h28.mm_per_px(0.0, False))


def _csv(tmp_path, rows):
    cols = ["index", "image_name", "px_to_mm_rate", "SubjectID", "Split",
            "bpd_1_x", "bpd_1_y", "bpd_2_x", "bpd_2_y", "ofd_1_x", "ofd_1_y", "ofd_2_x", "ofd_2_y"]
    p = tmp_path / "Head.csv"
    p.write_text(",".join(cols) + "\n" + "\n".join(",".join(str(r.get(c, "")) for c in cols) for r in rows) + "\n",
                 encoding="utf-8")
    return p


def test_reference_hc_from_calliper_points(tmp_path):
    # BPD de 100 px en vertical, OFD de 120 px en horizontal, 0,5 mm/px → semiejes 30 y 25 mm
    row = dict(index=0, image_name="a.png", px_to_mm_rate=0.5, SubjectID=7, Split="Test",
               bpd_1_x=60, bpd_1_y=0, bpd_2_x=60, bpd_2_y=100, ofd_1_x=0, ofd_1_y=50, ofd_2_x=120, ofd_2_y=50)
    bad = {**row, "image_name": "b.png", "px_to_mm_rate": ""}
    r = h28.head_rows(_csv(tmp_path, [row, bad]), "FP", rate_is_mm_per_px=True)
    assert r[0]["hc_ref_mm"] == pytest.approx(h27.ramanujan(30.0, 25.0))
    assert r[0]["bpd_mm"] == pytest.approx(50.0) and r[0]["ofd_mm"] == pytest.approx(60.0)
    assert r[0]["group"] == "FP:7" and r[0]["split"] == "test"
    assert math.isnan(r[1]["hc_ref_mm"])


def test_subject_falls_back_to_the_file_prefix_and_device_is_read(tmp_path):
    base = dict(index=0, px_to_mm_rate=0.5, Split="Train", bpd_1_x=0, bpd_1_y=0, bpd_2_x=0, bpd_2_y=10,
                ofd_1_x=0, ofd_1_y=0, ofd_2_x=12, ofd_2_y=0)
    rows = [{**base, "image_name": "020_2HC.jpeg", "SubjectID": ""}, {**base, "image_name": "x.png", "SubjectID": 9}]
    r = h28.head_rows(_csv(tmp_path, rows), "UCL", rate_is_mm_per_px=True)
    assert [x["group"] for x in r] == ["UCL:020", "UCL:9"]
    assert h28.subject_of({"SubjectID": "", "image_name": "005_HC.jpg"}) == "005"
    with pytest.raises(ValueError):
        h28.subject_of({"SubjectID": "", "image_name": "sin_numero.png"})
    assert all(x["device"] == "GE" for x in r)


def test_corrected_error_removes_a_constant_bias():
    assert h28.corrected(0.03, 0.03) == pytest.approx(0.0)
    assert h28.corrected(-0.02, 0.03) == pytest.approx(0.98 / 1.03 - 1)
    assert math.isnan(h28.corrected(float("nan"), 0.0))


def _case(light, err, group="FP:1", sflip=0.01, u=0.1, subset="FP", wg=None):
    return {"light": light, "rel_err": err, "group": group, "s_flip": sflip, "u_entropy": u, "subset": subset,
            "light_without_guard": wg or light}


def test_bias_and_gate_use_only_greens():
    train = [_case("verde", 0.04)] * 9 + [_case("amarilla", 0.5)] * 20
    assert h28.gate_t(train)["passed"] is False
    assert h28.convention_bias(train)["verdict"] == "no evaluable"
    train += [_case("verde", 0.02)]
    assert h28.gate_t(train)["passed"] is True
    b = h28.convention_bias(train)
    assert b["n"] == 10 and b["bias"] == pytest.approx(0.04)


def test_aurc_rewards_putting_failures_last():
    fails = np.array([False, False, False, True])
    good = h28.aurc([0, 1, 2, 3], fails)
    bad = h28.aurc([3, 2, 1, 0], fails)
    assert good < bad
    assert good == pytest.approx(np.mean([0, 0, 0, 1 / 4]))
    assert h28.aurc([float("nan"), 0, 1, 2], [True, False, False, False]) == pytest.approx(np.mean([0, 0, 0, 1 / 4]))


def test_entropy_score_is_low_for_confident_and_nan_for_empty():
    sure = np.zeros((20, 20)); sure[5:15, 5:15] = 1.0
    unsure = np.full((20, 20), 0.5)
    assert h28.entropy_score([sure] * 4) < 0.01
    assert h28.entropy_score([unsure] * 4) == pytest.approx(1.0, abs=1e-6)
    assert math.isnan(h28.entropy_score([np.zeros((5, 5))] * 4))


def test_analyse_runs_and_reports_both_references():
    cases = [_case("verde", 0.06 if i % 10 == 0 else 0.055, group=f"FP:{i}") for i in range(30)]
    cases += [_case("amarilla", 0.2, group=f"UCL:{i}", subset="UCL", wg="verde") for i in range(10)]
    out = h28.analyse(cases, bias=0.05)
    assert out["H28b"]["estimate"] == pytest.approx(1.0) and out["H28b"]["verdict"] == "no apoyada"
    assert out["H28b_corregida"]["verdict"] == "apoyada"
    assert out["H28c_sin_guardia"]["n_green"] == 40
    assert set(out["por_subconjunto"]) == {"FP", "UCL"}
    assert h28.analyse(cases, bias=None)["H28b_corregida"]["verdict"] == "no evaluable"
