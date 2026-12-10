"""geovida.headercheck y la orden ``geovida header`` (lección de H35)."""
import json

import nibabel as nib
import numpy as np

from geovida import cli, headercheck
from geovida.h35 import write_label_nrrd

LAB = np.zeros((8, 9, 10), dtype=np.int32)


def test_nrrd_like_lama_is_flagged_as_placeholder(tmp_path):
    p = tmp_path / "atlas.nrrd"
    write_label_nrrd(p, LAB, spacing_mm=(1, 1, 1), units=False)      # como E14_5_atlas_v24_40.nrrd
    r = headercheck.inspect(p, expect_um=14)
    assert r["forma"] == [8, 9, 10] and r["espaciado_cabecera"] == [1.0, 1.0, 1.0]
    assert not r["unidades_declaradas"] and r["voxel_por_defecto"] and r["direcciones_identidad"]
    assert r["esperado"]["veredicto"] == headercheck.EXPECT_UNCONFIRMABLE
    codes = {c["mensaje"] for c in r["problemas"]}
    assert any("valor por defecto" in m for m in codes) and any("sin unidades" in m for m in codes)


def test_declared_14um_is_confirmed_and_other_is_contradicted(tmp_path):
    p = tmp_path / "ok.nrrd"
    write_label_nrrd(p, LAB, spacing_mm=(0.014, 0.014, 0.014), units=True)
    r = headercheck.inspect(p, expect_um=14)
    assert r["unidades_declaradas"] and not r["voxel_por_defecto"] and r["ok"]
    assert np.allclose(r["espaciado_um"], 14.0)
    assert r["esperado"] == {"um": 14.0, "tolerancia_um": 0.7000000000000001, "veredicto": "confirmado"}
    assert headercheck.inspect(p, expect_um=28)["esperado"]["veredicto"] == headercheck.EXPECT_CONTRADICTED


def test_declared_one_mm_is_not_a_placeholder(tmp_path):
    p = tmp_path / "mm.nrrd"
    write_label_nrrd(p, LAB, spacing_mm=(1, 1, 1), units=True)
    r = headercheck.inspect(p)
    assert r["unidades_declaradas"] and not r["voxel_por_defecto"] and "esperado" not in r


def test_nifti_default_affine_is_placeholder(tmp_path):
    p = tmp_path / "x.nii.gz"
    nib.save(nib.Nifti1Image(LAB.astype(np.int16), np.eye(4)), str(p))
    r = headercheck.inspect(p)
    assert r["voxel_por_defecto"] and not r["unidades_declaradas"]


def test_unreadable_file_is_reported(tmp_path):
    p = tmp_path / "roto.nrrd"
    p.write_bytes(b"no soy un nrrd")
    r = headercheck.inspect(p)
    assert r["legible"] is False and "FormatError" in r["error"]


def test_cli_exit_codes(tmp_path, capsys):
    bad = tmp_path / "a.nrrd"
    write_label_nrrd(bad, LAB, spacing_mm=(1, 1, 1), units=False)
    good = tmp_path / "b.nrrd"
    write_label_nrrd(good, LAB, spacing_mm=(0.014, 0.014, 0.014), units=True)
    assert cli.main(["header", str(bad), "--expect-um", "14"]) == 2
    assert cli.main(["header", str(good), "--expect-um", "14"]) == 0
    assert cli.main(["header", str(bad)]) == 0                       # sin esperado: solo informa
    out = capsys.readouterr().out
    assert json.loads(out[out.rindex('{\n "archivo"'):])["voxel_por_defecto"]
