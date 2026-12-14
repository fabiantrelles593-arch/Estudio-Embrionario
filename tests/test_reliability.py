"""Laboratorio 7: la ficha de fiabilidad junta los módulos del motor, se abstiene con motivo y nunca decide la vista."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from geovida import reliability as rel
from geovida.imaging import ImagingSpec, render
from geovida.phantoms import make_phantom
from geovida.segment import segment

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "portal" / "fiabilidad.json"
CATALOG = ROOT / "portal" / "bioimagen.json"


def _image(t_over_h=12.0, psf=1.0, snr=10.0, seed=0):
    out = render(make_phantom("ball", t=1.0), ImagingSpec(h_xy=1.0 / t_over_h, psf_fwhm=psf, snr=snr),
                 np.random.default_rng(seed))
    return out.image, out.spacing


def test_an_in_domain_ball_is_evaluated_and_otsu_gives_green_volume():
    img, sp = _image()
    rows = rel.certificate_rows(img, sp)
    assert [r["segmentador"] for r in rows] == list(rel.SEGMENTERS)
    otsu = rows[1]
    assert otsu["volumen"]["luz"] == "verde" and otsu["volumen"]["dentro_dominio"]
    assert otsu["dominio_volumen"]["fuera"] == []
    assert otsu["topologia"]["beta"] == [1, 0, 0]
    assert rel.verdict(rows)["estado"] == "evaluado"


def test_out_of_domain_image_abstains_and_records_what_the_guard_prevented():
    # Mucho más desenfoque y ruido que en la calibración: ningún índice de dominio puede caer dentro.
    img, sp = _image(psf=3.0, snr=2.0, seed=3)
    rows = rel.certificate_rows(img, sp)
    for r in rows:
        for k in ("volumen", "topologia"):
            assert r[k]["luz"] != "verde"
            assert not r[k]["dentro_dominio"]
            assert r[k]["luz_sin_guardia"] in ("verde", "amarillo", "rojo")
        assert r["dominio_volumen"]["fuera"]
    v = rel.verdict(rows)
    assert v["estado"] == "abstencion" and "fuera del dominio" in v["motivo"]
    assert v["verdes_con_guardia"] == 0


def test_without_an_image_the_verdict_is_an_abstention_with_its_reason():
    v = rel.verdict(None, "solo máscaras")
    assert v == {"estado": "abstencion", "motivo": "solo máscaras", "verdes_con_guardia": 0, "verdes_sin_guardia": 0}


def test_domain_report_marks_an_unmeasurable_index_as_outside():
    env = {"snr_hat": [8.0, 10.0], "edge_width": [0.5, 1.1]}
    d = rel.domain_report({"snr_hat": float("nan"), "edge_width": 0.8}, env)
    assert d["fuera"] == ["snr_hat"]
    assert d["indices"][0]["motivo"] == "no medible en esta imagen" and d["indices"][1]["dentro"]
    assert rel.domain_report({}, None)["fuera"] == ["snr_hat", "edge_width"]


def test_agreement_uses_the_manual_mask_as_reference_and_margin_reports_the_reference_topology():
    img, sp = _image()
    ref = segment("otsu", img, sp)
    rows = rel.agreement_rows(img, sp, ref)
    assert rows[1]["segmentador"] == "otsu" and rows[1]["dice"] == pytest.approx(1.0)
    assert rows[1]["size_diff_rel"] == pytest.approx(0.0)
    m = rel.reference_margin(ref, sp)
    assert m["beta_26"] == [1, 0, 0]
    assert set(m["sitios_criticos"]) == {"erosion", "dilatacion"}


def test_chainguard_is_declared_not_applicable_and_all_five_modules_are_listed():
    assert [m["modulo"] for m in rel.MODULES] == ["certificate", "domain", "agreement", "topomargin", "chainguard"]
    assert rel.CHAINGUARD_NOT_APPLICABLE.startswith("No aplica")
    assert any("no decide si una imagen se muestra" in x for x in rel.limits())


@pytest.fixture(scope="module")
def published():
    return json.loads(PUBLISHED.read_text(encoding="utf-8"))


def test_published_file_covers_every_viewer_specimen_and_matches_the_catalog(published):
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert published["fuente"]["ficha_visor_sha256"] == hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    assert [f["id"] for f in published["especimenes"]] == [e["id"] for e in cat["especimenes"]]
    by_id = {e["id"]: e for e in cat["especimenes"]}
    for f in published["especimenes"]:
        assert f["veredicto"]["estado"] in ("abstencion", "evaluado") and f["veredicto"]["motivo"]
        assert f["cadena"]["estado"] == "no aplica"
        if f["certificado"] is None:
            assert f["certificado_motivo"] and by_id[f["id"]].get("imagen") == "no_descargada"
        else:
            assert f["imagen_analizada"]["sha256"] == by_id[f["id"]]["original"][0]["sha256"]
            assert len(f["certificado"]) == len(rel.SEGMENTERS)
        assert "filas" in f["acuerdo"] or f["acuerdo"]["motivo"]
        # el acuerdo solo se calcula contra una anotación manual del propio espécimen con cabeceras coincidentes
        if "filas" in f["acuerdo"]:
            assert by_id[f["id"]].get("comparacion_umbral")


def test_published_file_never_carries_a_visibility_switch(published):
    text = json.dumps(published, ensure_ascii=False).lower()
    # «diagnóstico» sí aparece, en el límite que lo descarta; lo que no puede haber es un interruptor de la vista.
    for word in ("ocult", "mostrar", "visible"):
        assert word not in text, word


def test_a_green_is_only_published_inside_the_calibration_domain(published):
    for f in published["especimenes"]:
        for r in f["certificado"] or []:
            for k in ("volumen", "topologia"):
                if r[k]["luz"] == "verde":
                    assert r[k]["dentro_dominio"]


def test_every_published_topology_green_on_qiu_ultrasound_carries_the_h11e_caveat(published):
    """Una luz verde de topología en la ecografía de Qiu se publica tal cual, pero con el resultado de H11e al lado."""
    for f in published["especimenes"]:
        greens = [r["segmentador"] for r in f["certificado"] or [] if r["topologia"]["luz"] == "verde"]
        if greens and f["conjunto"] == "qiu2021":
            assert f["aviso_topologia"]["segmentadores_con_verde"] == greens
            assert "H11e" in f["aviso_topologia"]["texto"]
        else:
            assert "aviso_topologia" not in f


def test_annotate_adds_the_caveat_only_for_a_qiu_topology_green():
    rec = {"certificado": [{"segmentador": "global", "topologia": {"luz": "verde"}}]}
    assert "aviso_topologia" not in rel.annotate(dict(rec), False)
    assert rel.annotate(dict(rec), True)["aviso_topologia"]["segmentadores_con_verde"] == ["global"]
