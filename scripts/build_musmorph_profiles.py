"""Perfiles multiórgano (GEOVIDA-TRACE D) de los especímenes E15.5 de MusMorph ya descargados.

    python scripts/build_musmorph_profiles.py rows       # mide (≈ 2 min por espécimen; reanuda si se corta)
    python scripts/build_musmorph_profiles.py profiles   # perfiles y resumen a partir de las filas

Datos: MusMorph IMPC E15.5, FaceBase 3-JZA6, CC BY 4.0 (Devine et al. 2022), en ``data/external/musmorph``.
Las etiquetas son el atlas KOMP2 **propagado por registro** y remuestreado con interpolación trilineal: se recuperan
con ``p3_data.load_labels(rule="nearest")``, la regla fijada en la desviación D1 de P3. Por eso la topología se marca
como heredada del atlas (``profile``, ``label_origin="propagada_por_registro"``).

Cada estructura (``komp2.GROUPS``) se recorta a su caja con 2 vóxeles de margen antes de medir: no cambia la topología
ni el volumen, y hace el cálculo unas 15 veces más rápido. Descriptivo; nada se compara entre genotipos.
Salida en ``results/profiles_musmorph/`` (fuera de git).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import komp2, maskqc, p3_data, profile  # noqa: E402
from geovida.scaleaxis import mask_scale_profile  # noqa: E402

MM = ROOT / "data" / "external" / "musmorph"
META = MM / "metadata" / "MusMorph_Metadata_Mar2024.csv"
OUT = ROOT / "results" / "profiles_musmorph"
ALLOWED = list(range(1, 49)) + [102, 103]
SENS = {"ventriculos_cerebrales+23": ("ventriculos_cerebrales", (23,))}
PAD = 2


def specimens() -> dict[str, Path]:
    out = {}
    for folder in ("impc_e15_5", "impc_e15_5_confirm"):
        for p in sorted((MM / folder).glob("*_Segs.mnc")):
            out.setdefault(p.name.replace("_Segs.mnc", ""), p)
    return out


def metadata() -> dict[str, dict]:
    with META.open(encoding="utf-8") as f:
        return {r["Biosample"]: r for r in csv.DictReader(f)}


def crop(mask: np.ndarray, pad: int = PAD) -> np.ndarray:
    idx = np.argwhere(mask)
    if idx.size == 0:
        return mask[:0, :0, :0]
    lo = np.maximum(idx.min(0) - pad, 0)
    hi = np.minimum(idx.max(0) + pad + 1, mask.shape)
    return np.pad(mask[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]], pad)


def measure(lab: np.ndarray, vox, sid: str, extra=()) -> dict:
    m = crop(komp2.group_mask(lab, sid, extra))
    if m.size == 0 or not m.any():
        return {"estado": "vacia"}
    return {"estado": "ok", "maskqc": maskqc.topology_qc(m), "escala": mask_scale_profile(m, vox)}


def cmd_rows(a) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows_p = OUT / "rows.jsonl"
    done = set()
    if rows_p.exists():
        done = {json.loads(l)["especimen"] for l in rows_p.read_text(encoding="utf-8").splitlines() if l.strip()}
    specs = specimens()
    t0 = time.time()
    with rows_p.open("a", encoding="utf-8", newline="\n") as f:
        for i, (sp, path) in enumerate(specs.items()):
            if sp in done:
                continue
            lab, _, vox, _, info = p3_data.load_labels(path, allowed=ALLOWED, rule="nearest")
            row = {"especimen": sp, "archivo": path.relative_to(ROOT).as_posix(), "vox_mm": list(map(float, vox)),
                   "recuperacion": {k: v for k, v in info.items() if not isinstance(v, (list, dict))}, "estructuras": {}}
            for sid in komp2.GROUPS:
                row["estructuras"][sid] = measure(lab, vox, sid)
            for name, (sid, extra) in SENS.items():
                row["estructuras"][name] = measure(lab, vox, sid, extra)
            f.write(json.dumps(row, ensure_ascii=False, default=float) + "\n")
            f.flush()
            print(f"{i + 1}/{len(specs)} {sp} · {time.time() - t0:.0f} s", flush=True)
    return 0


def cmd_profiles(a) -> int:
    rows = [json.loads(l) for l in (OUT / "rows.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    meta = metadata()
    profiles, sens = [], defaultdict(list)
    for r in rows:
        st = {sid: v for sid, v in r["estructuras"].items() if sid in komp2.GROUPS and v["estado"] == "ok"}
        p = profile.build_profile(r["especimen"], "Mus musculus", "E15.5", st, ratios=(), modality="microtc_yodo",
                                  label_origin="propagada_por_registro")
        m = meta.get(r["especimen"], {})
        p.update({"genotipo": m.get("Zygosity", "desconocido"), "gen": m.get("Gene", "NA"), "sexo": m.get("Sex", "NA"),
                  "grupo": m.get("Experimental_Group", "NA"), "cepa": m.get("Strain", "NA"),
                  "estructuras_vacias": sorted(sid for sid, v in r["estructuras"].items() if v["estado"] != "ok")})
        profiles.append(p)
        for name, (sid, _) in SENS.items():
            v = r["estructuras"].get(name)
            if v and v["estado"] == "ok":
                sens[name].append(profile.structure_features(v["maskqc"], v["escala"], label_origin="propagada_por_registro"))
    (OUT / "perfiles.json").write_text(json.dumps(profiles, ensure_ascii=False, indent=1, default=float), encoding="utf-8")

    def stats(vals):
        v = np.asarray(vals, float)
        return {"n": int(v.size), "mediana": float(np.median(v)) if v.size else None,
                "cv": float(v.std(ddof=1) / v.mean()) if v.size > 1 and v.mean() > 0 else None}

    summary = {"perfiles": len(profiles), "genotipo": {}, "sexo": {}, "por_estructura": {}, "sensibilidad": {}}
    for key in ("genotipo", "sexo"):
        for p in profiles:
            summary[key][p[key]] = summary[key].get(p[key], 0) + 1
    controls = [p for p in profiles if p["grupo"] == "Control"]
    for sid in komp2.GROUPS:
        ps = [p for p in profiles if sid in p["estructuras"]]
        rel = {m: float(np.mean([p["estructuras"][sid][m]["fiable"] for p in ps])) if ps else math.nan
               for m in ("volumen_mm3", "superficie_mm2", "betti_26_6")}
        vol_ok = [p["estructuras"][sid]["volumen_mm3"]["valor"] for p in controls
                  if sid in p["estructuras"] and p["estructuras"][sid]["volumen_mm3"]["fiable"]]
        drift = [p["estructuras"][sid]["volumen_mm3"]["deriva_x2"] for p in ps]
        b0 = [p["estructuras"][sid]["betti_26_6"]["valor"][0] for p in ps]
        summary["por_estructura"][sid] = {"n": len(ps), "fiable": rel, "volumen_controles_fiable": stats(vol_ok),
                                          "mediana_deriva_volumen_x2": float(np.median(drift)) if drift else None,
                                          "mediana_b0_26": float(np.median(b0)) if b0 else None}
    for name, feats in sens.items():
        summary["sensibilidad"][name] = {"n": len(feats), "volumen_fiable": float(np.mean([f["volumen_mm3"]["fiable"] for f in feats])),
                                         "mediana_volumen": float(np.median([f["volumen_mm3"]["valor"] for f in feats]))}
    (OUT / "resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("rows")
    sub.add_parser("profiles")
    a = ap.parse_args(argv)
    return {"rows": cmd_rows, "profiles": cmd_profiles}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
