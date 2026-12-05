"""Estabilidad 5D (eje de escala, ADR-007) por estructura y estadio sobre las máscaras manuales de Qiu 2021.

    python scripts/audit_qiu_scale.py

Descriptivo. Para cada máscara que pasa la comprobación de cabeceras: volumen, superficie y Betti a k = 1, 2, 4
(``scaleaxis.mask_scale_profile``). Resumen: medianas de deriva y fracción de máscaras con la misma topología o el
mismo β0 que a la escala nativa. Salida en ``results/scale5d/`` (fuera de git).
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import calibcheck, h11, realdata  # noqa: E402
from geovida.scaleaxis import mask_scale_profile  # noqa: E402

QIU = ROOT / "data" / "external" / "ieee_qiu2021" / "nii"
OUT = ROOT / "results" / "scale5d"
STRUCT = {"BODY": "cuerpo", "BV": "ventriculos"}


def summarize(rows):
    out = {"n": len(rows)}
    for k_idx, k in ((1, 2), (2, 4)):
        dv = [r["niveles"][k_idx]["deriva_volumen"] for r in rows]
        ds = [r["niveles"][k_idx]["deriva_superficie"] for r in rows]
        out[f"k{k}"] = {"mediana_deriva_volumen": float(np.nanmedian(dv)), "p90_deriva_volumen": float(np.nanpercentile(dv, 90)),
                        "mediana_deriva_superficie": float(np.nanmedian(ds)),
                        "objeto_perdido": int(sum(not math.isfinite(x) for x in dv)),
                        "betti_igual": float(np.mean([r["niveles"][k_idx]["betti_igual_nativo"] for r in rows])),
                        "b0_igual": float(np.mean([r["niveles"][k_idx]["b0_igual_nativo"] for r in rows]))}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, rejected = [], defaultdict(int)
    t0 = time.time()
    masks = sorted(QIU.rglob("*_labels.nii"))
    with (OUT / "qiu_scale_rows.jsonl").open("w", encoding="utf-8") as f:
        for i, mp in enumerate(masks):
            kind = "BODY" if mp.name.endswith("_BODY_labels.nii") else "BV" if mp.name.endswith("_BV_labels.nii") else None
            if kind is None:
                continue
            img = mp.with_name(mp.name.replace(f"_{kind}_labels", ""))
            rel = mp.relative_to(QIU).as_posix()
            try:
                calibcheck.gate(calibcheck.check_pair_files(img, mp, h11.QIU2021_UNITS), module="audit_qiu_scale", input_ref=rel)
            except calibcheck.CalibrationError:
                rejected[f"{STRUCT[kind]}|{mp.parent.name}"] += 1
                continue
            lab, vox, _ = realdata.load_volume(mp)
            row = {"mascara": rel, "estructura": STRUCT[kind], "estadio": mp.parent.name, "vox_mm": list(vox),
                   **mask_scale_profile(lab > 0, vox)}
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            if (i + 1) % 50 == 0:
                print(f"{i + 1}/{len(masks)} · {time.time() - t0:.0f} s", flush=True)
    by_s, by_st = defaultdict(list), defaultdict(list)
    for r in rows:
        by_s[r["estructura"]].append(r)
        by_st[f"{r['estructura']}|{r['estadio']}"].append(r)
    summary = {"medidas": len(rows), "rechazadas": dict(rejected), "por_estructura": {k: summarize(v) for k, v in by_s.items()},
               "por_estadio": {k: summarize(v) for k, v in sorted(by_st.items())}}
    (OUT / "qiu_scale_resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary["por_estructura"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
