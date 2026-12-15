"""Asistente, bloque VIII: escribe ``portal/planificador.json`` con ``geovida.planner``.

El archivo contiene cada combinación del planificador de análisis y los resúmenes técnicos de los estudios por motor
y por grupo. La página ``/planificador/`` solo lo lee. ``tests/test_planner.py`` comprueba que el archivo versionado
coincide con lo que produce el código.

Uso::

    python scripts/build_planificador.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import planner  # noqa: E402

REGISTRY = ROOT / "portal" / "estudios.json"
OUT = ROOT / "portal" / "planificador.json"


def render() -> str:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return json.dumps(planner.build_payload(registry), ensure_ascii=False, indent=1) + "\n"


def main() -> int:
    text = render()
    OUT.write_text(text, encoding="utf-8", newline="\n")
    data = json.loads(text)
    ok = sum(p["estado"] == "disponible" for p in data["planes"])
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(data['planes'])} planes ({ok} disponibles, "
          f"{len(data['planes']) - ok} no disponibles), {len(data['resumenes'])} resúmenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
