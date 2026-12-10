"""H37 (docs/h37/PREREGISTRO_H37_BORRADOR.md): la cadena de medida de real2d en ecografía real (HC18).

    python scripts/run_h37.py gates     # G1 (fantomas), G0-r (md5 de Zenodo), G0-ref y G0-n; NO ejecuta real2d en HC18
    python scripts/run_h37.py freeze    # huella del código y de la calibración, para el preregistro
    python scripts/run_h37.py measure   # una sola vez: real2d en todas las imágenes, estadísticos y lectura

Usa la copia local de HC18 (Zenodo 10.5281/zenodo.1327317, CC BY 4.0) que ya bajó H27, en ``data/hc18`` (fuera de
git). Las imágenes nunca entran en el repositorio; los resultados por imagen van a ``results/raw/h37`` (fuera de git).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from geovida import h27, h37  # noqa: E402
from geovida.biometry import models_from_json  # noqa: E402
from run_h33 import sha256, _dump  # noqa: E402
from run_h27 import CSV, EXTRACT, RAW, MD5, _hash  # noqa: E402

OUT = ROOT / "results" / "h37"
CACHE = ROOT / "results" / "raw" / "h37"
FROZEN_MODELS = ROOT / "results" / "summary" / "h14_frozen.json"
CODE = ("src/geovida/h37.py", "scripts/run_h37.py", "src/geovida/real2d.py", "src/geovida/h27.py",
        "src/geovida/biometry.py", "src/geovida/twod.py", "results/summary/h14_frozen.json")


def _load(fn: str):
    from PIL import Image
    gray = np.asarray(Image.open(EXTRACT / fn).convert("L"))
    ann = np.asarray(Image.open(EXTRACT / fn.replace(".png", "_Annotation.png")).convert("L"))
    return gray, ann


def cmd_gates(_a) -> int:
    models = models_from_json(FROZEN_MODELS.read_text())
    report = {"g1": h37.gate_g1(models)}
    print("G1:", report["g1"], flush=True)
    report["g0_r"] = {n: {"md5": _hash(RAW / n, "md5"), "passed": _hash(RAW / n, "md5") == want}
                      for n, want in MD5.items()}
    report["g0_r_passed"] = all(v["passed"] for v in report["g0_r"].values())
    print("G0-r:", report["g0_r"], flush=True)
    rows = h27.read_csv(CSV)
    refs, failed = [], []
    for r in rows:
        fn = r["filename"]
        try:
            _, ann = _load(fn)
            ref = h37.reference(ann, r["pixel_mm"])
            refs.append({"file": fn, "group": r["group"], "hc_csv_mm": r["hc_mm"], "hc_fit_mm": ref["hc_mm"]})
        except Exception as exc:  # noqa: BLE001 — se informa y el caso no entra
            failed.append({"file": fn, "error": str(exc)})
    report["n_csv"] = len(rows)
    report["reference_failed"] = failed
    report["g0_ref"] = h37.gate_reference(refs)
    report["g0_n"] = h37.gate_counts(refs)
    report["evaluable"] = bool(report["g1"]["passed"] and report["g0_r_passed"] and report["g0_ref"]["passed"]
                               and report["g0_n"]["passed"])
    _dump(report, OUT / "gates.json")
    print("G0-ref:", report["g0_ref"], "\nG0-n:", report["g0_n"], "\nfallos de referencia:", len(failed),
          "\nevaluable:", report["evaluable"])
    return 0


def cmd_freeze(_a) -> int:
    fp = {f: sha256(ROOT / f) for f in CODE}
    _dump(fp, OUT / "freeze.json")
    for f, h in fp.items():
        print(h, f)
    return 0


def _run(rows, models, margin):
    cases = []
    t = time.time()
    for i, r in enumerate(rows):
        gray, ann = _load(r["filename"])
        base = {"file": r["filename"], "group": r["group"], "hc_csv_mm": r["hc_mm"], "pixel_mm": r["pixel_mm"]}
        try:
            c = h37.measure_case(gray, ann, r["pixel_mm"], models, margin)
            if not c["measured_mm"] > 0:
                raise ValueError("medida nula")
        except Exception as exc:  # noqa: BLE001 — un fallo cuenta como error máximo, no se excluye
            c = {"measured_mm": None, "rel_err": 1.0, "rel_err_native": 1.0, "error": str(exc)}
        cases.append({**base, **c})
        if i % 100 == 0:
            print(f"margen {margin}: {i + 1}/{len(rows)}, {time.time() - t:.0f} s", flush=True)
    return cases


def cmd_measure(_a) -> int:
    if (OUT / "results.json").exists():
        print("H37 ya se midió: la medida es única")
        return 1
    if not (OUT / "freeze.json").exists() or not (OUT / "gates.json").exists():
        print("faltan gates.json o freeze.json: primero gates y freeze")
        return 1
    frozen = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    changed = [f for f, h in frozen.items() if sha256(ROOT / f) != h]
    if changed:
        print("el código cambió desde el congelado:", changed)
        return 1
    g = json.loads((OUT / "gates.json").read_text(encoding="utf-8"))
    if not g["evaluable"]:
        _dump({"evaluable": False, "reason": "puertas"}, OUT / "results.json")
        print("no evaluable según las puertas")
        return 0
    models = models_from_json(FROZEN_MODELS.read_text())
    bad = {f["file"] for f in g["reference_failed"]}
    rows = [r for r in h27.read_csv(CSV) if r["filename"] not in bad]
    primary = _run(rows, models, h37.ROI_MARGIN)
    _dump(primary, CACHE / "cases_primary.json")
    st = h37.statistics(primary)
    res = {"evaluable": True, "primary": st, "verdict": h37.verdict(*st["ci95"]),
           "n_failed_runs": sum(1 for c in primary if c.get("measured_mm") is None),
           "n_roi_clipped": sum(1 for c in primary if c.get("roi_clipped")),
           "secondary": {"native": h37.statistics([c for c in primary], key="rel_err_native")}}
    for m in h37.SENS_MARGINS:
        cs = _run(rows, models, m)
        _dump(cs, CACHE / f"cases_margin_{m}.json")
        res["secondary"][f"margin_{m}"] = h37.statistics(cs)
    _dump(res, OUT / "results.json")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("gates", cmd_gates), ("freeze", cmd_freeze), ("measure", cmd_measure)):
        sub.add_parser(name).set_defaults(fn=fn)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
