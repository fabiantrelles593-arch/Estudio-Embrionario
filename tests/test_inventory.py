"""scripts/inventory.py: cada módulo aparece, los estados son de la lista y cada evidencia citada existe."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("inventory", ROOT / "scripts" / "inventory.py")
inv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inv)


def test_every_module_is_listed_with_a_valid_state():
    rs = inv.rows()
    mods = {p.stem for p in (ROOT / "src" / "geovida").glob("*.py")} - {"__init__"}
    assert {r["modulo"] for r in rs} == mods
    assert all(r["estado"] in inv.STATES for r in rs)


def test_cited_evidence_exists_and_modules_are_real():
    for m, (state, _, _, doc) in inv.EVIDENCE.items():
        assert (ROOT / "src" / "geovida" / f"{m}.py").exists(), m
        assert state in inv.STATES and (ROOT / doc).exists(), (m, doc)


def test_inventory_document_is_in_sync():
    assert (ROOT / "docs" / "INVENTARIO_MODULOS.md").read_text(encoding="utf-8") == inv.markdown(inv.rows())


def test_rule_without_evidence_entry_depends_only_on_tests():
    for r in inv.rows():
        if r["modulo"] not in inv.EVIDENCE:
            assert r["estado"] == ("Implementado y probado" if r["pruebas"] else "Implementado")
