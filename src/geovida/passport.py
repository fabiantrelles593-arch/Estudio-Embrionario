"""Pasaporte morfométrico del espécimen (GEOVIDA-TRACE, propuesta A; Mandato V6.0 §6.2).

Reúne, para un espécimen, todo lo que hace falta para reproducir y auditar sus medidas: especie y estadio con su
convención, fuente y licencia, huellas de los archivos, resolución y calibración, versión del código, referencia de
segmentación, medidas y topología **por estructura anatómica**, incertidumbre, estado de certificación, historial de
ejecuciones y advertencias.

* El identificador es un **seudónimo** derivado de la huella del archivo (``SP-`` + 12 hex). No se guarda la ruta
  local ni ningún dato personal; ``build_passport`` rechaza claves que suelen contener datos identificables.
* Lo que no se ha estimado se dice: si no hay incertidumbre calibrada para una estructura o modalidad, el campo lo
  declara en lugar de quedar vacío o inventarse.
"""
from __future__ import annotations

import hashlib
import json

from . import __version__
from .anatomy import lineage
from .ontology import StageRecord

FORBIDDEN_KEYS = {"nombre", "name", "paciente", "patient", "fecha_nacimiento", "birth", "dni", "documento", "direccion",
                  "address", "telefono", "phone", "email", "hospital", "ruta_local", "path"}
NOT_ESTIMATED = "no estimada: no hay incertidumbre calibrada para esta estructura y modalidad"
NO_CERT = "sin certificado: no hay un certificado calibrado para esta estructura y modalidad"


class PassportError(ValueError):
    pass


def pseudonym(file_sha256: str) -> str:
    if len(file_sha256) != 64:
        raise PassportError("se espera la huella SHA-256 del archivo de imagen")
    return "SP-" + hashlib.sha256(("geovida-pasaporte:" + file_sha256).encode()).hexdigest()[:12]


def _scan(obj, where="pasaporte"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                raise PassportError(f"{where}: clave no permitida «{k}» (posible dato personal o ruta local)")
            _scan(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _scan(v, f"{where}[{i}]")


def structure_entry(structure_id: str, record: dict, segmentation: str) -> dict:
    """Una estructura medida, a partir del registro de ``demo_runs.run_3d_volume``."""
    r = record.get("result") or {}
    ok = record["status"] == "ok"
    return {"estructura": structure_id, "linaje": lineage(structure_id), "ejecucion": record["id"], "estado": record["status"],
            "segmentacion": segmentation,
            "medidas": {"volumen_mm3": r.get("volumen_mm3"), "superficie_mc_mm2": r.get("superficie_mc_mm2"),
                        "extension_mm": r.get("extension_mm"), "n_voxeles": r.get("n_voxeles")} if ok else None,
            "topologia": {"betti_26_6": r.get("betti_26_6"), "chi_26": r.get("chi_26"),
                          "betti_6_26": r.get("betti_6_26"), "chi_6": r.get("chi_6")} if ok else None,
            "incertidumbre": NOT_ESTIMATED, "certificacion": NO_CERT,
            "errores": [e.splitlines()[0] for e in record.get("errors", [])]}


def build_passport(stage: StageRecord, image_record: dict, structures: list[dict], warnings: list[str] | None = None) -> dict:
    inp = image_record["input"]
    r = image_record.get("result") or {}
    p = {
        "id": pseudonym(inp["sha256"]),
        "especie": stage.species, "estadio": stage.stage, "sistema_de_estadios": stage.system,
        "edad": stage.age, "convencion_temporal": stage.convention,
        "modalidad": stage.modality, "fuente": inp.get("dataset"), "atribucion": inp.get("atribucion"), "licencia": inp.get("licencia"),
        "imagen": {"archivo": inp.get("archivo"), "sha256": inp["sha256"]},
        "resolucion_mm": r.get("voxel_mm"), "matriz_vox": r.get("forma_vox"),
        "calibracion": {"lectura": image_record["params"].get("lectura"), "unidades_declaradas": image_record["params"].get("unidades_declaradas"),
                        "avisos": r.get("avisos_cabecera", [])},
        "software": {"geovida": __version__, "huellas_de_codigo": image_record["version"]},
        "estructuras": structures,
        "historial": [image_record["id"]] + [s["ejecucion"] for s in structures if s["ejecucion"] != image_record["id"]],
        "advertencias": list(warnings or []),
    }
    _scan(p)
    p["huella_del_pasaporte"] = hashlib.sha256(json.dumps(p, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return p
