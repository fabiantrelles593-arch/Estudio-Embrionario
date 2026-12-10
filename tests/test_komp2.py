"""Correspondencia KOMP2 → catálogo anatómico (geovida.komp2) y recorte del constructor de perfiles de MusMorph.

Qué haría fallar cada prueba: si un código cayera en dos grupos, un vóxel contaría en dos órganos; si un grupo no
estuviera en el catálogo, el perfil no podría declarar su homología; si una etiqueta dudosa (la 23) entrara en los
ventrículos, su volumen dependería de una interpretación no declarada; si el recorte cambiara la topología o el
volumen, el atajo de velocidad falsearía las medidas. Sin datos reales.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from geovida import anatomy, komp2, maskqc
from geovida.scaleaxis import mask_scale_profile

_spec = importlib.util.spec_from_file_location(
    "build_musmorph_profiles", Path(__file__).resolve().parents[1] / "scripts" / "build_musmorph_profiles.py")
bmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bmp)


def test_catalog_and_mapping_valid():
    anatomy.validate_catalog()
    komp2.validate()
    assert len(komp2.LABELS) == 50 and komp2.LABELS[25] == "cerebral_aqueduct"
    assert 23 not in komp2.GROUPS["ventriculos_cerebrales"] and 23 in komp2.AMBIGUOUS
    assert komp2.GROUPS["pulmones"] == (1, 2, 3, 4, 5) and komp2.GROUPS["higado"] == (10, 11, 12, 13)
    assert anatomy.lineage("ventriculos_cardiacos") == ["organismo", "cv", "corazon", "ventriculos_cardiacos"]


def test_validate_rejects_overlap(monkeypatch):
    monkeypatch.setitem(komp2.GROUPS, "recto", (16, 17))                 # 17 ya es la vejiga
    with pytest.raises(ValueError, match="dos grupos"):
        komp2.validate()


def test_group_mask_and_extra():
    seg = np.array([[[0, 22, 23, 25, 10]]])
    assert komp2.group_mask(seg, "ventriculos_cerebrales").tolist() == [[[False, True, False, True, False]]]
    assert komp2.group_mask(seg, "ventriculos_cerebrales", (23,)).sum() == 3


def test_crop_preserves_topology_and_volume():
    m = np.zeros((40, 40, 40), bool)
    m[10:20, 10:20, 10:20] = True
    m[13:17, 13:17, 13:17] = False                                       # cavidad: β2 = 1
    m[25:29, 25:29, 25:29] = True                                        # segunda pieza
    c = bmp.crop(m)
    assert c.shape[0] < m.shape[0] and c.sum() == m.sum()
    assert maskqc.topology_qc(c)["betti_26_6"] == maskqc.topology_qc(m)["betti_26_6"] == [2, 0, 1]
    vox = (0.027,) * 3
    assert mask_scale_profile(c, vox)["niveles"][0]["volumen_mm3"] == pytest.approx(
        mask_scale_profile(m, vox)["niveles"][0]["volumen_mm3"])
    assert bmp.crop(np.zeros((5, 5, 5), bool)).size == 0
