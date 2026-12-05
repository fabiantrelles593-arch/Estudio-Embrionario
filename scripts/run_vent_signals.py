"""Rediseño de señales de ventrículos (docs/trace/PROTOCOLO_SENALES_VENTRICULOS.md), exploratorio.

    python scripts/run_vent_signals.py

Lee los 74 casos de H25 (``results/h25/cal_rows.jsonl`` y ``test_rows.jsonl``), calcula las 8 señales y las evalúa
como fija el protocolo. Si alguna «merece confirmación», repite la simulación D-6 (escenario ``piloto``) con su
cociente AURC / fallo base. Salida: ``results/vent_signals/resultado.json`` (fuera de git).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import trace_b_power as tp, vent_signals as vs  # noqa: E402

PROTOCOL = ROOT / "docs" / "trace" / "PROTOCOLO_SENALES_VENTRICULOS.md"
OUT = ROOT / "results" / "vent_signals"
TAU, SEED = 0.10, 20261203
CORE = ("S1_s_flip", "S2_s_stage", "S3_geom", "S4_geom_flip", "S5_pequeno")
NEW = ("S3_geom", "S4_geom_flip", "S5_pequeno", "S6_snr", "S7_borde", "S8_contraste")


def _rows(p):
    return [json.loads(l.replace("NaN", "null")) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = _rows(ROOT / "results/h25/cal_rows.jsonl") + _rows(ROOT / "results/h25/test_rows.jsonl")
    cases = []
    for r in rows:
        err = vs._num(r.get("rel_error_volume"))
        c = {"embryo": r["embryo_id"], "image": r["image"], "rel_err": err, **vs.signals(r)}
        cases.append(c)
    usable = [c for c in cases if math.isfinite(c["rel_err"]) and all(math.isfinite(c[s]) for s in CORE)]
    res = {"protocolo_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
           "codigo_sha256": hashlib.sha256((ROOT / "src/geovida/vent_signals.py").read_bytes()).hexdigest(),
           "filas": len(rows), "casos_usables": len(usable), "embriones": len({c["embryo"] for c in usable}),
           "excluidos_por_valores_no_finitos": len(rows) - len(usable)}
    fails = np.array([abs(c["rel_err"]) > TAU for c in usable])
    res["fallo_base"] = float(fails.mean())

    # Señales de calidad de imagen: solo donde son finitas (se informa cuántas).
    res["n_finitos_por_senal"] = {s: int(sum(math.isfinite(c[s]) for c in usable)) for s in vs.SIGNALS}
    full = [s for s in vs.SIGNALS if res["n_finitos_por_senal"][s] == len(usable)]
    risks = {s: [c[s] for c in usable] for s in full}
    cv_risk = vs.cv_logistic_risk(usable, ["S3_geom", "S1_s_flip", "S2_s_stage"], fails, seed=SEED)
    risks["logistico_S3_S1_S2_cv"] = list(cv_risk)
    res["senales"] = vs.bootstrap_by_embryo([c["embryo"] for c in usable], risks, fails, "S1_s_flip", seed=SEED)
    partial = {}
    for s in vs.SIGNALS:
        if s in full:
            continue
        sub = [c for c in usable if math.isfinite(c[s])]
        if len(sub) >= 20:
            f2 = np.array([abs(c["rel_err"]) > TAU for c in sub])
            partial[s] = {"n": len(sub), **vs.bootstrap_by_embryo([c["embryo"] for c in sub],
                                                                  {s: [c[s] for c in sub], "S1_s_flip": [c["S1_s_flip"] for c in sub]},
                                                                  f2, "S1_s_flip", seed=SEED)[s]}
    res["senales_subconjunto"] = partial

    def merits(v):
        return v["ic95_dif_vs_ref"][1] < 0 and v["ic95_dif_vs_azar"][1] < 0
    cand = {s: v for s, v in {**res["senales"], **partial}.items() if s in NEW and merits(v)}
    res["merecen_confirmacion"] = sorted(cand)

    if cand:
        best = min(cand, key=lambda s: cand[s]["aurc"])
        ratio = cand[best]["aurc"] / res["fallo_base"]
        rb = tp.calibrate_rho(0.085, 0.033 / 0.085)
        rv = tp.calibrate_rho(0.419, ratio)
        models = (tp.StructureModel("cuerpo", 0.085, rb), tp.StructureModel("ventriculos", 0.419, rv))
        res["potencia_rehecha"] = {"senal": best, "cociente_aurc_azar": ratio, "rho_ventriculos": rv, "celdas": []}
        for i, n in enumerate((60, 100, 150, 200, 300)):
            p = tp.power(models, 92, n, reps=300, seed=20261204 + 1000 * i)
            res["potencia_rehecha"]["celdas"].append(p)
            print(f"potencia con {best}: n={n} apoyada={p['apoyada']:.3f} no_evaluable={p['no_evaluable']:.3f}", flush=True)

    (OUT / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "potencia_rehecha"}, ensure_ascii=False, indent=1, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
