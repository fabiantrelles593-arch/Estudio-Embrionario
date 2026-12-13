"""Fase 6: comparación entre estadios con las máscaras manuales de Matula et al. 2021.

Se comprueba el catálogo versionado (``portal/estadios.json``): procedencia, avisos, coherencia con H33 y referencias
del motor. Donde existen las máscaras engrosadas (``results/estadios``, fuera de git), se comprueba además que el
motor las lee y da exactamente la referencia guardada.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pytest

from geovida import formats, h33, weblab

ROOT = Path(__file__).resolve().parents[1]
CAT = json.loads((ROOT / "portal" / "estadios.json").read_text(encoding="utf-8"))
SCAN = json.loads((ROOT / "results" / "h33" / "scan.json").read_text(encoding="utf-8"))
OUT = ROOT / "results" / "estadios"
_spec = importlib.util.spec_from_file_location("build_estadios", ROOT / "scripts" / "build_estadios.py")
be = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(be)


def test_one_row_per_matula_head_in_stage_order_and_licence():
    assert [s["id"] for s in CAT["estadios"]] == [f"matula2021-{h}" for h in h33.HEADS]
    assert [s["estadio"] for s in CAT["estadios"]] == ["E12.5", "E13.5", "E14.5", "E15.5", "E16.5", "E17.5", "E18.5"]
    assert CAT["fuente"]["licencia"] == "CC0 1.0" and CAT["fuente"]["doi"] == "10.5524/100862"
    assert "manual" in CAT["fuente"]["segmentacion"]


def test_rows_are_the_files_h33_analysed_and_keep_every_native_voxel():
    for s in CAT["estadios"]:
        head = s["id"].split("-")[1]
        assert s["sha256_original"] == SCAN["files"][f"{head}_Masks.tar.gz"]["sha256"]
        assert s["n_voxeles_nativos"] == SCAN["heads"][head]["values"]["1"]
        assert s["voxel_nativo_mm"] == SCAN["heads"][head]["voxel_mm"]
        assert s["volumen_nativo_mm3"] == pytest.approx(s["n_voxeles_nativos"] * s["voxel_nativo_mm"] ** 3, rel=1e-12)
        assert s["voxel_mm"] == pytest.approx(s["factor_engrosado"] * s["voxel_nativo_mm"], rel=1e-12)
        assert int(np.prod(s["forma"])) <= weblab.MAX_VOXELS


def test_the_common_grid_is_close_across_stages():
    v = [s["voxel_mm"] for s in CAT["estadios"]]
    assert max(v) / min(v) < 1.15, v


def test_the_caveats_say_what_the_comparison_cannot_show():
    text = " ".join(CAT["avisos"])
    for phrase in ("embrión distinto", "n = 1", "condensaciones mesenquimatosas", "anotación", "dependen de la escala",
                   "Carnegie", "no es una medida clínica"):
        assert phrase in text, phrase
    tissue = {s["estadio"]: s["tejido"] for s in CAT["estadios"]}
    assert "condensaciones" in tissue["E12.5"] and "condensaciones" in tissue["E13.5"]
    assert all("condensaciones" not in tissue[e] for e in ("E14.5", "E15.5", "E16.5", "E17.5", "E18.5"))


def test_references_are_engine_records_with_code_fingerprints():
    for s in CAT["estadios"]:
        ref = s["referencia_cpython"]
        assert re.fullmatch(r"weblab\.3d\.mascara-[0-9a-f]{16}", ref["id"])
        assert {"measure", "topology", "formats", "weblab"} <= set(ref["version"])
        m = ref["resultado"]["medidas"]
        assert m["volume"] > 0 and m["b0_26"] >= 1
        assert m["volume"] == pytest.approx(ref["resultado"]["n_voxeles"] * s["voxel_mm"] ** 3, abs=1e-6)   # el registro redondea a 6 decimales


def test_no_local_paths_in_the_published_catalogue():
    text = json.dumps(CAT, ensure_ascii=False)
    assert not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/]|\\\\|/Users/|data/external|data/private", text)


def test_the_catalogue_was_written_by_the_current_script():
    from geovida.provenance import git_blob_sha
    assert CAT["generador"]["git_blob"] == git_blob_sha((ROOT / "scripts" / "build_estadios.py").read_bytes())


def test_nrrd_writer_round_trips_through_the_engine_reader(tmp_path):
    rng = np.random.default_rng(3)
    mask = rng.random((7, 5, 9)) > 0.6
    p = tmp_path / "m.nrrd"
    p.write_bytes(be.nrrd_bytes(mask, 0.033))
    arr, spacing, meta = formats.load(p)
    assert np.array_equal(arr > 0, mask) and spacing == pytest.approx((0.033,) * 3) and meta["unit_known"]


@pytest.mark.skipif(not OUT.exists(), reason="results/estadios no está generado aquí (no se versiona)")
def test_published_masks_give_the_stored_reference():
    s = CAT["estadios"][0]
    data = (OUT / s["derivado"]["archivo"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == s["derivado"]["sha256"]
    rec = weblab.execute("3d.mascara", {}, data, "m.nrrd")["record"]
    assert rec["id"] == s["referencia_cpython"]["id"]
    assert rec["result"] == s["referencia_cpython"]["resultado"]


def test_the_page_is_wired_and_measures_only_through_the_engine():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    assert tpl.count('data-view="estadios"') == 1 and '<a href="#estadios">Comparación entre estadios</a>' in tpl
    src = (ROOT / "web" / "visor" / "src" / "estadios.ts").read_text(encoding="utf-8")
    assert 'motor.ejecutar("3d.mascara"' in src and 'crypto.subtle.digest("SHA-256"' in src
    assert "derivado_no_generado" in src
