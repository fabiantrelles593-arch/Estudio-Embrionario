"""H35 (docs/h35/PREREGISTRO_H35_BORRADOR.md): réplica de H34a en el atlas E14.5 de LAMA.

    python scripts/run_h35.py gates     # G1, G0-r (md5 de Zenodo), G0-v, G0-m, G0-n y G0-s (recuentos); guarda las filas
    python scripts/run_h35.py freeze    # huella del código, para anotarla en el preregistro antes de medir
    python scripts/run_h35.py measure   # una sola vez: ΔR, AUC(S) − AUC(−m), sensibilidad y especificidad

Necesita ``E14_5_atlas_v24_40.nrrd`` y ``E14_5_atlas_v24_40_4_label_info.csv`` (Zenodo 10.5281/zenodo.4559800,
CC BY 4.0) en ``data/external/lama_e145``. Filas por ventana en ``results/raw/h35`` (fuera de git).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from geovida import h35  # noqa: E402
from run_h33 import sha256, _dump  # noqa: E402

RAW = ROOT / "data" / "external" / "lama_e145"
OUT = ROOT / "results" / "h35"
CACHE = ROOT / "results" / "raw" / "h35"
CODE = ("src/geovida/h35.py", "scripts/run_h35.py", "src/geovida/h34.py", "src/geovida/h33.py",
        "src/geovida/topology.py", "src/geovida/topomargin.py", "src/geovida/formats.py")


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_gates(_a) -> int:
    report = {"g1": h35.gate_g1(), "files": {}}
    print("G1:", report["g1"], flush=True)
    for name, want in h35.ZENODO_MD5.items():
        p = RAW / name
        got = md5(p) if p.exists() else None
        report["files"][name] = {"bytes": p.stat().st_size if p.exists() else None, "md5": got,
                                 "sha256": sha256(p) if p.exists() else None, "g0_r_passed": got == want}
    report["g0_r_passed"] = report["files"][h35.ATLAS]["g0_r_passed"]
    print("G0-r:", report["files"], flush=True)
    report["evaluable"] = False
    if not (report["g1"]["passed"] and report["g0_r_passed"]):
        _dump(report, OUT / "gates.json")
        print("no evaluable: falla G1 o G0-r")
        return 0
    tracemalloc.start()
    t = time.time()
    lab, spacing, meta = h35.load_atlas(RAW / h35.ATLAS)
    report["shape"] = list(lab.shape)
    report["g0_v"] = h35.gate_voxel(spacing, meta)
    print("forma:", lab.shape, "\nG0-v:", report["g0_v"], flush=True)
    if not report["g0_v"]["evaluable"]:
        tracemalloc.stop()
        _dump(report, OUT / "gates.json")
        print("no evaluable: G0-v")
        return 0
    boxes = h35.label_boxes(lab)
    report["n_labels_present"] = len(boxes)
    rows = []
    for i, (v, box) in enumerate(boxes.items()):
        rows += h35.label_rows(lab, v, box)
        if i % 20 == 0:
            print(f"etiqueta {v} ({i + 1}/{len(boxes)}), {len(rows)} filas, {time.time() - t:.0f} s", flush=True)
    del lab
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    report["peak_bytes"] = peak
    report["g0_m_passed"] = peak <= h35.MEMORY_LIMIT_BYTES
    report["seconds"] = round(time.time() - t, 1)
    _dump(rows, CACHE / "rows.json")
    report["n_labels_with_windows"] = len({r["head"] for r in rows})
    report["g0_n"] = {str(k): h35.gate_counts(rows, k) for k in (h35.K0_PRIMARY, h35.K0_SECONDARY)}
    primary = next((k for k in (h35.K0_PRIMARY, h35.K0_SECONDARY) if report["g0_n"][str(k)]["passed"]), None)
    report["primary_k0"] = primary
    report["g0_s"] = h35.gate_signal(rows, primary) if primary else None
    report["evaluable"] = bool(report["g0_v"]["passed"] and report["g0_m_passed"] and primary is not None
                               and report["g0_s"]["passed"])
    _dump(report, OUT / "gates.json")
    print("G0-m:", peak, "\nG0-n:", report["g0_n"], "\nk0 primaria:", primary, "\nG0-s:", report["g0_s"],
          "\nevaluable:", report["evaluable"])
    return 0


def cmd_freeze(_a) -> int:
    fp = {f: sha256(ROOT / f) for f in CODE}
    _dump(fp, OUT / "freeze.json")
    for f, h in fp.items():
        print(h, f)
    return 0


def cmd_measure(_a) -> int:
    if (OUT / "results.json").exists():
        print("H35 ya se midió: la medida es única")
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
    rows = json.loads((CACHE / "rows.json").read_text(encoding="utf-8"))
    res = {"primary_k0": g["primary_k0"], "primary": h35.statistics(rows, g["primary_k0"])}
    other = h35.K0_SECONDARY if g["primary_k0"] == h35.K0_PRIMARY else h35.K0_PRIMARY
    if g["g0_n"][str(other)]["passed"] and h35.gate_signal(rows, other)["passed"]:
        res["secondary"] = {"k0": other, **h35.statistics(rows, other)}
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
