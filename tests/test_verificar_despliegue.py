"""scripts/verificar_despliegue.py: pasa con el sitio recién construido y encuentra cada fallo que debe impedir un
despliegue (fase 8 del prompt maestro de reingeniería)."""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vd = _load("verificar_despliegue")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    if not (ROOT / "web" / "visor" / "dist" / "visor.js").exists():
        pytest.skip("web/visor/dist no está compilado aquí")
    out = tmp_path_factory.mktemp("despliegue") / "sitio"
    _load("portal_multipage").export(out, "https://geovida.netlify.app/")   # como en el despliegue real
    return out


@pytest.fixture
def site(built, tmp_path):
    copy = tmp_path / "sitio"
    shutil.copytree(built, copy)
    return copy


def test_a_fresh_build_passes(built):
    rep = vd.check(built)
    assert rep["ok"], rep["fallos"]
    assert rep["paginas"] >= 20 and rep["paridad"]["fuera_de_ok_o_abstiene"] == []
    assert rep["bioimagen"]["especimenes"] == 21


def test_complete_mode_demands_every_declared_derivative(built):
    rep = vd.check(built, complete=True)
    if rep["bioimagen"]["presentes"] == rep["bioimagen"]["declarados"]:
        assert rep["ok"], rep["fallos"]
    else:   # la CI construye sin los derivados, que no se versionan
        assert any(f.startswith("bioimagen: falta") for f in rep["fallos"])


def test_a_derivative_without_its_fingerprint_is_caught(site):
    cat = json.loads((site / "assets/bioimagen/catalogo.json").read_text(encoding="utf-8"))
    d = cat["especimenes"][0]["derivados"][0]
    f = site / "assets/bioimagen" / d["archivo"]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"no es la tira")
    rep = vd.check(site)
    assert not rep["ok"] and any("no tiene la huella de su ficha" in x for x in rep["fallos"])


def test_a_page_without_csp_is_caught(site):
    text = (site / "_headers").read_text(encoding="utf-8")
    (site / "_headers").write_text(text.replace("/visor/\n", "/visor-retirado/\n", 1), encoding="utf-8")
    rep = vd.check(site)
    assert any(x.startswith("visor/index.html: sin CSP") for x in rep["fallos"]), rep["fallos"]


def test_a_missing_global_header_is_caught(site):
    text = (site / "_headers").read_text(encoding="utf-8")
    (site / "_headers").write_text(text.replace("  X-Frame-Options: DENY\n", "", 1), encoding="utf-8")
    rep = vd.check(site)
    assert any("x-frame-options" in x for x in rep["fallos"]), rep["fallos"]


def test_a_stale_viewer_module_is_caught(site):
    (site / "assets/visor/visor.js").write_text("// otra versión\n", encoding="utf-8")
    rep = vd.check(site)
    assert "assets/visor/visor.js no es el compilado en web/visor" in rep["fallos"]


def test_an_engine_file_the_browser_would_refuse_is_caught(site):
    """El worker hashea los bytes servidos tal cual: un CRLF cambia la huella aunque git la normalice."""
    f = site / "engine/geovida/weblab.py"
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
    rep = vd.check(site)
    assert any("el navegador rechazaría ['weblab.py']" in x for x in rep["fallos"]), rep["fallos"]


def test_a_broken_parity_case_is_caught(site):
    p = site / "engine/paridad.json"
    par = json.loads(p.read_text(encoding="utf-8"))
    par["casos"][0]["estado"] = "difiere"
    p.write_text(json.dumps(par), encoding="utf-8")
    rep = vd.check(site)
    assert any(x.startswith("engine/paridad.json: casos sin paridad") for x in rep["fallos"])


@pytest.mark.parametrize("leak,reason", [
    ("C:" + "\\\\Users\\\\alguien\\\\datos", "contiene una ruta local"),
    ("/home/" + "alguien/datos", "contiene una ruta local"),
    ("escriba a alguien.x" + "@" + "gmail.com", "contiene un correo no permitido"),
])
def test_local_paths_and_personal_emails_are_caught(site, leak, reason):
    p = site / "acerca" / "index.html"
    p.write_text(p.read_text(encoding="utf-8") + f"<!-- {leak} -->", encoding="utf-8")
    rep = vd.check(site)
    assert f"acerca/index.html: {reason}" in rep["fallos"], rep["fallos"]


def test_the_project_address_and_the_words_desarrollo_embrionario_are_allowed(site):
    p = site / "acerca" / "index.html"
    p.write_text(p.read_text(encoding="utf-8") + "<p>Desarrollo embrionario humano · exilyungeovida" + "@" +
                 "gmail.com</p>", encoding="utf-8")
    assert vd.check(site)["ok"]
