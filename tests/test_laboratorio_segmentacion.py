"""Laboratorio 3 del visor (segmentación): umbral automático del motor frente a la segmentación manual publicada.

La operación ``weblab.2d.comparar`` no calcula nada propio: llama a ``segment.segment`` y a ``agreement.compare_masks``.
Estas pruebas comprueban que las métricas son exactamente las de esas funciones, que solo compara con una referencia
manual verificada y que el catálogo ofrece la comparación únicamente donde la referencia es adecuada.
"""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from geovida import demo_runs, weblab
from geovida.agreement import compare_masks
from geovida.segment import segment

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))


def _png(a):
    buf = io.BytesIO()
    Image.fromarray(np.asarray(a, np.uint8)).save(buf, "PNG")
    return buf.getvalue()


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _case(seg="otsu", origin="manual", **over):
    """Dos cortes de 40 × 30: un cuerpo claro (etiqueta 1) con una cavidad oscura (etiqueta 2) y ruido fijo."""
    y, x = np.mgrid[:40, :30]
    body = ((x - 15) / 11.0) ** 2 + ((y - 20) / 15.0) ** 2 <= 1
    cav = ((x - 15) / 4.0) ** 2 + ((y - 16) / 5.0) ** 2 <= 1
    lab = np.zeros((40, 30), np.uint8)
    lab[body] = 1
    lab[cav & body] = 2
    rng = np.random.default_rng(5)
    img = np.clip(50 + 140 * body - 120 * (cav & body) + rng.normal(0, 18, lab.shape), 0, 255).astype(np.uint8)
    img2, lab2 = np.vstack([img, img[::-1]]), np.vstack([lab, lab[::-1]])
    bi, bl = _png(img2), _png(lab2)
    p = {"especimen": "prueba", "eje": 0, "indice_original": 7, "origen_etiqueta": origin, "alto": 40, "ancho": 30,
         "fila0": 0, "referencia": [1, 2], "segmentador": seg, "pixel_mm_filas": 0.05, "pixel_mm_columnas": 0.05,
         "bytes_imagen": len(bi), "sha256_imagen": _sha(bi), "sha256_tira": _sha(bl)}
    p.update(over)
    return p, bi + bl, img, lab


@pytest.mark.parametrize("seg", ["otsu", "smoothed_otsu"])
def test_metrics_are_exactly_those_of_the_engine_functions(seg):
    p, data, img, lab = _case(seg)
    out = weblab.execute("2d.comparar", p, data)
    rec = out["record"]
    assert rec["status"] == "ok", rec.get("errors")
    auto = segment(seg, img.astype(np.float64) / 255.0, (0.05, 0.05))
    ref = np.isin(lab, [1, 2])
    want = compare_masks(auto, ref, spacing=(0.05, 0.05))
    assert rec["result"]["metricas"] == demo_runs._clean(want)   # el registro redondea a 6 decimales, nada más
    px = rec["result"]["pixeles"]
    assert px["coinciden"] == int((auto & ref).sum())
    assert px["solo_automatica"] == int((auto & ~ref).sum()) and px["solo_referencia"] == int((~auto & ref).sum())
    assert rec["result"]["unidades"]["hd95_pooled"] == "mm" and rec["result"]["unidades"]["size_a"] == "mm²"
    # la vista devuelve la máscara automática del corte, para dibujar las diferencias
    v = out["view"]["automatica"]
    import base64
    got = np.frombuffer(base64.b64decode(v["b64"]), np.uint8).reshape(v["h"], v["w"]) > 0
    assert (got == auto).all()


def test_the_record_says_what_was_compared_and_its_scope():
    p, data, _, _ = _case()
    rec = weblab.execute("2d.comparar", p, data)["record"]
    assert rec["module"] == "weblab.2d.comparar"
    assert rec["input"]["referencia"] == [1, 2] and rec["input"]["sha256_imagen"] == p["sha256_imagen"]
    assert set(rec["version"]) >= {"agreement", "segment", "measure", "weblab"}
    assert "no es un modelo entrenado ni una anotación" in rec["params"]["alcance"]
    assert "8 bits" in rec["params"]["segmentador"]


@pytest.mark.parametrize("over,msg", [
    ({"origen_etiqueta": "propagada"}, "no es una referencia adecuada"),
    ({"origen_etiqueta": "atlas"}, "no es una referencia adecuada"),
    ({"segmentador": "global"}, "segmentador fuera"),
    ({"sha256_imagen": "0" * 64}, "tira de imagen no coincide"),
    ({"sha256_tira": "0" * 64}, "tira de etiquetas no coincide"),
    ({"bytes_imagen": 0}, "no separa las dos tiras"),
    ({"pixel_mm_columnas": 0.06}, "píxel no cuadrado"),
    ({"referencia": []}, "lista de etiquetas"),
    ({"referencia": [9]}, "referencia está vacía"),
    ({"fila0": 20}, "no está dentro de la tira"),
])
def test_inadequate_or_unverified_inputs_are_refused_with_the_reason(over, msg):
    p, data, _, _ = _case(**over)
    if "sha256_imagen" in over or "sha256_tira" in over:
        p.update(over)
    rec = weblab.execute("2d.comparar", p, data)["record"]
    assert rec["status"] == "entrada_rechazada"
    assert msg in rec["errors"][0], rec["errors"]


def test_the_comparison_is_offered_only_where_a_manual_reference_and_an_image_exist():
    with_rule = [e for e in CATALOGUE["especimenes"] if e.get("comparacion_umbral")]
    # 7 volúmenes de Qiu menos los 3 cuyo cuerpo no pasa la comprobación de cabeceras (ERRATA E34)
    assert {e["conjunto"] for e in with_rule} == {"qiu2021"} and len(with_rule) == 4
    for e in CATALOGUE["especimenes"]:
        c = e.get("comparacion_umbral")
        if not c:
            continue
        by_value = {x["valor"]: x for x in e["etiquetas"]}
        assert set(c["referencia"]) <= set(by_value)
        assert all(by_value[v]["origen"] == "manual" for v in c["referencia"])
        assert e.get("imagen") != "no_descargada" and any(d["tipo"] == "imagen" for d in e["derivados"])
        assert e["espaciado_vista_mm"] and "vóxeles de BV quedan fuera de BODY" in c["nota"]
    # MusMorph (propagadas), Matula (sin imagen) y LAMA (atlas, sin escala) no la tienen
    for conj in ("musmorph_impc", "matula2021", "lama_e145"):
        assert not any(e.get("comparacion_umbral") for e in CATALOGUE["especimenes"] if e["conjunto"] == conj)


def test_the_viewer_operation_is_in_the_browser_parity_cases():
    assert "2d.comparar" in weblab.VIEWER_OPS and "agreement" in weblab.BROWSER_MODULES
    assert any(op == "2d.comparar" for op, _, _ in weblab.PARITY_CASES)


STRIPS = ROOT / "results" / "bioimagen"


@pytest.mark.skipif(not (STRIPS / "files").exists(), reason="derivados de bioimagen no construidos (fuera de git)")
def test_on_a_real_qiu_slice_the_engine_reproduces_the_published_derivative_and_reports_the_agreement():
    e = next(x for x in CATALOGUE["especimenes"] if x["id"] == "qiu2021-20170207_En1_E13_E2a")
    d = {(x["eje"], x["tipo"]): x for x in e["derivados"]}
    im, lb = d[(0, "imagen")], d[(0, "etiquetas")]
    bi, bl = (STRIPS / im["archivo"]).read_bytes(), (STRIPS / lb["archivo"]).read_bytes()
    assert _sha(bi) == im["sha256"] and _sha(bl) == lb["sha256"]
    k = im["indice_original"].index(88)
    p = {"especimen": e["id"], "eje": 0, "indice_original": 88, "origen_etiqueta": "manual", "alto": im["alto_corte"],
         "ancho": im["ancho_corte"], "fila0": k * im["alto_corte"], "referencia": e["comparacion_umbral"]["referencia"],
         "segmentador": "otsu", "pixel_mm_filas": 0.05, "pixel_mm_columnas": 0.05, "bytes_imagen": len(bi),
         "sha256_imagen": im["sha256"], "sha256_tira": lb["sha256"]}
    rec = weblab.execute("2d.comparar", p, bi + bl)["record"]
    assert rec["status"] == "ok"
    # valores obtenidos el 13 dic 2026 en CPython y en el navegador (Pyodide), iguales en los dos
    assert rec["result"]["pixeles"] == {"coinciden": 8590, "solo_automatica": 4011, "solo_referencia": 622}
    assert rec["result"]["metricas"]["dice"] == pytest.approx(0.788, abs=5e-4)
