"""Laboratorio 4 (GEOVIDA 2.0): genera ``portal/comparacion_qiu.json`` desde los perfiles de Qiu 2021.

Los perfiles están fuera de git (``results/profiles/qiu_profiles.json``, de ``scripts/build_qiu_profiles.py``); el
resumen que publica la página sí se versiona, con la huella del archivo de perfiles del que sale. Todas las cifras las
calcula ``geovida.stagecomp``; la página solo las dibuja.

    python scripts/build_comparacion.py --perfiles results/profiles/qiu_profiles.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import stagecomp  # noqa: E402

OUT = ROOT / "portal" / "comparacion_qiu.json"


def generate(profiles_path: Path) -> dict:
    raw = profiles_path.read_bytes()
    out = stagecomp.build(json.loads(raw))
    out["fuente"]["perfiles_sha256"] = hashlib.sha256(raw).hexdigest()
    out["generado_por"] = "scripts/build_comparacion.py (geovida.stagecomp)"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--perfiles", type=Path, default=ROOT / "results" / "profiles" / "qiu_profiles.json")
    ap.add_argument("--salida", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if not a.perfiles.exists():
        print(f"falta {a.perfiles}: genérelo con scripts/build_qiu_profiles.py", file=sys.stderr)
        return 2
    data = generate(a.perfiles)
    a.salida.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{a.salida.relative_to(ROOT).as_posix()}: {data['embriones']} embriones de {data['perfiles_leidos']} perfiles")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
