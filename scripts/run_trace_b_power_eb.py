"""D-6 v2 de TRACE-B: potencia con el fallo en unidades de borde (e_b > 0,5 vóxeles).
Plan fijado en ``docs/trace/POTENCIA_TRACE_B_D6.md`` §7 antes de calcular.

    python scripts/run_trace_b_power_eb.py --root data/external/ieee_qiu2021/nii --manifest results/h11/manifiesto_qiu2021.csv

1. Parámetros del piloto (145 casos ya usados): fallo base con e_b y cociente AURC / fallo base de b_flip y b_stage,
   por estructura. En el cuerpo, A_R se calcula sobre la máscara manual y se toma A_M ≈ A_R (aproximación declarada).
2. Potencia paramétrica (``geovida.trace_b_power``) con esos parámetros.
Salida: ``results/trace_b_power/potencia_eb.json`` (fuera de git).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h24, trace_b, trace_b_power as tp  # noqa: E402

EB_TOL = 0.5
N_CAL, N_TEST, SEED = 92, (30, 60, 100, 150, 200, 300), 20261204


def _rows(p):
    return [json.loads(l.replace("NaN", "null")) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def _mod(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def body_cases(root, manifest, cache: Path) -> list[dict]:
    """Casos de cuerpo con e_b y señales de borde. A_R se guarda en caché para no recalcularla."""
    run_h18 = _mod("run_h18", "run_h18.py")
    man = pd.read_csv(manifest)
    man = man[man["structure"] == "body"].set_index("image")
    done = {r["image"]: r for r in _rows(cache)} if cache.exists() else {}
    out = []
    rows = _rows(ROOT / "results/h20/cal_signals.jsonl") + _rows(ROOT / "results/h20/test_rows.jsonl")
    for r in rows:
        err = r.get("rel_error_volume", r.get("rel_error_identity"))
        if err is None or not math.isfinite(float(err)):
            continue
        if r["image"] not in done:
            case = man.loc[r["image"]].to_dict() | {"image": r["image"]}
            _, _, ref = run_h18._load(root, case)
            done[r["image"]] = {"image": r["image"], "v_ref": float(ref.sum()), "area_ref": h24.area_voxels(ref)}
            with cache.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(done[r["image"]]) + "\n")
            print(f"cuerpo {len(done)}: {r['image']}", flush=True)
        d = done[r["image"]]
        v = [float(x) for x in r["volumes"]]
        a = d["area_ref"]
        out.append({"embryo": r["embryo_id"], "structure": "cuerpo", "e_b": abs(float(err)) * d["v_ref"] / a,
                    "b_flip": (max(v) - min(v)) / a, "b_stage": float(r["s_stage"]) * float(r["v_identity"]) / a})
    return out


def vent_cases() -> list[dict]:
    rows = _rows(ROOT / "results/h25/cal_rows.jsonl") + _rows(ROOT / "results/h25/test_rows.jsonl")
    return [{"embryo": r["embryo_id"], "structure": "ventriculos", "e_b": float(r["e_b"]), "b_flip": float(r["b_flip"]),
             "b_stage": float(r["b_stage"])} for r in rows
            if all(r.get(k) is not None and math.isfinite(float(r[k])) for k in ("e_b", "b_flip", "b_stage"))]


def params(cases) -> dict:
    out = {}
    for s in ("cuerpo", "ventriculos"):
        cs = [c for c in cases if c["structure"] == s]
        f = np.array([c["e_b"] > EB_TOL for c in cs])
        p = float(f.mean())
        out[s] = {"casos": len(cs), "fallos": int(f.sum()), "fallo_base": p,
                  **{f"aurc_{k}": trace_b.aurc(np.array([c[k] for c in cs]), f) for k in ("b_flip", "b_stage")}}
        for k in ("b_flip", "b_stage"):
            out[s][f"cociente_{k}"] = out[s][f"aurc_{k}"] / p if p > 0 else math.nan
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data/external/ieee_qiu2021/nii")
    ap.add_argument("--manifest", default="results/h11/manifiesto_qiu2021.csv")
    ap.add_argument("--reps", type=int, default=300)
    a = ap.parse_args(argv)
    out_dir = ROOT / "results" / "trace_b_power"
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = body_cases(a.root, a.manifest, out_dir / "areas_cuerpo.jsonl") + vent_cases()
    par = params(cases)
    print(json.dumps(par, ensure_ascii=False, indent=1), flush=True)
    res = {"plan": "docs/trace/POTENCIA_TRACE_B_D6.md §7", "parametros_piloto": par, "celdas": []}

    def model(sig):
        ms = []
        for s in ("cuerpo", "ventriculos"):
            ratio = min(par[s][f"cociente_{sig}"], 1.0)
            ms.append(tp.StructureModel(s, par[s]["fallo_base"], tp.calibrate_rho(par[s]["fallo_base"], ratio)))
        return tuple(ms)
    b = model("b_flip")
    scn = {"piloto_eb": b, "piloto_eb_bstage": model("b_stage"),
           "nulo_eb": (b[0], tp.StructureModel("ventriculos", b[0].base_fail, b[0].rho))}
    res["modelos"] = {k: [m.__dict__ for m in v] for k, v in scn.items()}
    t0 = time.time()
    for name, ms in scn.items():
        for i, n in enumerate(N_TEST):
            r = tp.power(ms, N_CAL, n, reps=a.reps, seed=SEED + 1000 * i)
            r["escenario"] = name
            res["celdas"].append(r)
            print(f"{name:18s} n_test={n:4d} apoyada={r['apoyada']:.3f} no_evaluable={r['no_evaluable']:.3f} "
                  f"dif_mediana={r['diferencia_mediana']:+.4f} verdes {r['verdes_global_mediana']:.0f}/"
                  f"{r['verdes_por_estructura_mediana']:.0f} · {time.time() - t0:.0f} s", flush=True)
            (out_dir / "potencia_eb.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
