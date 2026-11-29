"""H27 (HC18): partición y puerta G0. Preregistro: docs/h27/PREREGISTRO_H27_BORRADOR.md.

Uso (desde la raíz del repositorio):
    python scripts/run_h27.py partition     # solo lee el CSV; escribe results/h27/reparto.json
    python scripts/run_h27.py g0            # 20 imágenes de ajuste; escribe results/h27/g0.json

Las imágenes se leen de data/hc18/ (fuera del repositorio, ADR-006). A results/ solo van números agregados y los
nombres de archivo, que no identifican a nadie.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h27  # noqa: E402

RAW = ROOT / "data" / "hc18" / "raw"
CSV = RAW / "training_set_pixel_size_and_HC.csv"
ZIP = RAW / "training_set.zip"
EXTRACT = ROOT / "data" / "hc18" / "training_set"
OUT = ROOT / "results" / "h27"
MD5 = {"training_set.zip": "00eb8198b9a505b2b3a6dfc740382497",
       "training_set_pixel_size_and_HC.csv": "c0761518fece2bd2d2ad4218f2cd9777"}
N_G0 = 20


def _hash(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_md5(names) -> None:
    for n in names:
        got = _hash(RAW / n, "md5")
        if got != MD5[n]:
            raise SystemExit(f"md5 de {n} no coincide con Zenodo: {got}")


def cmd_partition() -> None:
    _check_md5(["training_set_pixel_size_and_HC.csv"])
    rows = h27.read_csv(CSV)
    part = h27.partition(rows)
    by_set = {k: sorted(g for g, v in part.items() if v == k) for k in h27.FRACTIONS}
    images = {k: sorted(r["filename"] for r in rows if part[r["group"]] == k) for k in h27.FRACTIONS}
    multi = {}
    for r in rows:
        multi.setdefault(r["group"], []).append(r["hc_mm"])
    spreads = [max(v) - min(v) for v in multi.values() if len(v) > 1]
    rel = [(max(v) - min(v)) / np.median(v) for v in multi.values() if len(v) > 1]
    doc = {"semilla": h27.SEED, "fracciones": h27.FRACTIONS, "csv_md5": MD5["training_set_pixel_size_and_HC.csv"],
           "n_imagenes": len(rows), "n_grupos": len(part),
           "grupos": {k: len(v) for k, v in by_set.items()}, "imagenes": {k: len(v) for k, v in images.items()},
           "grupos_con_varias_imagenes": len(spreads),
           "dispersion_hc_mm_en_grupos_mediana": float(np.median(spreads)) if spreads else None,
           "dispersion_hc_rel_en_grupos_p95": float(np.quantile(rel, 0.95)) if rel else None,
           "asignacion": {str(g): v for g, v in sorted(part.items())}}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "reparto.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in doc.items() if k != "asignacion"})
    print("reparto.json sha256:", _hash(p, "sha256"))


def _extract() -> None:
    if EXTRACT.exists() and len(list(EXTRACT.glob("*.png"))) == 1998:
        return
    _check_md5(["training_set.zip"])
    EXTRACT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename).name
            if not name.endswith(".png") or "/" in name or ".." in name:
                continue
            (EXTRACT / name).write_bytes(z.read(info))


def cmd_g0() -> None:
    from PIL import Image
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(CSV)
    fit = sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == "ajuste")
    rng = np.random.default_rng(h27.SEED)
    chosen = [fit[i] for i in sorted(rng.choice(len(fit), N_G0, replace=False))]
    meta = {r["filename"]: r for r in rows}
    _extract()
    cases = []
    for fn in chosen:
        t0 = time.perf_counter()
        gray = np.asarray(Image.open(EXTRACT / fn).convert("L"))
        ann = np.asarray(Image.open(EXTRACT / fn.replace(".png", "_Annotation.png")).convert("L"))
        px, ref = meta[fn]["pixel_mm"], meta[fn]["hc_mm"]
        o = h27.hc_from_outline(ann, px)
        m = h27.hc_from_mask(h27.filled_from_outline(ann), px)
        gi = h27.guard_indices(gray, m["mask"], px)
        dt = time.perf_counter() - t0
        cases.append({"archivo": fn, "hc_csv_mm": ref, "hc_contorno_mm": round(o["hc_mm"], 3),
                      "dif_rel_contorno": round(abs(o["hc_mm"] - ref) / ref, 5),
                      "hc_mascara_mm": round(m["hc_mm"], 3), "dif_rel_mascara": round(abs(m["hc_mm"] - ref) / ref, 5),
                      "s_fit_referencia": round(h27.s_fit(m["mask"], m), 5),
                      "guardia": {k: (None if v != v else round(v, 4)) for k, v in gi.items()},
                      "segundos": round(dt, 3)})
    d_o = np.array([c["dif_rel_contorno"] for c in cases])
    d_m = np.array([c["dif_rel_mascara"] for c in cases])
    comp = np.mean([all(v is not None for v in c["guardia"].values()) for c in cases])
    crit = {
        "agrupamiento": rep["grupos_con_varias_imagenes"] > 0,
        "medida_mediana_le_1pc": bool(np.median(d_o) <= 0.01),
        "medida_maxima_le_3pc": bool(d_o.max() <= 0.03),
        "guardia_calculable_ge_95pc": bool(comp >= 0.95),
        "tiempo_le_10s": bool(max(c["segundos"] for c in cases) <= 10),
    }
    doc = {"n": len(cases), "criterios": crit, "pasa_G0": all(crit.values()),
           "dif_rel_contorno": {"mediana": float(np.median(d_o)), "max": float(d_o.max())},
           "dif_rel_mascara": {"mediana": float(np.median(d_m)), "max": float(d_m.max())},
           "guardia_calculable": float(comp), "casos": cases}
    (OUT / "g0.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if k != "casos"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["partition", "g0"])
    a = ap.parse_args()
    {"partition": cmd_partition, "g0": cmd_g0}[a.cmd]()
