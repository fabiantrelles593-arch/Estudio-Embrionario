"""Laboratorio web (geovida.weblab): el portal ejecuta el motor real en el navegador.

Si alguien sustituyera una operación por un cálculo propio, si una entrada sin escala o sin vóxel se midiera igual, si
el certificado verificado dejara pasar un resultado alterado, si el navegador necesitara un módulo que el sitio no
copia o si el código publicado no fuera el del repositorio, estas pruebas fallarían.
"""
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import weblab  # noqa: E402
from geovida.provenance import git_blob_sha  # noqa: E402


@pytest.fixture(scope="module")
def parity():
    return weblab.parity_run()


def test_every_operation_runs_on_its_parity_case(parity):
    assert {c["op"] for c in parity["casos"]} == set(weblab.OPS)
    assert all(c["estado"] in ("ok", "abstiene") for c in parity["casos"]), [(c["op"], c["estado"]) for c in parity["casos"]]


def test_parity_check_passes_against_itself_and_flags_a_change(parity):
    ok = weblab.parity_check(json.loads(json.dumps(parity)))
    assert ok["casos_iguales"] == ok["casos_total"] == len(weblab.PARITY_CASES)
    bad = json.loads(json.dumps(parity))
    bad["casos"][2]["resultado"]["medidas"]["volume"] *= 1.01
    assert weblab.parity_check(bad)["casos_iguales"] == ok["casos_total"] - 1


def test_records_carry_input_hash_code_hashes_and_the_original_request():
    rec = weblab.execute("3d.fantoma", {"forma": "torus", "t": 1, "t_sobre_h": 6, "semilla": 1})["record"]
    assert rec["status"] == "ok" and re.fullmatch(r"[0-9a-f]{64}", rec["input"]["sha256"])
    for m in ("phantoms", "imaging", "segment", "measure", "topology", "weblab"):
        assert rec["version"][m] == git_blob_sha((ROOT / "src" / "geovida" / f"{m}.py").read_bytes())
    assert rec["solicitud"]["op"] == "3d.fantoma" and rec["result"]["medidas"]["b1_26"] == 1   # un toro tiene un túnel


def test_inputs_without_a_declared_scale_are_refused_not_guessed():
    png, _ = weblab._case_bytes("png_elipse")
    npy, _ = weblab._case_bytes("npy_esfera_hueca")
    assert weblab.execute("2d.mascara", {}, png)["record"]["status"] == "entrada_rechazada"
    assert weblab.execute("3d.mascara", {}, npy, "m.npy")["record"]["status"] == "entrada_rechazada"
    assert weblab.execute("3d.mascara", {"vox_x": 1, "vox_y": 1, "vox_z": 1}, b"no es un volumen", "m.nii")["record"]["status"] == "entrada_rechazada"
    r = weblab.execute("2d.mascara", {"pixel_mm": 0.1}, png)["record"]
    assert r["status"] == "ok" and abs(r["result"]["eje_mayor_mm"] - 16.0) < 0.2   # semieje de 80 px a 0,1 mm/px


def test_two_uploaded_masks_are_compared_by_the_engine_and_never_guessed():
    from geovida.agreement import compare_masks
    from PIL import Image
    import io

    pair, fn = weblab._case_bytes("png_par_mascaras")
    k = int(fn.rsplit(".", 1)[1])
    p = {"pixel_mm": 0.1, "origen_a": "automatica", "origen_b": "manual", "bytes_a": k}
    rec = weblab.execute("2d.acuerdo", p, pair)["record"]
    assert rec["status"] == "ok"
    # el resultado es el de agreement.compare_masks sobre las mismas máscaras, sin cálculo propio
    a, b = (np.asarray(Image.open(io.BytesIO(x)).convert("L")) > 127 for x in (pair[:k], pair[k:]))
    ref = compare_masks(a, b, spacing=(0.1, 0.1))
    assert all(math.isclose(rec["result"]["metricas"][m], ref[m], rel_tol=1e-5)   # el registro guarda 6 cifras
               for m in ("dice", "iou", "hd95_pooled", "assd"))
    assert rec["input"]["sha256_a"] != rec["input"]["sha256_b"]
    assert "el acuerdo no es exactitud" in rec["params"]["alcance"]
    v = weblab.verify(rec, pair)
    assert v["resultado_identico"] and v["huella_entrada_coincide"]
    assert "no repetida" in weblab.verify(rec, pair[:k])["repeticion"]
    # sin escala, sin la segunda máscara, con tamaños distintos o con un origen inventado: se niega
    rejected = lambda q, d: weblab.execute("2d.acuerdo", q, d)["record"]   # noqa: E731
    assert "escala" in rejected({**p, "pixel_mm": None}, pair)["errors"][0]
    assert rejected({k_: v_ for k_, v_ in p.items() if k_ != "bytes_a"}, pair)["status"] == "entrada_rechazada"
    small = io.BytesIO()
    Image.fromarray((a[:60, :70] * 255).astype(np.uint8)).save(small, "PNG")
    r = rejected({**p, "bytes_a": len(small.getvalue())}, small.getvalue() + pair[k:])
    assert r["status"] == "entrada_rechazada" and "tamaños distintos" in r["errors"][0]
    assert rejected({**p, "origen_b": "experto"}, pair)["status"] == "entrada_rechazada"
    # una referencia que no se declara manual no se presenta como medida de exactitud
    auto = weblab.execute("2d.acuerdo", {**p, "origen_b": "automatica"}, pair)["record"]
    assert "acuerdo entre dos segmentaciones" in auto["params"]["alcance"]


def test_two_uploaded_volumes_are_compared_on_the_same_grid_and_never_resampled():
    from geovida.agreement import compare_masks
    import io

    pair, fn = weblab._case_bytes("npy_par_volumenes")
    k = int(fn.rsplit(".", 1)[1])
    p = {"vox_x": 0.05, "vox_y": 0.05, "vox_z": 0.08, "formato_a": ".npy", "formato_b": ".npy",
         "origen_a": "automatica", "origen_b": "manual", "bytes_a": k}
    rec = weblab.execute("3d.acuerdo", p, pair)["record"]
    assert rec["status"] == "ok"
    # el resultado es el de agreement.compare_masks con el vóxel anisótropo declarado, sin cálculo propio
    a, b = (np.load(io.BytesIO(x)) > 0 for x in (pair[:k], pair[k:]))
    ref = compare_masks(a, b, spacing=(0.05, 0.05, 0.08))
    assert all(math.isclose(rec["result"]["metricas"][m], ref[m], rel_tol=1e-5, abs_tol=1e-6)   # 6 decimales
               for m in ("dice", "iou", "hd95_pooled", "assd", "size_a", "size_b"))
    assert rec["result"]["unidades"]["size_a"] == "mm³"
    assert "el acuerdo no es exactitud" in rec["params"]["alcance"]
    v = weblab.verify(rec, pair)
    assert v["resultado_identico"] and v["huella_entrada_coincide"]
    assert "no repetida" in weblab.verify(rec, pair[:k])["repeticion"]
    rejected = lambda q, d: weblab.execute("3d.acuerdo", q, d)["record"]   # noqa: E731
    # sin vóxel, sin la segunda máscara, con un formato no admitido o un origen inventado: se niega
    assert "vóxel" in rejected({**p, "vox_z": None}, pair)["errors"][0]
    assert rejected({k_: v_ for k_, v_ in p.items() if k_ != "bytes_a"}, pair)["status"] == "entrada_rechazada"
    assert rejected({**p, "formato_b": ".nii"}, pair)["status"] == "entrada_rechazada"
    assert rejected({**p, "origen_a": "experto"}, pair)["status"] == "entrada_rechazada"
    # otra forma: no se remuestrea
    small = io.BytesIO()
    np.save(small, a[:20].astype(np.uint8))
    r = rejected({**p, "bytes_a": len(small.getvalue())}, small.getvalue() + pair[k:])
    assert r["status"] == "entrada_rechazada" and "formas distintas" in r["errors"][0]
    # una etiqueta que no está en A: máscara vacía, no un Dice de cero inventado
    assert "vacía" in rejected({**p, "etiqueta": 7}, pair)["errors"][0]
    auto = weblab.execute("3d.acuerdo", {**p, "origen_b": "desconocido"}, pair)["record"]
    assert "acuerdo entre dos segmentaciones" in auto["params"]["alcance"]


def test_a_series_that_is_not_what_it_declares_is_rejected():
    csv = "especimen,tiempo,valor\na,1,1\nb,2,2\nc,3,4\n"
    p = {"csv": csv, "organismo": "Mus musculus", "modalidad": "prueba", "base_temporal": "dias_post_coito"}
    assert weblab.execute("4d.serie", {**p, "tipo": "transversal"})["record"]["status"] == "ok"
    r = weblab.execute("4d.serie", {**p, "tipo": "longitudinal"})["record"]
    assert r["status"] == "rechazada" and "longitudinal" in r["result"]["motivo"]


def _as_javascript_json(x):
    """JSON.parse(JSON.stringify(x)) en un navegador: 1.0 vuelve como 1."""
    if isinstance(x, float) and x.is_integer():
        return int(x)
    if isinstance(x, dict):
        return {k: _as_javascript_json(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_as_javascript_json(v) for v in x]
    return x


def test_certificate_verification_accepts_the_original_and_catches_an_edit():
    rec = weblab.execute("cert.fantoma", {"forma": "ball", "t": 1, "t_sobre_h": 12, "semilla": 1})["record"]
    assert rec["certificado_id"].startswith("GV-CERT-")
    v = weblab.verify(_as_javascript_json(json.loads(json.dumps(rec))))
    assert v["certificado_id_coincide"] and v["resultado_identico"] and v["version_codigo_coincide"]
    rec["result"]["volume"]["light"] = "rojo" if rec["result"]["volume"]["light"] == "verde" else "verde"
    v = weblab.verify(rec)
    assert not v["certificado_id_coincide"] and not v["resultado_identico"]


def test_uploaded_inputs_are_only_repeated_with_the_same_file():
    npy, fn = weblab._case_bytes("npy_esfera_hueca")
    rec = weblab.execute("3d.mascara", {"vox_x": 0.05, "vox_y": 0.05, "vox_z": 0.05}, npy, fn)["record"]
    assert rec["result"]["medidas"]["b2_26"] == 1   # una esfera hueca encierra una cavidad
    assert "no repetida" in weblab.verify(rec)["repeticion"]
    assert weblab.verify(rec, npy)["resultado_identico"]


def test_browser_module_list_covers_every_import_of_the_lab():
    code = ("import sys, json; sys.path.insert(0, %r); from geovida import weblab as w; w.parity_run(); "
            "print(json.dumps(sorted(m.split('.', 1)[1] for m in sys.modules if m.startswith('geovida.'))))") % str(ROOT / "src")
    used = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
    assert set(used) <= set(weblab.BROWSER_MODULES), sorted(set(used) - set(weblab.BROWSER_MODULES))


def test_published_engine_files_are_the_repository_files(tmp_path):
    spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
    pv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pv)
    man = pv.export_engine(tmp_path)
    assert man["pyodide"] == weblab.PYODIDE_VERSION and man["operaciones"] == sorted(weblab.OPS)
    for rel, meta in man["archivos"].items():
        assert meta["git_blob_sha"] == git_blob_sha((ROOT / "src" / "geovida" / rel).read_bytes()), rel
        assert (tmp_path / "engine" / "geovida" / rel).read_bytes() == (ROOT / "src" / "geovida" / rel).read_bytes()
    assert len(json.loads((tmp_path / "engine" / "paridad.json").read_text(encoding="utf-8"))["casos"]) == len(weblab.PARITY_CASES)


def test_the_portal_lab_offers_exactly_the_engine_operations():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    block = tpl.split("const WB_OPS = [")[1].split("];")[0]
    assert set(re.findall(r'\{op: "([a-z0-9.]+)"', block)) == set(weblab.OPS) - weblab.MODULE_OPS
    assert "Modo sin servidor" not in tpl and 'data-wb-lab="cert"' in tpl
    assert f"pyodide/v{weblab.PYODIDE_VERSION}/full/" in tpl


def test_algorithm_registry_is_generated_from_the_current_code():
    spec = importlib.util.spec_from_file_location("algoritmos_registro", ROOT / "scripts" / "algoritmos_registro.py")
    ar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ar)
    stored = json.loads((ROOT / "docs" / "software" / "REGISTRO_ALGORITMOS.json").read_text(encoding="utf-8"))
    assert ar.build()["resumen"] == stored["resumen"], "regenere con: python scripts/algoritmos_registro.py"
