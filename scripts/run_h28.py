"""H28: réplica del certificado congelado de H27 en Multicentre Fetal Biometry (docs/h28/PREREGISTRO_H28.md).

Uso, en este orden:
    python scripts/run_h28.py g0       # md5, lista del zip, solo los CSV; fija la escala con HC18; sin imágenes
    python scripts/run_h28.py train    # mide la partición de entrenamiento de FP y UCL: puerta T y sesgo de convención
    python scripts/run_h28.py freeze   # escribe results/h28/h28_frozen.json con todas las huellas
    python scripts/run_h28.py test <sha256 del congelado>   # mide la prueba UNA vez

Los datos viven en data/mcfb/ (fuera del repositorio, ADR-006). A results/ solo van números agregados por imagen
(errores, señales, luces), nunca imágenes.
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
from geovida import h27, h28  # noqa: E402

ZIP = ROOT / "data" / "mcfb" / "raw" / "Multicentre-Fetal-Biometry-2026.zip"
ZIP_MD5 = "246e61808dacc92efa54a1380288ef71"
HC18_CSV = ROOT / "data" / "hc18" / "raw" / "training_set_pixel_size_and_HC.csv"
OUT = ROOT / "results" / "h28"
H27 = ROOT / "results" / "h27"
CODE = ROOT / "src" / "geovida" / "h28.py"
FROZEN = OUT / "h28_frozen.json"


def _hash(path: Path, algo: str) -> str:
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
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, dict):
        return {k: _json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json(v) for v in x]
    return x


def _write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(_json(obj), indent=1, ensure_ascii=False), encoding="utf-8")


def _zip() -> zipfile.ZipFile:
    if not ZIP.exists():
        raise SystemExit(f"falta {ZIP}")
    return zipfile.ZipFile(ZIP)


def _head_csv(names: list[str], subset: str) -> str:
    """El CSV completo de cabeza de un subconjunto (``annotations/<subset>/Head.csv``). Para UCL se usa
    ``annotations/UCL/px_to_mm/Head.csv``: según README-UCL.md son las 126 imágenes de cabeza con calibración."""
    want = f"annotations/{subset}/px_to_mm/Head.csv" if subset == "UCL" else f"annotations/{subset}/Head.csv"
    c = [n for n in names if n.endswith(want) and not n.startswith("__MACOSX")]
    if len(c) != 1:
        raise SystemExit(f"{subset}: se esperaba un CSV de cabeza y hay {len(c)}: {c[:5]}")
    return c[0]


def _rows_from_zip(z, names, subset: str, rate_is_mm_per_px: bool) -> list[dict]:
    member = _head_csv(names, subset)
    tmp = OUT / f"_{subset}_head.csv"
    OUT.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(z.read(member))
    try:
        return h28.head_rows(tmp, subset, rate_is_mm_per_px)
    finally:
        tmp.unlink()


def _image_index(names: list[str], subset: str) -> dict:
    """Nombre de archivo → miembro del zip, solo imágenes bajo un directorio del subconjunto."""
    idx = {}
    for n in names:
        if n.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")) and \
                f"/{subset.lower()}/" in ("/" + n.lower()):
            idx.setdefault(Path(n).name, n)
    return idx


# ------------------------------------------------------------------ G0
def cmd_g0() -> None:
    md5 = _hash(ZIP, "md5")
    if md5 != ZIP_MD5:
        raise SystemExit(f"md5 distinto: {md5}")
    z = _zip()
    names = z.namelist()
    top = {}
    for n in names:
        parts = n.split("/")
        key = "/".join(parts[:3]) if len(parts) > 3 else "/".join(parts[:-1])
        top[key] = top.get(key, 0) + 1
    csvs = [n for n in names if n.lower().endswith(".csv")]
    # Escala: se decide con HC18 (ya usado en H27), comparando con el tamaño de píxel del CSV original de HC18.
    hc18 = {}
    with open(HC18_CSV, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            hc18[r["filename"]] = (float(r["pixel size(mm)"]), float(r["head circumference (mm)"]))
    member = _head_csv(names, "HC18")
    raw = list(csv.DictReader(io.StringIO(z.read(member).decode("utf-8-sig"))))
    match = {"mm_por_px": 0, "px_por_mm": 0, "sin_pareja": 0}
    hc_diff = []
    for r in raw:
        name = Path(r["image_name"]).name
        if name not in hc18:
            match["sin_pareja"] += 1
            continue
        rate, (px, hc) = h28._f(r["px_to_mm_rate"]), hc18[name]
        if abs(rate - px) / px < 0.01:
            match["mm_por_px"] += 1
        elif rate > 0 and abs(1 / rate - px) / px < 0.01:
            match["px_por_mm"] += 1
        bpd, ofd = h28._dist(r, "bpd"), h28._dist(r, "ofd")
        hc_diff.append((h27.ramanujan(ofd / 2, bpd / 2) * px - hc) / hc)
    n = match["mm_por_px"] + match["px_por_mm"]
    if n == 0 or max(match["mm_por_px"], match["px_por_mm"]) < 0.95 * n:
        raise SystemExit(f"no se puede fijar el sentido de px_to_mm_rate: {match}")
    rate_is_mm_per_px = match["mm_por_px"] > match["px_por_mm"]
    counts = {}
    for s in h28.SUBSETS:
        rows = _rows_from_zip(z, names, s, rate_is_mm_per_px)
        idx = _image_index(names, s)
        counts[s] = {sp: {"filas": sum(r["split"] == sp for r in rows),
                          "sin_escala_o_puntos": sum(r["split"] == sp and r["hc_ref_mm"] != r["hc_ref_mm"] for r in rows),
                          "sin_imagen": sum(r["split"] == sp and Path(r["image"]).name not in idx for r in rows),
                          "sujetos": len({r["group"] for r in rows if r["split"] == sp})}
                     for sp in ("train", "test")}
    d = np.abs(np.array(hc_diff))
    _write("g0.json", {"md5": md5, "n_miembros": len(names), "directorios": top, "csv": csvs,
                       "escala": {"conteo": match, "rate_is_mm_per_px": rate_is_mm_per_px},
                       "hc18_hc_desde_puntos_vs_hc_original": {"n": int(len(d)), "mediana_abs": float(np.median(d)),
                                                               "p95_abs": float(np.percentile(d, 95))},
                       "conteos": counts})
    print(json.dumps(_json({"escala": match, "rate_is_mm_per_px": rate_is_mm_per_px,
                            "hc18_mediana_abs": float(np.median(d)), "conteos": counts}), indent=1))


# ------------------------------------------------------------------ medida
def _load_h27():
    frozen = json.loads((H27 / "h27_frozen.json").read_text(encoding="utf-8"))
    checks = {"congelado": _hash(H27 / "h27_frozen.json", "sha256") == h28.H27_FROZEN_SHA256,
              "red": _hash(H27 / "h27_net.pt", "sha256") == h28.H27_NET_SHA256 == frozen["net_sha256"],
              "codigo": _hash(ROOT / "src" / "geovida" / "h27.py", "sha256") == h28.H27_CODE_SHA256}
    if not all(checks.values()):
        raise SystemExit(f"el instrumento de H27 no es el congelado: {checks}")
    torch = h27._torch()
    net = h27.UNet2D()
    net.load_state_dict(torch.load(str(H27 / "h27_net.pt"), map_location="cpu"))
    net.eval()
    return net, frozen["envelope"]


def _measure(z, names, rows, net, env) -> list[dict]:
    from PIL import Image
    idx = {s: _image_index(names, s) for s in h28.SUBSETS}
    out = []
    for i, r in enumerate(rows):
        member = idx[r["subset"]].get(Path(r["image"]).name)
        base = {k: r[k] for k in ("subset", "image", "group", "device", "split", "pixel_mm", "hc_ref_mm")}
        if member is None or r["hc_ref_mm"] != r["hc_ref_mm"]:
            out.append({**base, "excluida": "sin imagen" if member is None else "sin escala o puntos"})
            continue
        g = np.asarray(Image.open(io.BytesIO(z.read(member))).convert("L"))
        px = r["pixel_mm"]
        m = h27.measure_case(net, g, px)
        gi = (h27.guard_indices(g, m["mask"], px) if m["mask"] is not None
              else {"pixel_mm": px, "contrast_abs": float("nan"), "fan_mean": float("nan")})
        c = {**base, "excluida": None, "shape": list(g.shape), "hc_mm": m["hc_mm"],
             "rel_err": (m["hc_mm"] - r["hc_ref_mm"]) / r["hc_ref_mm"] if m["hc_mm"] == m["hc_mm"] else float("nan"),
             "s_flip": m["s_flip"], "s_fit": m["s_fit"], **{f"g_{k}": v for k, v in gi.items()},
             "u_entropy": h28.entropy_score(h27.predict_flips(net, g))}
        c["in_domain"] = h27.inside(gi, env)
        c["light"] = h27.light(c["s_flip"], c["s_fit"], c["in_domain"])
        c["light_without_guard"] = h27.light(c["s_flip"], c["s_fit"], True)
        out.append(c)
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(rows)}", flush=True)
    return out


def _rows(z, names, split: str) -> list[dict]:
    g0 = json.loads((OUT / "g0.json").read_text(encoding="utf-8"))
    rate = g0["escala"]["rate_is_mm_per_px"]
    rows = []
    for s in h28.SUBSETS:
        rows += [r for r in _rows_from_zip(z, names, s, rate) if r["split"] == split]
    return sorted(rows, key=lambda r: (r["subset"], r["image"]))


def cmd_train() -> None:
    if (OUT / "h28_test.json").exists():
        raise SystemExit("la prueba ya está usada")
    net, env = _load_h27()
    z = _zip()
    names = z.namelist()
    cases = _measure(z, names, _rows(z, names, "train"), net, env)
    kept = [c for c in cases if c["excluida"] is None]
    gate = h28.gate_t(kept)
    bias = h28.convention_bias(kept)
    summary = {"n_filas": len(cases), "n_medidas": len(kept),
               "excluidas": {k: sum(c["excluida"] == k for c in cases) for k in ("sin imagen", "sin escala o puntos")},
               "puerta_T": gate, "sesgo": bias, "coverage": h28.coverage(kept),
               "sin_guardia": h28.without_guard(kept), "fallo_verdes_crudo": h27.green_failure(kept)}
    _write("h28_train.json", {"resumen": summary, "casos": cases})
    print(json.dumps(_json(summary), indent=1))


def cmd_freeze() -> None:
    tr = json.loads((OUT / "h28_train.json").read_text(encoding="utf-8"))["resumen"]
    frozen = {"codigo_h28_sha256": _hash(CODE, "sha256"), "runner_sha256": _hash(Path(__file__), "sha256"),
              "h27_congelado_sha256": h28.H27_FROZEN_SHA256, "g0_sha256": _hash(OUT / "g0.json", "sha256"),
              "train_sha256": _hash(OUT / "h28_train.json", "sha256"), "zip_md5": ZIP_MD5,
              "puerta_T": tr["puerta_T"], "sesgo": tr["sesgo"]}
    _write("h28_frozen.json", frozen)
    print("h28_frozen.json sha256:", _hash(FROZEN, "sha256"))


def cmd_test(frozen_sha: str) -> None:
    if (OUT / "h28_test.json").exists():
        raise SystemExit("la prueba ya está usada: no se repite")
    if not FROZEN.exists() or _hash(FROZEN, "sha256") != frozen_sha:
        raise SystemExit("la huella del congelado no coincide con la del preregistro")
    fr = json.loads(FROZEN.read_text(encoding="utf-8"))
    checks = {"codigo": _hash(CODE, "sha256") == fr["codigo_h28_sha256"],
              "runner": _hash(Path(__file__), "sha256") == fr["runner_sha256"],
              "g0": _hash(OUT / "g0.json", "sha256") == fr["g0_sha256"],
              "train": _hash(OUT / "h28_train.json", "sha256") == fr["train_sha256"]}
    if not all(checks.values()):
        raise SystemExit(f"huellas distintas: {checks}")
    if not fr["puerta_T"]["passed"]:
        raise SystemExit("la puerta T no se superó: la prueba no se abre (§5.3 del preregistro)")
    net, env = _load_h27()
    z = _zip()
    names = z.namelist()
    cases = _measure(z, names, _rows(z, names, "test"), net, env)
    kept = [c for c in cases if c["excluida"] is None]
    res = h28.analyse(kept, fr["sesgo"]["bias"])
    res["excluidas"] = {k: sum(c["excluida"] == k for c in cases) for k in ("sin imagen", "sin escala o puntos")}
    _write("h28_test.json", {"resultado": res, "casos": cases, "congelado_sha256": frozen_sha})
    print(json.dumps(_json(res), indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"g0": cmd_g0, "train": cmd_train, "freeze": cmd_freeze}.get(cmd, lambda: None)() if cmd != "test" \
        else cmd_test(sys.argv[2])
