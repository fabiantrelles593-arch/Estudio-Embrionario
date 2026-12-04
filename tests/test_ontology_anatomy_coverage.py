"""Ontología por especie, catálogo anatómico y matriz de cobertura (Mandato V6.0 §4–§5, §15.3)."""
import json
from pathlib import Path

import pytest

from geovida import anatomy, coverage, ontology
from geovida.ontology import OntologyError, StageRecord

ROOT = Path(__file__).resolve().parents[1]


def rec(**kw):
    base = dict(species="Mus musculus", stage=None, system=None, age=12.5, convention="dias_post_coito",
                source="Qiu 2021", modality="ecografía 3D")
    base.update(kw)
    return StageRecord(**base)


def test_carnegie_comes_from_the_atlas_and_has_23_stages():
    assert len(ontology.CARNEGIE.stages) == 23 and ontology.CARNEGIE.ages["CS1"] == (1, 1)
    assert ontology.gestational_from_postovulatory(20) == 34


def test_stage_system_must_belong_to_the_species():
    with pytest.raises(OntologyError, match="Carnegie es de Homo sapiens"):
        rec(stage="CS12", system="Carnegie")
    assert rec(stage="TS20", system="Theiler").stage == "TS20"
    with pytest.raises(OntologyError, match="no es un estadio"):
        rec(stage="TS29", system="Theiler")


def test_mouse_E_notation_is_rejected_for_humans_and_source_is_required():
    with pytest.raises(OntologyError, match="ratón"):
        rec(species="Homo sapiens")
    with pytest.raises(OntologyError, match="fuente"):
        rec(source="")


def test_no_automatic_equivalence_between_species():
    with pytest.raises(OntologyError, match="homología"):
        ontology.compare_stages(rec(), rec(species="Danio rerio", convention="horas_post_fecundacion", age=24))
    assert ontology.compare_stages(rec(age=11), rec(age=12.5)) == 1.5


def test_theiler_ages_are_not_invented():
    assert ontology.THEILER.ages == {} and "fuente verificada" in ontology.THEILER.notes


def test_catalog_is_a_single_rooted_hierarchy():
    anatomy.validate_catalog()
    assert anatomy.lineage("ventriculos_cerebrales") == ["organismo", "sn", "encefalo", "ventriculos_cerebrales"]


def test_catalog_validation_catches_bad_hierarchies():
    S = anatomy.Structure
    with pytest.raises(anatomy.AnatomyError, match="nivel superior"):
        anatomy.validate_catalog((S("organismo", "O", "organismo", None), S("a", "A", "organo", "organismo"), S("b", "B", "sistema", "a")))
    with pytest.raises(anatomy.AnatomyError, match="padre inexistente"):
        anatomy.validate_catalog((S("organismo", "O", "organismo", None), S("a", "A", "organo", "x")))


def test_not_seen_is_not_absent():
    with pytest.raises(anatomy.AnatomyError, match="no ver no es lo mismo que faltar"):
        anatomy.observation("corazon", "no_observable")
    o = anatomy.observation("corazon", "no_observable", "la ecografía 2D de cabeza no lo incluye")
    assert o["linaje"][-1] == "corazon"


def test_coverage_rows_match_catalog_and_include_empty_stages():
    ids = {c["id"] for c in json.loads((ROOT / "portal" / "catalogo.json").read_text(encoding="utf-8"))["conjuntos"]}
    coverage.validate(catalog_ids=ids)
    assert any(r.state == "Sin datos" and r.species == "Danio rerio" for r in coverage.ROWS)
    assert sum(r.state == "Sin datos" for r in coverage.ROWS) >= 4


def test_coverage_document_is_in_sync():
    assert (ROOT / "docs" / "COBERTURA_BIOLOGICA.md").read_text(encoding="utf-8") == coverage.markdown()
