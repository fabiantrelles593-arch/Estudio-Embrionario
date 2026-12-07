"""Genera ``docs/DICCIONARIO_VARIABLES.md`` desde ``geovida.variables`` (fase 2 de la hoja de ruta).

    python scripts/variables_doc.py [--out docs/DICCIONARIO_VARIABLES.md]

Antes de escribir ejecuta todas las comprobaciones; si alguna falla, no escribe nada y sale con código 1.
``tests/test_variables.py`` comprueba que el documento del repositorio coincide con lo que genera este script.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import variables as gv  # noqa: E402


def _cell(text: str) -> str:
    return text.replace("|", "/")


def markdown() -> str:
    lines = [
        "# Diccionario de variables del motor `geovida`", "",
        "> Generado por `scripts/variables_doc.py` desde `src/geovida/variables.py`; no se edita a mano. Cada fila tiene "
        "una comprobación que llama a la función sobre un objeto de valor conocido; la CI la ejecuta "
        "(`tests/test_variables.py`) y también comprueba que este documento coincide con el código.", "",
        "> **Unidades.** El motor no convierte unidades: «u» es la unidad del tamaño del vóxel. Los estudios del "
        "proyecto trabajan en milímetros (u³ = mm³); si un archivo no declara unidades, cada estudio documenta de dónde "
        "sale el tamaño del vóxel. **Las tolerancias son de software, no de validación científica**: el "
        "sesgo medido de cada estimador está en el documento de evidencia de su fila. Una comprobación superada no es "
        "validación biológica ni clínica.", "",
        f"**{len(gv.VARIABLES)} variables.**", "",
        "| Variable | Función | Definición | Unidades | Supuestos | Límites | Comprobación | Evidencia |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for v in gv.VARIABLES:
        lines.append(f"| `{v.key}` | `{v.function}` | {_cell(v.definition)} | {_cell(v.units)} | "
                     f"{_cell(v.assumptions)} | {_cell(v.limits)} | {_cell(v.check_text)} | `{v.evidence}` |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "DICCIONARIO_VARIABLES.md"))
    a = ap.parse_args(argv)
    failed = [(v.key, c) for v, c in gv.run_checks() if not c.passed]
    if failed:
        for key, c in failed:
            print(f"FALLA {key}: obtenido {c.obtained!r}, esperado {c.expected!r}")
        return 1
    Path(a.out).write_text(markdown(), encoding="utf-8", newline="\n")
    print(a.out, len(gv.VARIABLES), "variables; todas las comprobaciones superadas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
