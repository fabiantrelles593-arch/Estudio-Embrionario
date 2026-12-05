"""Prototipo del portal (scripts/portal_build.py): el catálogo es coherente y la página no promete más de lo que hay."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("portal_build", ROOT / "scripts" / "portal_build.py")
pb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pb)


@pytest.fixture(scope="module")
def page():
    return pb.build_page(pb.load_catalog(), pb.load_studies(), pb.load_modules(), pb.load_errata())


def test_catalog_has_license_state_and_use_for_every_dataset():
    cat = pb.load_catalog()
    assert cat["conjuntos"]
    for c in cat["conjuntos"]:
        assert c["licencia_estado"] in pb.LICENSE_STATES
        if c["licencia_estado"] == "no declarada":       # E32: sin licencia, solo uso local
            assert "local" in c["uso_en_el_proyecto"].lower()


def test_catalog_studies_exist_in_the_traceability_matrix():
    ids = {s["id"].split(" ")[0].rstrip(",") for s in pb.load_studies()}
    ids |= {p.strip() for s in pb.load_studies() for p in s["id"].split(",")}
    for c in pb.load_catalog()["conjuntos"]:
        missing = [e for e in c["estudios"] if e not in ids]
        assert not missing, f"{c['id']}: estudios sin fila en TRAZABILIDAD.md: {missing}"


def test_atlas_record_is_not_listed_as_cc_by():
    """Regresión de E32: 6-2EPY no declara licencia en su ficha de FaceBase."""
    atlas = [c for c in pb.load_catalog()["conjuntos"] if "6-2EPY" in c["fuente"]]
    assert atlas and all(c["licencia_estado"] == "no declarada" for c in atlas)


def test_rejects_a_dataset_without_license_state(tmp_path):
    bad = {"version": "x", "nota": "x", "conjuntos": [{"id": "a", "nombre": "a", "fuente": "a", "licencia": "?",
                                                         "licencia_estado": "quizá", "acceso": "a",
                                                         "uso_en_el_proyecto": "a", "estudios": ["H1"]}]}
    p = tmp_path / "c.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError):
        pb.load_catalog(p)


def test_every_view_carries_the_disclaimer(page):
    for view in ("inicio", "datos", "estudios", "software", "acerca"):
        section = re.search(rf'<section id="v-{view}".*?</section>', page, re.S).group(0)
        assert pb.DISCLAIMER in section


def test_page_loads_nothing_but_google_fonts(page):
    srcs = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', page)
    assert srcs and all(s.startswith("https://fonts.googleapis.com") for s in srcs)


def test_studies_table_matches_the_matrix(page):
    n = len(pb.load_studies())
    assert page.count('<tr data-kind="') == n and n > 40


def test_markdown_is_escaped():
    assert pb.md_inline("<script>x</script> `a<b>` **c**") == \
        "&lt;script&gt;x&lt;/script&gt; <code>a&lt;b&gt;</code> <strong>c</strong>"


def test_status_kind_is_coarse_and_explicit():
    assert pb.status_kind("**Cerrado el 21 nov**: …") == "done"
    assert pb.status_kind("**En curso desde el 24 nov**") == "open"
    assert pb.status_kind("**Bloqueado por G0-ética**") == "open"
    assert pb.status_kind("`docs/RESULTADOS.md`") == "done"
