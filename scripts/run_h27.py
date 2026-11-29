"""H27 (HC18): partición y puerta G0. Preregistro: docs/h27/PREREGISTRO_H27_BORRADOR.md.

Uso (desde la raíz del repositorio):
    python scripts/run_h27.py partition     # solo lee el CSV; escribe results/h27/reparto.json
    python scripts/run_h27.py g0            # 20 imágenes de ajuste; escribe results/h27/g0.json

Las imágenes se leen de data/hc18/ (fuera del repositorio, ADR-006). A results/ solo van números agregados y los
nombres de archivo, que no identifican a nadie.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h27  # noqa: E402

RAW = ROOT / "data" / "hc18" / "raw"
CSV = RAW / "training_set_pixel_size_and_HC.csv"
ZIP = RAW / "training_set.zip"
EXTRACT = ROOT / "data" / "hc18" / "training_set"
OUT = ROOT / "results" / "h27"
MD5 = {"training_set.zip": "00eb8198b9a505b2b3a6dfc740382497",
       "training_set_pixel_size_and_HC.csv": "c0761518fece2bd2d2ad4218f2cd9777"}
N_G0 = 20


def _hash(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_md5(names) -> None:
    for n in names:
        got = _hash(RAW / n, "md5")
        if got != MD5[n]:
            raise SystemExit(f"md5 de {n} no coincide con Zenodo: {got}")


def cmd_partition() -> None:
    _check_md5(["training_set_pixel_size_and_HC.csv"])
    rows = h27.read_csv(CSV)
    part = h27.partition(rows)
    by_set = {k: sorted(g for g, v in part.items() if v == k) for k in h27.FRACTIONS}
    images = {k: sorted(r["filename"] for r in rows if part[r["group"]] == k) for k in h27.FRACTIONS}
    multi = {}
    for r in rows:
        multi.setdefault(r["group"], []).append(r["hc_mm"])
    spreads = [max(v) - min(v) for v in multi.values() if len(v) > 1]
    rel = [(max(v) - min(v)) / np.median(v) for v in multi.values() if len(v) > 1]
    doc = {"semilla": h27.SEED, "fracciones": h27.FRACTIONS, "csv_md5": MD5["training_set_pixel_size_and_HC.csv"],
           "n_imagenes": len(rows), "n_grupos": len(part),
           "grupos": {k: len(v) for k, v in by_set.items()}, "imagenes": {k: len(v) for k, v in images.items()},
           "grupos_con_varias_imagenes": len(spreads),
           "dispersion_hc_mm_en_grupos_mediana": float(np.median(spreads)) if spreads else None,
           "dispersion_hc_rel_en_grupos_p95": float(np.quantile(rel, 0.95)) if rel else None,
           "asignacion": {str(g): v for g, v in sorted(part.items())}}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "reparto.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in doc.items() if k != "asignacion"})
    print("reparto.json sha256:", _hash(p, "sha256"))


def _extract() -> None:
    if EXTRACT.exists() and len(list(EXTRACT.glob("*.png"))) == 1998:
        return
    _check_md5(["training_set.zip"])
    EXTRACT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename).name
            if not name.endswith(".png") or "/" in name or ".." in name:
                continue
            (EXTRACT / name).write_bytes(z.read(info))


def cmd_g0() -> None:
    from PIL import Image
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(CSV)
    fit = sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == "ajuste")
    rng = np.random.default_rng(h27.SEED)
    chosen = [fit[i] for i in sorted(rng.choice(len(fit), N_G0, replace=False))]
    meta = {r["filename"]: r for r in rows}
    _extract()
    cases = []
    for fn in chosen:
        t0 = time.perf_counter()
        gray = np.asarray(Image.open(EXTRACT / fn).convert("L"))
        ann = np.asarray(Image.open(EXTRACT / fn.replace(".png", "_Annotation.png")).convert("L"))
        px, ref = meta[fn]["pixel_mm"], meta[fn]["hc_mm"]
        o = h27.hc_from_outline(ann, px)
        m = h27.hc_from_mask(h27.filled_from_outline(ann), px)
        gi = h27.guard_indices(gray, m["mask"], px)
        dt = time.perf_counter() - t0
        cases.append({"archivo": fn, "hc_csv_mm": ref, "hc_contorno_mm": round(o["hc_mm"], 3),
                      "dif_rel_contorno": round(abs(o["hc_mm"] - ref) / ref, 5),
                      "hc_mascara_mm": round(m["hc_mm"], 3), "dif_rel_mascara": round(abs(m["hc_mm"] - ref) / ref, 5),
                      "s_fit_referencia": round(h27.s_fit(m["mask"], m), 5),
                      "guardia": {k: (None if v != v else round(v, 4)) for k, v in gi.items()},
                      "segundos": round(dt, 3)})
    d_o = np.array([c["dif_rel_contorno"] for c in cases])
    d_m = np.array([c["dif_rel_mascara"] for c in cases])
    comp = np.mean([all(v is not None for v in c["guardia"].values()) for c in cases])
    crit = {
        "agrupamiento": rep["grupos_con_varias_imagenes"] > 0,
        "medida_mediana_le_1pc": bool(np.median(d_o) <= 0.01),
        "medida_maxima_le_3pc": bool(d_o.max() <= 0.03),
        "guardia_calculable_ge_95pc": bool(comp >= 0.95),
        "tiempo_le_10s": bool(max(c["segundos"] for c in cases) <= 10),
    }
    doc = {"n": len(cases), "criterios": crit, "pasa_G0": all(crit.values()),
           "dif_rel_contorno": {"mediana": float(np.median(d_o)), "max": float(d_o.max())},
           "dif_rel_mascara": {"mediana": float(np.median(d_m)), "max": float(d_m.max())},
           "guardia_calculable": float(comp), "casos": cases}
    (OUT / "g0.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if k != "casos"}, ensure_ascii=False, indent=1))


def _fit_files(rep, rows):
    return sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == "ajuste")


def cmd_train() -> None:
    """Entrena con el conjunto de ajuste (constantes de h27, fijadas en docs/h27/PREREGISTRO_H27.md)."""
    from PIL import Image
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    if _hash(OUT / "reparto.json", "sha256") != "8fac7ba09716b06e162061977e693f47f56682820fa3949a5288b0c764b534ba":
        raise SystemExit("reparto.json no coincide con la huella del preregistro")
    rows = h27.read_csv(CSV)
    _extract()
    samples = []
    for fn in _fit_files(rep, rows):
        g = np.asarray(Image.open(EXTRACT / fn).convert("L"))
        a = np.asarray(Image.open(EXTRACT / fn.replace(".png", "_Annotation.png")).convert("L"))
        samples.append((h27.to_net(g), h27.target_to_net(h27.filled_from_outline(a))))
    log = []
    t0 = time.time()

    def _log(ep, loss):
        log.append({"epoca": ep + 1, "perdida": round(loss, 5), "minutos": round((time.time() - t0) / 60, 1)})
        (OUT / "train_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
        print(log[-1], flush=True)

    net = h27.train(samples, log=_log)
    torch = h27._torch()
    torch.save(net.state_dict(), str(OUT / "h27_net.pt"))
    print("h27_net.pt sha256:", _hash(OUT / "h27_net.pt", "sha256"), "imagenes:", len(samples))


NET = OUT / "h27_net.pt"
ENV = OUT / "envelope.json"
CAL = OUT / "calibration.json"
FROZEN = OUT / "h27_frozen.json"
USED = OUT / "test_used.json"
CODE = ROOT / "src" / "geovida" / "h27.py"


def _load_net():
    if not NET.exists():
        raise SystemExit("falta results/h27/h27_net.pt: ejecuta primero `train`")
    torch = h27._torch()
    net = h27.UNet2D()
    net.load_state_dict(torch.load(str(NET), map_location="cpu"))
    net.eval()
    return net


def _measure(files, rows, net, env=None, with_reference=True) -> list[dict]:
    """Mide cada imagen: HC, señales, guardia y, si hay envolvente, dominio y luz."""
    from PIL import Image
    meta = {r["filename"]: r for r in rows}
    out = []
    for i, fn in enumerate(files):
        g = np.asarray(Image.open(EXTRACT / fn).convert("L"))
        px, ref = meta[fn]["pixel_mm"], meta[fn]["hc_mm"]
        r = h27.measure_case(net, g, px)
        gi = (h27.guard_indices(g, r["mask"], px) if r["mask"] is not None
              else {"pixel_mm": px, "contrast_abs": float("nan"), "fan_mean": float("nan")})
        c = {"archivo": fn, "group": meta[fn]["group"], "hc_ref_mm": ref, "hc_mm": r["hc_mm"],
             "rel_err": (r["hc_mm"] - ref) / ref if r["hc_mm"] == r["hc_mm"] else float("nan"),
             "s_flip": r["s_flip"], "s_fit": r["s_fit"], **{f"g_{k}": v for k, v in gi.items()}}
        if with_reference and r["mask"] is not None:
            a = np.asarray(Image.open(EXTRACT / fn.replace(".png", "_Annotation.png")).convert("L"))
            refm = h27.filled_from_outline(a)
            inter = np.logical_and(refm, r["mask"]).sum()
            c["dice"] = float(2 * inter / (refm.sum() + r["mask"].sum()))
        if env is not None:
            c["in_domain"] = h27.inside(gi, env)
            c["light"] = h27.light(c["s_flip"], c["s_fit"], c["in_domain"])
            c["light_without_guard"] = h27.light(c["s_flip"], c["s_fit"], True)
        out.append(c)
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(files)}", flush=True)
    return out


def _files(rep, rows, which):
    return sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == which)


def _json(x):
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, (np.floating, np.integer)):
        return _json(x.item())
    if isinstance(x, dict):
        return {k: _json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json(v) for v in x]
    return x


def cmd_envelope() -> None:
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(CSV)
    cases = _measure(_files(rep, rows, "ajuste"), rows, _load_net(), env=None, with_reference=False)
    env = h27.fit_envelope([{k: c[f"g_{k}"] for k in h27.GUARD_KEYS} for c in cases])
    ENV.write_text(json.dumps({"envelope": env, "n": len(cases), "net_sha256": _hash(NET, "sha256")}, indent=1),
                   encoding="utf-8")
    print(json.dumps(env, indent=1))


def cmd_calibrate() -> None:
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(CSV)
    env = json.loads(ENV.read_text(encoding="utf-8"))["envelope"]
    cases = _measure(_files(rep, rows, "calibracion"), rows, _load_net(), env=env)
    gate = h27.gate_c(cases)
    lights = {k: sum(c["light"] == k for c in cases) for k in ("verde", "amarilla", "roja")}
    ok5 = float(np.mean(np.abs([c["rel_err"] for c in cases]) <= h27.TAU))
    doc = {"puerta_C": gate, "luces": lights, "n": len(cases), "fraccion_a_5pc": ok5,
           "net_sha256": _hash(NET, "sha256"), "casos": cases}
    CAL.write_text(json.dumps(_json(doc), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(_json({k: v for k, v in doc.items() if k != "casos"}), ensure_ascii=False, indent=1))
    if not gate["passed"]:
        raise SystemExit("PUERTA C NO SUPERADA: la prueba no se abre (§4 del preregistro)")


def cmd_freeze() -> None:
    cal = json.loads(CAL.read_text(encoding="utf-8"))
    if not cal["puerta_C"]["passed"]:
        raise SystemExit("la puerta C no se superó: no se congela")
    frozen = {
        "net_sha256": _hash(NET, "sha256"), "envelope": json.loads(ENV.read_text(encoding="utf-8"))["envelope"],
        "reparto_sha256": _hash(OUT / "reparto.json", "sha256"), "codigo_h27_sha256": _hash(CODE, "sha256"),
        "umbrales": {"tau": h27.TAU, "verde_flip": h27.TAU / 2, "verde_fit": h27.TAU, "roja_flip": 2 * h27.TAU,
                     "roja_fit": 3 * h27.TAU},
        "constantes": {"NET_W": h27.NET_W, "NET_H": h27.NET_H, "CHANNELS": h27.CHANNELS, "EPOCHS": h27.EPOCHS,
                       "BATCH": h27.BATCH, "LR": h27.LR, "SEED": h27.SEED},
        "puerta_C": cal["puerta_C"],
    }
    FROZEN.write_text(json.dumps(frozen, indent=1), encoding="utf-8")
    print("h27_frozen.json sha256:", _hash(FROZEN, "sha256"))
    print("Anótala en docs/h27/PREREGISTRO_H27.md («Huella del congelado») y súbela ANTES de ejecutar `test`.")


def cmd_test(frozen_sha: str) -> None:
    if USED.exists():
        raise SystemExit("la prueba ya se usó: no se vuelve a abrir")
    if not FROZEN.exists() or _hash(FROZEN, "sha256") != frozen_sha:
        raise SystemExit("la huella del congelado no coincide con la anotada")
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    checks = {"red": _hash(NET, "sha256") == frozen["net_sha256"],
              "reparto": _hash(OUT / "reparto.json", "sha256") == frozen["reparto_sha256"],
              "codigo": _hash(CODE, "sha256") == frozen["codigo_h27_sha256"]}
    if not all(checks.values()):
        raise SystemExit(f"algo cambió desde el congelado: {checks}")
    rep = json.loads((OUT / "reparto.json").read_text(encoding="utf-8"))
    rows = h27.read_csv(CSV)
    USED.write_text(json.dumps({"abierta": time.strftime("%Y-%m-%d %H:%M:%S"), "frozen_sha256": frozen_sha}),
                    encoding="utf-8")
    cases = _measure(_files(rep, rows, "prueba"), rows, _load_net(), env=frozen["envelope"])
    err = np.abs([c["rel_err"] for c in cases])
    hc = np.array([c["hc_ref_mm"] for c in cases])
    terc = np.digitize(hc, np.quantile(hc, [1 / 3, 2 / 3]))
    free = [c for c in cases if c["light_without_guard"] == "verde"]
    doc = {
        "n": len(cases), "n_grupos": len({c["group"] for c in cases}),
        "H27b": h27.green_failure(cases), "H27d": h27.separation(cases),
        "H27a": {"fraccion_verde": float(np.mean([c["light"] == "verde" for c in cases])),
                 "luces": {k: sum(c["light"] == k for c in cases) for k in ("verde", "amarilla", "roja")}},
        "H27c": {"error_abs_mediano": float(np.nanmedian(err)), "fraccion_a_5pc": float(np.mean(err <= h27.TAU)),
                 "dice_mediano": float(np.nanmedian([c.get("dice", float("nan")) for c in cases])),
                 "por_tercil": [{"tercil": t + 1, "n": int((terc == t).sum()),
                                 "fraccion_a_5pc": float(np.mean(err[terc == t] <= h27.TAU))} for t in range(3)]},
        "guardia": {"dentro_del_dominio": float(np.mean([c["in_domain"] for c in cases])),
                    "verdes_sin_guardia": len(free),
                    "verdes_sin_guardia_fallidas": int(h27.fails([c["rel_err"] for c in free]).sum())},
        "casos": cases,
    }
    (OUT / "test_results.json").write_text(json.dumps(_json(doc), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(_json({k: v for k, v in doc.items() if k != "casos"}), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["partition", "g0", "train", "envelope", "calibrate", "freeze", "test"])
    ap.add_argument("--frozen-sha", default="")
    a = ap.parse_args()
    if a.cmd == "test":
        cmd_test(a.frozen_sha)
    else:
        {"partition": cmd_partition, "g0": cmd_g0, "train": cmd_train, "envelope": cmd_envelope,
         "calibrate": cmd_calibrate, "freeze": cmd_freeze}[a.cmd]()
