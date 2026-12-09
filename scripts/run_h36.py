"""H36 (docs/h36/PREREGISTRO_H36_BORRADOR.md): error de estadificación real en SLICE-2.

    python scripts/run_h36.py gates     # G1, G0-r (md5 de Zenodo por embrión), lectura y G0-n
    python scripts/run_h36.py freeze    # huella del código, para anotarla en el preregistro antes de medir
    python scripts/run_h36.py measure   # una sola vez: σ_s, IC bootstrap y lectura

Necesita los 15 archivos ``Kraemer2026A-DS00NN-Metadata.xlsx`` (DS0002–DS0016; Zenodo, CC BY 4.0) en
``data/external/slice2``. DS0001 se usó solo para el diseño y no entra.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from geovida import h36  # noqa: E402
from run_h33 import sha256, _dump  # noqa: E402
from run_h35 import md5  # noqa: E402

RAW = ROOT / "data" / "external" / "slice2"
OUT = ROOT / "results" / "h36"
CODE = ("src/geovida/h36.py", "scripts/run_h36.py")


def _rows(report: dict) -> list[dict]:
    rows = []
    for ds in sorted(h36.ZENODO_MD5):
        if report["files"][ds]["g0_r_passed"]:
            rows.append(h36.embryo_row(ds, h36.read_metadata(RAW / h36.file_name(ds))))
    return rows


def cmd_gates(_a) -> int:
    report = {"g1": h36.gate_g1(), "files": {}}
    print("G1:", report["g1"], flush=True)
    for ds, want in sorted(h36.ZENODO_MD5.items()):
        p = RAW / h36.file_name(ds)
        got = md5(p) if p.exists() else None
        report["files"][ds] = {"bytes": p.stat().st_size if p.exists() else None, "md5": got,
                               "sha256": sha256(p) if p.exists() else None, "g0_r_passed": got == want}
    report["excluded_g0_r"] = [ds for ds, f in report["files"].items() if not f["g0_r_passed"]]
    print("G0-r, excluidos:", report["excluded_g0_r"], flush=True)
    rows = _rows(report) if report["g1"]["passed"] else []
    report["rows"] = rows
    report["g0_n"] = h36.gate_counts(rows)
    report["evaluable"] = bool(report["g1"]["passed"] and report["g0_n"]["g0_n1_passed"]
                               and report["g0_n"]["g0_n2_passed"])
    _dump(report, OUT / "gates.json")
    print("G0-n:", report["g0_n"], "\nevaluable:", report["evaluable"])
    return 0


def cmd_freeze(_a) -> int:
    fp = {f: sha256(ROOT / f) for f in CODE}
    _dump(fp, OUT / "freeze.json")
    for f, h in fp.items():
        print(h, f)
    return 0


def cmd_measure(_a) -> int:
    if (OUT / "results.json").exists():
        print("H36 ya se midió: la medida es única")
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
        res = {"evaluable": False, "reason": "puertas", "g0_n": g["g0_n"]}
    else:
        rows = g["rows"]
        point = h36.sigma_s(rows)
        ci = h36.bootstrap(rows)
        res = {"evaluable": True, "n_embryos": len(rows), "point": point, "ci95": ci}
        if not ci["undefined_ok"] or "lo" not in ci:
            res["verdict"] = "no evaluable: demasiadas réplicas bootstrap sin σ_s definido"
        else:
            res["verdict"] = h36.verdict(ci["lo"], ci["hi"])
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
