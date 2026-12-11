"""Portal V11, segunda entrega: galerías de evidencia, registro de algoritmos y centro de reproducibilidad.

Si una figura de una ficha no existiera, cambiara sin que su huella lo dijera, se atribuyera a un script que no la
genera o a un estudio que no está en el registro; si el registro de algoritmos del sitio no fuera el del código; o si
la página cargara imágenes de fuera del propio sitio, estas pruebas fallarían.
"""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)


@pytest.fixture(scope="module")
def figs():
    return pv.figures_payload()


def test_every_figure_is_a_project_file_with_its_hash_and_generating_script(figs):
    assert len(figs) >= 25
    for f in figs:
        data = (ROOT / "docs" / "figures" / f["archivo"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == f["sha256"] and len(data) == f["bytes"]
        assert f["script"] and f["archivo"].rsplit(".", 1)[0] in (ROOT / f["script"]).read_text(encoding="utf-8", errors="replace"), f["archivo"]
        for c in f["citas"]:
            assert f["archivo"] in (ROOT / c["doc"]).read_text(encoding="utf-8").splitlines()[c["linea"] - 1]


def test_figure_titles_come_from_the_generating_script(figs):
    for f in figs:
        if f["titulo"]:
            assert f["titulo"] in (ROOT / f["script"]).read_text(encoding="utf-8", errors="replace"), f["archivo"]


def test_gallery_figures_belong_to_studies_in_the_registry(figs):
    ids = {r["id"] for r in json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))["estudios"]}
    for f in figs:
        assert set(f["estudios"]) <= ids, (f["archivo"], f["estudios"])
        assert (f["grupo"] == "estudio") == bool(f["estudios"])


def test_export_copies_every_registered_figure(tmp_path, figs):
    assert pv.export_figures(tmp_path) == len(figs)
    for f in figs:
        assert (tmp_path / "figuras" / f["archivo"]).read_bytes() == (ROOT / "docs" / "figures" / f["archivo"]).read_bytes()


def test_site_algorithm_registry_is_the_generated_one():
    a = pv.algorithms_payload()
    stored = json.loads((ROOT / "docs" / "software" / "REGISTRO_ALGORITMOS.json").read_text(encoding="utf-8"))
    assert a["resumen"] == stored["resumen"]
    assert sum(len(m["e"]) for m in a["modulos"]) == stored["resumen"]["elementos_publicos"]
    assert {m["m"] for m in a["modulos"] if m["w"]} == {m["modulo"] for m in stored["modulos"] if m["en_el_navegador"]}


def test_template_has_the_new_pages_and_loads_images_only_from_the_site():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    for v in ("algoritmos", "reproducibilidad"):
        assert f'data-view="{v}"' in tpl and f'<a href="#{v}">' in tpl and f"inits.{v} = function" in tpl
    assert 'const FIG_URL = (window.GEO_BASE || "./") + "figuras/";' in tpl
    assert "im.src = FIG_URL + a.dataset.img" in tpl and not re.search(r"\.src\s*=\s*[\"'`]https?:", tpl)
    assert "108 de 108" not in tpl   # cifra de paridad antigua


def test_early_models_are_regenerated_from_the_script_and_labelled_conceptual():
    spec = importlib.util.spec_from_file_location("build_early_models", ROOT / "scripts" / "build_early_models.py")
    bm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bm)
    built = json.loads(json.dumps(bm.build(), ensure_ascii=False))
    stored = json.loads((ROOT / "portal" / "models" / "early_conceptual.json").read_text(encoding="utf-8"))
    # caras, colores y textos idénticos; vértices iguales salvo el último decimal del redondeo a 4 cifras, que puede
    # cambiar entre plataformas por una diferencia de un bit en la normalización (numpy/BLAS distintos)
    for mb, ms in zip(built["models"], stored["models"], strict=True):
        assert {k: v for k, v in mb.items() if k != "v"} == {k: v for k, v in ms.items() if k != "v"}, mb["id"]
        import numpy as np
        assert len(mb["v"]) == len(ms["v"]) and np.max(np.abs(np.array(mb["v"]) - np.array(ms["v"]))) <= 2e-4, mb["id"]
    assert {k: v for k, v in built.items() if k != "models"} == {k: v for k, v in stored.items() if k != "models"}
    assert stored["tipo"] == "Modelo conceptual procedimental" and {m["stage"] for m in stored["models"]} == {1, 2, 3}
    for m in stored["models"]:
        assert len(m["c"]) * 3 == len(m["f"]) and max(m["f"]) < len(m["v"]) // 3
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    assert "Modelo conceptual procedimental" in tpl and "No es una reconstrucción de datos ni una medida" in tpl


def _activos():
    spec = importlib.util.spec_from_file_location("activos_registro", ROOT / "scripts" / "activos_registro.py")
    ar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ar)
    return ar


def test_asset_registry_is_current_and_every_asset_has_licence_and_nature():
    ar = _activos()
    built = json.loads(json.dumps(ar.build(), ensure_ascii=False))
    stored = json.loads((ROOT / "docs" / "software" / "REGISTRO_ACTIVOS.json").read_text(encoding="utf-8"))
    assert built == stored, "regenere con: python scripts/activos_registro.py"
    clases = {a["clase"] for a in stored["activos"]}
    assert {"Figura", "Código del motor", "Modelo 3D de terceros", "Modelo 3D conceptual"} <= clases
    for a in stored["activos"]:
        assert a["licencia"] and a["naturaleza"], a["id"]
        if a["clase"] == "Modelo 3D conceptual":
            assert "no es una reconstrucción de datos" in a["naturaleza"]
        if a["clase"] == "Modelo 3D de terceros":
            assert a["origen"].startswith("https://3d.nih.gov/") and "CC BY" in a["licencia"]


def test_asset_check_finds_a_missing_image_and_a_changed_figure(tmp_path):
    ar = _activos()
    reg = ar.build()
    fig = next(a for a in reg["activos"] if a["clase"] == "Figura")
    (tmp_path / "figuras").mkdir()
    (tmp_path / fig["ruta"]).write_bytes(b"no es la figura")
    (tmp_path / "index.html").write_text('<img src="figuras/falta.png" alt=""><a href="/otra/">x</a>'
                                         '<script src="https://evil.example/x.js"></script>', encoding="utf-8")
    bad = ar.check(tmp_path, reg)
    assert any("falta.png" in b for b in bad) and any("/otra/" in b for b in bad)
    assert any(fig["id"] in b and "huella" in b for b in bad)
    assert any("evil.example" in b for b in bad)
