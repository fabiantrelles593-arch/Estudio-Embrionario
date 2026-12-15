"""Accesibilidad del sitio público que se puede comprobar sin navegador (la parte con navegador está en
tests/test_portal_e2e.py).

- Cada página es un documento HTML estándar con el idioma declarado. Sin <!doctype> el navegador entra en modo de
  compatibilidad (quirks), y sin lang los lectores de pantalla leen el español con reglas de otro idioma.
- El Markdown de los documentos convierte los bloques de código en <pre>: antes, un comentario de shell («# …»)
  salía como un título de primer nivel.
- Los colores de texto de la plantilla alcanzan el contraste 4,5:1 de WCAG 2.1 AA sobre todos los fondos, en los
  dos temas.

No sustituye una revisión con lectores de pantalla ni con personas que los usan."""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mp = _load("portal_multipage")
TEMPLATE = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("a11y")
    mp.export(out, None)
    return out


def test_every_page_is_a_standard_html_document_in_spanish(site):
    pages = sorted(site.rglob("index.html"))
    assert len(pages) == 32   # + /inventario/ (bloque II), /morfogenesis/ (lab. 5), /comparacion/ (lab. 4), /multiescala/ (lab. 6), /volumen/ (criterio 4) y /planificador/ (bloque VIII)
    for p in pages:
        assert p.read_text(encoding="utf-8").startswith('<!doctype html>\n<html lang="es">\n'), p


def test_every_page_has_a_skip_link_to_the_main_content(site):
    for p in site.rglob("index.html"):
        s = p.read_text(encoding="utf-8")
        assert '<a class="skip" href="#main">' in s and '<main id="main">' in s, p


def test_markdown_code_blocks_stay_code_and_headings_drop_one_level():
    md = "# Título\n\nTexto.\n\n```bash\n# un comentario, no un título\npython x.py <a>\n```\n\n## Sección\n"
    out = mp.pv.md_block(md)
    assert "<h2>Título</h2>" in out and "<h3>Sección</h3>" in out
    assert "<h1>" not in out
    assert "<pre><code># un comentario, no un título\npython x.py &lt;a&gt;</code></pre>" in out
    assert "```" not in out
    assert "<h1>Título</h1>" in mp.pv.md_block(md, shift=0)     # el texto legal no tiene cabecera propia


def test_the_reproduction_manual_renders_its_commands_as_code():
    out = mp.pv.md_block((ROOT / "docs" / "REPRODUCCION.md").read_text(encoding="utf-8"))
    assert out.count("<pre><code>") >= 10
    assert "<h1>" not in out and "```" not in out


def _tokens(block: str) -> dict:
    return dict(re.findall(r"--([a-z]+):(#[0-9a-f]{6})", block))


def _themes():
    light = re.search(r":root\[data-theme=\"light\"\]\{(.*?)\}", TEMPLATE, re.S).group(1)
    dark = re.search(r":root\[data-theme=\"dark\"\]\{(.*?)\}", TEMPLATE, re.S).group(1)
    return {"claro": _tokens(light), "oscuro": _tokens(dark)}


def _contrast(a: str, b: str) -> float:
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


@pytest.mark.parametrize("theme", ["claro", "oscuro"])
def test_text_colours_reach_wcag_aa_on_every_background(theme):
    t = _themes()[theme]
    texts = ["paper", "mineral", "signal", "lumen", "violet", "ok", "warn", "bad"]
    backgrounds = ["void", "deep", "panel", "raise"]
    low = [(f, b, round(_contrast(t[f], t[b]), 2)) for f in texts for b in backgrounds if _contrast(t[f], t[b]) < 4.5]
    assert not low, low


def test_the_light_theme_is_the_same_with_or_without_the_toggle():
    media = re.search(r"@media \(prefers-color-scheme: light\)\{:root:not\(\[data-theme=\"dark\"\]\)\{(.*?)\}\}", TEMPLATE, re.S).group(1)
    assert _tokens(media) == _themes()["claro"]


def test_primary_buttons_keep_aa_contrast():
    # .btn.primary pinta el texto con --void sobre --signal
    for theme, t in _themes().items():
        assert _contrast(t["void"], t["signal"]) >= 4.5, theme
