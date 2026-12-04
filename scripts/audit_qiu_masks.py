"""Control topológico de todas las máscaras manuales publicadas de Qiu 2021 (cuerpo y ventrículos).

    python scripts/audit_qiu_masks.py

Descriptivo, sin hipótesis: caracteriza las referencias, no evalúa ningún certificado. Cada par imagen–máscara pasa
antes por la comprobación de cabeceras (unidades declaradas de H11). Los rechazos se cuentan. Salida en
``results/maskqc/`` (fuera de git): una fila por máscara y un resumen por estructura y estadio.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import calibcheck, h11, maskqc, realdata  # noqa: E402

QIU = ROOT / "data" / "external" / "ieee_qiu2021" / "nii"
OUT = ROOT / "results" / "maskqc"
STRUCT = {"BODY": "cuerpo", "BV": "ventriculos"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    pairs = sorted(QIU.rglob("*_labels.nii"))
    t0 = time.time()
    with (OUT / "qiu_rows.jsonl").open("w", encoding="utf-8") as f:
        for i, mask_path in enumerate(pairs):
            kind = "BODY" if mask_path.name.endswith("_BODY_labels.nii") else "BV" if mask_path.name.endswith("_BV_labels.nii") else None
            if kind is None:
                continue
            img = mask_path.with_name(mask_path.name.replace(f"_{kind}_labels", ""))
            rel = mask_path.relative_to(QIU).as_posix()
            row = {"mascara": rel, "estructura": STRUCT[kind], "particion": rel.split("/")[0], "estadio": mask_path.parent.name}
            try:
                calibcheck.gate(calibcheck.check_pair_files(img, mask_path, h11.QIU2021_UNITS), module="audit_qiu_masks", input_ref=rel)
                lab, _, _ = realdata.load_volume(mask_path)
                row.update(estado="ok", **maskqc.topology_qc(lab > 0))
            except calibcheck.CalibrationError as e:
                row.update(estado="rechazada", motivo=str(e).split(":", 1)[-1].strip()[:200])
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            if (i + 1) % 25 == 0:
                print(f"{i + 1}/{len(pairs)} · {time.time() - t0:.0f} s", flush=True)
    summary = {"total": len(rows), "rechazadas": sum(r["estado"] == "rechazada" for r in rows), "por_estructura": {}, "por_estadio": {}}
    by_s, by_st = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["estado"] == "ok":
            by_s[r["estructura"]].append(r)
            by_st[f"{r['estructura']}|{r['estadio']}"].append(r)
    summary["por_estructura"] = {k: maskqc.summarize(v) for k, v in by_s.items()}
    summary["por_estadio"] = {k: maskqc.summarize(v) for k, v in sorted(by_st.items())}
    rej = defaultdict(int)
    for r in rows:
        if r["estado"] == "rechazada":
            rej[f"{r['estructura']}|{r['estadio']}"] += 1
    summary["rechazadas_por_estadio"] = dict(sorted(rej.items()))
    (OUT / "qiu_resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("total", "rechazadas", "por_estructura")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
