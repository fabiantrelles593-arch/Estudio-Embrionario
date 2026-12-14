"""Laboratorio 7: ficha de fiabilidad técnica de cada espécimen del visor (``portal/fiabilidad.json``).

Lee la ficha del visor (``portal/bioimagen.json``), abre los originales locales que ella declara, comprueba que su huella
SHA-256 coincide y aplica ``geovida.reliability``. No toca los originales ni escribe imágenes.

* Qiu 2021: imagen completa, vóxel de 50 µm. La referencia para el acuerdo es la misma del laboratorio 3 del visor
  (unión de BODY y BV) y solo se usa cuando las dos cabeceras coinciden con la de la imagen.
* MusMorph E15.5: la imagen con paso 2 (54 µm), la misma resolución que muestra el visor; un volumen de 723 × 567 × 486
  a resolución completa no cabe en la memoria de este equipo junto con las transformadas de distancia. Sus etiquetas se
  propagaron desde un atlas: no hay referencia para el acuerdo ni topología propia que medir.
* Matula 2021 y el atlas LaMA: la imagen de intensidades no se descargó; solo hay máscaras. El certificado se abstiene.

Uso::

    python scripts/build_fiabilidad.py --data data          # escribe portal/fiabilidad.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import minc, realdata, reliability  # noqa: E402
from geovida.budget import GREEN, RED  # noqa: E402

MUSMORPH_STEP = 2
OUT = ROOT / "portal" / "fiabilidad.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def checked(path: Path, declared: dict) -> Path:
    if not path.exists():
        raise SystemExit(f"falta {path}: la ficha del visor lo declara")
    if sha256(path) != declared["sha256"]:
        raise SystemExit(f"{path.name}: la huella no coincide con portal/bioimagen.json")
    return path


def qiu(esp: dict, data: Path) -> dict:
    folder = data / "external/ieee_qiu2021/nii/nii_train" / esp["estadio"]
    img_d, body_d, bv_d = esp["original"]
    image = realdata.load_volume(checked(folder / img_d["archivo"], img_d))[0]
    spacing = tuple(float(s) for s in esp["espaciado_mm"])
    rec = {"imagen_analizada": {"archivo": img_d["archivo"], "sha256": img_d["sha256"], "forma": list(image.shape),
                                "espaciado_mm": list(spacing), "paso": 1},
           "certificado": reliability.certificate_rows(image, spacing)}
    comp = esp.get("comparacion_umbral")
    if comp:
        body = realdata.load_volume(checked(folder / body_d["archivo"], body_d))[0] > 0.5
        bv = realdata.load_volume(checked(folder / bv_d["archivo"], bv_d))[0] > 0.5
        ref = body | bv
        rec["acuerdo"] = {"referencia": comp["nombre"], "origen": "manual",
                          "nota": "Umbral de toda la imagen frente a la máscara manual (como H11 para el cuerpo).",
                          "filas": reliability.agreement_rows(image, spacing, ref)}
        rec["margen_referencia"] = {"referencia": comp["nombre"], **reliability.reference_margin(ref, spacing)}
    else:
        why = esp.get("comparacion_umbral_motivo") or "sin referencia manual adecuada"
        rec["acuerdo"] = {"motivo": why}
        rec["margen_referencia"] = {"motivo": why}
    return rec


def musmorph(esp: dict, data: Path) -> dict:
    img_d = esp["original"][0]
    arr, spacing, _ = minc.load_minc(checked(data / "external/musmorph/impc_e15_5" / img_d["archivo"], img_d))
    s = MUSMORPH_STEP
    image = np.ascontiguousarray(arr[::s, ::s, ::s])
    del arr
    sp = tuple(round(float(x) * s, 6) for x in spacing)
    why = ("Las etiquetas de MusMorph se propagaron desde un atlas por registro: no son una anotación de este "
           "espécimen, así que no sirven de referencia para el acuerdo y su topología es la del atlas.")
    return {"imagen_analizada": {"archivo": img_d["archivo"], "sha256": img_d["sha256"], "forma": list(image.shape),
                                 "espaciado_mm": list(sp), "paso": s,
                                 "nota": "Paso 2 en cada eje, la resolución que muestra el visor (declarado)."},
            "certificado": reliability.certificate_rows(image, sp),
            "acuerdo": {"motivo": why}, "margen_referencia": {"motivo": why}}


def without_image(esp: dict) -> dict:
    why = ("La imagen de intensidades de este conjunto no se descargó; solo están sus máscaras. El certificado mide "
           "la imagen, así que se abstiene.")
    return {"imagen_analizada": None, "certificado": None, "certificado_motivo": why,
            "acuerdo": {"motivo": "Sin imagen no hay segmentación automática que comparar."},
            "margen_referencia": {"motivo": "No calculado: el laboratorio 7 solo evalúa especímenes con imagen."}}


def build(data: Path) -> dict:
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    recs = []
    for esp in cat["especimenes"]:
        t0 = time.time()
        if esp["conjunto"] == "qiu2021":
            rec = qiu(esp, data)
        elif esp["conjunto"].startswith("musmorph"):
            rec = musmorph(esp, data)
        else:
            rec = without_image(esp)
        rec["veredicto"] = reliability.verdict(rec["certificado"], rec.get("certificado_motivo"))
        reliability.annotate(rec, esp["conjunto"] == "qiu2021")
        rec["cadena"] = {"estado": "no aplica", "motivo": reliability.CHAINGUARD_NOT_APPLICABLE}
        recs.append({"id": esp["id"], "conjunto": esp["conjunto"], "estadio": esp["estadio"], **rec})
        print(f"  {esp['id']}: {rec['veredicto']['estado']} ({time.time() - t0:.0f} s)", flush=True)
    return {
        "version": 1,
        "aviso": ("Fiabilidad técnica de una medida automática dentro del dominio documentado del certificado. "
                  "Abstenerse es un resultado válido. La imagen se muestra siempre, con o sin certificado. "
                  "Solo investigación y educación: sin interpretación clínica."),
        "fuente": {"ficha_visor": "portal/bioimagen.json",
                   "ficha_visor_sha256": hashlib.sha256((ROOT / "portal" / "bioimagen.json").read_bytes()).hexdigest(),
                   "modelos": "src/geovida/frozen/h9_frozen.json", "perfil_declarado": reliability.PROFILE,
                   "segmentadores": list(reliability.SEGMENTERS)},
        "umbrales": {"verde": GREEN, "rojo": RED},
        "modulos": list(reliability.MODULES),
        "limites": reliability.limits(),
        "generado_por": "scripts/build_fiabilidad.py",
        "especimenes": recs,
    }


def reannotate(path: Path) -> None:
    """Aplica de nuevo los avisos (``reliability.annotate``) a una ficha ya calculada, sin repetir el cálculo."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    for rec in doc["especimenes"]:
        rec.pop("aviso_topologia", None)
        reliability.annotate(rec, rec["conjunto"] == "qiu2021")
    doc["limites"] = reliability.limits()
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--reanotar", help="ficha ya calculada a la que solo se le aplican de nuevo los avisos")
    a = ap.parse_args(argv)
    if a.reanotar:
        reannotate(Path(a.reanotar))
        print(f"reanotado {a.reanotar}")
        return 0
    doc = build(Path(a.data))
    Path(a.out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"escrito {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
