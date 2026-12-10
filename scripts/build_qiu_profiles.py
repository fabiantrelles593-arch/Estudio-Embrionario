"""Perfiles morfo-topológicos (GEOVIDA-TRACE D) de los embriones de Qiu 2021, a partir de los controles ya hechos.

    python scripts/audit_qiu_masks.py && python scripts/audit_qiu_scale.py && python scripts/build_qiu_profiles.py

Une, por espécimen (nombre del volumen), las filas de ``results/maskqc/qiu_rows.jsonl`` y
``results/scale5d/qiu_scale_rows.jsonl`` de cuerpo y ventrículos, y aplica ``geovida.profile`` con τ = 10 %.
Descriptivo y **transversal**: cada estadio son embriones distintos. Salida en ``results/profiles/`` (fuera de git).
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import profile  # noqa: E402

SID = {"cuerpo": "organismo", "ventriculos": "ventriculos_cerebrales"}


def _rows(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def specimen_of(mask_rel: str) -> str:
    """Carpeta + nombre del volumen: algunos nombres se repiten entre carpetas (p. ej. nii_hard y la del estadio)."""
    return mask_rel.replace("_BODY_labels.nii", "").replace("_BV_labels.nii", "")


def main() -> int:
    qc = {r["mascara"]: r for r in _rows(ROOT / "results/maskqc/qiu_rows.jsonl") if r.get("estado") == "ok"}
    by_spec = defaultdict(dict)
    stage = {}
    for r in _rows(ROOT / "results/scale5d/qiu_scale_rows.jsonl"):
        if r["mascara"] not in qc:
            continue
        s = specimen_of(r["mascara"])
        by_spec[s][SID[r["estructura"]]] = {"maskqc": qc[r["mascara"]], "escala": r}
        stage[s] = r["estadio"]
    profiles = [profile.build_profile(s, "Mus musculus", stage[s], st, modality="ecografia_3d", label_origin="manual")
                for s, st in sorted(by_spec.items())]
    # Genotipo (En1): la lista de mutantes y los nombres del conjunto de clasificación vienen del mismo archivo
    # publicado (mutant_classification.zip). Coincidencia exacta de nombre; si no aparece, «desconocido».
    meta = ROOT / "data" / "external" / "ieee_qiu2021" / "clasificacion_meta"
    mutants = set((meta / "mutant_image_names.txt").read_text(encoding="utf-8").split()) if meta.exists() else set()
    in_cls = set((meta / "classification_stems.txt").read_text(encoding="utf-8").split()) if meta.exists() else set()
    for p in profiles:
        stem = p["especimen"].rsplit("/", 1)[-1]
        p["genotipo"] = "mutante" if stem in mutants else "control" if stem in in_cls else "desconocido"
    out = ROOT / "results" / "profiles"
    out.mkdir(parents=True, exist_ok=True)
    (out / "qiu_profiles.json").write_text(json.dumps(profiles, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = {"perfiles": len(profiles), "con_las_dos_estructuras": sum(len(p["estructuras"]) == 2 for p in profiles), "por_estadio": {},
               "fiabilidad_por_medida": {}}
    for sid in SID.values():
        for m in ("volumen_mm3", "superficie_mm2", "betti_26_6"):
            vals = [p["estructuras"][sid][m]["fiable"] for p in profiles if sid in p["estructuras"]]
            summary["fiabilidad_por_medida"][f"{sid}.{m}"] = {"n": len(vals), "fiable": float(np.mean(vals)) if vals else math.nan}
    summary["genotipo"] = {g: sum(p["genotipo"] == g for p in profiles) for g in ("mutante", "control", "desconocido")}
    groups = defaultdict(list)
    for p in profiles:
        groups[p["estadio"]].append(p)
        groups[f"{p['estadio']}|{p['genotipo']}"].append(p)
    for st, ps in sorted(groups.items()):
        body = [p["estructuras"]["organismo"]["volumen_mm3"]["valor"] for p in ps
                if "organismo" in p["estructuras"] and p["estructuras"]["organismo"]["volumen_mm3"]["fiable"]]
        bv = [p["estructuras"]["ventriculos_cerebrales"]["volumen_mm3"]["valor"] for p in ps
              if "ventriculos_cerebrales" in p["estructuras"] and p["estructuras"]["ventriculos_cerebrales"]["volumen_mm3"]["fiable"]]
        ratio = [p["derivados"]["volumen_ventriculos_cerebrales_entre_organismo"]["valor"] for p in ps
                 if p["derivados"].get("volumen_ventriculos_cerebrales_entre_organismo", {}).get("fiable")]
        both = sum(len(p["estructuras"]) == 2 for p in ps)
        summary["por_estadio"][st] = {"especimenes": len(ps), "con_las_dos": both,
                                      "volumen_cuerpo_fiable": {"n": len(body), "mediana": float(np.median(body)) if body else None},
                                      "volumen_ventriculos_fiable": {"n": len(bv), "mediana": float(np.median(bv)) if bv else None},
                                      "cociente_ventriculos_cuerpo": {"n": len(ratio), "mediana": float(np.median(ratio)) if ratio else None,
                                                                      "p25": float(np.percentile(ratio, 25)) if ratio else None,
                                                                      "p75": float(np.percentile(ratio, 75)) if ratio else None}}
    (out / "qiu_profiles_resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
