"""Ejecuta el motor sobre las muestras de demostración y deja registros y recursos de dibujo en ``results/demo/``.

    python scripts/build_demo_runs.py

Selección fija, sin elegir casos por su resultado:
* HC18: 6 imágenes equiespaciadas (orden alfabético, una de cada ⌊n/6⌋) de la partición de prueba de H27
  (``results/h27/reparto.json``). Cambio declarado: la primera regla (las 4 primeras) dio 4 amarillas, porque las
  primeras del orden alfabético no representan la lista (21 amarillas de 208 en H27); el reparto equiespaciado cubre
  toda la partición. Ninguna de las dos reglas mira la luz de cada caso.
* Qiu 2021: el primer volumen (orden alfabético) de ``nii_test`` que tiene máscara de cuerpo (``_BODY_labels``).
* Serie 4D: en cada carpeta de estadio de ``nii_train`` (E10 … E14), el primer volumen (orden alfabético) cuya
  máscara de cuerpo **pasa la comprobación de cabeceras** sin exenciones. Los rechazados quedan registrados (en E10,
  E11.5 y E12.5 el primero trae la máscara con otro vóxel y el origen desplazado, el defecto documentado en H11). Un
  embrión distinto por estadio: serie **transversal**, no seguimiento. La regla no mira ninguna medida.

``results/demo/`` no se sube al repositorio (ADR-006: imágenes y resultados por imagen en local). El portal v2 lo
incorpora si existe.
"""
from __future__ import annotations

import base64
import io
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import demo_runs, h11, h27, passport  # noqa: E402
from geovida.ontology import StageRecord  # noqa: E402

OUT = ROOT / "results" / "demo"
HC_DIR = ROOT / "data" / "hc18" / "training_set"
HC_CSV = ROOT / "data" / "hc18" / "raw" / "training_set_pixel_size_and_HC.csv"
QIU = ROOT / "data" / "external" / "ieee_qiu2021" / "nii" / "nii_test"
QIU_TRAIN = ROOT / "data" / "external" / "ieee_qiu2021" / "nii" / "nii_train"
N_HC18 = 6
MAX_TRIES = 6   # serie 4D: archivos probados por estadio hasta el primero que pasa la comprobación de cabeceras


def png(arr: np.ndarray, max_side: int = 420) -> tuple[str, float]:
    from PIL import Image
    a = np.asarray(arr, dtype=float)
    lo, hi = np.percentile(a, 0.5), np.percentile(a, 99.5)
    a = np.clip((a - lo) / (hi - lo + 1e-9) * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    s = min(1.0, max_side / max(im.size))
    if s < 1:
        im = im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode(), s


def contours(mask, scale: float, step: int = 2) -> list[list[float]]:
    from skimage.measure import find_contours
    if mask is None or not np.asarray(mask).any():
        return []
    out = []
    for c in find_contours(np.asarray(mask, dtype=float), 0.5):
        if len(c) < 8:
            continue
        out.append([round(float(v) * scale, 1) for p in c[::step] for v in (p[1], p[0])])
    return out


def load_net():
    torch = h27._torch()
    net = h27.UNet2D()
    net.load_state_dict(torch.load(str(ROOT / "results" / "h27" / "h27_net.pt"), map_location="cpu"))
    net.eval()
    return net


def hc18_cases() -> list[dict]:
    rep = json.loads((ROOT / "results" / "h27" / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(HC_CSV)
    test = sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == "prueba")
    meta = {r["filename"]: r for r in rows}
    step = len(test) // N_HC18
    return [meta[test[i * step]] for i in range(N_HC18)]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = json.loads((ROOT / "results" / "h27" / "h27_frozen.json").read_text(encoding="utf-8"))
    net = load_net()
    records, assets = [], {}
    for c in hc18_cases():
        fn = c["filename"]
        rec, a = demo_runs.run_2d_hc18(HC_DIR / fn, HC_DIR / fn.replace(".png", "_Annotation.png"),
                                       c["pixel_mm"], c["hc_mm"], net, frozen)
        records.append(rec)
        if a.get("gray") is not None:
            src, s = png(a["gray"], 520)
            assets[rec["id"]] = {"img": src, "scale": s, "ref": contours(a["ref"], s), "mask": contours(a.get("mask"), s)}
        print(rec["id"], rec["status"], rec["result"].get("luz"), rec["elapsed_s"], "s")

    pairs = sorted(p for p in QIU.rglob("*_BODY_labels.nii"))
    img_path = pairs[0].with_name(pairs[0].name.replace("_BODY_labels", ""))
    rec3, a3 = demo_runs.run_3d_volume(img_path, pairs[0], declared_units=h11.QIU2021_UNITS,
                                       extra_input={"etapa": pairs[0].parent.name + " (carpeta del conjunto; días de gestación del ratón)"})
    records.append(rec3)
    print(rec3["id"], rec3["status"], rec3["elapsed_s"], "s", rec3["errors"][:1])
    if rec3["status"] == "ok":
        sl = demo_runs.central_slices(a3["image"], a3["mask"])
        st = demo_runs.slice_stack(a3["image"], a3["mask"])
        planes = {}
        for name, ax in demo_runs.SLICE_AXES:
            im, m = sl[name]
            src, s = png(im.T, 360)
            stack = []
            for k, im_k, m_k in st[name]:
                src_k, s_k = png(im_k.T, 360)
                stack.append({"k": k, "img": src_k, "mask": contours(m_k.T, s_k, 1)})
            planes[name] = {"img": src, "mask": contours(m.T, s, 1), "k0": sl["centro_ijk"][ax],
                            "n": int(a3["image"].shape[ax]), "stack": stack}
        v, f = a3["verts"], a3["faces"]
        assets[rec3["id"]] = {"planes": planes, "centro_ijk": sl["centro_ijk"],
                              "verts": [round(float(x), 3) for x in v.ravel()], "faces": f.ravel().astype(int).tolist()}
        rec5, _ = demo_runs.run_scale(a3["mask"], a3["spacing"], {"archivo": rec3["input"]["mascara"],
                                                                   "sha256": rec3["input"]["sha256_mascara"],
                                                                   "origen": rec3["id"], **demo_runs.QIU2021})
        records.append(rec5)
        print(rec5["id"], rec5["status"], rec5["elapsed_s"], "s")
    # Serie 4D transversal: un embrión distinto por estadio (primer archivo de cada carpeta de nii_train).
    stage_recs = []
    for d in sorted((p for p in QIU_TRAIN.iterdir() if p.is_dir() and p.name.startswith("E")), key=lambda p: demo_runs.stage_days(p.name)):
        for body in sorted(d.glob("*_BODY_labels.nii"))[:MAX_TRIES]:
            img = body.with_name(body.name.replace("_BODY_labels", ""))
            r, a = demo_runs.run_3d_volume(img, body, declared_units=h11.QIU2021_UNITS, max_faces=5000,
                                           extra_input={"etapa": d.name + " (días post coito, notación del conjunto)",
                                                        "etapa_codigo": d.name, "uso": "serie 4D"})
            records.append(r)
            print(r["id"], d.name, r["status"], r["result"].get("volumen_mm3"), r["elapsed_s"], "s")
            if r["status"] == "ok":
                stage_recs.append(r)
                assets[r["id"]] = {"verts": [round(float(x), 3) for x in a["verts"].ravel()], "faces": a["faces"].ravel().astype(int).tolist()}
                break
    # Pasaportes por espécimen (GEOVIDA-TRACE A) con dos estructuras: cuerpo y ventrículos cerebrales (máscaras de los autores).
    passports = []
    for r in stage_recs:
        img = QIU_TRAIN / r["input"]["etapa_codigo"] / r["input"]["archivo"]
        bv_path = img.with_name(img.name.replace(".nii", "_BV_labels.nii"))
        rbv, _ = demo_runs.run_3d_volume(img, bv_path, declared_units=h11.QIU2021_UNITS, max_faces=800,
                                         extra_input={"etapa_codigo": r["input"]["etapa_codigo"], "uso": "pasaporte", "estructura": "ventriculos_cerebrales"})
        records.append(rbv)
        st = StageRecord("Mus musculus", None, None, demo_runs.stage_days(r["input"]["etapa_codigo"]), "dias_post_coito",
                         demo_runs.QIU2021["dataset"], demo_runs.QIU2021["modalidad"], segmentation_reference="manual publicada")
        seg = "Segmentación manual publicada por los autores (Qiu et al. 2021)"
        passports.append(passport.build_passport(st, r, [passport.structure_entry("organismo", r, seg),
                                                         passport.structure_entry("ventriculos_cerebrales", rbv, seg)],
                                                 warnings=["Unidades tomadas del artículo: la cabecera no las declara."]))
        print("pasaporte", passports[-1]["id"], r["input"]["etapa_codigo"], rbv["status"], rbv["result"].get("volumen_mm3"))
    (OUT / "passports.json").write_text(json.dumps(passports, ensure_ascii=False, indent=1), encoding="utf-8")
    rec4, _ = demo_runs.run_stage_series(stage_recs)
    records.append(rec4)
    print(rec4["id"], rec4["status"], rec4["result"].get("serie", {}).get("tendencia_cohorte"))
    (OUT / "runs.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "assets.json").write_text(json.dumps(assets, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(OUT / "runs.json", len(records), "ejecuciones;", (OUT / "assets.json").stat().st_size, "bytes de recursos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
