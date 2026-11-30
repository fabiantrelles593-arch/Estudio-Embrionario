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


def test_issue_codes_are_stable():
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 31), _aff(spacing=(1.0, 1.0, 1.0), origin=(5, 0, 0)))
    assert {i.code for i in issues} == {cc.SHAPE_MISMATCH, cc.SPACING_MISMATCH, cc.ORIGIN_MISMATCH}
    assert cc.check_spacing([0.1, 0.1, 0.1], units=None)[0].code == cc.NO_UNITS


def test_gate_records_every_error_and_blocks_unless_allowed(tmp_path):
    p = tmp_path / "i.jsonl"
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(spacing=(1.0, 1.0, 1.0)))
    with pytest.raises(cc.CalibrationError, match="no coinciden") as e:
        cc.gate(issues, incidents=p, module="m", input_ref="caso 1")
    assert e.value.issues == issues
    kept = cc.gate(issues, allow=(cc.SPACING_MISMATCH,), incidents=p, module="m", input_ref="caso 1")
    assert kept == issues
    assert [x.category for x in inc.load(p)] == ["calibración espacial"] * 2   # admitido o no, queda registrado
    assert cc.gate([], incidents=tmp_path / "vacio.jsonl") == [] and not (tmp_path / "vacio.jsonl").exists()


def _nii(path, shape=(6, 7, 8), zooms=(0.05, 0.05, 0.05), units=None, origin=(0, 0, 0)):
    nib = pytest.importorskip("nibabel")
    aff = np.diag([*zooms, 1.0])
    aff[:3, 3] = origin
    im = nib.Nifti1Image(np.zeros(shape, np.uint8), aff)
    if units:
        im.header.set_xyzt_units(units)
    nib.save(im, str(path))
    return path


def test_check_pair_files_units_from_the_publication(tmp_path):
    """Qiu 2021: sin unidades en la cabecera. Sin fuente es un error; con la cita publicada (E2), un aviso."""
    img, lab = _nii(tmp_path / "a.nii"), _nii(tmp_path / "a_lab.nii")
    assert [i.code for i in cc.check_pair_files(img, lab)] == [cc.NO_UNITS]
    out = cc.check_pair_files(img, lab, declared_units="mm: 50 µm, Qiu et al. 2021 §III")
    assert [(i.code, i.severity) for i in out] == [(cc.NO_UNITS, "aviso")] and "Qiu" in out[0].detail["fuente"]
    assert cc.check_files(_nii(tmp_path / "b.nii", units="mm"), _nii(tmp_path / "b_l.nii", units="mm"))["ok"]


def test_check_pair_files_reproduces_the_qiu_header_error(tmp_path):
    """Las 47 etiquetas de cuerpo de Qiu 2021: 1 mm y origen en 0 frente a 0,05 mm de la imagen."""
    img = _nii(tmp_path / "x.nii", units="mm", origin=(0.4, 0.3, 0.2))
    lab = _nii(tmp_path / "x_BODY_labels.nii", zooms=(1.0, 1.0, 1.0), units="mm")
    assert {i.code for i in cc.check_pair_files(img, lab)} == {cc.SPACING_MISMATCH, cc.ORIGIN_MISMATCH}


def test_unreadable_header_is_a_reading_issue(tmp_path):
    bad = tmp_path / "roto.nii"
    bad.write_bytes(b"no es un nifti")
    out = cc.check_pair_files(bad, bad)
    assert [(i.code, i.category) for i in out] == [(cc.READ_ERROR, "lectura")]


def test_load_pair_checks_headers_before_reading(tmp_path):
    from geovida.realdata import load_pair
    img = _nii(tmp_path / "y.nii", units="mm")
    ok = _nii(tmp_path / "y_ok.nii", units="mm")
    other = _nii(tmp_path / "y_otro.nii", zooms=(0.1, 0.1, 0.1), units="mm")
    image, mask, spacing, issues = load_pair(img, ok)
    assert image.shape == mask.shape == (6, 7, 8) and spacing == pytest.approx((0.05,) * 3) and issues == []
    p = tmp_path / "inc.jsonl"
    with pytest.raises(cc.CalibrationError, match="vóxel"):
        load_pair(img, other, incidents=p, input_ref="y")
    _, _, spacing, _ = load_pair(img, other, allow=(cc.SPACING_MISMATCH,), incidents=p, input_ref="y")
    assert spacing == pytest.approx((0.05,) * 3)                 # siempre el vóxel de la imagen
    assert len(inc.load(p)) == 2 and {x.input_ref for x in inc.load(p)} == {"y"}


def test_calibration_errors_become_incidents(tmp_path):
    issues = cc.check_pair((10, 20, 30), _aff(), (10, 20, 30), _aff(rot_deg=4.0))
    recs = inc.from_calibration(issues, module="geovida.p3_data", input_ref="espécimen 0429", path=tmp_path / "i.jsonl")
    assert len(recs) == 1 and recs[0].category == "orientación"
