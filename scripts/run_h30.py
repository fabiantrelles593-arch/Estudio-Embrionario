"""H30: índice de estructura para la guardia (docs/h30/PREREGISTRO_H30.md).

Uso, en este orden:
    python scripts/run_h30.py envelope   # envolvente de estructura con las 594 imágenes de AJUSTE de HC18 (datos de H27)
    python scripts/run_h30.py g0         # recuentos de los CSV de fémur, abdomen y cabeza (sin imágenes)
    python scripts/run_h30.py freeze     # results/h30/h30_frozen.json con todas las huellas
    python scripts/run_h30.py test <sha256 del congelado>   # mide UNA vez fémur, abdomen y retención en cabeza

Datos: data/hc18/ y data/mcfb/ (fuera del repositorio, ADR-006). A results/h30/ solo van números por imagen.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h27, h28, h30  # noqa: E402

H27 = ROOT / "results" / "h27"
OUT = ROOT / "results" / "h30"
HC18_CSV = ROOT / "data" / "hc18" / "raw" / "training_set_pixel_size_and_HC.csv"
HC18_IMG = ROOT / "data" / "hc18" / "training_set"
ZIP = ROOT / "data" / "mcfb" / "raw" / "Multicentre-Fetal-Biometry-2026.zip"
CODE = ROOT / "src" / "geovida" / "h30.py"
FROZEN = OUT / "h30_frozen.json"
ANN = "FetalBiometry-Multicentre-Landmarks-2026/annotations/"
CSVS = {("FP", "Femur"): "FP/Femur.csv", ("UCL", "Femur"): "UCL/px_to_mm/Femur.csv",
        ("FP", "Abdomen"): "FP/Abdomen.csv", ("UCL", "Abdomen"): "UCL/px_to_mm/Abdomen.csv",
        ("FP", "Head"): "FP/Head.csv", ("UCL", "Head"): "UCL/px_to_mm/Head.csv"}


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


# ------------------------------------------------------------------ envolvente de estructura (solo ajuste de HC18)
def cmd_envelope() -> None:
    from PIL import Image
    net, _ = _load_h27()
    rep = json.loads((H27 / "reparto.json").read_text(encoding="utf-8"))
    rows = [r for r in h27.read_csv(HC18_CSV) if rep["asignacion"][str(r["group"])] == "ajuste"]
    vals = []
    for i, r in enumerate(sorted(rows, key=lambda r: r["filename"])):
        g = np.asarray(Image.open(HC18_IMG / r["filename"]).convert("L"))
        m = h27.measure_case(net, g, r["pixel_mm"])
        vals.append({"archivo": r["filename"], **h30.struct_indices(g, m["mask"], r["pixel_mm"])})
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(rows)}", flush=True)
    env = h30.fit_envelope(vals)
    _write("envelope_struct.json", {"envelope": env, "n": len(vals), "reparto_sha256": _hash(H27 / "reparto.json"),
                                    "valores": vals})
    print(json.dumps({"envelope": env, "n": len(vals)}, indent=1))


# ------------------------------------------------------------------ G0 (solo CSV)
def _rows(z) -> dict:
    out = {}
    for (s, a), f in CSVS.items():
        tmp = OUT / f"_{s}_{a}.csv"
        OUT.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(z.read(ANN + f))
        try:
            out[(s, a)] = h28.head_rows(tmp, s, True) if a == "Head" else h30.anatomy_rows(tmp, s, a)
        finally:
            tmp.unlink()
    return out


def cmd_g0() -> None:
    z = zipfile.ZipFile(ZIP)
    rows = _rows(z)
    names = z.namelist()
    res = {}
    for (s, a), rs in rows.items():
        idx = _index(names, s, a)
        sel = rs if a != "Head" else [r for r in rs if r["split"] == "train"]
        res[f"{s}/{a}"] = {"filas": len(sel), "sujetos": len({r["group"] for r in sel}),
                           "sin_escala": sum(1 for r in sel if not (r["pixel_mm"] == r["pixel_mm"])),
                           "sin_imagen": sum(1 for r in sel if Path(r["image"]).name not in idx)}
    _write("g0.json", res)
    print(json.dumps(res, indent=1, ensure_ascii=False))


def _index(names, subset: str, anatomy: str) -> dict:
    key = f"/images/{subset}/{anatomy}/".lower()
    return {Path(n).name: n for n in names if key in n.lower() and n.lower().endswith((".png", ".jpg", ".jpeg"))}


# ------------------------------------------------------------------ medida
def _measure(z, idx, r, net, env27, env30) -> dict:
    from PIL import Image
    base = {k: r.get(k) for k in ("subset", "image", "group", "split", "pixel_mm")}
    base["anatomy"] = r.get("anatomy", "Head")
    ref = r.get("ref_mm", r.get("hc_ref_mm"))
    member = idx.get(Path(r["image"]).name)
    if member is None or not (r["pixel_mm"] == r["pixel_mm"]):
        return {**base, "excluida": "sin imagen" if member is None else "sin escala"}
    g = np.asarray(Image.open(io.BytesIO(z.read(member))).convert("L"))
    px = r["pixel_mm"]
    m = h27.measure_case(net, g, px)
    gi = (h27.guard_indices(g, m["mask"], px) if m["mask"] is not None
          else {"pixel_mm": px, "contrast_abs": float("nan"), "fan_mean": float("nan")})
    si = h30.struct_indices(g, m["mask"], px)
    c = {**base, "excluida": None, "hc_mm": m["hc_mm"], "s_flip": m["s_flip"], "s_fit": m["s_fit"],
         **{f"g_{k}": v for k, v in gi.items()}, **si, "ref_mm": ref,
         "rel_err": ((m["hc_mm"] - ref) / ref) if (ref == ref and ref and m["hc_mm"] == m["hc_mm"]) else float("nan")}
    c["in_domain_h27"] = h27.inside(gi, env27)
    c["in_struct"] = h30.inside(si, env30)
    c.update(h30.lights(c["s_flip"], c["s_fit"], c["in_domain_h27"], c["in_struct"]))
    return c


def cmd_freeze() -> None:
    frozen = {"codigo_h30_sha256": _hash(CODE), "runner_sha256": _hash(Path(__file__)),
              "h27_congelado_sha256": h28.H27_FROZEN_SHA256, "envelope_struct_sha256": _hash(OUT / "envelope_struct.json"),
              "g0_sha256": _hash(OUT / "g0.json")}
    _write("h30_frozen.json", frozen)
    print("h30_frozen.json sha256:", _hash(FROZEN))


def cmd_test(frozen_sha: str) -> None:
    if (OUT / "h30_test.json").exists():
        raise SystemExit("la prueba ya está usada: no se repite")
    if not FROZEN.exists() or _hash(FROZEN) != frozen_sha:
        raise SystemExit("la huella del congelado no coincide con la del preregistro")
    fr = json.loads(FROZEN.read_text(encoding="utf-8"))
    checks = {"codigo": _hash(CODE) == fr["codigo_h30_sha256"], "runner": _hash(Path(__file__)) == fr["runner_sha256"],
              "envelope": _hash(OUT / "envelope_struct.json") == fr["envelope_struct_sha256"],
              "g0": _hash(OUT / "g0.json") == fr["g0_sha256"]}
    if not all(checks.values()):
        raise SystemExit(f"huellas distintas: {checks}")
    net, env27 = _load_h27()
    env30 = json.loads((OUT / "envelope_struct.json").read_text(encoding="utf-8"))["envelope"]
    z = zipfile.ZipFile(ZIP)
    names = z.namelist()
    rows = _rows(z)
    out = {"Femur": [], "Abdomen": [], "Head": []}
    for (s, a), rs in rows.items():
        idx = _index(names, s, a)
        sel = rs if a != "Head" else [r for r in rs if r["split"] == "train"]
        for i, r in enumerate(sorted(sel, key=lambda r: r["image"])):
            out[a].append(_measure(z, idx, r, net, env27, env30))
        print(f"  {s}/{a}: {len(sel)}", flush=True)
    kept = {a: [c for c in v if c["excluida"] is None] for a, v in out.items()}
    res = {"H30a_femur": h30.femur_verdict(kept["Femur"]),
           "H30b_retencion_cabeza": h30.retention(kept["Head"]),
           "H30c_abdomen": h30.abdomen_summary(kept["Abdomen"]),
           "excluidas": {a: sum(1 for c in v if c["excluida"]) for a, v in out.items()}}
    _write("h30_test.json", {"resultado": res, "casos": out, "congelado_sha256": frozen_sha})
    print(json.dumps(_json(res), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "test":
        cmd_test(sys.argv[2])
    else:
        {"envelope": cmd_envelope, "g0": cmd_g0, "freeze": cmd_freeze}[cmd]()
