"""H35 (docs/h35/PREREGISTRO_H35_BORRADOR.md): incluye la puerta G1 del §5 (fantoma de H34 y lectura del NRRD)."""
import numpy as np

from geovida import h34, h35


def test_constants_match_preregistration():
    assert (h35.K0_PRIMARY, h35.K0_SECONDARY, h35.WINDOW) == (2, 4, 64)
    assert (h35.N_BOOT, h35.SEED) == (2000, 20261209)
    assert (h35.MIN_PER_CLASS, h35.MIN_LABELS_PER_CLASS, h35.MIN_SIGNAL) == (30, 10, 10)
    assert h35.MEMORY_LIMIT_BYTES == int(2.5e9)
    assert (h35.VOXEL_UM, h35.VOXEL_TOL_UM) == (14.0, 0.5)
    assert h35.ZENODO_MD5 == {"E14_5_atlas_v24_40.nrrd": "0522877bd4fadf8648f934f3b81cfe72",
                              "E14_5_atlas_v24_40_4_label_info.csv": "0393db5257332c0f300745f8e68b8328"}
    assert sum(h35.ZENODO_BYTES.values()) == 1804873


def test_gate_g1_passes():
    g = h35.gate_g1()
    assert g["phantom_h34"]["passed"]
    assert g["reader"] == {"identical_volume": True, "voxels_per_label_kept": True, "crop_equals_full": True,
                           "voxel_gate_on_phantom": True, "passed": True}


def test_label_boxes_cover_only_touched_windows():
    lab = np.zeros((128, 128, 192), dtype=np.int32)
    lab[70:80, 10:20, 130:140] = 5
    lab[0:3, 0:3, 0:3] = 9
    lab[127, 127, 191] = 4          # en una ventana entera: cuenta
    assert h35.label_boxes(lab) == {4: ((1, 2), (1, 2), (2, 3)), 5: ((1, 2), (0, 1), (2, 3)),
                                    9: ((0, 1), (0, 1), (0, 1))}
    lab2 = np.zeros((100, 64, 64), dtype=np.int32)
    lab2[90, 10, 10] = 3            # fuera de las ventanas enteras: no cuenta
    assert h35.label_boxes(lab2) == {}


def test_label_rows_use_global_window_index():
    lab = np.zeros((128, 128, 128), dtype=np.int32)
    lab[64 + 20:64 + 24, 8:56, 8:56] = 2
    lab[64 + 20:64 + 24, 31:33, 31:33] = 0
    rows = {r["k0"]: r for r in h35.label_rows(lab, 2, h35.label_boxes(lab)[2])}
    assert rows[2]["window"] == [1, 0, 0] and rows[2]["head"] == "2"
    assert rows[2]["betti_1"] == [1, 1, 0] and rows[2]["error"]


def test_voxel_gate_rules():
    meta = {"unit_known": True, "zooms_raw": [0.014] * 3, "dtype": "unsigned short"}
    assert h35.gate_voxel((0.014,) * 3, meta)["passed"]
    raw_um = {"unit_known": False, "zooms_raw": [14.0] * 3, "dtype": "unsigned short"}
    assert h35.gate_voxel((14.0,) * 3, raw_um)["passed"]
    raw_mm = {"unit_known": False, "zooms_raw": [0.014] * 3, "dtype": "uchar"}
    assert h35.gate_voxel((0.014,) * 3, raw_mm)["passed"]
    aniso = dict(meta, zooms_raw=[0.014, 0.014, 0.028])
    g = h35.gate_voxel((0.014, 0.014, 0.028), aniso)
    assert not g["passed"] and not g["evaluable"]
    other = dict(meta, zooms_raw=[0.028] * 3)
    g = h35.gate_voxel((0.028,) * 3, other)
    assert not g["passed"] and g["evaluable"]
    assert not h35.gate_voxel((0.014,) * 3, dict(meta, dtype="float"))["passed"]


def test_statistics_bootstrap_by_label_and_gates():
    rng = np.random.default_rng(0)
    rows = []
    for lab in range(12):
        for _ in range(30):
            s = bool(rng.random() < 0.3)
            err = bool(rng.random() < (0.8 if s else 0.1))
            rows.append({"head": str(lab), "k0": 2, "error": err, "S": s, "m": float(rng.choice([0.0, 0.6, 1.0, 2.0]))})
    st = h35.statistics(rows, 2)
    assert st["n_labels"] == 12 and st["n_windows"] == 360
    assert st["verdicts"]["H35a"] and st["delta_R"]["value"] > 0.5
    assert st["verdicts"]["H35b"] and not st["verdicts"]["H34b_negative_replicated"]
    assert h35.gate_counts(rows, 2)["passed"]
    assert not h35.gate_counts([r for r in rows if int(r["head"]) < 9], 2)["passed"]   # 9 etiquetas < 10
    assert h35.gate_signal is h34.gate_signal


def test_margin_beats_signal_is_reported_as_negative_replication():
    rows = []
    for lab in range(12):
        for i in range(40):
            err = i % 2 == 0
            rows.append({"head": str(lab), "k0": 2, "error": err, "S": err and i % 4 == 0,
                         "m": 0.0 if err else 2.0})
    st = h35.statistics(rows, 2)
    assert st["verdicts"]["H35a"] and st["verdicts"]["H34b_negative_replicated"] and not st["verdicts"]["H35b"]
