"""Portal V10: registro curado de estudios, enlaces, recursos visuales y modelos 3D de referencia.

Si alguien cambiara un estado en portal/estudios.json para «mejorar» la presentación (H11 como simulación, H37 como
apoyada, MT-D como completado), si un enlace del portal apuntara a un archivo que no existe, si la página cargara una
imagen de otro sitio o si los modelos de NIH 3D perdieran su atribución, estas pruebas fallarían.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)
import portal_build as pb  # noqa: E402

REG = json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))
BY_ID = {r["id"]: r for r in REG["estudios"]}


@pytest.fixture(scope="module")
def page():
    return pv.build_page(pv.build_data())


def test_every_row_of_the_traceability_matrix_has_a_study_page_or_a_stated_reason():
    covered = {t for r in REG["estudios"] for t in r.get("traz", [])} | set(REG["excluidos"])
    missing = [s["id"] for s in pb.load_studies() if s["id"] not in covered]
    assert missing == []


def test_every_entry_cites_an_existing_results_document_and_a_known_status():
    for r in REG["estudios"]:
        assert (ROOT / r["doc"]).exists(), r["id"]
        assert r["estado"] in REG["estados"] and r["evidencia"] and all(e in REG["evidencia"] for e in r["evidencia"]), r["id"]
        assert r["resumen"] and r["limite"], r["id"]


def test_key_verdicts_are_shown_as_they_came_out():
    assert BY_ID["H11"]["estado"] == "no_evaluable" and "sim" not in BY_ID["H11"]["evidencia"]
    assert "No fue una simulación" in BY_ID["H11"]["resumen"]
    assert BY_ID["H37"]["estado"] == "no_apoyado" and "11,2 %" in BY_ID["H37"]["resumen"]
    assert BY_ID["ONTO-MAP"]["estado"] == "contrario"
    assert BY_ID["MT-D"]["estado"] == "en_curso" and "pendiente" in BY_ID["MT-D"]["resumen"]
    assert any("no interpretable" in v for v in BY_ID["P3"]["veredictos"])
    assert BY_ID["H35"]["estado"] == "no_evaluable"
    assert BY_ID["H36"]["evidencia"] == ["tiempo"] and "no mamífero" in BY_ID["H36"]["limite"]
    assert "3 de 187" in BY_ID["H27"]["resumen"] and "36 de 824" in BY_ID["H28"]["resumen"]


def test_every_github_link_in_the_page_points_to_a_file_that_exists(page):
    links = set(re.findall(r'https://github\.com/fabiantrelles593-arch/Estudio-Embrionario/(?:blob|tree)/([^"\'\s<>)\\]+)', page))
    assert len(links) > 100
    bad = []
    for link in links:
        for ref in ("geovida/v0.1-desde-cero", "geovida/web-v10", "v1.0.0"):
            if link.startswith(ref):
                path = link[len(ref):].lstrip("/").split("#")[0]
                if path and not (ROOT / path).exists():
                    bad.append(link)
                break
        else:
            bad.append(link)
    assert bad == []


def test_no_image_is_loaded_from_another_site(page):
    assert not re.search(r'<img[^>]+src="https?://', page)
    assert not re.search(r"url\(\s*['\"]?https?://", page)


def test_reference_embryo_models_keep_their_attribution_and_label(page):
    doc = json.loads((ROOT / "portal" / "models" / "carnegie_nih3d.json").read_text(encoding="utf-8"))
    assert doc["licencia"] == "CC BY 4.0" and [m["stage"] for m in doc["models"]] == [12, 14, 16, 18, 20, 23]
    assert all(m["entry"].startswith("3DPX-0169") and m["url"].startswith("https://3d.nih.gov/entries/") for m in doc["models"])
    atlas = page.split('data-view="atlas"')[1].split('data-view="motores"')[0]
    assert "No son datos ni medidas de GEOVIDA" in atlas and "Modelo de referencia anatómica" in atlas


def test_impact_page_states_the_who_figure_with_its_scope(page):
    view = page.split('data-view="impacto"')[1].split('data-view="estudio"')[0]
    assert "graves" in view and "No es el 94 % de todos" in view and "27 de febrero de 2023" in view
    assert "primero en nada" in view  # no se afirma ser el primero


def test_the_public_site_uses_the_founder_name_the_author_chose(page):
    assert "Benjamín Fabián" not in page and "Benjamín F. Ugarte Trelles" in page
