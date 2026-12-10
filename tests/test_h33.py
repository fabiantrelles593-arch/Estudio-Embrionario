"""H33 (docs/h33/PREREGISTRO_H33_BORRADOR.md): incluye la puerta G1 (control sintético) del §5."""
import io
import math
import tarfile

import numpy as np
import pytest
from scipy import ndimage as ndi

from geovida import h33
from geovida.scaleaxis import block_mean


def test_constants_match_preregistration():
    assert (h33.K0_PRIMARY, h33.K0_SECONDARY, h33.WINDOW) == (2, 4, 64)
    assert (h33.FRAC_MIN, h33.FRAC_MAX) == (0.01, 0.99)
    assert h33.HIGH_ERROR == pytest.approx(math.log(1.10)) and h33.CAP == 2.0
    assert (h33.N_BOOT, h33.SEED) == (2000, 20261207)
    assert (h33.MIN_PER_CLASS, h33.MIN_HEADS_PER_CLASS, h33.MIN_HEADS) == (30, 4, 5)
    assert h33.IDENTICAL_MAX == 0.20 and h33.MEMORY_LIMIT_BYTES == int(2.5e9) and h33.G1_AUC_MIN == 0.8


def test_gate_g1_phantom_passes():
    g = h33.gate_phantom()
    assert g["passed"] and g["n_high"] > 0


@pytest.mark.parametrize("k", [2, 4, 8])
def test_coarsen_equals_repeated_block_mean(k):
    m = np.random.default_rng(k).random((32, 32, 32)) < 0.4
    ref = m.astype(np.float32)
    for _ in range(int(math.log2(k))):
        ref = block_mean(ref)
    assert np.array_equal(h33.coarsen(m, k), ref >= 0.5)


def test_interior_depth_equals_full_transform():
    rng = np.random.default_rng(3)
    m = ndi.binary_opening(rng.random((90, 70, 80)) < 0.7, iterations=2)
    m[10:80, 10:60, 10:70] |= True                      # un bloque grueso obliga a ampliar el margen
    got = h33.interior_depth(m, block=32, margin=4)
    ref = ndi.distance_transform_edt(m)
    assert np.allclose(got[m], ref[m], atol=1e-5)


def test_auc_and_ties():
    assert h33.auc([3, 4, 1, 2], [1, 1, 0, 0]) == 1.0
    assert h33.auc([1, 1, 1, 1], [1, 0, 1, 0]) == 0.5
    assert math.isnan(h33.auc([1, 2], [1, 1]))


def test_ppv_gain():
    assert h33.ppv_gain([1, 1, 0, 0], [1, 1, 0, 0]) == pytest.approx(0.5)
    assert math.isnan(h33.ppv_gain([0, 0], [1, 0]))


def test_window_rows_edge_rules():
    m = np.zeros((64, 64, 64), dtype=bool)
    m[10, 10, 10:30] = True                              # hilo de 1 vóxel: desaparece a ×2 y a ×4
    m[30:50, 30:50, 30:50] = True                        # completa la fracción mínima del 1 %
    rows = h33.window_rows(m, 0.01, "x")
    assert len(rows) == 2 and {r["k0"] for r in rows} == {2, 4}
    for r in rows:
        assert r["E"] >= 0 and r["D"] >= 0 and r["T"] <= 0
    big = np.zeros((64, 64, 64), dtype=bool)
    big[16:48, 16:48, 16:48] = True                      # cubo alineado con los bloques: sin error ni deriva
    r2 = [r for r in h33.window_rows(big, 0.01, "y") if r["k0"] == 2][0]
    assert r2["E"] == 0 and r2["D"] == 0 and not r2["high"] and r2["agree_native"] and r2["agree_coarse"]


def test_window_rows_vanished_window():
    m = np.zeros((64, 64, 64), dtype=bool)
    idx = np.arange(0, 64, 4)
    m[np.ix_(idx, idx, idx)] = True                      # 4096 vóxeles sueltos (1,6 %): desaparecen al engrosar
    r = [r for r in h33.window_rows(m, 0.01, "z") if r["k0"] == 2][0]
    assert r["E"] == h33.CAP and r["D"] == 0.0 and r["T"] == 0.0 and r["high"]


def test_statistics_bootstrap_by_head():
    rng = np.random.default_rng(0)
    rows = []
    for h in "abcdef":
        for _ in range(40):
            hi = bool(rng.random() < 0.4)
            rows.append({"head": h, "k0": 2, "high": hi, "D": rng.normal(1.0 if hi else 0.0, 0.3), "T": rng.normal(),
                         "agree_native": hi is False, "agree_coarse": hi is False})
    s = h33.statistics(rows, 2)
    assert s["auc_D"]["value"] > 0.9 and s["verdicts"]["H33a"]
    assert s["verdicts"]["H33b"] and s["verdicts"]["H33c"]
    assert s["n_windows"] == 240 and s["heads"] == list("abcdef")


def test_gate_counts():
    rows = [{"head": h, "k0": 2, "high": i % 2 == 0} for h in "abcd" for i in range(16)]
    g = h33.gate_counts(rows, 2)
    assert g["high"] == g["low"] == 32 and g["passed"]
    assert not h33.gate_counts(rows[:40], 2)["passed"]


def test_read_voxel_and_tar_slices(tmp_path):
    import tifffile
    (tmp_path / "i.txt").write_text("voxel size [mm] x 0.0055 y 0.0055 z 0.0055")
    assert h33.read_voxel_mm(tmp_path / "i.txt") == 0.0055
    vol = np.zeros((3, 8, 9), dtype=np.uint8)
    vol[1, 2:5, 3:6] = 1
    tar = tmp_path / "m.tar.gz"
    with tarfile.open(tar, "w:gz") as t:
        for z in (2, 0, 1):                              # orden desordenado en el archivo
            buf = io.BytesIO()
            tifffile.imwrite(buf, vol[z])
            info = tarfile.TarInfo(f"Masks/mask_X_{z + 1:04d}.tif")
            info.size = buf.tell()
            buf.seek(0)
            t.addfile(info, buf)
        info = tarfile.TarInfo("Masks/Thumbs.db")
        info.size = 0
        t.addfile(info, io.BytesIO(b""))
    s = h33.scan(tar)
    assert s["n_slices"] == 3 and s["contiguous"] and s["values"] == {"0": 207, "1": 9}
    assert s["box_lo"] == [2, 2, 3] and s["box_hi"] == [2, 4, 5]
    start, size = h33.crop_box(s["box_lo"], s["box_hi"], s["first"], [3, 8, 9], window=4)
    crop = h33.load_crop(tar, s["first"], start, size)
    assert crop.sum() == 9 and tuple(size) == (4, 4, 4)
