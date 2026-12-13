"""Operación ``2d.corte`` (fase 5): el visor mide una etiqueta de un corte real con el motor, sin copiarlo en JS.

Con una tira sintética se comprueba lo medido frente a la geometría conocida y cada rechazo de entrada; con las tiras
reales (solo donde existe ``results/bioimagen``, que no se versiona) se comprueba que el resultado coincide con
llamar directamente a ``twod.measure_mask_2d``.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import pytest

from geovida import demo_runs, twod, weblab

ROOT = Path(__file__).resolve().parents[1]
STRIP, _ = weblab._case_bytes("png_tira_etiquetas")
SHA = hashlib.sha256(STRIP).hexdigest()
BASE = {"pixel_mm_filas": 0.05, "pixel_mm_columnas": 0.05, "origen_etiqueta": "manual", "alto": 60, "ancho": 50,
        "fila0": 0, "etiqueta": 1, "sha256_tira": SHA}


def run(**over):
    return weblab.execute("2d.corte", {**BASE, **over}, STRIP)["record"]


def test_a_ring_has_one_hole_and_two_discs_are_two_components():
    ring = run()
    assert ring["status"] == "ok"
    m = ring["result"]["mascara_completa"]
    assert (m["b0"], m["b1"], m["chi_8"]) == (1, 1, 0)
    truth = math.pi * (21 * 14 - 10 * 6) * 0.05 ** 2
    assert abs(m["area"] - truth) / truth < 0.02
    discs = run(fila0=60, etiqueta=2)["result"]
    assert (discs["mascara_completa"]["b0"], discs["mascara_completa"]["b1"]) == (2, 0)
    assert discs["componente_mayor"]["b0"] == 1
    assert discs["componente_mayor"]["area_mm2"] < discs["mascara_completa"]["area"]


def test_the_record_names_the_label_origin_and_the_scope():
    rec = run(origen_etiqueta="propagada")
    assert "no es una anotación experta" in rec["input"]["origen"]
    assert "no es un volumen ni una medida anatómica validada" in rec["params"]["alcance"]
    assert rec["input"]["sha256"] == SHA and set(rec["version"]) >= {"twod", "demo_runs", "weblab"}


@pytest.mark.parametrize("over, message", [
    ({"sha256_tira": "0" * 64}, "huella"),
    ({"pixel_mm_columnas": 0.06}, "píxel no cuadrado"),
    ({"origen_etiqueta": "experto"}, "origen de la etiqueta"),
    ({"etiqueta": 7}, "no aparece en este corte"),
    ({"fila0": 30}, "no está dentro de la tira"),
    ({"fila0": 120}, "no está dentro de la tira"),
    ({"ancho": 49}, "no está dentro de la tira"),
    ({"etiqueta": 0}, "entre 1 y 255"),
    ({"pixel_mm_filas": 0}, "espaciado"),
])
def test_bad_requests_are_rejected_with_a_reason(over, message):
    rec = run(**over)
    assert rec["status"] == "entrada_rechazada"
    assert message in rec["errors"][0]


def test_an_rgb_png_is_not_taken_as_a_label_strip():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (50, 120), (1, 1, 1)).save(buf, "PNG")
    data = buf.getvalue()
    rec = weblab.execute("2d.corte", {**BASE, "sha256_tira": hashlib.sha256(data).hexdigest()}, data)["record"]
    assert rec["status"] == "entrada_rechazada" and "un canal" in rec["errors"][0]


def test_the_viewer_operation_is_in_the_parity_cases_and_not_in_the_lab():
    assert "2d.corte" in weblab.OPS and weblab.VIEWER_OPS == {"2d.corte", "2d.comparar", "3d.perfil"}   # laboratorios 3, y 1 y 2
    assert sum(op == "2d.corte" for op, _, _ in weblab.PARITY_CASES) == 2
    par = weblab.parity_run()
    cases = [c for c in par["casos"] if c["op"] == "2d.corte"]
    assert [c["estado"] for c in cases] == ["ok", "ok"]


OUT = ROOT / "results" / "bioimagen"


@pytest.mark.skipif(not OUT.exists(), reason="results/bioimagen no está generado aquí (no se versiona)")
def test_real_strips_give_what_the_engine_gives_directly():
    from PIL import Image
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    for esp in (cat["especimenes"][3], cat["especimenes"][8]):
        der = next(d for d in esp["derivados"] if d["eje"] == 0 and d["tipo"] == "etiquetas")
        data = (OUT / der["archivo"]).read_bytes()
        strip = np.asarray(Image.open(io.BytesIO(data)))
        k = der["cortes"] // 2
        cut = strip[k * der["alto_corte"]:(k + 1) * der["alto_corte"]]
        label = int(np.bincount(cut[cut > 0]).argmax())
        px = esp["espaciado_vista_mm"][1]
        p = {"pixel_mm_filas": px, "pixel_mm_columnas": esp["espaciado_vista_mm"][2], "alto": der["alto_corte"],
             "ancho": der["ancho_corte"], "fila0": k * der["alto_corte"], "etiqueta": label, "sha256_tira": der["sha256"],
             "origen_etiqueta": next(e["origen"] for e in esp["etiquetas"] if e["valor"] == label)}
        rec = weblab.execute("2d.corte", p, data)["record"]
        assert rec["status"] == "ok", rec.get("errors")
        direct = twod.measure_mask_2d(cut == label, px)
        for key in ("area", "perim_crofton", "b0", "b1", "b0_4", "b1_4"):
            assert rec["result"]["mascara_completa"][key] == pytest.approx(direct[key], rel=1e-6)   # el registro redondea a 6 cifras
        assert rec["result"]["componente_mayor"]["area_mm2"] == pytest.approx(
            demo_runs.morphometry_2d(cut == label, px)["area_mm2"], rel=1e-6)


def test_parity_compares_the_pixels_not_the_png_bytes():
    # Pillow de Pyodide y de CPython codifican la misma tira con bytes distintos; la paridad compara los píxeles.
    from PIL import Image
    rec = run()
    pixels = np.asarray(Image.open(io.BytesIO(STRIP)))
    assert rec["input"]["sha256_pixeles"] == hashlib.sha256(np.ascontiguousarray(pixels).tobytes()).hexdigest()
    case = next(c for c in weblab.parity_run()["casos"] if c["op"] == "2d.corte")
    assert case["sha256"] == rec["input"]["sha256_pixeles"]


def test_the_parity_shapes_have_a_defined_orientation():
    # Una forma con simetría circular no tiene orientación: la paridad entre plataformas no debe depender de ella.
    for over in ({}, {"fila0": 60, "etiqueta": 2}):
        c = run(**over)["result"]["componente_mayor"]
        assert c["relacion_aspecto"] > 1.3 and c["excentricidad"] > 0.5
