"""H33 (docs/h33/PREREGISTRO_H33_BORRADOR.md): deriva entre escalas frente al error de una máscara experta engrosada.

    python scripts/run_h33.py scan      # G0-l y G0-f: SHA-256, licencia, vóxel, valores y caja de cada pila
    python scripts/run_h33.py gates     # G0-i, G0-m y G0-n (cuenta ventanas por error, sin mirar D ni T); guarda las filas
    python scripts/run_h33.py freeze    # huella del código, para anotarla en el preregistro antes de medir
    python scripts/run_h33.py measure   # una sola vez: AUC de D y de T, diferencia y H33c, con IC por espécimen

Las máscaras (Matula et al. 2021, CC0) se leen desde ``data/external/matula2021/raw`` sin extraerlas. Las filas por
ventana van a ``results/raw/h33`` (fuera de git); los resúmenes pequeños, a ``results/h33``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import h33  # noqa: E402

RAW = ROOT / "data" / "external" / "matula2021" / "raw"
OUT = ROOT / "results" / "h33"
CACHE = ROOT / "results" / "raw" / "h33"
CODE = ("src/geovida/h33.py", "scripts/run_h33.py", "src/geovida/topology.py")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _dump(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, allow_nan=True), encoding="utf-8", newline="\n")


def cmd_scan(_a) -> int:
    readme = (RAW / "readme_100862.txt").read_text(encoding="utf-8", errors="replace")
    out = {"licence_cc0_in_readme": "CC0 1.0 Universal" in readme, "files": {}, "heads": {}}
    for p in sorted(RAW.iterdir()):
        out["files"][p.name] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    for head in h33.HEADS:
        t = time.time()
        s = h33.scan(RAW / f"{head}_Masks.tar.gz")
        s["voxel_mm"] = h33.read_voxel_mm(RAW / f"{head}_info.txt")
        s["seconds"] = round(time.time() - t, 1)
        out["heads"][head] = s
        print(head, s["values"], s["slice_shape"], s["n_slices"], s["box_lo"], s["box_hi"], s["seconds"], "s", flush=True)
    _dump(out, OUT / "scan.json")
    print("licencia CC0 en el readme:", out["licence_cc0_in_readme"])
    return 0


def cmd_gates(_a) -> int:
    scan = json.loads((OUT / "scan.json").read_text(encoding="utf-8"))
    heads, report = [], {"heads": {}, "phantom": h33.gate_phantom()}
    print("G1:", report["phantom"], flush=True)
    for head in h33.HEADS:
        s = scan["heads"][head]
        if s["box_lo"] is None or set(s["values"]) - {"0", "1", "255"}:
            report["heads"][head] = {"included": False, "why": "pila vacía o no binaria (G0-f)"}
            continue
        if head in h33.G0F_EXCLUDED:
            report["heads"][head] = {"included": False, "why": "G0-f: " + h33.G0F_EXCLUDED[head]}
            print(head, report["heads"][head], flush=True)
            continue
        full = [s["last"] - s["first"] + 1, *s["slice_shape"]]
        start, size = h33.crop_box(s["box_lo"], s["box_hi"], s["first"], full)
        tracemalloc.start()
        t = time.time()
        native = h33.load_crop(RAW / f"{head}_Masks.tar.gz", s["first"], start, size)
        ident = h33.identical_fraction(native)
        rows = h33.window_rows(native, s["voxel_mm"], head)
        del native
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        worst = max(v for v in ident.values() if not math.isnan(v))
        ok_i = worst < h33.IDENTICAL_MAX
        report["heads"][head] = {"crop_start": start.tolist(), "crop_size": size.tolist(), "identical_fraction": ident,
                                 "g0_i_passed": ok_i, "peak_bytes": peak, "g0_m_passed": peak <= h33.MEMORY_LIMIT_BYTES,
                                 "n_rows": len(rows), "seconds": round(time.time() - t, 1), "included": ok_i}
        if ok_i:
            heads.append(head)
            _dump(rows, CACHE / f"rows_{head}.json")
        print(head, report["heads"][head], flush=True)
    rows = [r for h in heads for r in json.loads((CACHE / f"rows_{h}.json").read_text(encoding="utf-8"))]
    report["g0_heads"] = {"included": heads, "passed": len(heads) >= h33.MIN_HEADS}
    report["g0_n"] = {str(k0): h33.gate_counts(rows, k0) for k0 in (h33.K0_PRIMARY, h33.K0_SECONDARY)}
    primary = h33.K0_PRIMARY if report["g0_n"][str(h33.K0_PRIMARY)]["passed"] else (
        h33.K0_SECONDARY if report["g0_n"][str(h33.K0_SECONDARY)]["passed"] else None)
    report["primary_k0"] = primary
    report["evaluable"] = bool(report["phantom"]["passed"] and report["g0_heads"]["passed"] and primary is not None)
    _dump(report, OUT / "gates.json")
    print("G0 cabezas:", report["g0_heads"], "\nG0-n:", report["g0_n"], "\nk0 primaria:", primary,
          "evaluable:", report["evaluable"])
    return 0


def cmd_freeze(_a) -> int:
    fp = {f: sha256(ROOT / f) for f in CODE}
    _dump(fp, OUT / "freeze.json")
    for f, h in fp.items():
        print(h, f)
    return 0


def cmd_measure(_a) -> int:
    if (OUT / "results.json").exists():
        print("H33 ya se midió: la medida es única")
        return 1
    frozen = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    changed = [f for f, h in frozen.items() if sha256(ROOT / f) != h]
    if changed:
        print("el código cambió desde el congelado:", changed)
        return 1
    g = json.loads((OUT / "gates.json").read_text(encoding="utf-8"))
    if not g["evaluable"]:
        print("no evaluable según las puertas; no se mide")
        return 1
    rows = [r for h in g["g0_heads"]["included"] for r in json.loads((CACHE / f"rows_{h}.json").read_text(encoding="utf-8"))]
    res = {"primary_k0": g["primary_k0"], "primary": h33.statistics(rows, g["primary_k0"])}
    other = h33.K0_SECONDARY if g["primary_k0"] == h33.K0_PRIMARY else h33.K0_PRIMARY
    if g["g0_n"][str(other)]["passed"]:
        res["secondary"] = {"k0": other, **h33.statistics(rows, other)}
    _dump(res, OUT / "results.json")
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("scan", "gates", "freeze", "measure"))
    a = ap.parse_args(argv)
    return {"scan": cmd_scan, "gates": cmd_gates, "freeze": cmd_freeze, "measure": cmd_measure}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
