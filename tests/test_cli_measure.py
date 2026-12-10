"""Órdenes «geovida measure» y «geovida maskqc»: registro trazable, sin rutas locales, y negativa ante cabeceras malas."""
import json

import numpy as np
import pytest

from geovida import cli

sitk = pytest.importorskip("SimpleITK")


def write(path, zyx, spacing=(0.1, 0.1, 0.1)):
    img = sitk.GetImageFromArray(zyx)
    img.SetSpacing(spacing)
    sitk.WriteImage(img, str(path))


def ball_zyx(n=30, r=9):
    z, y, x = np.mgrid[:n, :n, :n]
    return ((x - n / 2) ** 2 + (y - n / 2) ** 2 + (z - n / 2) ** 2 <= r * r).astype(np.uint8)


def test_measure_returns_a_record_with_volume_topology_and_no_paths(tmp_path, capsys):
    m = ball_zyx()
    write(tmp_path / "img.nrrd", (m * 100).astype(np.uint8))
    write(tmp_path / "mask.nrrd", m)
    out = tmp_path / "r.json"
    code = cli.main(["measure", str(tmp_path / "img.nrrd"), str(tmp_path / "mask.nrrd"),
                     "--declared-units", "mm: prueba sintética", "--out", str(out)])
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and rec["status"] == "ok" and rec["module"] == "cli.measure"
    assert rec["result"]["volumen_mm3"] == pytest.approx(4 / 3 * np.pi * 0.9 ** 3, rel=0.05)
    assert rec["result"]["betti_26_6"] == [1, 0, 0] and rec["result"]["control_mascara"]["una_pieza_26"]
    assert str(tmp_path) not in json.dumps(rec)          # solo nombres de archivo y huellas


def test_measure_refuses_without_units_and_exits_2(tmp_path, capsys):
    m = ball_zyx()
    write(tmp_path / "img.mha", m)
    write(tmp_path / "mask.mha", m)
    code = cli.main(["measure", str(tmp_path / "img.mha"), str(tmp_path / "mask.mha")])
    rec = json.loads(capsys.readouterr().out)
    assert code == 2 and rec["status"] == "error" and "CalibrationError" in rec["errors"][0]


def test_maskqc_command(tmp_path, capsys):
    m = ball_zyx()
    m[0, 0, 0] = 1
    write(tmp_path / "mask.nrrd", m)
    assert cli.main(["maskqc", str(tmp_path / "mask.nrrd")]) == 0
    q = json.loads(capsys.readouterr().out)
    assert q["componentes_26"] == 2 and q["piezas_diminutas_26"] == 1
