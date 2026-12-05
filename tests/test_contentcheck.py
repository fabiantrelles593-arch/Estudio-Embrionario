"""Comprobación del contenido imagen–máscara (paso E3). Fantomas sintéticos: no validan ninguna imagen real."""
import numpy as np
import pytest

from geovida import contentcheck as cc


def _phantom(shape=(48, 40, 36), seed=0):
    """Imagen con tres «órganos» de intensidad distinta y sus etiquetas exactas."""
    rng = np.random.default_rng(seed)
    z, y, x = np.indices(shape)
    labels = np.zeros(shape, np.int32)
    for k, (c, r) in enumerate((((20, 18, 16), 9), ((30, 22, 20), 6), ((14, 26, 22), 5)), start=1):
        labels[((z - c[0]) ** 2 + (y - c[1]) ** 2 + (x - c[2]) ** 2) <= r * r] = k
    means = np.array([0.1, 0.8, 0.4, 1.2])
    image = means[labels] + rng.normal(0, 0.05, shape)
    return image.astype(np.float32), labels


def test_aligned_mask_has_zero_offset():
    image, labels = _phantom()
    t, info = cc.best_offset(image, labels)
    assert t == (0, 0, 0) and info["cost_best"] == pytest.approx(info["cost_zero"])


@pytest.mark.parametrize("t0", [(3, 0, 0), (-2, 4, 1), (0, -5, 3)])
def test_recovers_a_known_shift(t0):
    image, labels = _phantom()
    displaced = np.roll(labels, tuple(-v for v in t0), (0, 1, 2))       # máscara publicada desplazada
    t, info = cc.best_offset(image, displaced)
    assert t == t0 and info["cost_best"] < info["cost_zero"]


def test_fft_cost_matches_direct_cost():
    image, labels = _phantom(shape=(20, 18, 16))
    image = (image - image.mean()) / image.std()
    cost = cc.within_class_cost(image, labels)
    codes = np.unique(labels, return_inverse=True)[1].reshape(labels.shape).astype(np.int32)
    for t in [(0, 0, 0), (2, -1, 3), (-3, 2, 0)]:
        assert cost[t] == pytest.approx(cc._cost_at(image, codes, t), rel=1e-6)


def test_max_shift_limits_the_search():
    image, labels = _phantom()
    t, _ = cc.best_offset(image, np.roll(labels, (-6, 0, 0), (0, 1, 2)), max_shift=3)
    assert max(abs(v) for v in t) <= 3


def _save(path, arr, zooms=(0.027,) * 3):
    nib = pytest.importorskip("nibabel")
    im = nib.Nifti1Image(arr, np.diag([*zooms, 1.0]))
    im.header.set_xyzt_units("mm")
    nib.save(im, str(path))
    return path


def test_check_content_flags_a_large_offset_and_not_a_small_one(tmp_path):
    image, labels = _phantom(shape=(64, 56, 48))
    img = _save(tmp_path / "img.nii", image)
    ok = _save(tmp_path / "ok.nii", labels.astype(np.int16))
    bad = _save(tmp_path / "bad.nii", np.roll(labels, (-8, 6, 0), (0, 1, 2)).astype(np.int16))
    r_ok = cc.check_content(img, ok, coarse=2, fine=1, max_shift=16)
    assert r_ok["offset_vox"] == [0, 0, 0] and not r_ok["flagged"] and cc.issues_from(r_ok) == []
    r_bad = cc.check_content(img, bad, coarse=2, fine=1, max_shift=16)
    assert r_bad["offset_vox"] == [8, -6, 0] and r_bad["flagged"] and r_bad["cost_reduction"] > 0.5
    assert r_bad["offset_mm"] == pytest.approx([8 * 0.027, -6 * 0.027, 0.0], abs=1e-4)
    (iss,) = cc.issues_from(r_bad)
    assert iss.code == cc.CONTENT_OFFSET and iss.severity == "error"


def test_read_reduced_keeps_labels_unmixed(tmp_path):
    _, labels = _phantom(shape=(32, 32, 32))
    p = _save(tmp_path / "lab.nii", labels.astype(np.int16))
    red, sp = cc.read_reduced(p, 2, labels=True)
    assert red.shape == (16, 16, 16) and set(np.unique(red)) <= set(np.unique(labels))
    assert sp == pytest.approx((0.054,) * 3)
