"""MT-F (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md): segundo intento de transferencia automática.

    python scripts/mtf_transferencia.py memcheck    # G0-m: E18.5 ×2 y un registro de prueba (no guarda puntos)
    python scripts/mtf_transferencia.py synthetic   # etapa S: G1-s con K1–K4 (no toca el par real)
    python scripts/mtf_transferencia.py real        # etapa R: solo candidatos que pasaron G1-s; G1-r y selección
    python scripts/mtf_transferencia.py analyze     # MT-F1–F3, solo si hay candidato seleccionado

Cada orden se niega a correr si la anterior no está superada. Los registros se guardan uno a uno en un archivo
parcial y se reanudan si el proceso se corta (no se repite ninguno ya hecho). Resultados fuera de git en
``results/morpho_trace/mtf/``. Solo datos animales publicados (MusMorph/IMPC, CC BY 4.0).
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
import mte_transferencia as mte  # noqa: E402
from mtd_anotacion import mtc_space  # noqa: E402

from geovida import atlas_anchor as aa  # noqa: E402
from geovida import atlas_effect as ae  # noqa: E402
from geovida import auto_transfer as at  # noqa: E402
from geovida import auto_transfer_v2 as at2  # noqa: E402
from geovida import landmarks as lm  # noqa: E402
from geovida import manual_landmarks as ml  # noqa: E402

OUT = Path("results/morpho_trace/mtf")


def load_reduced(path: Path, cache: Path, factor: int) -> dict:
    """Volumen reducido ``factor`` veces (caché ``*_x{factor}.npz``). Para ×4 es la caché de MT-A/MT-E."""
    if factor == gates.FACTOR:
        return gates.load_x4(path, cache)
    from geovida import minc
    cached = cache / (path.stem + f"_x{factor}.npz")
    if cached.exists():
        z = np.load(cached)
        return {"downsampled": z["downsampled"], "affine_ds": z["affine_ds"], "affine": z["affine"]}
    shape, affine, _ = minc.minc_header(path)
    r = ae.stream_volume(lambda: minc.minc_slabs(path, factor), shape, affine, factor=factor)
    cache.mkdir(parents=True, exist_ok=True)
    np.savez(cached, downsampled=r["downsampled"], affine_ds=r["affine_ds"], affine=affine)
    return {"downsampled": r["downsampled"], "affine_ds": r["affine_ds"], "affine": affine}


def same_orientation(a1, a2, tol_mm: float = None) -> bool:
    """Mismos cosenos directores y un origen a menos de un vóxel grueso: las dos rejillas cubren el mismo mundo."""
    a1, a2 = np.asarray(a1, float), np.asarray(a2, float)
    d1 = a1[:3, :3] / np.linalg.norm(a1[:3, :3], axis=0)
    d2 = a2[:3, :3] / np.linalg.norm(a2[:3, :3], axis=0)
    tol = float(np.linalg.norm(a2[:3, :3], axis=0).max()) if tol_mm is None else tol_mm
    return bool(np.allclose(d1, d2, atol=1e-6) and np.linalg.norm(a1[:3, 3] - a2[:3, 3]) <= tol)


def need(p: Path, what: str) -> dict:
    """La etapa anterior debe existir y estar superada; si no, el preregistro no permite seguir."""
    if not Path(p).exists() or not mte._read(p).get("passed"):
        raise SystemExit(f"{what} no está superada; el preregistro no permite seguir")
    return mte._read(p)


def load_atlas(atlas_dir: Path, cache: Path, atlas22: dict) -> dict:
    out = {}
    for st in at.STAGES:
        red = load_reduced(atlas_dir / gates.ATLAS_IMAGES[st], cache, at2.FACTORS[st])
        spacing = np.linalg.norm(np.asarray(red["affine_ds"], float)[:3, :3], axis=0)
        if not at2.check_spacing(spacing):
            raise SystemExit(f"{st}: la rejilla reducida es {spacing} mm, no {at2.TARGET_SPACING_MM} mm (§3.1)")
        if at2.FACTORS[st] != gates.FACTOR:   # la caché nueva debe tener la orientación de la ×4 de MT-E
            ref = gates.load_x4(atlas_dir / gates.ATLAS_IMAGES[st], cache)
            if not same_orientation(red["affine_ds"], ref["affine_ds"]):
                raise SystemExit(f"{st}: la reducción ×{at2.FACTORS[st]} no tiene la orientación de la ×4")
        tags = np.asarray(lm.read_tag(atlas_dir / gates.ATLAS_TAG[st]), float)
        if not np.allclose(tags[:aa.N_HOMOLOGOUS], atlas22[st]):
            raise SystemExit(f"{st}: los 22 landmarks del atlas no coinciden con los de MT-C")
        lo, hi = ae.head_box(tags, mte.CROP_MM)
        sub, a = ae.crop_to_box(red["downsampled"], red["affine_ds"], lo, hi)
        out[st] = {"arr": sub, "affine": a, "mask_box": ae.head_box(tags, mte.MASK_MM),
                   "tags22": tags[:aa.N_HOMOLOGOUS], "spacing_mm": spacing.tolist(), "crop_shape": list(sub.shape)}
    return out


def _register(fixed_img, moving_img, mask, init, points, seed: int, config: str) -> dict:
    t0 = time.time()
    names = at2.candidates_of(config)
    try:
        res = ae.register_head(fixed_img, moving_img, fixed_mask=mask, initial=ae.affine_to_sitk(init),
                               meshes=at2.MESHES, seed=seed, **at2.CONFIGS[config])
    except RuntimeError as exc:           # pragma: no cover - fallo de ITK
        return {"seconds": time.time() - t0, **{k: {"ok": False, "error": str(exc)} for k in names.values()}}
    out = {"seconds": time.time() - t0}
    for mesh, (tx, info) in res.items():
        pts = ae.transfer_points(tx, points)
        metrics = [v for k, v in info.items() if k.endswith("_metric")]
        out[names[mesh]] = {"points": pts.tolist(), "info": info,
                            "ok": bool(np.all(np.isfinite(pts)) and np.all(np.isfinite(metrics)))}
    return out


def _load_partial(p: Path) -> dict:
    return mte._read(p) if p.exists() else {}


def _save_partial(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, default=float, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def cmd_memcheck(atlas: dict) -> dict:
    """G0-m: E18.5 ×2 recortado contra sí mismo, configuración K1, semilla fuera del estudio; no se guarda nada
    del registro, solo el tiempo y el pico de memoria."""
    A = atlas["E18.5"]
    img = ae.to_sitk(A["arr"], A["affine"])
    mask = mte._mask(img, A["arr"], A["affine"], A["mask_box"])
    t0 = time.time()
    ae.register_head(img, img, fixed_mask=mask, initial=ae.affine_to_sitk(np.eye(4)), meshes=(4,),
                     seed=at2.MEMCHECK_SEED, **at2.CONFIGS["base"])
    g = at2.gate_memory(at2.peak_memory_bytes())
    g.update({"seconds": time.time() - t0,
              "crop_shape": {st: atlas[st]["crop_shape"] for st in at.STAGES},
              "spacing_mm": {st: atlas[st]["spacing_mm"] for st in at.STAGES}})
    return g


def cmd_synthetic(atlas: dict) -> dict:
    part_p = OUT / "sintetico_parcial.json"
    part = _load_partial(part_p)
    refs = at.REFERENCES
    for st in at.STAGES:
        A = atlas[st]
        other = atlas[[s for s in at.STAGES if s != st][0]]
        v = at.synthetic_vectors(A["tags22"], other["tags22"], refs)
        syn = at.synthetic_moving(A["arr"], A["affine"], A["tags22"], v)
        mask = mte._mask(syn["fixed"], A["arr"], A["affine"], A["mask_box"])
        init = at.initial_affine(A["tags22"], A["tags22"], refs)
        blk = part.setdefault(st, {"v_mm": v.tolist(), "jacobian_min": syn["jacobian_min"], "runs": {}})
        for s in at2.SEEDS:
            for config in at2.CONFIGS:
                key = f"{s}/{config}"
                if key in blk["runs"]:
                    continue
                blk["runs"][key] = _register(syn["fixed"], syn["image"], mask, init, A["tags22"], s, config)
                _save_partial(part_p, part)
                print(f"sintético {st} semilla {s} {config}: {blk['runs'][key]['seconds']:.0f} s", flush=True)
        del syn
    t = [i - 1 for i in at.TARGETS]
    qsim = {k: {} for k in at2.CANDIDATES}
    for st, blk in part.items():
        own_t = np.asarray(atlas[st]["tags22"], float)[t]
        v = np.asarray(blk["v_mm"], float)
        for k, (config, _) in at2.CANDIDATES.items():
            vals = []
            for s in at2.SEEDS:
                x = blk["runs"][f"{s}/{config}"].get(k, {})
                vals.append(at.q_synthetic(np.asarray(x["points"])[t], own_t, v) if x.get("ok") else float("nan"))
            qsim[k][st] = vals
    g_s = at2.gate_synthetic(qsim)
    return {"G1-s": g_s, "stage_r_candidates": at2.stage_r_candidates(g_s), "passed": bool(g_s["passed"]),
            "jacobian_min": {st: part[st]["jacobian_min"] for st in part}}


def cmd_real(atlas: dict, cands: list[str], g_s: dict, atlas22: dict, mean, avec) -> dict:
    part_p = OUT / "real_parcial.json"
    part = _load_partial(part_p)
    refs = at.REFERENCES
    for fixed, moving in at.DIRECTIONS:
        F, M = atlas[fixed], atlas[moving]
        f_img, m_img = ae.to_sitk(F["arr"], F["affine"]), ae.to_sitk(M["arr"], M["affine"])
        mask = mte._mask(f_img, F["arr"], F["affine"], F["mask_box"])
        init = at.initial_affine(F["tags22"], M["tags22"], refs)
        dk = at.direction_key(fixed, moving)
        blk = part.setdefault(dk, {"initial_affine": init.tolist(), "runs": {}})
        for s in at2.SEEDS:
            for config in at2.configs_for(cands):
                key = f"{s}/{config}"
                if key in blk["runs"]:
                    continue
                blk["runs"][key] = _register(f_img, m_img, mask, init, F["tags22"], s, config)
                _save_partial(part_p, part)
                print(f"real {dk} semilla {s} {config}: {blk['runs'][key]['seconds']:.0f} s", flush=True)
    r = [i - 1 for i in refs]
    ref_err = {k: {} for k in cands}
    for fixed, moving in at.DIRECTIONS:
        dk = at.direction_key(fixed, moving)
        for k in cands:
            config = at2.CANDIDATES[k][0]
            vals = []
            for s in at2.SEEDS:
                x = part[dk]["runs"][f"{s}/{config}"].get(k, {})
                if not x.get("ok"):
                    vals.append(float("inf"))
                    continue
                e = at.tangent_ref_error(atlas22, moving, refs, np.asarray(x["points"])[r], mean)
                vals.append(float(np.median(e)))
            ref_err[k][dk] = vals
    g_r = at.gate_references(ref_err, avec)
    sel = at.select_candidate(g_s, g_r)
    return {"G1-r": g_r, "Selección": sel, "chosen": sel["chosen"], "passed": bool(sel["passed"])}


def cmd_analyze(chosen: str, atlas22: dict, mean, avec, d) -> dict:
    part = mte._read(OUT / "real_parcial.json")
    t = [i - 1 for i in at.TARGETS]
    config = at2.CANDIDATES[chosen][0]
    qs, rs, rows, dist = [], [], [], {}
    for fixed, moving in at.DIRECTIONS:
        dk = at.direction_key(fixed, moving)
        target = np.asarray(atlas22[moving], float)
        dd = []
        for s in at2.SEEDS:
            x = part[dk]["runs"][f"{s}/{config}"][chosen]
            pts = np.asarray(x["points"])
            a_aut = at.transferred_difference(atlas22, fixed, pts[t], mean)
            q, r = ml.q_value(a_aut, avec), ml.r_manual(d, a_aut)
            qs.append(q); rs.append(r); rows.append({"direction": dk, "seed": s, "q": q, "r": r})
            dd.append(np.linalg.norm(pts - target, axis=1))
        med = np.median(np.array(dd), axis=0)
        dist[dk] = {ml.label(i + 1): float(v) for i, v in enumerate(med)}
    return {"analysis": "MT-F", "chosen": chosen, "q": qs, "r": rs, "rows": rows,
            "verdict": at2.verdicts(qs, rs), "distance_mm_median_over_seeds": dist}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["memcheck", "synthetic", "real", "analyze"])
    ap.add_argument("--atlas", default="data/external/musmorph/atlas")
    ap.add_argument("--cache", default="results/morpho_trace/cache")
    ap.add_argument("--landmarks-confirm", default="data/external/musmorph/landmarks_confirm")
    ap.add_argument("--sel-v2", default="results/morpho_trace/v2/seleccion_v2.json", help="confirmatorio de 597 (d)")
    ap.add_argument("--mtd-manifest", default="results/morpho_trace/mtd/manifest.json")
    a = ap.parse_args(argv)
    mte.check_references(Path(a.mtd_manifest))
    atlas22, mean, avec, d = mtc_space(a)
    mem_p, syn_p, real_p, an_p = OUT / "g0m.json", OUT / "etapa_s.json", OUT / "etapa_r.json", OUT / "analisis.json"

    if a.cmd == "analyze":
        g = need(real_p, "la etapa R")
        if an_p.exists():
            raise SystemExit("el análisis ya existe; no se repite")
        res = cmd_analyze(g["chosen"], atlas22, mean, avec, d)
        mte._write(res, an_p, show={"chosen": res["chosen"], "verdict": res["verdict"]})
        return 0
    atlas = load_atlas(Path(a.atlas), Path(a.cache), atlas22)
    if a.cmd == "memcheck":
        if mem_p.exists():
            raise SystemExit("G0-m ya se ejecutó; no se repite")
        g = cmd_memcheck(atlas)
        mte._write(g, mem_p, show=g)
        return 0 if g["passed"] else 1
    if a.cmd == "synthetic":
        need(mem_p, "G0-m")
        if syn_p.exists():
            raise SystemExit("la etapa S ya se evaluó; no se repite")
        t0 = time.time()
        res = cmd_synthetic(atlas)
        res["seconds_this_call"] = time.time() - t0
        mte._write(res, syn_p, show=res)
        return 0 if res["passed"] else 1
    g_s = need(syn_p, "la etapa S")
    if real_p.exists():
        raise SystemExit("la etapa R ya se evaluó; no se repite")
    res = cmd_real(atlas, g_s["stage_r_candidates"], g_s["G1-s"], atlas22, mean, avec)
    mte._write(res, real_p, show=res)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
