"""MT-K (docs/morpho_trace/PREREGISTRO_CONTRASTE_LOCAL.md): contraste local de la imagen en los landmarks 17–22.

    python scripts/mtk_contraste.py gates     # G0-c, G1 (fantoma), G0-s y G0-m (solo para la sensibilidad nativa)
    python scripts/mtk_contraste.py measure   # G y R en la rejilla común y, si G0-m pasó, a resolución nativa

Sin registro y sin colocar ningún punto: usa las posiciones publicadas de los landmarks de los atlas. Por la decisión
K2 del autor, ``contraste.json`` queda fuera de git hasta que termine la parte A de MT-D; ``measure`` imprime solo su
SHA-256. Solo uso local de los atlas (términos de FaceBase; errata E32). Nada humano ni clínico.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_effect_gates as gates  # noqa: E402
import mte_transferencia as mte  # noqa: E402
import mtf_transferencia as mtf  # noqa: E402
from mtd_anotacion import mtc_space  # noqa: E402

from geovida import atlas_effect as ae  # noqa: E402
from geovida import auto_transfer as at  # noqa: E402
from geovida import auto_transfer_v2 as at2  # noqa: E402
from geovida import landmarks as lm  # noqa: E402
from geovida import local_contrast as lc  # noqa: E402
from geovida import manual_landmarks as ml  # noqa: E402

OUT = Path("results/morpho_trace/mtk")


def points_of(tags22: np.ndarray) -> dict[int, np.ndarray]:
    """Fila i de la configuración de 22 → landmark i + 1."""
    return {i + 1: np.asarray(p, float) for i, p in enumerate(np.asarray(tags22, float))}


def native_crop(atlas_dir: Path, stage: str) -> tuple[np.ndarray, np.ndarray]:
    """Recorte de cabeza (la misma caja de mundo que MT-F) leído a la resolución nativa del atlas."""
    from geovida import minc
    path = atlas_dir / gates.ATLAS_IMAGES[stage]
    tags = np.asarray(lm.read_tag(atlas_dir / gates.ATLAS_TAG[stage]), float)
    shape, affine, _ = minc.minc_header(path)
    lo, hi = ae.head_box(tags, mte.CROP_MM)
    sl = ml.box_slices(shape, affine, lo, hi)
    return minc.minc_box_reader(path)(sl), ml.shifted_affine(affine, sl)


def cmd_gates(atlas_dir: Path, atlas: dict) -> dict:
    res = {"G0-c": {"passed": True, "spacing_mm": {st: atlas[st]["spacing_mm"] for st in atlas},
                    "crop_shape": {st: atlas[st]["crop_shape"] for st in atlas}}}
    res["G1"] = lc.gate_phantom()
    if not res["G1"]["passed"]:
        res["passed"] = False
        return res
    exc = {}
    for st in at.STAGES:
        shape, aff = atlas[st]["arr"].shape, atlas[st]["affine"]
        exc[st] = [k for k, p in points_of(atlas[st]["tags22"]).items() if not lc.sphere_fits(shape, aff, p, max(lc.RADII_MM))]
    res["G0-s"] = lc.gate_spheres({st: {"excluded": exc[st]} for st in exc})
    res["G0-s"]["excluded_all"] = exc
    res["passed"] = res["G0-s"]["passed"]
    if not res["passed"]:
        return res
    t0 = time.time()
    shapes = {}
    for st in at.STAGES:   # G0-m: leer y calcular el gradiente nativo de cada atlas, sin guardar nada
        arr, aff = native_crop(atlas_dir, st)
        shapes[st] = {"shape": list(arr.shape), "spacing_mm": lc.spacing_of(aff).tolist()}
        g = lc.gradient_magnitude(arr, aff)
        del g, arr
    peak = at2.peak_memory_bytes()
    res["G0-m"] = {"peak_bytes": peak, "limit_bytes": lc.MEMORY_LIMIT_BYTES, "native": shapes,
                   "seconds": time.time() - t0,
                   "passed": bool(peak is not None and peak <= lc.MEMORY_LIMIT_BYTES)}
    return res


def cmd_measure(atlas_dir: Path, atlas: dict, native: bool) -> dict:
    t0 = time.time()
    common = {st: lc.measure(lc.ImageStats(atlas[st]["arr"], atlas[st]["affine"]), points_of(atlas[st]["tags22"]))
              for st in at.STAGES}
    out = {"common_grid": {"per_stage": common, "summary": lc.summarize(common)}}
    if native:
        nat = {}
        for st in at.STAGES:
            arr, aff = native_crop(atlas_dir, st)
            stats = lc.ImageStats(arr, aff)
            del arr
            nat[st] = lc.measure(stats, points_of(atlas[st]["tags22"]))
            del stats
        out["native"] = {"per_stage": nat, "summary": lc.summarize(nat)}
    else:
        out["native"] = "no se hace: G0-m no superada (§4)"
    out["seconds"] = time.time() - t0
    out["peak_bytes"] = at2.peak_memory_bytes()
    out["preregistration"] = "docs/morpho_trace/PREREGISTRO_CONTRASTE_LOCAL.md"
    return out


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["gates", "measure"])
    ap.add_argument("--atlas", default="data/external/musmorph/atlas")
    ap.add_argument("--cache", default="results/morpho_trace/cache")
    ap.add_argument("--landmarks-confirm", default="data/external/musmorph/landmarks_confirm")
    ap.add_argument("--sel-v2", default="results/morpho_trace/v2/seleccion_v2.json")
    ap.add_argument("--mtd-manifest", default="results/morpho_trace/mtd/manifest.json")
    a = ap.parse_args(argv)
    atlas22, _, _, _ = mtc_space(a)
    atlas = mtf.load_atlas(Path(a.atlas), Path(a.cache), atlas22)   # G0-c: vóxel, orientación y landmarks de MT-C
    g_p, m_p = OUT / "gates.json", OUT / "contraste.json"
    if a.cmd == "gates":
        if g_p.exists():
            raise SystemExit("las puertas ya se evaluaron; no se repiten")
        res = cmd_gates(Path(a.atlas), atlas)
        mte._write(res, g_p, show={k: v.get("passed") for k, v in res.items() if isinstance(v, dict)} | {"passed": res["passed"]})
        return 0 if res["passed"] else 1
    g = mtf.need(g_p, "las puertas G0-c, G1 y G0-s")
    if m_p.exists():
        raise SystemExit("la medida ya existe; no se repite")
    res = cmd_measure(Path(a.atlas), atlas, native=bool(g.get("G0-m", {}).get("passed")))
    mte._write(res, m_p)   # sin «show»: por K2 no se imprime ningún valor
    print(json.dumps({"archivo": str(m_p), "sha256": sha256(m_p), "segundos": round(res["seconds"], 1)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
