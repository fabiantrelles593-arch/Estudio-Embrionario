"""OME-Zarr 0.6 sin dependencias (geovida.omezarr) y su evaluación (bloque II)."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from geovida import omezarr

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "results/summary/omezarr_evaluacion.json"


def _vol(shape=(70, 33, 130), seed=0, dtype=np.float32):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=shape).astype(dtype)
    a[:32] = 0                                  # fragmentos vacíos: no se escriben
    return a


def test_array_round_trip_and_partial_read(tmp_path):
    a = _vol()
    rec = omezarr.write_array(tmp_path / "a", a, chunk=32)
    assert rec["fragmentos"] == 3 * 2 * 5 and rec["fragmentos_escritos"] < rec["fragmentos"]
    assert np.array_equal(omezarr.read_array(tmp_path / "a"), a)
    st = {}
    part = omezarr.read_array(tmp_path / "a", (slice(40, 41), slice(None), slice(5, 70)), stats=st)
    assert np.array_equal(part, a[40:41, :, 5:70])
    assert st["fragmentos_leidos"] == 1 * 2 * 3


def test_array_metadata_follows_zarr_v3(tmp_path):
    omezarr.write_array(tmp_path / "a", np.arange(24, dtype=np.uint16).reshape(2, 3, 4), chunk=2)
    m = json.loads((tmp_path / "a/zarr.json").read_text(encoding="utf-8"))
    assert m["zarr_format"] == 3 and m["node_type"] == "array" and m["data_type"] == "uint16"
    assert m["chunk_grid"] == {"name": "regular", "configuration": {"chunk_shape": [2, 2, 2]}}
    assert m["chunk_key_encoding"] == {"name": "default", "configuration": {"separator": "/"}}
    assert [c["name"] for c in m["codecs"]] == ["bytes", "gzip"]
    # fragmento del borde: tamaño completo, gzip RFC 1952, little-endian
    raw = gzip.decompress((tmp_path / "a/c/0/1/1").read_bytes())
    blk = np.frombuffer(raw, "<u2").reshape(2, 2, 2)
    assert blk[0, 0, 0] == 10 and blk[0, 1, 0] == 0          # (0,2,2) y relleno fuera del arreglo


def test_compact_is_lossless_only():
    assert omezarr.compact(np.array([0., 1., 2.], np.float32)).dtype == np.uint8
    assert omezarr.compact(np.array([-3., 300.], np.float32)).dtype == np.int16
    assert omezarr.compact(np.array([0., 0.5], np.float32)).dtype == np.float32
    assert omezarr.compact(np.array([0., np.nan], np.float32)).dtype == np.float32


def test_pyramid_is_stride_two_without_interpolation():
    a = _vol((150, 161, 141))
    lv = omezarr.pyramid(a, 64)
    assert [x.shape for x in lv] == [(150, 161, 141), (75, 81, 71), (38, 41, 36)]
    assert np.array_equal(lv[2], a[::4, ::4, ::4])


def test_image_with_labels_is_valid_ome_zarr_06(tmp_path):
    img = _vol((80, 40, 70))
    lab = (img > 1).astype(np.uint8)
    s = omezarr.write_image(tmp_path / "s.ome.zarr", img, [0.05, 0.05, 0.05], name="prueba",
                            labels={"m": {"array": lab, "colors": [{"label-value": 1, "rgba": [1, 2, 3, 4]}]}})
    root = tmp_path / "s.ome.zarr"
    assert omezarr.validate(root) == []
    ome = json.loads((root / "zarr.json").read_text(encoding="utf-8"))["attributes"]["ome"]
    assert ome["version"] == "0.6"
    ms = ome["multiscales"][0]
    assert [a["name"] for a in ms["coordinateSystems"][0]["axes"]] == ["i0", "i1", "i2"]
    t1 = ms["datasets"][1]["coordinateTransformations"][0]
    assert t1 == {"type": "scale", "scale": [0.1, 0.1, 0.1], "input": {"path": "1"}, "output": {"name": "fisico"}}
    lab_ome = json.loads((root / "labels/m/zarr.json").read_text(encoding="utf-8"))["attributes"]["ome"]
    assert lab_ome["image-label"]["source"] == {"image": "../../"}
    assert len(lab_ome["multiscales"][0]["datasets"]) == len(s["niveles"])
    for n in range(len(s["niveles"])):
        k = 2 ** n
        assert np.array_equal(omezarr.read_level(root, n), img[::k, ::k, ::k])
        assert np.array_equal(omezarr.read_level(root, n, "m"), lab[::k, ::k, ::k])


def test_without_spacing_there_is_no_unit(tmp_path):
    omezarr.write_image(tmp_path / "s", np.ones((5, 6, 7), np.uint8), None, name="x")
    ms = json.loads((tmp_path / "s/zarr.json").read_text(encoding="utf-8"))["attributes"]["ome"]["multiscales"][0]
    assert all("unit" not in a for a in ms["coordinateSystems"][0]["axes"])
    assert ms["coordinateSystems"][0]["name"] == "indices"


def test_refuses_to_overwrite_and_rejects_bad_labels(tmp_path):
    img = np.ones((5, 6, 7), np.uint8)
    omezarr.write_image(tmp_path / "s", img, None, name="x")
    with pytest.raises(FileExistsError):
        omezarr.write_image(tmp_path / "s", img, None, name="x")
    with pytest.raises(ValueError):
        omezarr.write_image(tmp_path / "t", img, None, name="x", labels={"f": {"array": img.astype(np.float32)}})
    with pytest.raises(ValueError):
        omezarr.write_image(tmp_path / "u", img, None, name="x", labels={"f": {"array": img[:4]}})


def test_validate_names_broken_rules(tmp_path):
    root = tmp_path / "s"
    omezarr.write_image(root, _vol((80, 40, 70)), [1, 1, 1], name="x",
                        labels={"m": {"array": np.zeros((80, 40, 70), np.uint8),
                                      "colors": [{"label-value": 1, "rgba": [0, 0, 0, 300]}]}})
    g = json.loads((root / "zarr.json").read_text(encoding="utf-8"))
    g["attributes"]["ome"]["version"] = "0.5"
    g["attributes"]["ome"]["multiscales"][0]["datasets"].reverse()
    (root / "zarr.json").write_text(json.dumps(g), encoding="utf-8")
    probs = omezarr.validate(root)
    assert any("version" in p for p in probs)
    assert any("mayor a menor" in p for p in probs)
    assert any("rgba" in p for p in probs)


def test_validate_requires_same_label_values_in_colors_and_properties(tmp_path):
    # el validador de referencia (ome-zarr-models 0.6) rechazó así una primera versión del almacén de MusMorph
    root = tmp_path / "s"
    lab = np.zeros((8, 8, 8), np.uint8)
    lab[0, 0, :2] = [1, 2]
    omezarr.write_image(root, np.ones((8, 8, 8), np.uint8), None, name="x", labels={"m": {
        "array": lab, "colors": [{"label-value": 1}, {"label-value": 2}], "properties": [{"label-value": 1}]}})
    assert any("solo en colors: [2]" in p for p in omezarr.validate(root))


# ------------------------------------------------------------------------------------- informe versionado

@pytest.fixture(scope="module")
def report():
    if not REPORT.exists():
        pytest.skip("sin informe de evaluación")
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_honest_about_scope(report):
    assert report["especificacion"]["ome_zarr"] == "0.6"
    assert "no es el validador oficial" in report["comprobacion"]
    assert report["generador"]["script"] == "scripts/evaluar_omezarr.py"
    assert len(report["especimenes"]) >= 3
    assert {e["conjunto"] for e in report["especimenes"]} == {"qiu2021", "musmorph_impc"}


def test_report_every_store_is_exact_and_valid(report):
    for e in report["especimenes"]:
        assert e["ida_y_vuelta_exacta"] is True, e["id"]
        assert e["problemas_estructurales"] == [], e["id"]
        assert len(e["etiquetas"]) >= 1
        for recs in e["etiquetas"].values():
            assert len(recs) == len(e["niveles"])
        assert e["niveles"][0]["forma"] == e["forma"]


def test_report_reference_check(report):
    for e in report["especimenes"]:
        ref = e["referencia"]
        if not ref["disponible"]:
            continue
        assert ref["zarr_lee_lo_mismo"] is True and ref["modelos_0_6_validos"] is True, e["id"]
        assert ref["errores"] == {}
        oz = ref["ome_zarr_py"]
        assert oz["formas_coinciden"] is True
        # hallazgo registrado: ome-zarr-py 0.21 no entiende coordinateSystems (0.6) y cae en t, c, z, y, x
        assert oz["entiende_coordinateSystems"] is (oz["ejes_que_entiende"] == ["i0", "i1", "i2"])


def test_report_ids_exist_in_catalogue(report):
    cat = json.loads((ROOT / "portal/bioimagen.json").read_text(encoding="utf-8"))
    by = {e["id"]: e for e in cat["especimenes"]}
    for e in report["especimenes"]:
        assert e["id"] in by
        assert e["forma"] == by[e["id"]]["forma"]
