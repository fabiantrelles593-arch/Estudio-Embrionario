"""Laboratorio 6: el eje de escala sobre máscaras e imágenes reales, con el certificado a cada escala."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from geovida import multiscale as ms
from geovida.imaging import ImagingSpec, render
from geovida.phantoms import make_phantom
from geovida.profile import structure_features
from geovida.segment import segment

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "portal" / "multiescala.json"


def _image(seed=0):
    out = render(make_phantom("ball", t=1.0), ImagingSpec(h_xy=1 / 12, psf_fwhm=1.0, snr=10.0), np.random.default_rng(seed))
    return out.image, out.spacing


def test_mask_axis_reports_each_scale_relative_to_the_first():
    img, sp = _image()
    m = ms.mask_axis(segment("otsu", img, sp), sp, "manual")
    ks = [n["k"] for n in m["niveles"]]
    assert ks == [1, 2, 4]
    assert m["niveles"][1]["voxel_mm"] == pytest.approx([s * 2 for s in sp])
    assert m["niveles"][0]["cambio_volumen"] == 0.0 and m["niveles"][0]["beta"] == [1, 0, 0]
    assert m["topologia_es_evidencia"] and "topologia_nota" not in m


def test_propagated_labels_are_not_topological_evidence():
    img, sp = _image()
    m = ms.mask_axis(segment("otsu", img, sp), sp, "propagada_por_registro")
    assert not m["topologia_es_evidencia"] and "atlas" in m["topologia_nota"]


def test_image_axis_certifies_each_scale_and_the_coarse_ball_loses_its_greens():
    img, sp = _image()
    ref = float(segment("otsu", img, sp).sum() * np.prod(sp))
    levels = ms.image_axis(img, sp, ref)
    assert [lv["k"] for lv in levels] == [1, 2, 4]
    assert levels[1]["forma"] == [s // 2 for s in img.shape]
    otsu1 = next(r for r in levels[0]["filas"] if r["segmentador"] == "otsu")
    assert otsu1["cambio_volumen"] == 0.0 and otsu1["diferencia_referencia"] == pytest.approx(0.0)
    assert otsu1["luz_volumen"] == "verde"
    # a ×4 la bola tiene unos 6 vóxeles de lado: ya no hay verde (sonda previa: rojo con los tres segmentadores)
    assert all(r["luz_volumen"] != "verde" for r in levels[2]["filas"])
    s = ms.certificate_summary(levels)
    assert any(c["segmentador"] == "otsu" and c["medida"] == "volumen" and c["luz"][0] == "verde" for c in s["cambios"])


def test_the_topology_scale_reason_is_the_one_profile_writes():
    scale = {"niveles": [{"volumen_mm3": 1.0, "superficie_mm2": 1.0, "betti_26_6": [1, 0, 0]},
                         {"deriva_volumen": 0.0, "deriva_superficie": 0.0, "betti_igual_nativo": False}]}
    f = structure_features({"estable_en_adyacencia": True}, scale)
    assert ms.TOPOLOGY_SCALE_REASON in f["betti_26_6"]["motivo"]


def test_dataset_drift_groups_by_stage_and_counts_stable_topology():
    def prof(stage, dv, reason):
        feat = {"volumen_mm3": {"deriva_x2": dv}, "superficie_mm2": {"deriva_x2": 2 * dv},
                "betti_26_6": {"motivo": reason}}
        return {"estadio": stage, "estructuras": {"organismo": feat}}
    rows = ms.dataset_drift([prof("E10", 0.01, None), prof("E10", 0.03, ms.TOPOLOGY_SCALE_REASON),
                             prof("E11", 0.02, None), prof("hard", 0.5, None)], ("E10", "E11"))
    assert [(r["estadio"], r["exploraciones"], r["beta_estable_x2"]) for r in rows] == [("E10", 2, 1), ("E11", 1, 1)]
    assert rows[0]["deriva_volumen_x2"]["mediana"] == pytest.approx(0.02)


def test_limits_say_the_scale_is_not_a_biological_dimension():
    assert any("no es una dimensión biológica" in x for x in ms.limits())


@pytest.fixture(scope="module")
def published():
    return json.loads(PUBLISHED.read_text(encoding="utf-8"))


def test_published_file_covers_every_viewer_specimen_with_an_image(published):
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    assert published["fuente"]["ficha_visor_sha256"] == hashlib.sha256((ROOT / "portal" / "bioimagen.json").read_bytes()).hexdigest()
    with_image = [e["id"] for e in cat["especimenes"] if e.get("imagen") != "no_descargada"]
    assert [e["id"] for e in published["especimenes"]] == with_image
    assert [e["id"] for e in published["sin_imagen"]] == [e["id"] for e in cat["especimenes"] if e["id"] not in with_image]
    for e in published["especimenes"]:
        assert [lv["k"] for lv in e["imagen_escalas"]] == [1, 2, 4]
        assert all(len(lv["filas"]) == 3 for lv in e["imagen_escalas"])
        for m in e["mascaras"]:
            assert m["topologia_es_evidencia"] == (m["origen"] == "manual")
    assert published["conjunto_qiu"]["perfiles"] == 231


def test_initial_scale_agrees_with_the_published_reliability_card(published):
    """La escala ×1 es exactamente lo que el laboratorio 7 certificó: mismas luces, mismo volumen y misma β."""
    fiab = {f["id"]: f for f in json.loads((ROOT / "portal" / "fiabilidad.json").read_text(encoding="utf-8"))["especimenes"]}
    for e in published["especimenes"]:
        lab7 = {r["segmentador"]: r for r in fiab[e["id"]]["certificado"]}
        for r in e["imagen_escalas"][0]["filas"]:
            c = lab7[r["segmentador"]]
            assert r["volumen_mm3"] == pytest.approx(c["volumen"]["valor_mm3"])
            assert (r["luz_volumen"], r["luz_topologia"]) == (c["volumen"]["luz"], c["topologia"]["luz"])
            assert r["beta"] == c["topologia"]["beta"]
