"""Lectores NRRD y MetaImage (geovida.formats), contrastados con SimpleITK como referencia independiente."""
import gzip

import numpy as np
import pytest

from geovida import calibcheck, formats, realdata

sitk = pytest.importorskip("SimpleITK")

SPACING = (0.05, 0.08, 0.12)
ORIGIN = (1.5, -2.0, 3.25)
DIRECTION = (0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0)   # rotación de 90° en el plano (no identidad)


def volume(dtype):
    rng = np.random.default_rng(0)
    zyx = (rng.random((7, 9, 11)) * 200).astype(dtype)            # SimpleITK usa [z, y, x]
    return zyx


def write(tmp_path, name, zyx, compress=False):
    img = sitk.GetImageFromArray(zyx)
    img.SetSpacing(SPACING)
    img.SetOrigin(ORIGIN)
    img.SetDirection(DIRECTION)
    p = tmp_path / name
    sitk.WriteImage(img, str(p), useCompression=compress)
    return p, img


@pytest.mark.parametrize("name", ["v.nrrd", "v.mha", "v.mhd", "v.nhdr"])
@pytest.mark.parametrize("dtype", [np.uint8, np.int16, np.float32])
@pytest.mark.parametrize("compress", [False, True])
def test_matches_simpleitk_voxels_spacing_origin_direction(tmp_path, name, dtype, compress):
    zyx = volume(dtype)
    p, img = write(tmp_path, name, zyx, compress)
    arr, spacing, meta = formats.load(p)
    np.testing.assert_allclose(arr, zyx.transpose(2, 1, 0).astype(np.float32))       # [i, j, k] = [x, y, z]
    np.testing.assert_allclose(spacing, SPACING, rtol=1e-6)
    aff = np.array(meta["affine"])
    ref = np.eye(4)
    ref[:3, :3] = np.array(img.GetDirection()).reshape(3, 3) @ np.diag(img.GetSpacing())
    ref[:3, 3] = img.GetOrigin()
    np.testing.assert_allclose(aff, ref, atol=1e-6)
    # índice → mundo coincide con SimpleITK en un vóxel cualquiera
    idx = (3, 5, 2)
    np.testing.assert_allclose((aff @ np.array([*idx, 1.0]))[:3], img.TransformIndexToPhysicalPoint(idx), atol=1e-6)


def test_metaimage_never_claims_units(tmp_path):
    p, _ = write(tmp_path, "v.mha", volume(np.uint8))
    _, _, meta = formats.load(p)
    assert meta["unit_known"] is False
    assert calibcheck.read_header(p)[2] is False


def nrrd_bytes(units=None, encoding="raw", sizes=(4, 3, 2), extra=""):
    data = np.arange(np.prod(sizes), dtype="<i2").tobytes()
    if encoding == "gzip":
        data = gzip.compress(data)
    head = ("NRRD0004\ntype: short\ndimension: 3\n"
            f"sizes: {' '.join(map(str, sizes))}\nencoding: {encoding}\nendian: little\n"
            "space: left-posterior-superior\nspace directions: (50,0,0) (0,50,0) (0,0,100)\nspace origin: (0,0,0)\n")
    if units:
        head += f"space units: {units}\n"
    return (head + extra + "\n").encode() + data


def test_nrrd_micrometres_are_converted_to_mm(tmp_path):
    p = tmp_path / "um.nrrd"
    p.write_bytes(nrrd_bytes('"um" "um" "um"'))
    arr, spacing, meta = formats.load(p)
    assert spacing == pytest.approx((0.05, 0.05, 0.1)) and meta["unit_known"] is True
    assert arr[1, 0, 0] == 1 and arr[0, 1, 0] == 4 and arr[0, 0, 1] == 12     # primer eje el más rápido


def test_nrrd_without_units_is_flagged_and_gzip_works(tmp_path):
    p = tmp_path / "nounits.nrrd"
    p.write_bytes(nrrd_bytes(encoding="gzip"))
    _, _, meta = formats.load(p)
    assert meta["unit_known"] is False and calibcheck.read_header(p)[2] is False


@pytest.mark.parametrize("payload,match", [
    (nrrd_bytes(encoding="bzip2"), "codificación"),
    (nrrd_bytes(units='"mm" "um" "mm"'), "unidades"),
    (nrrd_bytes(sizes=(4, 3, 2, 2)), "3D"),
    (b"NOTNRRD\n\n", "firma"),
])
def test_bad_nrrd_is_rejected_with_a_clear_error(tmp_path, payload, match):
    p = tmp_path / "bad.nrrd"
    p.write_bytes(payload)
    with pytest.raises(formats.FormatError, match=match):
        formats.load(p)


def test_truncated_data_is_rejected(tmp_path):
    p = tmp_path / "trunc.nrrd"
    p.write_bytes(nrrd_bytes()[:-10])
    with pytest.raises(formats.FormatError, match="incompletos"):
        formats.load(p)


def test_detached_data_outside_header_folder_is_refused(tmp_path):
    p = tmp_path / "v.mhd"
    p.write_text("NDims = 3\nDimSize = 2 2 2\nElementType = MET_UCHAR\nElementSpacing = 1 1 1\n"
                 "ElementDataFile = ../secreto.raw\n", encoding="ascii")
    with pytest.raises(formats.FormatError, match="fuera de la carpeta"):
        formats.load(p)


def test_realdata_load_pair_works_with_nrrd_and_catches_mismatch(tmp_path):
    zyx = volume(np.uint8)
    img_p, _ = write(tmp_path, "img.nrrd", zyx)
    mask_p, _ = write(tmp_path, "mask.nrrd", (zyx > 100).astype(np.uint8))
    # sin unidades declaradas en el archivo: la comprobación exige una declaración citada
    with pytest.raises(calibcheck.CalibrationError):
        realdata.load_pair(img_p, mask_p)
    img, mask, vox, _ = realdata.load_pair(img_p, mask_p, declared_units="mm: prueba sintética")
    assert img.shape == (11, 9, 7) and vox == pytest.approx(SPACING)
    other = sitk.GetImageFromArray((zyx > 100).astype(np.uint8))
    other.SetSpacing((0.1, 0.08, 0.12))
    other.SetOrigin(ORIGIN)
    other.SetDirection(DIRECTION)
    bad = tmp_path / "mask_bad.nrrd"
    sitk.WriteImage(other, str(bad))
    with pytest.raises(calibcheck.CalibrationError):
        realdata.load_pair(img_p, bad, declared_units="mm: prueba sintética")
