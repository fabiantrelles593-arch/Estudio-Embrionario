"""Auditoría de calibración espacial de las cabeceras imagen–máscara de los conjuntos de ratón locales (mandato v3, §6.2).

Solo lee cabeceras. Conjuntos:
* MusMorph IMPC E15.5 (micro-TC, MINC): ``X.mnc`` frente a ``X_Segs.mnc``;
* IEEE DataPort, Qiu et al. 2021 (ecografía 3D de alta frecuencia, NIfTI): ``X.nii`` frente a ``X_BODY_labels.nii``
  y ``X_BV_labels.nii``.

Escribe ``results/summary/calibcheck_audit.json`` (agregados y nombres de caso; sin imágenes).
Uso: python scripts/calibcheck_audit.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import calibcheck as cc  # noqa: E402

EXT = ROOT / "data" / "external"


def pairs():
    for img in sorted((EXT / "musmorph" / "impc_e15_5").glob("*.mnc")):
        if img.stem.endswith("_Segs"):
            continue
        seg = img.with_name(img.stem + "_Segs.mnc")
        if seg.exists():
            yield "musmorph_e15_5", img, seg
    for img in sorted((EXT / "ieee_qiu2021" / "nii").rglob("*.nii")):
        if img.stem.endswith("_labels"):
            continue
        for lab in ("BODY", "BV"):
            seg = img.with_name(f"{img.stem}_{lab}_labels.nii")
            if seg.exists():
                yield f"qiu2021_{lab}", img, seg


def main() -> None:
    by_set: dict[str, dict] = {}
    for name, img, seg in pairs():
        d = by_set.setdefault(name, {"n": 0, "ok": 0, "categorias": Counter(), "casos_con_error": []})
        d["n"] += 1
        try:
            s = cc.check_files(img, seg)
        except Exception as exc:  # una cabecera ilegible es una incidencia de lectura, no se oculta
            s = {"ok": False, "problemas": [{"categoria": "lectura", "gravedad": "error", "mensaje": str(exc)[:200]}]}
        if s["ok"]:
            d["ok"] += 1
        else:
            d["casos_con_error"].append({"caso": img.name, "problemas": s["problemas"]})
        for p in s["problemas"]:
            d["categorias"][f'{p["categoria"]} ({p["gravedad"]})'] += 1
    out = {k: {**v, "categorias": dict(v["categorias"])} for k, v in by_set.items()}
    dest = ROOT / "results" / "summary" / "calibcheck_audit.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for k, v in out.items():
        print(k, {"n": v["n"], "ok": v["ok"], "categorias": v["categorias"]})
        for c in v["casos_con_error"][:3]:
            print("   ", c["caso"], [p["mensaje"] for p in c["problemas"]][:2])


if __name__ == "__main__":
    main()
