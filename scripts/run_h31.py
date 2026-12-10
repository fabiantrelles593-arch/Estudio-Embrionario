"""H31: umbral de estructura fijado de antemano (docs/h31/PREREGISTRO_H31_BORRADOR.md, aprobado el 3 dic 2026).

Uso, en este orden (el preregistro fija que la descarga va después de subir código, pruebas y huella):
    python scripts/run_h31.py develop     # t, envolvente, puerta D y lista de casos elegibles; sin imágenes nuevas
    python scripts/run_h31.py freeze      # results/h31/h31_frozen.json; su SHA-256 se anota en el preregistro
    python scripts/run_h31.py download    # imágenes de los casos elegibles, por rangos HTTP, CRC32 comprobado; reanudable
    python scripts/run_h31.py headers     # solo cabeceras (anonimización)
    python scripts/run_h31.py test <sha256 del congelado>   # mide UNA vez

Los datos viven en data/acouslic/ (fuera del repositorio, ADR-006). A results/h31/ solo van números por imagen.
"""
from __future__ import annotations

import json
import struct
import sys
import time
import urllib.request
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import h27, h29, h30, h31  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("run_h29", ROOT / "scripts" / "run_h29.py")
run_h29 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_h29)

OUT = ROOT / "results" / "h31"
H29 = ROOT / "results" / "h29"
H30 = ROOT / "results" / "h30"
IMAGES = run_h29.IMAGES
CODE = ROOT / "src" / "geovida" / "h31.py"
FROZEN = OUT / "h31_frozen.json"
RECORD = "https://zenodo.org/api/records/12697994"
MEMBER = "images/stacked_fetal_ultrasound/{}.mha"


def _write(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(run_h29._json(obj), indent=1, ensure_ascii=False), encoding="utf-8")


def _read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ desarrollo (datos ya usados)
def cmd_develop() -> None:
    env_struct = json.loads((H30 / "envelope_struct.json").read_text(encoding="utf-8"))
    t = h31.threshold(env_struct["valores"])
    env31 = h31.envelope(env_struct["envelope"], t)
    h30_cases = json.loads((H30 / "h30_test.json").read_text(encoding="utf-8"))["casos"]
    gate = h31.gate_d(h30_cases["Head"], h30_cases["Abdomen"], env31)
    g0 = json.loads((H29 / "g0.json").read_text(encoding="utf-8"))
    elig = h31.eligible(g0["casos"], g0["muestra"])
    n_img = sum(sum(a.get("frame") is not None for a in c["annotated"]) for c in elig)
    res = {"t_rim_ratio_p5": t, "n_valores_hc18": len(env_struct["valores"]), "envolvente_h31": env31,
           "envolvente_h30": env_struct["envelope"], "puerta_D": gate,
           "casos_elegibles": len(elig), "imagenes_anotadas_elegibles": n_img,
           "sujetos_elegibles": len({c["subject"] for c in elig})}
    _write("develop.json", res)
    (OUT / "casos.txt").write_text("\n".join(c["uuid"] for c in elig) + "\n", encoding="utf-8")
    print(json.dumps(run_h29._json(res), indent=1, ensure_ascii=False))


def cmd_freeze() -> None:
    dev = _read("develop.json")
    if not dev["puerta_D"]["passed"]:
        raise SystemExit("la puerta D no se superó: H31 se cierra sin descargar (§5)")
    fr = {"codigo_h31_sha256": run_h29._hash(CODE), "runner_sha256": run_h29._hash(Path(__file__)),
          "codigo_h30_sha256": run_h29._hash(ROOT / "src" / "geovida" / "h30.py"),
          "h27_congelado_sha256": run_h29.h28.H27_FROZEN_SHA256,
          "develop_sha256": run_h29._hash(OUT / "develop.json"), "casos_sha256": run_h29._hash(OUT / "casos.txt"),
          "h29_g0_sha256": run_h29._hash(H29 / "g0.json"), "envolvente_h31": dev["envolvente_h31"]}
    _write("h31_frozen.json", fr)
    print("h31_frozen.json sha256:", run_h29._hash(FROZEN))


# ------------------------------------------------------------------ descarga por rangos del zip de Zenodo
def _get(url, start=None, end=None, tries=6):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "geovida-research-client"})
            if start is not None:
                req.add_header("Range", f"bytes={start}-{end}")
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read(), r.headers
        except Exception as e:  # red inestable: reintento con espera creciente
            if k == tries - 1:
                raise
            print(f"  reintento {k + 1}: {e}", flush=True)
            time.sleep(10 * (k + 1))


def _zip_url() -> tuple[str, int]:
    rec = json.loads(_get(RECORD)[0])
    files = [f for f in rec["files"] if f["key"].endswith(".zip") and "train" in f["key"]]
    if len(files) != 1:
        raise SystemExit(f"no se encuentra un único zip de entrenamiento: {[f['key'] for f in rec['files']]}")
    return files[0]["links"]["self"], int(files[0]["size"])


def _central_directory(url: str, size: int) -> dict:
    tail, _ = _get(url, size - 65536, size - 1)
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise SystemExit("sin fin de directorio central")
    cd_size, cd_off = struct.unpack("<II", tail[i + 12:i + 20])
    j = tail.rfind(b"PK\x06\x06")                       # ZIP64
    if j >= 0:
        cd_size, cd_off = struct.unpack("<QQ", tail[j + 40:j + 56])
    cd, _ = _get(url, cd_off, cd_off + cd_size - 1)
    entries, p = {}, 0
    while p < len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        method, = struct.unpack("<H", cd[p + 10:p + 12])
        crc, csize, usize = struct.unpack("<III", cd[p + 16:p + 28])
        nlen, xlen, clen = struct.unpack("<HHH", cd[p + 28:p + 34])
        off, = struct.unpack("<I", cd[p + 42:p + 46])
        name = cd[p + 46:p + 46 + nlen].decode("utf-8")
        extra = cd[p + 46 + nlen:p + 46 + nlen + xlen]
        q = 0
        while q < len(extra):                           # campos ZIP64 en el orden fijado por la especificación
            hid, hl = struct.unpack("<HH", extra[q:q + 4])
            if hid == 1:
                vals, r = [], q + 4
                for flag in (usize, csize, off):
                    if flag == 0xFFFFFFFF:
                        vals.append(struct.unpack("<Q", extra[r:r + 8])[0])
                        r += 8
                    else:
                        vals.append(flag)
                usize, csize, off = vals
            q += 4 + hl
        entries[name.split("/", 1)[1] if name.count("/") > 2 else name] = {
            "name": name, "method": method, "crc": crc, "csize": csize, "usize": usize, "off": off}
        p += 46 + nlen + xlen + clen
    return entries


def _crc_of_deflate(path: Path) -> int:
    d, crc = zlib.decompressobj(-15), 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            crc = zlib.crc32(d.decompress(b), crc)
    return zlib.crc32(d.flush(), crc) & 0xFFFFFFFF


def cmd_download() -> None:
    if not FROZEN.exists():
        raise SystemExit("primero freeze (y anotar la huella en el preregistro)")
    cases = [u for u in (OUT / "casos.txt").read_text(encoding="utf-8").split() if u]
    url, size = _zip_url()
    entries = _central_directory(url, size)
    IMAGES.mkdir(parents=True, exist_ok=True)
    log = OUT / "descarga.jsonl"
    t0 = time.time()
    for i, u in enumerate(cases):
        dst = IMAGES / f"{u}.mha.deflate"
        ok = dst.with_suffix(".ok")
        if ok.exists():
            continue
        key = next((k for k in entries if k.endswith(MEMBER.format(u))), None)
        if key is None:
            rec = {"caso": u, "estado": "no está en el zip"}
        else:
            e = entries[key]
            head, _ = _get(url, e["off"], e["off"] + 29)
            nlen, xlen = struct.unpack("<HH", head[26:30])
            start = e["off"] + 30 + nlen + xlen
            tmp = dst.with_suffix(".part")
            have = tmp.stat().st_size if tmp.exists() else 0
            with open(tmp, "ab") as f:
                pos = start + have
                while pos < start + e["csize"]:
                    hi = min(pos + (8 << 20), start + e["csize"]) - 1
                    chunk, _ = _get(url, pos, hi)
                    f.write(chunk)
                    pos += len(chunk)
            crc = _crc_of_deflate(tmp)
            if crc == e["crc"] and e["method"] == 8:
                tmp.replace(dst)
                ok.write_text("crc32 ok\n", encoding="utf-8")
                rec = {"caso": u, "estado": "ok", "bytes": e["csize"]}
            else:
                tmp.unlink()
                rec = {"caso": u, "estado": "crc distinto"}
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{i + 1}/{len(cases)} {rec['estado']} · {time.time() - t0:.0f} s", flush=True)


def cmd_headers() -> None:
    cases = [u for u in (OUT / "casos.txt").read_text(encoding="utf-8").split() if u]
    heads = {u: h29.header_only(IMAGES / f"{u}.mha.deflate") for u in cases if (IMAGES / f"{u}.mha.deflate").exists()}
    keys = set().union(*[set(h) for h in heads.values()]) if heads else set()
    res = {"n": len(heads), "faltan": [u for u in cases if u not in heads], "claves_no_esperadas": sorted(keys - run_h29.HEADER_KEYS_OK),
           "ElementSpacing": sorted({h.get("ElementSpacing") for h in heads.values()})}
    _write("headers.json", res)
    print(json.dumps(res, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ medida única
def cmd_test(frozen_sha: str) -> None:
    if (OUT / "h31_test.json").exists():
        raise SystemExit("la prueba ya está usada: no se repite")
    if not FROZEN.exists() or run_h29._hash(FROZEN) != frozen_sha:
        raise SystemExit("la huella del congelado no coincide con la del preregistro")
    fr = json.loads(FROZEN.read_text(encoding="utf-8"))
    checks = {"codigo": run_h29._hash(CODE) == fr["codigo_h31_sha256"], "runner": run_h29._hash(Path(__file__)) == fr["runner_sha256"],
              "h30": run_h29._hash(ROOT / "src" / "geovida" / "h30.py") == fr["codigo_h30_sha256"],
              "develop": run_h29._hash(OUT / "develop.json") == fr["develop_sha256"],
              "casos": run_h29._hash(OUT / "casos.txt") == fr["casos_sha256"]}
    if not all(checks.values()):
        raise SystemExit(f"huellas distintas: {checks}")
    net, env27 = run_h29._load_h27()
    env31 = fr["envolvente_h31"]
    g0 = json.loads((H29 / "g0.json").read_text(encoding="utf-8"))
    by = {c["uuid"]: c for c in g0["casos"]}
    cases = [u for u in (OUT / "casos.txt").read_text(encoding="utf-8").split() if u]
    annotated, unannotated, missing = [], [], []

    def one(vol, f, extra):
        """Como ``run_h29._measure`` (misma medida y guardia de H27), con una sola pasada de la red y los índices de
        estructura de H30 sobre la misma máscara."""
        gray = np.array(vol[f])
        m = h27.measure_case(net, gray, h29.PIXEL_MM)
        gi = (h27.guard_indices(gray, m["mask"], h29.PIXEL_MM) if m["mask"] is not None
              else {"pixel_mm": h29.PIXEL_MM, "contrast_abs": float("nan"), "fan_mean": float("nan")})
        ref = extra.get("ref_mm")
        c = {**extra, "hc_mm": m["hc_mm"], "s_flip": m["s_flip"], "s_fit": m["s_fit"],
             **{f"g_{k}": v for k, v in gi.items()},
             "rel_err": ((m["hc_mm"] - ref) / ref) if (ref and m["hc_mm"] == m["hc_mm"]) else float("nan"),
             **h30.struct_indices(gray, m["mask"], h29.PIXEL_MM)}
        c["in_domain_h27"] = h27.inside(gi, env27)
        c.update(h31.relight(c, env31))
        return c
    for i, u in enumerate(cases):
        p = IMAGES / f"{u}.mha.deflate"
        if not p.with_suffix(".ok").exists():
            missing.append(u)
            continue
        _, vol = h29.read_mha(h29.inflate(p))
        for a in by[u]["annotated"]:
            if a.get("frame") is not None:
                annotated.append(one(vol, a["frame"], {"group": u, "sweep": a["sweep"], "frame": a["frame"],
                                                       "label": a["label"], "ref_mm": a["ref_mm"]}))
        for f in by[u]["unannotated"]:
            unannotated.append(one(vol, f, {"group": u, "frame": f}))
        del vol
        print(f"  caso {i + 1}/{len(cases)}", flush=True)
    res = h31.analyse(annotated, unannotated)
    res["faltan"] = missing
    _write("h31_test.json", {"resultado": res, "anotadas": annotated, "sin_anotacion": unannotated,
                             "congelado_sha256": frozen_sha})
    print(json.dumps(run_h29._json(res), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "test":
        cmd_test(sys.argv[2])
    else:
        {"develop": cmd_develop, "freeze": cmd_freeze, "download": cmd_download, "headers": cmd_headers}[cmd]()
