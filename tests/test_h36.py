"""Pruebas de H36 (error de estadificación real en SLICE-2). No usan los embriones de prueba."""
from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from geovida import h36

ROOT = Path(__file__).resolve().parents[1]
DS0001 = ROOT / "data" / "external" / "slice2" / h36.file_name("DS0001")


def _xlsx(path: Path, pairs: list[tuple[str, str]]) -> Path:
    rows = "".join(
        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>{a}</t></is></c>'
        f'<c r="B{i}" t="inlineStr"><is><t>{b}</t></is></c></row>'
        for i, (a, b) in enumerate(pairs, 1))
    sheet = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             f"<sheetData>{rows}</sheetData></worksheet>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    return path


META = [
    ("Embryo Collection", "imaging cultures were given 01:00 h at room temperature"),
    ("Pre-Imaging Incubation", "incubation for ~15:00 h, resulting in a total of ~16:00 h incubation"),
    ("TP Interval", "30 min"),
    ("Onset (I) Blastoderm Formation", "TP0001"),
    ("Onset (II) Early Gastrulation", "TP0010"),
    ("Onset (III) Germband Elongation", "TP0028"),
    ("Onset (IV) Germband Retraction", "-"),
]


def test_read_and_parse(tmp_path):
    meta = h36.read_metadata(_xlsx(tmp_path / "m.xlsx", META))
    row = h36.embryo_row("X", meta)
    assert row["incubation_h"] == 16.0 and row["laying_window_h"] == 1.0 and row["tp_interval_h"] == 0.5
    assert row["onset_tp"] == {"II": 10, "III": 28}          # TP0001 censurado, «-» ausente
    assert row["ages_h"] == {"II": 16.5 + 4.5, "III": 16.5 + 13.5}


def test_unparseable_age_gives_no_ages(tmp_path):
    meta = h36.read_metadata(_xlsx(tmp_path / "m.xlsx", [p for p in META if p[0] != "Pre-Imaging Incubation"]))
    assert h36.embryo_row("X", meta)["ages_h"] == {}


def test_phantom_recovers_sigma():
    for s in (0.1, 0.3, 0.6):
        est = h36.sigma_s(h36.phantom(s, n=200, seed=1))["sigma_s"]
        assert abs(est - s) < 0.1 * s + 0.02


def test_zero_spread_and_undefined():
    assert h36.sigma_s(h36.phantom(0.0, n=10))["sigma_s"] == pytest.approx(0.0)
    one_event = h36.phantom(0.3, n=10, window=(2, 3))     # sin pares consecutivos: d̄ indefinido
    assert h36.sigma_s(one_event)["sigma_s"] is None


def test_verdict():
    assert h36.verdict(0.1, 0.4) == "dentro del rango de H2"
    assert h36.verdict(0.6, 0.9) == "fuera del rango de H2"
    assert h36.verdict(0.3, 0.7) == "no concluyente"


def test_gates_and_g1():
    g = h36.gate_counts(h36.phantom(0.3, n=12))
    assert g["g0_n1_passed"] and g["g0_n2_passed"]
    assert not h36.gate_counts(h36.phantom(0.3, n=12, window=(2, 3)))["g0_n2_passed"]
    assert h36.gate_g1()["passed"]


def test_design_embryo_excluded_from_test_set():
    assert h36.DESIGN_ONLY not in h36.ZENODO_MD5 and len(h36.ZENODO_MD5) == 15
    assert set(h36.ZENODO_MD5) == set(h36.ZENODO_RECORD)


@pytest.mark.skipif(not DS0001.exists(), reason="metadatos de DS0001 no descargados")
def test_ds0001_design_file():
    row = h36.embryo_row("DS0001", h36.read_metadata(DS0001))
    assert row["t0_h"] == 16.5 and row["tp_interval_h"] == 0.5
    assert row["ages_h"] == {"III": 30.0}
