"""Visor volumétrico 3D (GEOVIDA 2.0, criterio 4): la ficha de volúmenes, su regla de paso y su página.

Los mosaicos PNG no se versionan (son imágenes, como las tiras del visor). Lo que sí se comprueba siempre es la ficha
``portal/volumen3d.json`` frente al catálogo del visor; los archivos se comprueban donde existen.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
VISOR = ROOT / "web" / "visor"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vb = _load("build_volumen3d")
mp = _load("portal_multipage")
CAT = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
MAN = json.loads((ROOT / "portal" / "volumen3d.json").read_text(encoding="utf-8"))
FILES = ROOT / "results" / "bioimagen"


def test_the_step_is_the_view_step_times_the_smallest_integer_that_fits():
    assert vb.factor([150, 161, 141], 1) == 1
    assert vb.factor([180, 261, 281], 1) == 2
    assert vb.factor([723, 567, 486], 2) == 2           # vista 362 → 181
    assert vb.factor([1344, 1344, 1801], 6) == 2        # vista 301 → 151
    assert vb.factor([10, 10, 10], 1, max_lado=4) == 3


@pytest.mark.parametrize("forma", [(1, 3, 4), (7, 5, 6), (16, 2, 9), (150, 3, 2)])
def test_the_mosaic_keeps_every_slice_and_pads_with_zeros(forma):
    rng = np.random.default_rng(0)
    vol = rng.integers(1, 256, forma, dtype=np.uint8)
    img, cols, rows = vb.mosaic(vol)
    assert cols == math.ceil(math.sqrt(forma[0])) and rows * cols >= forma[0] > (rows - 1) * cols
    assert img.shape == (rows * forma[1], cols * forma[2])
    assert np.array_equal(vb.unmosaic(img, *forma, cols), vol)
    assert int((img == 0).sum()) == (rows * cols - forma[0]) * forma[1] * forma[2]


def test_the_manifest_covers_every_viewer_specimen_with_the_declared_rule():
    by_id = {e["id"]: e for e in CAT["especimenes"]}
    assert [e["id"] for e in MAN["especimenes"]] == [e["id"] for e in CAT["especimenes"]]
    for v in MAN["especimenes"]:
        e = by_id[v["id"]]
        m = vb.factor(e["forma"], e["paso_vista"])
        assert v["paso"] == e["paso_vista"] * m, v["id"]
        assert v["forma"] == [-(-n // v["paso"]) for n in e["forma"]], v["id"]
        assert max(v["forma"]) <= vb.MAX_LADO
        if e["espaciado_vista_mm"]:
            assert v["espaciado_mm"] == pytest.approx([x * m for x in e["espaciado_vista_mm"]])
        else:
            assert v["espaciado_mm"] is None                 # LAMA: sin escala física, sin mm
        # sin imagen descargada no hay mosaico de imagen, y nada lo sustituye
        assert (v["imagen"] is None) == (e.get("imagen") == "no_descargada"), v["id"]
        assert set(v["valores"]) <= {x["valor"] for x in e["etiquetas"]}
        assert v["valores"], v["id"]
        for f in (v["imagen"], v["etiquetas"]):
            if f:
                assert f["archivo"] == f"files/{v['id']}/vol3d_{'imagen' if f is v['imagen'] else 'etiquetas'}.png"
                assert len(f["sha256"]) == 64 and f["bytes"] > 0
                c, r = f["mosaico"]["columnas"], f["mosaico"]["filas"]
                assert c * r >= v["forma"][0] > c * (r - 1)
        assert v["comprobacion"]["coinciden"] is True and v["comprobacion"]["cortes_comparados"] > 0, v["id"]


def test_the_manifest_records_its_generator_and_the_catalogue_it_was_built_from():
    assert MAN["generador"]["blob"] == vb.bio.git_blob(ROOT / "scripts" / "build_volumen3d.py")
    assert MAN["catalogo"] == {"generado": CAT["generado"], "blob": CAT["generador"]["blob"]}
    assert "sin interpolar" in MAN["regla_paso"] and "No se mide" in MAN["aviso"]


@pytest.mark.skipif(not (FILES / "files").exists(), reason="results/bioimagen no está aquí (no se versiona)")
def test_the_mosaics_match_their_fingerprint_and_the_published_strips():
    from PIL import Image
    by_id = {e["id"]: e for e in CAT["especimenes"]}
    checked = 0
    for v in MAN["especimenes"]:
        if not (FILES / v["etiquetas"]["archivo"]).exists():
            continue
        e = by_id[v["id"]]
        m = v["paso"] // e["paso_vista"]
        vols = {}
        for tipo in ("imagen", "etiquetas"):
            f = v[tipo]
            if not f:
                continue
            data = (FILES / f["archivo"]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == f["sha256"]
            from io import BytesIO
            img = np.asarray(Image.open(BytesIO(data)))
            vols[tipo] = vb.unmosaic(img, *v["forma"], f["mosaico"]["columnas"])
        assert sorted(int(x) for x in np.unique(vols["etiquetas"]) if x) == v["valores"]
        # la misma comprobación que el script, repetida aquí sobre los archivos ya escritos
        assert vb.compare_strips(FILES, e, m, vols)["cortes_comparados"] == v["comprobacion"]["cortes_comparados"]
        checked += 1
    assert checked or pytest.skip("sin mosaicos en results/bioimagen")


def test_the_page_is_registered_and_the_renderer_reads_voxels_without_interpolation():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    assert tpl.count('data-view="volumen"') == 1 and '<a href="#volumen">Visor volumétrico 3D</a>' in tpl
    assert '<div id="volumen3d" data-catalogo="" data-volumenes="" data-base="" data-visor="">' in tpl
    assert "volumen" in [r for r, _, _ in mp.pv.PAGES]
    src = (VISOR / "src" / "volumen.ts").read_text(encoding="utf-8")
    assert "gl.NEAREST" in src and "gl.LINEAR" not in src and "texelFetch" in src
    # sin WebGL2 lo dice y deja la ficha y el enlace a los cortes; nunca dibuja otra cosa en su lugar
    assert "Este navegador no ofrece WebGL2" in src and "La ficha y los cortes del visor 2D siguen disponibles" in src
    assert "No se dibuja ninguna imagen en su lugar" in src
    assert "no una unidad física" in src and "Sin escala física declarada" in src


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if not (VISOR / "dist" / "volumen.js").exists():
        pytest.skip("web/visor/dist no está compilado aquí")
    out = tmp_path_factory.mktemp("volumen")
    mp.export(out, None)
    return out


def test_the_built_site_loads_the_module_only_on_its_page_and_declares_what_it_carries(site):
    page = (site / "volumen" / "index.html").read_text(encoding="utf-8")
    assert '<script type="module" src="../assets/visor/volumen.js"></script>' in page
    assert ('data-catalogo="../assets/bioimagen/catalogo.json" data-volumenes="../assets/volumen3d/volumen3d.json" '
            'data-base="../assets/volumen3d/" data-visor="../visor/"') in page
    for other in ("visor", "datos"):
        assert "volumen.js" not in (site / other / "index.html").read_text(encoding="utf-8")
    built = json.loads((site / "assets" / "volumen3d" / "volumen3d.json").read_text(encoding="utf-8"))
    declared = {f["archivo"]: f["sha256"] for v in MAN["especimenes"] for f in (v["imagen"], v["etiquetas"]) if f}
    pngs = sorted(p.relative_to(site / "assets" / "volumen3d").as_posix() for p in (site / "assets" / "volumen3d").rglob("*.png"))
    assert set(pngs) <= set(declared)
    for rel in pngs:
        assert hashlib.sha256((site / "assets" / "volumen3d" / rel).read_bytes()).hexdigest() == declared[rel]
    assert built["construccion"] == {"incluidos": len(pngs), "declarados": len(declared)}
    assert {k: v for k, v in built.items() if k != "construccion"} == MAN
    # los mosaicos no se mezclan con las tiras del visor (cuya carpeta solo lleva lo que declara su catálogo)
    assert not list((site / "assets" / "bioimagen").rglob("vol3d_*.png"))
    csp = (site / "_headers").read_text(encoding="utf-8")
    assert "/volumen/\n  Content-Security-Policy: default-src 'self'; script-src 'self'" in csp
