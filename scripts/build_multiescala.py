"""Laboratorio 6: validación multiescala de los especímenes del visor (``portal/multiescala.json``).

Para cada espécimen con imagen (7 de Qiu 2021 y 6 de MusMorph) mide a ×1, ×2 y ×4:

* sus máscaras (``geovida.multiscale.mask_axis``): las manuales de Qiu cuya cabecera coincide con la imagen y, en
  MusMorph, el embrión entero (unión de las etiquetas propagadas);
* su imagen, resegmentada y certificada (``geovida.multiscale.image_axis``).

Añade la deriva ×2 de los 231 perfiles de Qiu 2021 (``results/profiles/qiu_profiles.json``) por estadio.
Los originales se abren con las mismas comprobaciones de huella que el laboratorio 7 (``build_fiabilidad.checked``).
MusMorph empieza en paso 2 (54 µm), la resolución del visor y del laboratorio 7.

Uso::

    python scripts/build_multiescala.py --data data --perfiles results/profiles/qiu_profiles.json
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_fiabilidad import MUSMORPH_STEP, checked  # noqa: E402
from geovida import minc, multiscale, p3_data, realdata  # noqa: E402
from geovida.reliability import PROFILE, SEGMENTERS  # noqa: E402

OUT = ROOT / "portal" / "multiescala.json"
QIU_STAGES = ("E10", "E11", "E11.5", "E12", "E12.5", "E13", "E14")


def qiu(esp: dict, data: Path) -> dict:
    folder = data / "external/ieee_qiu2021/nii/nii_train" / esp["estadio"]
    img_d, body_d, bv_d = esp["original"]
    image = realdata.load_volume(checked(folder / img_d["archivo"], img_d))[0]
    sp = tuple(float(s) for s in esp["espaciado_mm"])
    masks = {"organismo": realdata.load_volume(checked(folder / body_d["archivo"], body_d))[0] > 0.5,
             "ventriculos_cerebrales": realdata.load_volume(checked(folder / bv_d["archivo"], bv_d))[0] > 0.5}
    p3 = esp["perfil_3d"]
    estructuras = [{"id": s["id"], "nombre": s["nombre"], "origen": "manual",
                    **multiscale.mask_axis(masks[s["id"]], sp, "manual")} for s in p3["estructuras"]]
    excluidas = [{"id": s["id"], "nombre": s["nombre"], "motivo": s["motivo"]} for s in p3["excluidas"]]
    comp = esp.get("comparacion_umbral")
    ref_v = float((masks["organismo"] | masks["ventriculos_cerebrales"]).sum() * np.prod(sp)) if comp else None
    return {"imagen": {"archivo": img_d["archivo"], "sha256": img_d["sha256"], "forma": list(image.shape),
                       "voxel_mm": list(sp), "paso_inicial": 1},
            "mascaras": estructuras, "mascaras_excluidas": excluidas,
            "referencia_imagen": ({"nombre": comp["nombre"], "volumen_mm3": ref_v} if comp else
                                  {"motivo": esp.get("comparacion_umbral_motivo") or "sin referencia manual adecuada"}),
            "imagen_escalas": multiscale.image_axis(image, sp, ref_v)}


def musmorph(esp: dict, data: Path) -> dict:
    img_d, seg_d = esp["original"][0], esp["original"][1]
    folder = data / "external/musmorph/impc_e15_5"
    arr, spacing, _ = minc.load_minc(checked(folder / img_d["archivo"], img_d))
    s = MUSMORPH_STEP
    image = np.ascontiguousarray(arr[::s, ::s, ::s])
    shape = arr.shape
    del arr
    lab, box, _, _, _ = p3_data.load_labels(checked(folder / seg_d["archivo"], seg_d))
    union = np.zeros(shape, bool)
    union[box] = lab > 0
    del lab
    union = np.ascontiguousarray(union[::s, ::s, ::s])
    sp = tuple(round(float(x) * s, 6) for x in spacing)
    return {"imagen": {"archivo": img_d["archivo"], "sha256": img_d["sha256"], "forma": list(image.shape),
                       "voxel_mm": list(sp), "paso_inicial": s,
                       "nota": "La escala inicial ya es la de paso 2 (54 µm), la del visor; ×2 y ×4 parten de ella."},
            "mascaras": [{"id": "embrion", "nombre": "Embrión entero (unión de las etiquetas propagadas)",
                          "origen": "propagada_por_registro", **multiscale.mask_axis(union, sp, "propagada_por_registro")}],
            "mascaras_excluidas": [],
            "referencia_imagen": {"motivo": "Las etiquetas de MusMorph se propagaron desde un atlas: no son una "
                                            "referencia del espécimen para el umbral."},
            "imagen_escalas": multiscale.image_axis(image, sp, None)}


def build(data: Path, profiles_path: Path) -> dict:
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    recs = []
    for esp in cat["especimenes"]:
        if esp["conjunto"] == "qiu2021":
            fn = qiu
        elif esp["conjunto"].startswith("musmorph"):
            fn = musmorph
        else:
            continue
        t0 = time.time()
        rec = fn(esp, data)
        rec["certificado_resumen"] = multiscale.certificate_summary(rec["imagen_escalas"])
        recs.append({"id": esp["id"], "conjunto": esp["conjunto"], "estadio": esp["estadio"], **rec})
        print(f"  {esp['id']}: {time.time() - t0:.0f} s", flush=True)
    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
    sin_imagen = [{"id": e["id"], "motivo": "Solo máscaras: la imagen de intensidades no se descargó."}
                  for e in cat["especimenes"] if e.get("imagen") == "no_descargada"]
    return {
        "version": 1,
        "aviso": ("La escala es una dimensión de la medición, no del espécimen: medir con vóxeles más grandes no crea "
                  "otro embrión ni otro estadio. Solo investigación y educación: sin interpretación clínica."),
        "fuente": {"ficha_visor_sha256": hashlib.sha256((ROOT / "portal" / "bioimagen.json").read_bytes()).hexdigest(),
                   "perfiles_sha256": hashlib.sha256(profiles_path.read_bytes()).hexdigest(),
                   "perfil_declarado": PROFILE, "segmentadores": list(SEGMENTERS), "factores": list(multiscale.FACTORS),
                   "operacion": "promedio de bloques 2×2×2 (scaleaxis.block_mean); en las máscaras, umbral 0,5 tras promediar"},
        "limites": multiscale.limits(),
        "generado_por": "scripts/build_multiescala.py (geovida.multiscale)",
        "especimenes": recs,
        "sin_imagen": sin_imagen,
        "conjunto_qiu": {"perfiles": len(profiles), "unidad": "exploración (la pregunta es sobre la medición)",
                         "tau": 0.10, "regla": "medida fiable si su deriva ×2 ≤ τ/2 = 0,05",
                         "filas": multiscale.dataset_drift(profiles, QIU_STAGES)},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default="data")
    ap.add_argument("--perfiles", default="results/profiles/qiu_profiles.json")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    doc = build(Path(a.data), Path(a.perfiles))
    Path(a.out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"escrito {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
