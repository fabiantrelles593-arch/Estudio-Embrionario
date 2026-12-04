"""Privacidad: ningún correo personal de webmail en los textos versionados.

Decisión del autor (1 dic 2026): no se publica su correo personal; el autor es menor de edad y el repositorio es
público. Qué haría fallar la prueba: una dirección de gmail, hotmail, outlook, yahoo o icloud en cualquier archivo de
texto de docs/, src/, scripts/, tests/, portal/v2/ o de la raíz.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|googlemail|hotmail|outlook|live|yahoo|icloud)\.[a-z]{2,}", re.I)
TEXT = {".md", ".py", ".tex", ".html", ".txt", ".json", ".cff", ".csv", ".yml", ".yaml", ".toml", ".cfg", ""}
DIRS = ["docs", "src", "scripts", "tests", "portal/v2"]


def _files():
    for d in DIRS:
        for p in (ROOT / d).rglob("*"):
            if p.is_file() and p.suffix.lower() in TEXT and "egg-info" not in p.as_posix() and "__pycache__" not in p.parts:
                yield p
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix.lower() in TEXT:
            yield p


def test_no_personal_webmail_in_versioned_text():
    hits = []
    for p in _files():
        for m in PATTERN.finditer(p.read_text(encoding="utf-8", errors="ignore")):
            hits.append(f"{p.relative_to(ROOT).as_posix()}: {m.group(0)[:3]}…")
    assert not hits, hits


def test_pattern_catches_and_spares():
    assert PATTERN.search("contacto: alguien.x" + "@" + "gmail.com")   # partido para no dispararse a sí misma
    assert not PATTERN.search("doi:10.5281/zenodo.12697994 y issues de GitHub")
