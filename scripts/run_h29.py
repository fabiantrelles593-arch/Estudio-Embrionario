"""H29: prueba de estrés de la guardia con ACOUSLIC-AI (docs/h29/PREREGISTRO_H29.md).

Uso, en este orden:
    python scripts/run_h29.py g0        # CSV y máscaras (anotaciones); elige imágenes y la muestra; sin ecografías
    (descarga de las imágenes de la muestra: scripts externos, por rangos, con CRC)
    python scripts/run_h29.py headers   # solo las cabeceras de las imágenes de la muestra (anonimización)
    python scripts/run_h29.py freeze    # results/h29/h29_frozen.json con todas las huellas
    python scripts/run_h29.py test <sha256 del congelado>   # mide UNA vez

Los datos viven en data/acouslic/ (fuera del repositorio, ADR-006). A results/h29/ solo van números por imagen.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h27, h28, h29  # noqa: E402

DATA = ROOT / "data" / "acouslic" / "acouslic-ai-train-set"
CSV = DATA / "circumferences" / "fetal_abdominal_circumferences_per_sweep.csv"
MASKS = DATA / "masks" / "stacked_fetal_abdomen"
IMAGES = DATA / "images" / "stacked_fetal_ultrasound"
OUT = ROOT / "results" / "h29"
H27 = ROOT / "results" / "h27"
CODE = ROOT / "src" / "geovida" / "h29.py"
FROZEN = OUT / "h29_frozen.json"
HEADER_KEYS_OK = {"ObjectType", "NDims", "BinaryData", "BinaryDataByteOrderMSB", "CompressedData", "TransformMatrix",
                  "Offset", "CenterOfRotation", "AnatomicalOrientation", "ElementSpacing", "DimSize", "ElementType",
                  "ElementDataFile", "ElementNumberOfChannels", "CompressedDataSize"}


def _hash(path: Path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _json(x):
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, (np.floating, np.integer)):
        return _json(x.item())
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, dict):
        return {k: _json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json(v) for v in x]
    return x


def _write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(_json(obj), indent=1, ensure_ascii=False), encoding="utf-8")


def _read_csv() -> list[dict]:
    rows = []
    with open(CSV, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ac = {s: float(r[f"sweep_{s}_ac_mm"]) for s in range(1, 7) if r[f"sweep_{s}_ac_mm"].strip()}
            rows.append({"uuid": r["uuid"], "subject": r["subject_id"], "ac": ac})
    return rows


# ------------------------------------------------------------------ G0: solo anotaciones
def cmd_g0() -> None:
    rows = _read_csv()
    cases, diffs, keys = [], [], set()
    for i, r in enumerate(rows):
        p = MASKS / f"{r['uuid']}.mha.deflate"
        if not p.exists():
            cases.append({**r, "error": "sin máscara"})
            continue
        head, mask = h29.read_mha(h29.inflate(p))
        keys |= set(head)
        lab = h29.frame_labels(mask)
        chosen = []
        for s, ac in sorted(r["ac"].items()):
            f = h29.annotated_frame(lab, s)
            if f is None:
                chosen.append({"sweep": s, "frame": None, "ac_csv": ac})
                continue
            ref = h29.reference_circumference(mask[f])
            diffs.append((ref - ac) / ac)
            chosen.append({"sweep": s, "frame": f, "label": int(lab[f]), "ac_csv": ac, "ref_mm": ref})
        rng = np.random.default_rng((h29.SEED, int(r["subject"])))
        un = h29.unannotated_frames(lab, rng)
        cases.append({**r, "shape": list(mask.shape), "n_optimal": int((lab == 1).sum()),
                      "n_suboptimal": int((lab == 2).sum()), "annotated": chosen, "unannotated": un})
        del mask
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(rows)}", flush=True)
    usable = [c["uuid"] for c in cases if any(a.get("frame") is not None for a in c.get("annotated", []))]
    sample = h29.sample_cases(usable)
    d = np.abs(np.array(diffs))
    summary = {"n_casos_csv": len(rows), "n_con_mascara": sum("error" not in c for c in cases),
               "n_utilizables": len(usable), "n_muestra": len(sample),
               "barridos_con_ac": sum(len(c["ac"]) for c in rows),
               "ref_vs_csv": {"n": int(len(d)), "mediana_abs": float(np.median(d)), "p95_abs": float(np.percentile(d, 95)),
                              "max_abs": float(d.max())},
               "claves_cabecera_mascaras": sorted(keys),
               "claves_no_esperadas": sorted(keys - HEADER_KEYS_OK),
               "muestra_imagenes_anotadas": sum(sum(a.get("frame") is not None for a in c["annotated"])
                                               for c in cases if c["uuid"] in sample),
               "muestra_imagenes_sin_anotacion": sum(len(c["unannotated"]) for c in cases if c["uuid"] in sample)}
    _write("g0.json", {"resumen": summary, "muestra": sample, "casos": cases})
    (OUT / "muestra.txt").write_text("\n".join(f"{u}.mha" for u in sample) + "\n", encoding="utf-8")
    print(json.dumps(_json(summary), indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ cabeceras de las imágenes (sin píxeles)
def cmd_headers() -> None:
    g0 = json.loads((OUT / "g0.json").read_text(encoding="utf-8"))
    heads, missing = {}, []
    for u in g0["muestra"]:
        p = IMAGES / f"{u}.mha.deflate"
        if not p.exists():
            missing.append(u)
            continue
        heads[u] = h29.header_only(p)
    keys = set().union(*[set(h) for h in heads.values()]) if heads else set()
    spacing = sorted({h.get("ElementSpacing") for h in heads.values()})
    dims = sorted({h.get("DimSize") for h in heads.values()})
    res = {"n": len(heads), "faltan": missing, "claves": sorted(keys), "claves_no_esperadas": sorted(keys - HEADER_KEYS_OK),
           "ElementSpacing": spacing, "DimSize": dims}
    _write("headers.json", res)
    print(json.dumps(res, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ medida
def _load_h27():
    frozen = json.loads((H27 / "h27_frozen.json").read_text(encoding="utf-8"))
    checks = {"congelado": _hash(H27 / "h27_frozen.json") == h28.H27_FROZEN_SHA256,
              "red": _hash(H27 / "h27_net.pt") == h28.H27_NET_SHA256 == frozen["net_sha256"],
              "codigo": _hash(ROOT / "src" / "geovida" / "h27.py") == h28.H27_CODE_SHA256}
    if not all(checks.values()):
        raise SystemExit(f"el instrumento de H27 no es el congelado: {checks}")
    torch = h27._torch()
    net = h27.UNet2D()
    net.load_state_dict(torch.load(str(H27 / "h27_net.pt"), map_location="cpu"))
    net.eval()
    return net, frozen["envelope"]


def _measure(net, env, gray: np.ndarray, extra: dict) -> dict:
    m = h27.measure_case(net, gray, h29.PIXEL_MM)
    gi = (h27.guard_indices(gray, m["mask"], h29.PIXEL_MM) if m["mask"] is not None
          else {"pixel_mm": h29.PIXEL_MM, "contrast_abs": float("nan"), "fan_mean": float("nan")})
    ref = extra.get("ref_mm")
    c = {**extra, "hc_mm": m["hc_mm"], "s_flip": m["s_flip"], "s_fit": m["s_fit"],
         **{f"g_{k}": v for k, v in gi.items()}, "u_entropy": h28.entropy_score(h27.predict_flips(net, gray)),
         "rel_err": ((m["hc_mm"] - ref) / ref) if (ref and m["hc_mm"] == m["hc_mm"]) else float("nan")}
    c["in_domain"] = h27.inside(gi, env)
    c["light"] = h27.light(c["s_flip"], c["s_fit"], c["in_domain"])
    c["light_without_guard"] = h27.light(c["s_flip"], c["s_fit"], True)
    return c


def cmd_freeze() -> None:
    frozen = {"codigo_h29_sha256": _hash(CODE), "runner_sha256": _hash(Path(__file__)),
              "h27_congelado_sha256": h28.H27_FROZEN_SHA256, "g0_sha256": _hash(OUT / "g0.json"),
              "headers_sha256": _hash(OUT / "headers.json"), "muestra_sha256": _hash(OUT / "muestra.txt")}
    _write("h29_frozen.json", frozen)
    print("h29_frozen.json sha256:", _hash(FROZEN))


def cmd_test(frozen_sha: str) -> None:
    if (OUT / "h29_test.json").exists():
        raise SystemExit("la prueba ya está usada: no se repite")
    if not FROZEN.exists() or _hash(FROZEN) != frozen_sha:
        raise SystemExit("la huella del congelado no coincide con la del preregistro")
    fr = json.loads(FROZEN.read_text(encoding="utf-8"))
    checks = {"codigo": _hash(CODE) == fr["codigo_h29_sha256"], "runner": _hash(Path(__file__)) == fr["runner_sha256"],
              "g0": _hash(OUT / "g0.json") == fr["g0_sha256"], "headers": _hash(OUT / "headers.json") == fr["headers_sha256"],
              "muestra": _hash(OUT / "muestra.txt") == fr["muestra_sha256"]}
    if not all(checks.values()):
        raise SystemExit(f"huellas distintas: {checks}")
    net, env = _load_h27()
    g0 = json.loads((OUT / "g0.json").read_text(encoding="utf-8"))
    by = {c["uuid"]: c for c in g0["casos"]}
    annotated, unannotated, missing = [], [], []
    for i, u in enumerate(g0["muestra"]):
        p = IMAGES / f"{u}.mha.deflate"
        if not p.exists():
            missing.append(u)
            continue
        _, vol = h29.read_mha(h29.inflate(p))
        case = by[u]
        for a in case["annotated"]:
            if a.get("frame") is None:
                continue
            annotated.append(_measure(net, env, np.array(vol[a["frame"]]),
                                      {"group": u, "sweep": a["sweep"], "frame": a["frame"], "label": a["label"],
                                       "ref_mm": a["ref_mm"], "ac_csv": a["ac_csv"]}))
        for f in case["unannotated"]:
            unannotated.append(_measure(net, env, np.array(vol[f]), {"group": u, "frame": f}))
        del vol
        print(f"  caso {i + 1}/{len(g0['muestra'])}", flush=True)
    res = h29.analyse(annotated, unannotated, env)
    res["faltan"] = missing
    _write("h29_test.json", {"resultado": res, "anotadas": annotated, "sin_anotacion": unannotated,
                             "congelado_sha256": frozen_sha})
    print(json.dumps(_json(res), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "test":
        cmd_test(sys.argv[2])
    else:
        {"g0": cmd_g0, "headers": cmd_headers, "freeze": cmd_freeze}[cmd]()
