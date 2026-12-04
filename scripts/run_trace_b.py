"""TRACE-B exploratorio (docs/trace/PROTOCOLO_TRACE_B_EXPLORATORIO.md): calibración global frente a por estructura,
con las medidas ya existentes de H20 (cuerpo) y H25 (ventrículos).

    python scripts/run_trace_b.py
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
from geovida import trace_b  # noqa: E402

PROTOCOL = ROOT / "docs" / "trace" / "PROTOCOLO_TRACE_B_EXPLORATORIO.md"
OUT = ROOT / "results" / "trace_b"
TAU, TARGET, K, SEED = 0.10, 0.05, 5, 20261201


def _rows(path):
    return [json.loads(l.replace("NaN", "null")) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def _num(x):
    return float(x) if x is not None and math.isfinite(float(x)) else math.nan


def body_case(r):
    v = r["volumes"]
    vid = _num(r["v_identity"])
    err = r.get("rel_error_volume", r.get("rel_error_identity"))
    return {"embryo": r["embryo_id"], "structure": "cuerpo", "image": r["image"],
            "s_flip": (max(v) - min(v)) / vid if vid else math.nan, "drift": _num(r["s_stage"]), "in_domain": True, "rel_err": _num(err)}


def bv_case(r):
    v = r["volumes"]
    vid = _num(r["v_identity"])
    stage = _num(r["b_stage"]) * _num(r["area_m"]) / vid if vid else math.nan
    return {"embryo": r["embryo_id"], "structure": "ventriculos", "image": r["image"],
            "s_flip": (max(v) - min(v)) / vid if vid else math.nan, "drift": stage, "in_domain": True, "rel_err": _num(r["rel_error_volume"])}


def load_cases():
    raw = [body_case(r) for f in ("h20/cal_signals.jsonl", "h20/test_rows.jsonl") for r in _rows(ROOT / "results" / f)]
    raw += [bv_case(r) for f in ("h25/cal_rows.jsonl", "h25/test_rows.jsonl") for r in _rows(ROOT / "results" / f)]
    ok = [c for c in raw if all(math.isfinite(c[k]) for k in ("s_flip", "drift", "rel_err"))]
    return ok, len(raw) - len(ok)


def per_structure_summary(cases, lights):
    f = trace_b._fails(cases, TAU)
    out = {}
    for s in sorted({c["structure"] for c in cases}):
        m = np.array([c["structure"] == s for c in cases])
        out[s] = {"casos": int(m.sum()), "fallo_base": float(f[m].mean()),
                  **{f"{k}_verdes": int(lights[k][m].sum()) for k in lights},
                  **{f"{k}_fallo_entre_verdes": trace_b.false_green(f[m], lights[k][m]) for k in lights},
                  "aurc_s_flip": trace_b.aurc(np.array([c["s_flip"] for c in cases])[m], f[m]),
                  "aurc_s_stage": trace_b.aurc(np.array([c["drift"] for c in cases])[m], f[m]),
                  "aurc_azar_esperado": float(f[m].mean())}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cases, excluded = load_cases()
    cv = trace_b.cross_validate(cases, TAU, TARGET, K, SEED)
    main_cmp = trace_b.compare(cases, cv["global"], cv["por_estructura"], TAU)
    sens = {}
    for s in (1, 2, 3):
        c2 = trace_b.cross_validate(cases, TAU, TARGET, K, s)
        r = trace_b.compare(cases, c2["global"], c2["por_estructura"], TAU, n_boot=500, seed=s)
        sens[str(s)] = {k: r[k] for k in ("verdes_global", "verdes_por_estructura", "fallo_entre_verdes_global",
                                          "fallo_entre_verdes_por_estructura", "ic95_diferencia", "ic95_cobertura")}
    res = {"protocolo": str(PROTOCOL.relative_to(ROOT)).replace("\\", "/"),
           "protocolo_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
           "codigo_trace_b_sha256": hashlib.sha256((ROOT / "src" / "geovida" / "trace_b.py").read_bytes()).hexdigest(),
           "tau": TAU, "objetivo": TARGET, "pliegues": K, "semilla": SEED,
           "casos": len(cases), "excluidos_no_finitos": excluded, "embriones": len({c["embryo"] for c in cases}),
           "principal": main_cmp, "por_estructura": per_structure_summary(cases, cv),
           "umbrales_ajustados_todos_los_casos": {"global": trace_b.fit_global(cases, TAU, TARGET),
                                                  "por_estructura": trace_b.fit_per_structure(cases, TAU, TARGET)},
           "sensibilidad_semillas": sens, "naturaleza": "exploratorio: los datos ya se usaron en H19–H25"}
    (OUT / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("casos", "excluidos_no_finitos", "embriones", "principal")}, ensure_ascii=False, indent=1, default=float))
    print(json.dumps(res["por_estructura"], ensure_ascii=False, indent=1))
    print(json.dumps(res["sensibilidad_semillas"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
