"""Calibración espacial imagen–máscara (calibcheck) y registro de incidencias (incidents)."""
import numpy as np
import pytest

from geovida import calibcheck as cc
from geovida import incidents as inc


def _aff(spacing=(0.027, 0.027, 0.027), origin=(0, 0, 0), rot_deg=0.0):
    t = np.radians(rot_deg)
    r = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    a = np.eye(4)
    a[:3, :3] = r @ np.diag(spacing)
    a[:3, 3] = origin
    return a


def test_coherent_pair_has_no_issues():
    assert cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff()) == []


def test_shape_mismatch():
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 31), _aff())
    assert [i.category for i in issues] == ["integración"]


def test_spacing_mismatch():
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(spacing=(0.054, 0.027, 0.027)))
    assert any(i.category == "calibración espacial" and "espaciado" in i.message for i in issues)


def test_origin_shift_in_header():
    # origen de la cabecera desplazado 20 vóxeles de 27 µm (análogo de cabecera de D3; D3 estaba en el contenido)
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(origin=(20 * 0.027, 0, 0)))
    assert any("origen desplazado" in i.message for i in issues)
    assert not cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(origin=(0.2 * 0.027, 0, 0)))


def test_rotation_in_header():
    # dirección de la cabecera girada 4° (análogo de cabecera de D5, que estaba en el contenido)
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(rot_deg=4.0))
    assert any(i.category == "orientación" for i in issues)


def test_bad_spacing_and_units():
    assert cc.check_spacing([0.1, 0.0, 0.1])[0].severity == "error"
    assert cc.check_spacing([0.1, float("nan"), 0.1])[0].severity == "error"
    assert any(i.category == "resolución" for i in cc.check_spacing([0.1, 0.1, 0.5]))
    assert any("unidades" in i.message for i in cc.check_spacing([0.1, 0.1, 0.1], units=None))


def test_singular_affine():
    a = _aff()
    a[:3, 2] = 0
    assert cc.check_affine(a)[0].category == "orientación"


def test_summary():
    s = cc.summary(cc.check_pair((10, 20, 30), _aff(), (10, 20, 31), _aff()))
    assert s["ok"] is False and s["n_errores"] == 1


def test_incident_record_and_load(tmp_path):
    p = tmp_path / "inc.jsonl"
    a = inc.record(inc.Incident(module="geovida.minc", category="lectura", message="no abre", input_ref="sha256:ab"), p)
    b = inc.record(inc.Incident(module="geovida.h27", category="segmentación", message="máscara vacía"), p)
    assert a.incident_id == "INC-0001" and b.incident_id == "INC-0002"
    loaded = inc.load(p)
    assert [x.module for x in loaded] == ["geovida.minc", "geovida.h27"] and loaded[0].version


def test_incident_rejects_unknown_category(tmp_path):
    with pytest.raises(ValueError):
        inc.record(inc.Incident(module="m", category="misterio", message="x"), tmp_path / "i.jsonl")


def test_calibration_errors_become_incidents(tmp_path):
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(rot_deg=4.0))
    recs = inc.from_calibration(issues, module="geovida.p3_data", input_ref="espécimen 0429", path=tmp_path / "i.jsonl")
    assert len(recs) == 1 and recs[0].category == "orientación"
