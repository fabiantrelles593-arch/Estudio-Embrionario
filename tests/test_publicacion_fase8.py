"""Fase 8 (publicación): los manuales, la política de datos y el registro de versiones solo citan lo que existe."""
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLAT = ROOT / "docs" / "plataforma"
DOCS = {n: PLAT / f"{n}.md" for n in ("MANUAL_INSTALACION", "MANUAL_USUARIO", "MANUAL_TECNICO", "POLITICA_DE_DATOS")}
CHANGELOG = ROOT / "CHANGELOG.md"
# Fuera de git a propósito (.gitignore): los documentos los nombran, pero no tienen por qué existir aquí.
NOT_VERSIONED = ("data/", "results/bioimagen", "results/estadios", "results/omezarr", "portal/site_multi", "web/visor/dist")


def _text(p):
    return p.read_text(encoding="utf-8")


def test_the_four_documents_and_the_changelog_exist():
    for p in (*DOCS.values(), CHANGELOG):
        assert p.exists() and len(_text(p)) > 1500, p


@pytest.mark.parametrize("name", sorted(DOCS))
def test_every_repository_path_a_document_cites_exists(name):
    paths = set(re.findall(r"`((?:src|scripts|docs|tests|web|portal|results|data)/[\w./-]*[\w/])`", _text(DOCS[name])))
    missing = [p for p in sorted(paths)
               if "<" not in p and not p.startswith(NOT_VERSIONED) and not (ROOT / p.rstrip("/")).exists()]
    assert missing == [], missing


def test_every_command_of_the_installation_manual_names_a_real_script_and_real_options():
    text = _text(DOCS["MANUAL_INSTALACION"])
    cmds = re.findall(r"^python (scripts/[\w_]+\.py)([^\n#]*)", text, re.M)
    assert len(cmds) >= 5
    for script, args in cmds:
        src = _text(ROOT / script)
        for opt in re.findall(r"(--[a-z][\w-]*)", args):
            assert f'"{opt}"' in src, f"{script} no define {opt}"
    assert "python -m geovida_api.app --port 8792" in text and '"--port"' in _text(ROOT / "src/geovida_api/app.py")
    pkg = json.loads(_text(ROOT / "web/visor/package.json"))
    for s in ("check", "build", "test"):
        assert f"npm run {s}" in text or f"npm {s}" in text
        assert s in pkg["scripts"]
    assert pkg["devDependencies"]["typescript"] in text


def test_the_data_policy_states_each_dataset_licence_as_the_catalogue_does():
    text = _text(DOCS["POLITICA_DE_DATOS"])
    for c in json.loads(_text(ROOT / "portal/bioimagen.json"))["conjuntos"]:
        lic = c["licencia"].split(" (")[0]
        assert lic in text, (c["id"], lic)
    flat = re.sub(r"\s*\n>?\s*", " ", text)       # sin saltos de línea ni marcas de cita
    assert "No es un texto legal" in flat and "LEGAL_BORRADORES.md" in flat
    assert "no tiene aprobación ética institucional propia" in flat


def test_the_user_manual_explains_every_study_state_with_the_site_label():
    text = _text(DOCS["MANUAL_USUARIO"])
    for label, _desc in json.loads(_text(ROOT / "portal/estudios.json"))["estados"].values():
        assert f"| {label} |" in text, label


def test_the_user_manual_lists_every_page_of_the_site():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pm", ROOT / "scripts" / "portal_multipage.py")
    pm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pm)
    from_template = {v for v, _ in pm.views(pm.pv.TEMPLATE.read_text(encoding="utf-8"))}
    text = _text(DOCS["MANUAL_USUARIO"])
    grouped = {"motor-2d", "motor-3d", "motor-4d", "motor-5d", "motores", "topologia", "morpho-trace", "metodos",
               "reproducibilidad", "algoritmos", "biblioteca", "impacto", "fronteras", "hoja-de-ruta", "inicio"}
    missing = [v for v in sorted(from_template - grouped) if f"(`/{v}/`)" not in text]
    assert missing == [], missing


def _shallow():
    try:
        r = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True)
    except FileNotFoundError:     # sin git en el PATH no hay historial que consultar
        return True
    return r.returncode != 0 or r.stdout.strip() == "true"


def test_every_commit_the_changelog_cites_is_in_the_history():
    cited = set(re.findall(r"`([0-9a-f]{7})`", _text(CHANGELOG)))
    assert len(cited) >= 25
    if _shallow():
        pytest.skip("sin historial: clon superficial (la CI clona con profundidad 1) o sin git en el PATH")
    bad = [c for c in sorted(cited)
           if subprocess.run(["git", "cat-file", "-e", f"{c}^{{commit}}"], cwd=ROOT, capture_output=True).returncode]
    assert bad == [], bad


def test_the_changelog_keeps_version_1_0_0_and_does_not_invent_a_new_number():
    text = _text(CHANGELOG)
    assert "## [1.0.0] — 9 dic 2026" in text and "`3b19ebd`" in text
    assert "## [Sin versión]" in text
    assert not re.search(r"^## \[(?!1\.0\.0\]|Sin versión\])", text, re.M)


def test_the_package_author_is_the_one_in_citation_cff():
    """Decisión del autor (13 dic 2026): el paquete usa el mismo nombre que CITATION.cff y el sitio."""
    import tomllib
    meta = tomllib.loads(_text(ROOT / "pyproject.toml"))["project"]
    cff = _text(ROOT / "CITATION.cff")
    given = re.search(r'given-names: "([^"]+)"', cff).group(1)
    family = re.search(r'family-names: "([^"]+)"', cff).group(1)
    assert [a["name"] for a in meta["authors"]] == [f"{given} {family}"] == ["Benjamín F. Ugarte Trelles"]
