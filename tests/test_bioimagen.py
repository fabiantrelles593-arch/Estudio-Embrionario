"""Catálogo de bioimágenes (fase 3): la ficha versionada cumple las reglas de licencia, procedencia y honestidad.

La ficha ``portal/bioimagen.json`` se comprueba siempre. Las huellas de las imágenes derivadas solo se comprueban
donde existe ``results/bioimagen`` (no se versiona: son imágenes).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "portal/bioimagen.json"
OUT = ROOT / "results/bioimagen"
CAT = json.loads(MANIFEST.read_text(encoding="utf-8"))
SPECIMENS = CAT["especimenes"]
PUBLISHABLE = {"qiu2021": {"CC BY"}, "musmorph_impc": {"CC BY 4.0"}, "matula2021": {"CC0 1.0"}, "lama_e145": {"CC BY 4.0"}}
LABELS_ONLY = {"matula2021", "lama_e145"}
NEVER = {"musmorph_atlas", "memos_pesos", "mcfb", "acouslic"}


def _script():
    spec = importlib.util.spec_from_file_location("build_bioimagen", ROOT / "scripts/build_bioimagen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_catalogue_dataset_has_an_explicit_viewer_state():
    ids = {c["id"] for c in json.loads((ROOT / "portal/catalogo.json").read_text(encoding="utf-8"))["conjuntos"]}
    states = {c["id"]: c["estado_visor"] for c in CAT["conjuntos"]}
    assert set(states) == ids, "ningún conjunto puede desaparecer en silencio del catálogo"
    assert set(states.values()) <= set(CAT["estados"])
    for d in NEVER:
        assert states[d] == "restringido"


def test_only_openly_licensed_animal_datasets_have_derivatives():
    assert SPECIMENS
    for s in SPECIMENS:
        assert s["conjunto"] in PUBLISHABLE, s["id"]
        assert s["licencia"] in PUBLISHABLE[s["conjunto"]]
        assert s["atribucion"] and s["doi"]
        assert s["especie"] == "Mus musculus"
        assert s["conjunto"] not in NEVER


def test_no_physical_storage_paths_are_published():
    text = MANIFEST.read_text(encoding="utf-8")
    assert not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/]|\\\\|/Users/|data/external|data/private", text)
    for s in SPECIMENS:
        for o in s["original"]:
            assert "/" not in o["archivo"] and "\\" not in o["archivo"]
            assert re.fullmatch(r"[0-9a-f]{64}", o["sha256"]) and o["bytes"] > 0


def test_every_derivative_is_fingerprinted_and_located_under_its_specimen():
    for s in SPECIMENS:
        kinds = {(d["eje"], d["tipo"]) for d in s["derivados"]}
        types = ("etiquetas",) if s.get("imagen") == "no_descargada" else ("imagen", "etiquetas")
        # el volumen completo de bits (perfil 3D) solo acompaña a las fichas que declaran perfil_3d
        extra = {(0, "volumen_bits")} if s.get("perfil_3d") else set()
        assert kinds == {(a, t) for a in range(3) for t in types} | extra
        for d in s["derivados"]:
            assert d["archivo"] == f"files/{s['id']}/eje{d['eje']}_{d['tipo']}.png"
            assert re.fullmatch(r"[0-9a-f]{64}", d["sha256"]) and d["bytes"] > 0
            assert len(d["indice_original"]) == d["cortes"] >= 2
            assert d["indice_original"] == sorted(set(d["indice_original"]))


def test_physical_spacing_and_its_source_are_declared():
    for s in SPECIMENS:
        assert s["espaciado_origen"]
        if s["conjunto"] == "lama_e145":
            # D-1 (H35): la cabecera no declara el vóxel; los 14 µm de Zenodo no se usan como escala
            assert s["espaciado_mm"] is None and s["espaciado_vista_mm"] is None and "D-1" in s["espaciado_origen"]
            continue
        assert all(x > 0 for x in s["espaciado_mm"])
        assert s["espaciado_vista_mm"] == pytest.approx([x * s["paso_vista"] for x in s["espaciado_mm"]])
        if s["conjunto"] == "qiu2021":
            assert "artículo" in s["espaciado_origen"], "la cabecera de Qiu no declara la unidad"


def test_segmentations_say_whether_they_are_manual_or_propagated():
    for s in SPECIMENS:
        origins = {e["origen"] for e in s["etiquetas"]}
        expected = {"qiu2021": "manual", "matula2021": "manual", "musmorph_impc": "propagada", "lama_e145": "atlas"}
        assert origins == {expected[s["conjunto"]]}
        if s["conjunto"] == "lama_e145":
            assert s["muestra"] == "atlas_poblacion" and "no es un embrión concreto" in s["estadio_nota"]
            assert all("no es una anotación de un espécimen" in e["nota"] for e in s["etiquetas"])
        if s["conjunto"] == "musmorph_impc":
            assert all("no es una anotación experta" in e["nota"] for e in s["etiquetas"])
            assert s["recuperacion_etiquetas"]["regla"] == "nearest"


def test_landmarks_are_propagated_and_overlaid_only_when_aligned():
    for s in SPECIMENS:
        lm = s["landmarks"]
        if s["conjunto"] != "musmorph_impc":
            assert lm is None
            continue
        assert lm["origen"] == "propagados" and "No fueron colocados por un especialista" in lm["nota"]
        a = lm["alineacion"]
        assert a["cumple"] == (a["fraccion"] >= 0.95) == lm["superponer"]
        assert (lm["vista_ijk"] is not None) == lm["superponer"]
        if lm["superponer"]:
            assert len(lm["vista_ijk"]) == lm["n"]


def test_h36_lists_fifteen_embryos_and_no_images():
    rows = CAT["registros_h36"]
    assert [r["id"] for r in rows] == [f"slice2-DS{k:04d}" for k in range(2, 17)]
    for r in rows:
        assert r["especie"] == "Tribolium castaneum" and r["unidad"] == "embrión"
        assert r["imagen"] == "no_descargada" and "derivados" not in r
        assert r["doi"].startswith("10.5281/zenodo.")
    assert not any(s["conjunto"] == "slice2" for s in SPECIMENS)


def test_manifest_was_generated_by_the_current_builder():
    mod = _script()
    assert CAT["generador"]["blob"] == mod.git_blob(ROOT / "scripts/build_bioimagen.py")


def test_slice_positions_stay_inside_the_labelled_box():
    mod = _script()
    lab = np.zeros((40, 30, 20), np.uint8)
    lab[10:21, 5:25, 2:18] = 1
    pos = mod.slice_positions(lab, 0, n=16)
    assert pos[0] == 10 and pos[-1] == 20 and pos == sorted(set(pos))
    assert mod.slice_positions(np.zeros((5, 5, 5), np.uint8), 1, n=3) == [0, 2, 4]


def test_window_and_strip_do_not_invent_values():
    mod = _script()
    vol = np.arange(4 * 3 * 2, dtype=np.float32).reshape(4, 3, 2)
    lo, hi = mod.window(vol, (0, 100))
    assert (lo, hi) == (0.0, 23.0)
    u8 = mod.to_uint8(vol, lo, hi)
    assert u8.min() == 0 and u8.max() == 255
    s = mod.strip(vol, 0, [1, 3])
    assert s.shape == (6, 2) and np.array_equal(s[:3], vol[1]) and np.array_equal(s[3:], vol[3])


@pytest.mark.skipif(not OUT.exists(), reason="results/bioimagen no está generado aquí (no se versiona)")
def test_local_derivatives_match_their_fingerprints():
    for s in SPECIMENS:
        for d in s["derivados"]:
            data = (OUT / d["archivo"]).read_bytes()
            assert len(data) == d["bytes"] and hashlib.sha256(data).hexdigest() == d["sha256"]


def test_label_only_datasets_show_no_image_and_say_so():
    """Matula y LAMA solo tienen etiquetas: sin tira de imagen, sin ventana y con el estado «no_descargada»."""
    rows = [s for s in SPECIMENS if s["conjunto"] in LABELS_ONLY]
    assert [s["estadio"] for s in rows if s["conjunto"] == "matula2021"] == [
        "E12.5", "E13.5", "E14.5", "E15.5", "E16.5", "E17.5", "E18.5"]
    assert sum(s["conjunto"] == "lama_e145" for s in rows) == 1
    for s in rows:
        assert s["imagen"] == "no_descargada" and s["ventana"] is None
        assert all(d["tipo"] == "etiquetas" for d in s["derivados"])
    for s in SPECIMENS:
        if s["conjunto"] not in LABELS_ONLY:
            assert "imagen" not in s and s["ventana"] is not None


def test_matula_specimens_are_the_files_h33_analysed():
    scan = json.loads((ROOT / "results/h33/scan.json").read_text(encoding="utf-8"))
    for s in SPECIMENS:
        if s["conjunto"] != "matula2021":
            continue
        head = s["id"].split("-")[1]
        tar = s["original"][0]
        assert tar["archivo"] == f"{head}_Masks.tar.gz" and tar["sha256"] == scan["files"][tar["archivo"]]["sha256"]
        h = scan["heads"][head]
        assert s["forma"] == [h["n_slices"], *h["slice_shape"]]
        assert s["espaciado_vista_mm"][0] == pytest.approx(s["espaciado_mm"][0] * s["paso_vista"])
