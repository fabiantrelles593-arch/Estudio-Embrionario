"""Visor de bioimágenes (fase 4): módulo TypeScript propio y su integración en el sitio estático.

Necesita el módulo compilado (``web/visor/dist``, «npm ci && npm run build» en web/visor); la CI lo compila antes de
las pruebas. Las imágenes derivadas no se versionan: con ellas o sin ellas, el sitio debe declarar cuáles lleva.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VISOR = ROOT / "web" / "visor"
_spec = importlib.util.spec_from_file_location("portal_multipage", ROOT / "scripts" / "portal_multipage.py")
mp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mp)
CAT = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
NEEDS_DIST = pytest.mark.skipif(not (VISOR / "dist" / "visor.js").exists(),
                                reason="web/visor/dist no está compilado aquí")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if not (VISOR / "dist" / "visor.js").exists():
        pytest.skip("web/visor/dist no está compilado aquí")
    out = tmp_path_factory.mktemp("visor")
    mp.export(out, None)
    return out


def test_the_module_is_typescript_with_a_pinned_compiler_and_strict_types():
    pkg = json.loads((VISOR / "package.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", pkg["devDependencies"]["typescript"]), "versión exacta, sin rangos"
    assert not pkg.get("dependencies"), "el visor no carga bibliotecas externas"
    lock = json.loads((VISOR / "package-lock.json").read_text(encoding="utf-8"))
    assert lock["packages"]["node_modules/typescript"]["version"] == pkg["devDependencies"]["typescript"]
    cfg = json.loads((VISOR / "tsconfig.json").read_text(encoding="utf-8"))["compilerOptions"]
    assert cfg["strict"] is True and cfg["outDir"] == "dist"
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "web/visor/node_modules/" in ignored and "web/visor/dist/" in ignored
    assert {p.name for p in (VISOR / "src").glob("*.ts")} == {"visor.ts", "geometria.ts", "tipos.ts", "motor.ts", "motor.worker.ts", "dom.ts", "estadios.ts", "inventario.ts", "morfogenesis.ts", "comparacion.ts", "fiabilidad.ts", "multiescala.ts", "planificador.ts", "red.ts", "volgeom.ts", "volumen.ts"}


def test_the_viewer_does_not_compute_biology_in_javascript():
    """La regla da distancias con el espaciado de la ficha; el visor no reimplementa medidas del motor."""
    src = "\n".join(p.read_text(encoding="utf-8") for p in (VISOR / "src").glob("*.ts"))
    # El laboratorio 3 nombra los segmentadores del motor en un desplegable; eso no los implementa. Se quitan esas
    # dos opciones exactas y la regla sigue cazando cualquier otra mención (una función, un umbral calculado aquí).
    opts = ('el("option", { value: "otsu" }, "Otsu")',
            'el("option", { value: "smoothed_otsu" }, "Otsu tras suavizado gaussiano")')
    assert all(src.count(o) == 1 for o in opts)
    scan = src
    for o in opts:
        scan = scan.replace(o, "")
    # El perfil 3D lee del registro del motor los campos betti_26_6 y betti_6_26 y los muestra; no los calcula.
    scan = re.sub(r"\bbetti_(?:26_6|6_26)\b", "", scan)
    for word in ("betti", "euler", "marching", "otsu", "threshold", "diagnos", "cribado"):
        assert word not in scan.lower(), word
    assert "no es una medida anatómica validada" in src
    assert "crypto.subtle.digest(\"SHA-256\"" in src


def test_label_only_sets_get_no_substitute_image_and_no_scale_without_a_declared_voxel():
    """Matula y LAMA: sin imagen se pinta un fondo neutro, no otra imagen; sin vóxel declarado no hay mm, regla ni
    medida del motor."""
    src = (VISOR / "src" / "visor.ts").read_text(encoding="utf-8")
    assert 'const di = esp.imagen ? null : der("imagen");' in src
    assert "dibuja nada en su lugar" in src
    # sin etiquetas en el corte el selector queda con valor "" (opción «Ninguna etiqueta en este corte»)
    assert "bMedir.disabled = !st.tira || !e || !selEtq.value || !e.espaciado_vista_mm || rechazada;" in src
    assert 'selEtq.append(el("option", { value: "" }, "Ninguna etiqueta en este corte"));' in src
    assert "bRegla.disabled = !e.espaciado_vista_mm;" in src
    assert "sin escala física declarada" in src
    assert "Atlas promedio de población: no es un espécimen" in src


def test_the_worker_refuses_to_run_with_missing_pyodide_packages():
    """Un corte de red durante loadPackage no lanza error en Pyodide: el worker comprueba los paquetes cargados."""
    src = (VISOR / "src" / "motor.worker.ts").read_text(encoding="utf-8")
    assert "Object.keys(p.loadedPackages)" in src and "cargados.has(n.toLowerCase())" in src and "paquete_no_cargado" in src


def test_the_viewer_page_is_registered_and_linked():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    assert tpl.count('data-view="visor"') == 1 and '<a href="#visor">Visor de bioimágenes</a>' in tpl
    assert '<div id="bioviewer" data-catalogo="" data-base="">' in tpl
    assert "visor" in [r for r, _, _ in mp.pv.PAGES]


@NEEDS_DIST
def test_only_the_viewer_page_loads_the_module(site):
    page = (site / "visor" / "index.html").read_text(encoding="utf-8")
    assert '<script type="module" src="../assets/visor/visor.js"></script>' in page
    assert '<link rel="stylesheet" href="../assets/visor/visor.css">' in page
    assert 'data-catalogo="../assets/bioimagen/catalogo.json" data-base="../assets/bioimagen/"' in page
    for other in ("datos", "laboratorio"):
        assert "assets/visor/" not in (site / other / "index.html").read_text(encoding="utf-8")
    for f in ("visor.js", "geometria.js", "visor.css"):
        assert (site / "assets" / "visor" / f).stat().st_size > 0
    csp = (site / "_headers").read_text(encoding="utf-8")
    assert "/visor/\n  Content-Security-Policy: default-src 'self'; script-src 'self'" in csp


@NEEDS_DIST
def test_the_built_site_carries_only_declared_fingerprinted_derivatives(site):
    built = json.loads((site / "assets" / "bioimagen" / "catalogo.json").read_text(encoding="utf-8"))
    declared = {d["archivo"]: d["sha256"] for e in CAT["especimenes"] for d in e["derivados"]}
    pngs = sorted(p.relative_to(site / "assets" / "bioimagen").as_posix()
                  for p in (site / "assets" / "bioimagen").rglob("*.png"))
    assert set(pngs) <= set(declared)
    for rel in pngs:
        assert hashlib.sha256((site / "assets" / "bioimagen" / rel).read_bytes()).hexdigest() == declared[rel]
    assert built["construccion"] == {"derivados_incluidos": len(pngs), "derivados_declarados": len(declared)}
    assert {k: v for k, v in built.items() if k != "construccion"} == CAT
    restricted = ("musmorph_atlas", "memos", "mcfb", "acouslic", "private")
    assert not any(r in p for p in pngs for r in restricted)


def test_the_build_refuses_to_run_without_the_compiled_module(tmp_path, monkeypatch):
    monkeypatch.setattr(mp, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="web/visor/dist/visor.js"):
        mp.export_viewer(tmp_path / "out")


def test_the_engine_worker_refuses_altered_code_and_computes_nothing_itself():
    src = (VISOR / "src" / "motor.worker.ts").read_text(encoding="utf-8")
    assert "if (malos.length) throw" in src and "git_blob_sha" in src
    assert "weblab.execute" in src and src.count(".runPython(") == 2
    cli = (VISOR / "src" / "motor.ts").read_text(encoding="utf-8")
    assert "new Blob([src]" in cli, "worker blob: que hereda la CSP de la página, como el laboratorio"
    vis = (VISOR / "src" / "visor.ts").read_text(encoding="utf-8")
    assert 'motor.ejecutar("2d.corte"' in vis and "no una anotación experta" in vis


@NEEDS_DIST
def test_the_built_site_publishes_the_worker_and_the_slice_operation(site):
    assert (site / "assets" / "visor" / "motor.worker.js").stat().st_size > 0
    man = json.loads((site / "engine" / "manifest.json").read_text(encoding="utf-8"))
    assert "2d.corte" in man["operaciones"]
    par = json.loads((site / "engine" / "paridad.json").read_text(encoding="utf-8"))
    assert [c["estado"] for c in par["casos"] if c["op"] == "2d.corte"] == ["ok", "ok"]
