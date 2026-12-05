"""docs/portal/TRAZABILIDAD_PORTAL.md: cada elemento del portal apunta a una función, prueba y documento que existen."""
import importlib
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "portal" / "TRAZABILIDAD_PORTAL.md"
STATES = {"Propuesto", "En desarrollo", "Implementado", "Implementado y probado", "Validado con datos sintéticos",
          "Exploratorio", "Evaluado con datos biológicos", "Contrastado con referencia independiente"}


def rows():
    out = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| ") or line.startswith("| Elemento") or set(line) <= set("|- "):
            continue
        out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


def resolve(dotted: str):
    if dotted.startswith("scripts."):
        mod, attr = dotted.split(".")[1:]
        spec = importlib.util.spec_from_file_location(mod, ROOT / "scripts" / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules.setdefault(mod, m)
        spec.loader.exec_module(m)
        return getattr(m, attr)
    parts = dotted.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ModuleNotFoundError:
            continue
        for a in parts[i:]:
            obj = getattr(obj, a)
        return obj
    raise ImportError(dotted)


def test_matrix_is_not_empty_and_states_are_valid():
    r = rows()
    assert len(r) >= 20
    for row in r:
        assert len(row) == 5 and row[4] in STATES, row


def test_every_function_test_and_document_exists():
    for elem, fn, test, doc, state in rows():
        doc_path = re.findall(r"`([^`]+)`", doc)
        assert doc_path and (ROOT / doc_path[0]).exists(), (elem, doc)
        if state == "Propuesto":
            assert fn == "—", f"{elem}: lo propuesto no puede apuntar a una función"
            continue
        name = re.findall(r"`([^`]+)`", fn)[0]
        assert resolve(name) is not None, (elem, name)
        t = re.findall(r"`([^`]+)`", test)[0]
        assert (ROOT / t).exists(), (elem, t)
