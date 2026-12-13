"""Laboratorios 1 y 2 del visor: perfil morfo-topológico 3D de un espécimen real (``weblab 3d.perfil``).

La operación repite, para un espécimen, la tubería de ``scripts/build_qiu_profiles.py``: ``maskqc.topology_qc`` y
``scaleaxis.mask_scale_profile`` por estructura y ``profile.build_profile``. Estas pruebas comprueban que el resultado
es el de esas funciones, que la entrada se verifica y que, con los datos locales, reproduce los perfiles históricos.
"""
import hashlib
import io
import json
import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from geovida import demo_runs, maskqc, profile, scaleaxis, weblab

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
STRUCTS = [{"id": "organismo", "bit": 1}, {"id": "ventriculos_cerebrales", "bit": 2}]


def _bits_png(body, cav):
    bits = body.astype(np.uint8) | (cav.astype(np.uint8) << 1)
    buf = io.BytesIO()
    Image.fromarray(bits.reshape(-1, bits.shape[2])).save(buf, "PNG")
    return buf.getvalue()


def _case(**over):
    z, y, x = np.mgrid[:14, :16, :18]
    body = ((x - 8.5) / 7.5) ** 2 + ((y - 7.5) / 6.5) ** 2 + ((z - 6.5) / 5.5) ** 2 <= 1
    cav = ((x - 8.5) / 2.5) ** 2 + ((y - 7.5) / 2.5) ** 2 + ((z - 6.5) / 2.5) ** 2 <= 1
    body_hollow = body & ~cav                    # una cavidad cerrada: β2 = 1 en el cuerpo
    data = _bits_png(body_hollow, cav)
    p = {"especimen": "prueba", "forma": [14, 16, 18], "voxel_mm": [0.05, 0.05, 0.05], "origen_etiqueta": "manual",
         "estructuras": STRUCTS, "sha256_tira": hashlib.sha256(data).hexdigest()}
    p.update(over)
    return p, data, body_hollow, cav


def test_the_profile_is_exactly_that_of_the_engine_functions():
    p, data, body, cav = _case()
    rec = weblab.execute("3d.perfil", p, data)["record"]
    assert rec["status"] == "ok", rec.get("errors")
    sp = [0.05] * 3
    per = {sid: {"maskqc": maskqc.topology_qc(m), "escala": scaleaxis.mask_scale_profile(m, sp)}
           for sid, m in (("organismo", body), ("ventriculos_cerebrales", cav))}
    want = profile.build_profile("prueba", "", "", per, modality="desconocida", label_origin="manual")
    assert rec["result"]["perfil"] == demo_runs._clean(want)
    assert rec["result"]["perfil"]["estructuras"]["organismo"]["betti_26_6"]["valor"] == [1, 0, 1]   # la cavidad
    assert [n["k"] for n in rec["result"]["escala"]["organismo"]] == [1, 2, 4]
    assert rec["input"]["estructuras"] == {"organismo": int(body.sum()), "ventriculos_cerebrales": int(cav.sum())}
    assert set(rec["version"]) >= {"maskqc", "profile", "scaleaxis", "topology"}
    assert "cada estadio es un embrión distinto" in rec["params"]["alcance"]


def test_propagated_labels_never_get_a_reliable_topology():
    p, data, _, _ = _case(origen_etiqueta="propagada")
    rec = weblab.execute("3d.perfil", p, data)["record"]
    for s in rec["result"]["perfil"]["estructuras"].values():
        assert not s["betti_26_6"]["fiable"] and "heredada del atlas" in s["betti_26_6"]["motivo"]


@pytest.mark.parametrize("over,msg", [
    ({"sha256_tira": "0" * 64}, "huella SHA-256"),
    ({"origen_etiqueta": "atlas"}, "origen de las etiquetas"),
    ({"forma": [14, 16]}, "tres ejes"),
    ({"forma": [14, 18, 16]}, "forma declarada"),
    ({"voxel_mm": None}, "vóxel en mm"),
    ({"voxel_mm": [0.05, 0, 0.05]}, "vóxel"),
    ({"estructuras": []}, "ninguna estructura"),
    ({"estructuras": [{"id": "inventada", "bit": 1}]}, "catálogo anatómico"),
    ({"estructuras": [{"id": "organismo", "bit": 3}]}, "cada estructura es un bit"),
    ({"forma": [400, 400, 400]}, "máximo en el navegador"),
])
def test_unverified_or_undeclared_inputs_are_refused_with_the_reason(over, msg):
    p, data, _, _ = _case(**over)
    rec = weblab.execute("3d.perfil", p, data)["record"]
    assert rec["status"] == "entrada_rechazada" and msg in rec["errors"][0], rec["errors"]


def test_an_empty_structure_is_an_error_in_the_record_not_a_zero():
    z = np.zeros((14, 16, 18), bool)
    z[3:9, 3:9, 3:9] = True
    data = _bits_png(z, np.zeros_like(z))
    p = {"forma": [14, 16, 18], "voxel_mm": [0.05] * 3, "origen_etiqueta": "manual", "estructuras": STRUCTS,
         "sha256_tira": hashlib.sha256(data).hexdigest()}
    rec = weblab.execute("3d.perfil", p, data)["record"]
    assert rec["status"] == "error" and "ventriculos_cerebrales está vacía" in rec["errors"][0]


def test_the_catalogue_publishes_the_full_volume_only_for_qiu_with_both_manual_masks():
    with_profile = [e for e in CATALOGUE["especimenes"] if e.get("perfil_3d")]
    assert {e["conjunto"] for e in with_profile} == {"qiu2021"} and len(with_profile) == 7
    for e in with_profile:
        vol = [d for d in e["derivados"] if d["tipo"] == "volumen_bits"]
        assert len(vol) == 1
        d = vol[0]
        assert [d["cortes"], d["alto_corte"], d["ancho_corte"]] == e["forma"]        # sin submuestrear ni recortar
        assert d["indice_original"] == list(range(e["forma"][0]))
        assert np.prod(e["forma"]) <= weblab.MAX_PROFILE_VOXELS
        kept = [s["bit"] for s in e["perfil_3d"]["estructuras"]]
        excluded = [s["id"] for s in e["perfil_3d"].get("excluidas", [])]
        assert kept and set(kept) <= {1, 2} and len(kept) + len(excluded) == 2
    assert not any(d["tipo"] == "volumen_bits" for e in CATALOGUE["especimenes"] if not e.get("perfil_3d")
                   for d in e["derivados"])


# Lo que rechazó scripts/audit_qiu_masks.py el 3 dic (results/maskqc, fuera de git): el cuerpo de E10, E11.5 y E12.5.
REJECTED_BODY = {"E10", "E11.5", "E12.5"}


def test_masks_rejected_by_the_header_check_are_shown_but_never_measured():
    """ERRATA E34: la ficha marca las máscaras cuya cabecera no coincide con la imagen; siguen en el visor (sus tiras
    se publican) pero no entran en la comparación con el umbral ni en el perfil 3D."""
    qiu = [e for e in CATALOGUE["especimenes"] if e["conjunto"] == "qiu2021"]
    for e in qiu:
        hdr = {x["valor"]: x["cabecera"] for x in e["etiquetas"]}
        assert hdr[2]["coincide"] and hdr[1]["coincide"] == (e["estadio"] not in REJECTED_BODY), e["estadio"]
        assert all("calibcheck" in h["comprobacion"] for h in hdr.values())
        assert {d["tipo"] for d in e["derivados"]} >= {"imagen", "etiquetas"}          # se siguen mostrando
        ids = [s["id"] for s in e["perfil_3d"]["estructuras"]]
        if e["estadio"] in REJECTED_BODY:
            assert "espaciado" in hdr[1]["motivo"] and "organismo" not in ids
            assert [x["id"] for x in e["perfil_3d"]["excluidas"]] == ["organismo"]
            assert "comparacion_umbral" not in e and "no coincide" in e["comparacion_umbral_motivo"]
        else:
            assert ids == ["organismo", "ventriculos_cerebrales"] and e.get("comparacion_umbral")


def test_the_viewer_never_measures_a_rejected_mask():
    src = (ROOT / "web" / "visor" / "src" / "visor.ts").read_text(encoding="utf-8")
    assert "if (et?.cabecera?.coincide === false) return;" in src                 # «Medir con el motor»
    assert "Se dibuja tal como se publicó, sin corregir, y no se mide." in src      # aviso sobre la imagen


def test_the_operation_is_in_the_browser_and_in_the_parity_cases():
    assert "3d.perfil" in weblab.VIEWER_OPS
    assert {"anatomy", "maskqc", "profile", "scaleaxis"} <= set(weblab.BROWSER_MODULES)
    assert any(op == "3d.perfil" for op, _, _ in weblab.PARITY_CASES)


STRIPS = ROOT / "results" / "bioimagen" / "files"
# Salida de scripts/build_qiu_profiles.py (fuera de git); GEOVIDA_QIU_PROFILES apunta a otra copia local.
HISTORICAL = Path(os.environ.get("GEOVIDA_QIU_PROFILES", ROOT / "results" / "profiles" / "qiu_profiles.json"))


@pytest.mark.skipif(not (STRIPS.exists() and HISTORICAL.exists()),
                    reason="derivados de bioimagen o perfiles históricos de Qiu no construidos aquí (fuera de git)")
@pytest.mark.parametrize("sid", [e["id"] for e in CATALOGUE["especimenes"] if e.get("perfil_3d")])
def test_the_browser_profile_reproduces_the_historical_qiu_profile(sid):
    """Mismo espécimen, mismas máscaras, misma regla: el perfil del visor coincide con results/profiles (3 dic 2026)."""
    e = next(x for x in CATALOGUE["especimenes"] if x["id"] == sid)
    d = next(x for x in e["derivados"] if x["tipo"] == "volumen_bits")
    data = (ROOT / "results" / "bioimagen" / d["archivo"]).read_bytes()
    p = {"especimen": sid, "forma": e["forma"], "voxel_mm": e["espaciado_mm"], "origen_etiqueta": "manual",
         "estructuras": [{"id": s["id"], "bit": s["bit"]} for s in e["perfil_3d"]["estructuras"]],
         "sha256_tira": d["sha256"]}
    rec = weblab.execute("3d.perfil", p, data)["record"]
    assert rec["status"] == "ok", rec.get("errors")
    stem = e["original"][0]["archivo"].removesuffix(".nii")
    hist = [h for h in json.loads(HISTORICAL.read_text(encoding="utf-8")) if h["especimen"].endswith("/" + stem)]
    assert hist, stem
    got = rec["result"]["perfil"]["estructuras"]
    for struct, feats in hist[0]["estructuras"].items():
        for name, m in feats.items():
            g = got[struct][name]
            assert g["fiable"] == m["fiable"], (struct, name)
            if name == "betti_26_6":
                assert g["valor"] == m["valor"], (struct, name)
            else:
                assert g["valor"] == pytest.approx(m["valor"], rel=1e-6), (struct, name)
