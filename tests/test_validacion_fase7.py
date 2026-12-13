"""Fase 7 (validación) del prompt maestro de reingeniería, §14: pruebas que faltaban en el mapa de cobertura.

El mapa completo (cada requisito de §14 con sus pruebas) está en docs/portal/FASE7_INFORME_VALIDACION.md; la última
prueba de este archivo comprueba que todas las pruebas que cita ese informe existen.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import cli, weblab  # noqa: E402

REPORT = ROOT / "docs" / "portal" / "FASE7_INFORME_VALIDACION.md"


# ── Pruebas de imágenes: abrir TIFF; formato no admitido con un error que lo dice ──

@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_the_cli_opens_a_tiff_stack_exactly_and_declares_no_voxel(tmp_path, n):
    """ERRATA E33: con skimage.io, las pilas de 3 y 4 cortes salían como (alto, ancho, cortes)."""
    tifffile = pytest.importorskip("tifffile")
    vol = (np.arange(n * 5 * 6, dtype=np.uint16).reshape(n, 5, 6) * 37) % 4096
    p = tmp_path / f"pila_{n}.tif"
    tifffile.imwrite(p, vol, photometric="minisblack")
    arr, spacing = cli._load(p)
    assert arr.shape == vol.shape and arr.dtype == vol.dtype and np.array_equal(arr, vol)
    assert spacing is None, "un TIFF sin metadatos de escala no debe recibir un vóxel inventado"


def test_the_cli_refuses_an_unsupported_format_and_names_it(tmp_path):
    p = tmp_path / "corte.bmp"
    p.write_bytes(b"BM")
    with pytest.raises(SystemExit, match=r"formato no admitido: \.bmp"):
        cli._load(p)


# ── Abstención del certificado: la imagen sigue visible ──

def _case(op):
    return next(params for o, params, *_ in weblab.PARITY_CASES if o == op)


def test_a_certificate_abstention_keeps_the_image_slices_and_the_record():
    out = weblab.execute("cert.fantoma", _case("cert.fantoma"))
    rec, view = out["record"], out["view"]
    assert rec["status"] == "abstiene", rec.get("status")
    assert view.get("cortes"), "la abstención no puede ocultar la imagen: los cortes deben seguir en la vista"
    res = rec["result"]
    assert {res["volume"]["light"], res["topology"]["light"]} != {"verde"}
    assert rec.get("certificado_id"), "la abstención también queda registrada con su identificador"


# ── El informe solo cita pruebas que existen ──

def test_every_test_cited_by_the_validation_report_exists():
    text = REPORT.read_text(encoding="utf-8")
    cited = set(re.findall(r"`(tests/test_[a-z0-9_]+\.py)::(test_[a-z0-9_]+)`", text))
    assert len(cited) >= 30, len(cited)
    missing = []
    for path, name in sorted(cited):
        f = ROOT / path
        if not f.exists() or not re.search(rf"^\s*def {name}\(", f.read_text(encoding="utf-8"), re.M):
            missing.append(f"{path}::{name}")
    assert missing == [], missing
