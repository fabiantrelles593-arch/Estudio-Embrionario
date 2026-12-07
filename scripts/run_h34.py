"""H34 (docs/h34/PREREGISTRO_H34_BORRADOR.md): desacuerdo topológico entre escalas frente al error topológico.

    python scripts/run_h34.py gates     # G1, G0-r (SHA-256 de H33), G0-m, G0-n y G0-s (recuentos); guarda las filas
    python scripts/run_h34.py freeze    # huella del código, para anotarla en el preregistro antes de medir
    python scripts/run_h34.py measure   # una sola vez: ΔR, AUC(S) − AUC(−m), sensibilidad y especificidad

Necesita ``results/h33/scan.json`` (cajas de las máscaras) y las máscaras de Matula 2021 en
``data/external/matula2021/raw``. Filas por ventana en ``results/raw/h34`` (fuera de git).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from geovida import h33, h34  # noqa: E402
from run_h33 import RAW, sha256, _dump  # noqa: E402

OUT = ROOT / "results" / "h34"
CACHE = ROOT / "results" / "raw" / "h34"
CODE = ("src/geovida/h34.py", "scripts/run_h34.py", "src/geovida/h33.py", "src/geovida/topology.py",
        "src/geovida/topomargin.py")


def cmd_gates(_a) -> int:
    scan = json.loads((ROOT / "results" / "h33" / "scan.json").read_text(encoding="utf-8"))
    report = {"phantom": h34.gate_phantom(), "heads": {}}
    print("G1:", report["phantom"], flush=True)
    for head in h34.HEADS:
        name = f"{head}_Masks.tar.gz"
        ok_r = sha256(RAW / name) == scan["files"][name]["sha256"]
        s = scan["heads"][head]
        full = [s["last"] - s["first"] + 1, *s["slice_shape"]]
        start, size = h33.crop_box(s["box_lo"], s["box_hi"], s["first"], full)
        tracemalloc.start()
        t = time.time()
        native = h33.load_crop(RAW / name, s["first"], start, size)
        rows = h34.window_rows(native, head)
        del native
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        report["heads"][head] = {"g0_r_passed": ok_r, "peak_bytes": peak, "g0_m_passed": peak <= h34.MEMORY_LIMIT_BYTES,
                                 "n_rows": len(rows), "seconds": round(time.time() - t, 1)}
        if ok_r:
            _dump(rows, CACHE / f"rows_{head}.json")
        print(head, report["heads"][head], flush=True)
    heads = [h for h in h34.HEADS if report["heads"][h]["g0_r_passed"]]
    rows = [r for h in heads for r in json.loads((CACHE / f"rows_{h}.json").read_text(encoding="utf-8"))]
    report["included"] = heads
    report["g0_n"] = {str(k): h34.gate_counts(rows, k) for k in (h34.K0_PRIMARY, h34.K0_SECONDARY)}
    primary = next((k for k in (h34.K0_PRIMARY, h34.K0_SECONDARY) if report["g0_n"][str(k)]["passed"]), None)
    report["primary_k0"] = primary
    report["g0_s"] = h34.gate_signal(rows, primary) if primary else None
    report["evaluable"] = bool(report["phantom"]["passed"] and len(heads) >= h33.MIN_HEADS and primary is not None
                               and report["g0_s"]["passed"])
    _dump(report, OUT / "gates.json")
    print("G0-n:", report["g0_n"], "\nk0 primaria:", primary, "\nG0-s:", report["g0_s"], "\nevaluable:",
          report["evaluable"])
    return 0


def cmd_freeze(_a) -> int:
    fp = {f: sha256(ROOT / f) for f in CODE}
    _dump(fp, OUT / "freeze.json")
    for f, h in fp.items():
        print(h, f)
    return 0


def cmd_measure(_a) -> int:
    if (OUT / "results.json").exists():
        print("H34 ya se midió: la medida es única")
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
    rows = [r for h in g["included"] for r in json.loads((CACHE / f"rows_{h}.json").read_text(encoding="utf-8"))]
    res = {"primary_k0": g["primary_k0"], "primary": h34.statistics(rows, g["primary_k0"])}
    other = h34.K0_SECONDARY if g["primary_k0"] == h34.K0_PRIMARY else h34.K0_PRIMARY
    if g["g0_n"][str(other)]["passed"] and h34.gate_signal(rows, other)["passed"]:
        res["secondary"] = {"k0": other, **h34.statistics(rows, other)}
    _dump(res, OUT / "results.json")
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("gates", "freeze", "measure"))
    a = ap.parse_args(argv)
    return {"gates": cmd_gates, "freeze": cmd_freeze, "measure": cmd_measure}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
