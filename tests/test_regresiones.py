"""Pruebas de regresión de incidencias corregidas que no tenían una prueba propia (paso E5 de
docs/AUDITORIA_V3_2026-11-29.md). Cada prueba nombra su entrada de docs/ERRATA.md y falla con el fallo original.

La tabla completa (incidencia → prueba) está en la auditoría, §12.
"""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_e29_run_h11_uses_only_options_its_parser_defines():
    """E29: una prueba construía a mano los argumentos de ``run_h11.py`` y le faltó ``relaxed_spacing``; la CI estuvo
    en rojo dos días. Ahora el analizador es una función y todo atributo ``a.<x>`` que usa el script existe en él."""
    pytest.importorskip("pandas")
    rh = _load_script("run_h11")
    dests = {a.dest for a in rh.build_parser()._actions}
    used = set(re.findall(r"\ba\.([a-z_]+)\b", (ROOT / "scripts" / "run_h11.py").read_text(encoding="utf-8")))
    assert used <= dests, f"atributos sin opción en el analizador: {sorted(used - dests)}"
    args = rh.build_parser().parse_args(["m.csv", "--relaxed-spacing"])
    assert args.relaxed_spacing is True and args.root == "."


def test_e29_hand_built_namespace_in_the_cache_test_matches_the_parser():
    """El atajo que causó E29 sigue en ``tests/test_run_h11_cache.py``: si el analizador gana una opción que use
    ``_run_cached``, esta prueba lo dice en vez de dejar la CI en rojo sin explicación."""
    pytest.importorskip("pandas")
    rh = _load_script("run_h11")
    src = (ROOT / "scripts" / "run_h11.py").read_text(encoding="utf-8")
    body = src[src.index("def _run_cached"):src.index("def build_parser")]
    needed = set(re.findall(r"\ba\.([a-z_]+)\b", body))
    test_src = (ROOT / "tests" / "test_run_h11_cache.py").read_text(encoding="utf-8")
    m = re.search(r"argparse\.Namespace\((.*)\)\s*$", test_src, re.MULTILINE)
    given = set(re.findall(r"(\w+)=", m.group(1)))
    assert needed <= given, f"faltan en el Namespace de la prueba: {sorted(needed - given)}"
    assert needed <= {a.dest for a in rh.build_parser()._actions}
