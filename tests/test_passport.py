"""Pasaporte morfométrico (geovida.passport): seudónimo, sin datos personales, por estructura y reproducible."""
import pytest

from geovida import passport
from geovida.ontology import StageRecord

SHA = "a" * 64


def rec(rid="motor3d.x-1", status="ok", vol=10.0, betti=(1, 0, 0)):
    return {"id": rid, "status": status, "errors": [] if status == "ok" else ["CalibrationError: cabeceras"],
            "input": {"archivo": "e.nii", "sha256": SHA, "dataset": "Qiu 2021", "atribucion": "Qiu et al.", "licencia": "CC BY 4.0"},
            "params": {"lectura": "realdata.load_pair (calibcheck)", "unidades_declaradas": "mm"},
            "version": {"geovida": "0.11", "measure": "0" * 40},
            "result": {"volumen_mm3": vol, "superficie_mc_mm2": 20.0, "extension_mm": [1, 2, 3], "n_voxeles": 80,
                       "betti_26_6": list(betti), "chi_26": 1, "betti_6_26": [1, 0, 0], "chi_6": 1,
                       "voxel_mm": [0.05] * 3, "forma_vox": [10, 10, 10], "avisos_cabecera": []} if status == "ok" else {}}


STAGE = StageRecord("Mus musculus", None, None, 12.0, "dias_post_coito", "Qiu 2021", "ecografía 3D")


def test_passport_has_pseudonym_structures_and_declared_missing_uncertainty():
    body, bv = rec(), rec("motor3d.x-2", vol=0.4, betti=(2, 0, 0))
    p = passport.build_passport(STAGE, body, [passport.structure_entry("organismo", body, "manual publicada"),
                                              passport.structure_entry("ventriculos_cerebrales", bv, "manual publicada")])
    assert p["id"].startswith("SP-") and SHA not in p["id"]
    assert [s["estructura"] for s in p["estructuras"]] == ["organismo", "ventriculos_cerebrales"]
    assert p["estructuras"][1]["linaje"][:2] == ["organismo", "sn"]
    assert all(s["incertidumbre"] == passport.NOT_ESTIMATED and s["certificacion"] == passport.NO_CERT for s in p["estructuras"])
    assert p["historial"] == ["motor3d.x-1", "motor3d.x-2"] and len(p["huella_del_pasaporte"]) == 64


def test_passport_is_deterministic():
    body = rec()
    s = [passport.structure_entry("organismo", body, "manual")]
    assert passport.build_passport(STAGE, body, s)["huella_del_pasaporte"] == passport.build_passport(STAGE, body, s)["huella_del_pasaporte"]


def test_failed_structure_keeps_its_error_and_no_measures():
    e = passport.structure_entry("ventriculos_cerebrales", rec(status="error"), "manual")
    assert e["medidas"] is None and e["errores"][0].startswith("CalibrationError")


def test_personal_data_keys_are_rejected():
    body = rec()
    body["input"]["paciente"] = "x"                       # campos de entrada no previstos: no se copian
    assert "paciente" not in str(passport.build_passport(STAGE, body, []))
    bad = passport.structure_entry("organismo", rec(), "manual")
    bad["ruta_local"] = "C:/Users/..."                    # y si llegan por otra vía, se rechazan
    with pytest.raises(passport.PassportError, match="dato personal"):
        passport.build_passport(STAGE, rec(), [bad])


def test_pseudonym_requires_a_sha256():
    with pytest.raises(passport.PassportError):
        passport.pseudonym("abc")
