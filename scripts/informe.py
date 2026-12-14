"""Informe de investigación de 13 apartados a partir de un registro JSON del laboratorio (GEOVIDA 2.0, bloque IX).

    python scripts/informe.py registro.json                 # escribe registro.informe.md junto al registro
    python scripts/informe.py registro.json --out informe.md

Usa ``geovida.report``, el mismo código que el botón «Informe de investigación» del laboratorio en el navegador.
No recalcula nada: para comprobar el resultado, use «Verificar un registro» o ``geovida.weblab.verify``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import report  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("registro", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    rec = json.loads(a.registro.read_text(encoding="utf-8"))
    out = a.out or a.registro.with_suffix(".informe.md")
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out.write_text(report.markdown(rec, now), encoding="utf-8", newline="\n")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
