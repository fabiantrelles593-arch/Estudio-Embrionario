"""MT-E (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS.md): transferencia automática entre los dos atlas.

    python scripts/mte_transferencia.py gates     # registros reales y sintéticos; G1-s, G1-r y selección (no calcula q)
    python scripts/mte_transferencia.py analyze   # MT-E1–MT-E3, solo si las puertas pasaron

Registros con ``geovida.atlas_effect.register_head`` (MT-A v3) sin cambios, sobre los atlas reducidos ×4 de la caché
de MT-A. Resultados fuera de git en ``results/morpho_trace/mte/``. Solo datos animales publicados (MusMorph/IMPC,
CC BY 4.0).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_effect_gates as gates  # noqa: E402
from mtd_anotacion import mtc_space  # noqa: E402

from geovida import atlas_anchor as aa  # noqa: E402
from geovida import atlas_effect as ae  # noqa: E402
from geovida import auto_transfer as at  # noqa: E402
from geovida import landmarks as lm  # noqa: E402
from geovida import manual_landmarks as ml  # noqa: E402
from geovida.provenance import git_state  # noqa: E402

OUT = Path("results/morpho_trace/mte")
MASK_MM, CROP_MM = 1.0, 2.0               # como MT-A v3 (scripts/mta_v3.py)


def _read(p: Path) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _write(res: dict, out: Path, show=None) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    res["provenance"] = git_state()
    out.write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False) + "\n", encoding="utf-8")
    if show is not None:
        print(json.dumps(show, default=float, ensure_ascii=False)[:6000])


def check_references(mtd_manifest: Path) -> None:
    if mtd_manifest.exists():
        refs = _read(mtd_manifest).get("references")
        if refs is not None and [int(i) for i in refs] != list(at.REFERENCES):
            raise SystemExit(f"las referencias de MT-D ({refs}) no son las del preregistro de MT-E")


def load_atlas(atlas_dir: Path, cache: Path) -> dict:
    out = {}
    for st in at.STAGES:
        x4 = gates.load_x4(atlas_dir / gates.ATLAS_IMAGES[st], cache)
        tags = np.asarray(lm.read_tag(atlas_dir / gates.ATLAS_TAG[st]), float)
        lo, hi = ae.head_box(tags, CROP_MM)
        sub, a = ae.crop_to_box(x4["downsampled"], x4["affine_ds"], lo, hi)
        mlo, mhi = ae.head_box(tags, MASK_MM)
        out[st] = {"arr": sub, "affine": a, "mask_box": (mlo, mhi), "tags22": tags[:aa.N_HOMOLOGOUS]}
    return out


def _mask(img, arr, affine, box):
    sitk = ae._sitk()
    m = sitk.GetImageFromArray(ae.box_mask(arr.shape, affine, *box))
    m.CopyInformation(img)
    return m


def _run(fixed_img, moving_img, mask, init: np.ndarray, points: np.ndarray, seed: int) -> dict:
    t0 = time.time()
    try:
        res = ae.register_head(fixed_img, moving_img, fixed_mask=mask, initial=ae.affine_to_sitk(init),
                               meshes=at.MESHES, seed=seed)
    except RuntimeError as exc:           # pragma: no cover - fallo de ITK
        return {at.CANDIDATES[m]: {"ok": False, "error": str(exc)} for m in at.MESHES}
    out = {}
    for mesh, (tx, info) in res.items():
        pts = ae.transfer_points(tx, points)
        metrics = [v for k, v in info.items() if k.endswith("_metric")]
        out[at.CANDIDATES[mesh]] = {"points": pts.tolist(), "info": info,
                                    "ok": bool(np.all(np.isfinite(pts)) and np.all(np.isfinite(metrics)))}
    out["seconds"] = time.time() - t0
    return out


def run_registrations(atlas: dict) -> dict:
    refs = at.REFERENCES
    real, synth = {}, {}
    for fixed, moving in at.DIRECTIONS:
        F, M = atlas[fixed], atlas[moving]
        f_img, m_img = ae.to_sitk(F["arr"], F["affine"]), ae.to_sitk(M["arr"], M["affine"])
        mask = _mask(f_img, F["arr"], F["affine"], F["mask_box"])
        init = at.initial_affine(F["tags22"], M["tags22"], refs)
        key = at.direction_key(fixed, moving)
        real[key] = {"initial_affine": init.tolist(), "runs": {}}
        for s in at.SEEDS:
            real[key]["runs"][str(s)] = _run(f_img, m_img, mask, init, F["tags22"], s)
            print(f"real {key} semilla {s}: {real[key]['runs'][str(s)].get('seconds', 0):.0f} s", flush=True)
    for st in at.STAGES:
        A = atlas[st]
        other = atlas[[s for s in at.STAGES if s != st][0]]
        v = at.synthetic_vectors(A["tags22"], other["tags22"], refs)
        syn = at.synthetic_moving(A["arr"], A["affine"], A["tags22"], v)
        mask = _mask(syn["fixed"], A["arr"], A["affine"], A["mask_box"])
        init = at.initial_affine(A["tags22"], A["tags22"], refs)
        synth[st] = {"v_mm": v.tolist(), "jacobian_min": syn["jacobian_min"], "initial_affine": init.tolist(),
                     "runs": {}}
        for s in at.SEEDS:
            synth[st]["runs"][str(s)] = _run(syn["fixed"], syn["image"], mask, init, A["tags22"], s)
            print(f"sintético {st} semilla {s}: {synth[st]['runs'][str(s)].get('seconds', 0):.0f} s", flush=True)
    return {"real": real, "synthetic": synth}


def evaluate_gates(reg: dict, atlas22: dict, mean: np.ndarray, a: np.ndarray) -> dict:
    t = [i - 1 for i in at.TARGETS]
    r = [i - 1 for i in at.REFERENCES]
    cands = [at.CANDIDATES[m] for m in at.MESHES]
    qsim = {c: {} for c in cands}
    for st, block in reg["synthetic"].items():
        own_t = np.asarray(atlas22[st], float)[t]
        v = np.asarray(block["v_mm"], float)
        for c in cands:
            vals = []
            for run in block["runs"].values():
                x = run[c]
                vals.append(at.q_synthetic(np.asarray(x["points"])[t], own_t, v) if x.get("ok") else float("nan"))
            qsim[c][st] = vals
    ref_err = {c: {} for c in cands}
    for fixed, moving in at.DIRECTIONS:
        key = at.direction_key(fixed, moving)
        for c in cands:
            vals = []
            for run in reg["real"][key]["runs"].values():
                x = run[c]
                if not x.get("ok"):
                    vals.append(float("inf"))
                    continue
                e = at.tangent_ref_error(atlas22, moving, at.REFERENCES, np.asarray(x["points"])[r], mean)
                vals.append(float(np.median(e)))
            ref_err[c][key] = vals
    g_s, g_r = at.gate_synthetic(qsim), at.gate_references(ref_err, a)
    sel = at.select_candidate(g_s, g_r)
    return {"gates": {"G1-s": g_s, "G1-r": g_r, "Selección": sel}, "chosen": sel["chosen"],
            "passed": bool(sel["passed"])}


def descriptive_mm(reg: dict, atlas22: dict, cand: str) -> dict:
    out = {}
    for fixed, moving in at.DIRECTIONS:
        key = at.direction_key(fixed, moving)
        target = np.asarray(atlas22[moving], float)
        d = [np.linalg.norm(np.asarray(run[cand]["points"]) - target, axis=1) for run in reg["real"][key]["runs"].values()]
        med = np.median(np.array(d), axis=0)
        out[key] = {ml.label(i + 1): float(x) for i, x in enumerate(med)}
    return out


def run_analysis(reg: dict, g: dict, atlas22: dict, mean: np.ndarray, a: np.ndarray, d: np.ndarray) -> dict:
    t = [i - 1 for i in at.TARGETS]
    per_cand = {}
    for c in [at.CANDIDATES[m] for m in at.MESHES]:
        qs, rs, rows = [], [], []
        for fixed, moving in at.DIRECTIONS:
            key = at.direction_key(fixed, moving)
            for s, run in reg["real"][key]["runs"].items():
                x = run[c]
                if not x.get("ok"):
                    qs.append(float("nan")); rs.append(float("nan"))
                    continue
                a_aut = at.transferred_difference(atlas22, fixed, np.asarray(x["points"])[t], mean)
                q, r = ml.q_value(a_aut, a), ml.r_manual(d, a_aut)
                qs.append(q); rs.append(r); rows.append({"direction": key, "seed": int(s), "q": q, "r": r})
        per_cand[c] = {"q": qs, "r": rs, "rows": rows, "verdicts": at.verdicts(qs, rs)}
    chosen = g["chosen"]
    return {"analysis": "MT-E", "chosen": chosen, "main": per_cand[chosen],
            "verdict": per_cand[chosen]["verdicts"],
            "others_descriptive": {c: v for c, v in per_cand.items() if c != chosen},
            "distance_mm_median_over_seeds": descriptive_mm(reg, atlas22, chosen)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["gates", "analyze"])
    ap.add_argument("--atlas", default="data/external/musmorph/atlas")
    ap.add_argument("--cache", default="results/morpho_trace/cache")
    ap.add_argument("--landmarks-confirm", default="data/external/musmorph/landmarks_confirm")
    ap.add_argument("--sel-v2", default="results/morpho_trace/v2/seleccion_v2.json", help="confirmatorio de 597 (d)")
    ap.add_argument("--mtd-manifest", default="results/morpho_trace/mtd/manifest.json")
    a = ap.parse_args(argv)
    check_references(Path(a.mtd_manifest))
    atlas22, mean, avec, d = mtc_space(a)
    if a.cmd == "gates":
        if (OUT / "registros.json").exists():
            raise SystemExit("los registros ya existen; no se repiten")
        atlas = load_atlas(Path(a.atlas), Path(a.cache))
        for st in at.STAGES:   # los .tag de la caché y los de MT-C deben ser los mismos
            if not np.allclose(atlas[st]["tags22"], atlas22[st]):
                raise SystemExit(f"{st}: los 22 landmarks del atlas no coinciden con los de MT-C")
        t0 = time.time()
        reg = run_registrations(atlas)
        reg["seconds_total"] = time.time() - t0
        _write(reg, OUT / "registros.json")
        g = evaluate_gates(reg, atlas22, mean, avec)
        _write(g, OUT / "gates.json", show=g)
        return 0 if g["passed"] else 1
    g = _read(OUT / "gates.json")
    if not g.get("passed"):
        raise SystemExit("las puertas de MT-E no están superadas; el preregistro no permite seguir")
    res = run_analysis(_read(OUT / "registros.json"), g, atlas22, mean, avec, d)
    _write(res, OUT / "analisis.json", show={"chosen": res["chosen"], "verdict": res["verdict"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
