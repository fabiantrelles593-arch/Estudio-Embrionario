"""Catálogo de la comparación entre estadios (fase 6): máscaras manuales de Matula et al. 2021 en una rejilla común.

    python scripts/build_estadios.py [--data DIR] [--out DIR]

Para cada cabeza de ratón E12.5–E18.5 de Matula et al. 2021 (GigaDB 10.5524/100862, CC0 1.0):

1. comprueba que el archivo de máscaras es el mismo que analizó H33 (SHA-256 de ``results/h33/scan.json``);
2. recorta la caja de la máscara que H33 registró, sin extraer nada a disco (``h33.iter_slices``);
3. la engrosa por un factor entero k con ``h33.coarsen`` (fracción del bloque k³ ≥ 0,5) hasta un vóxel de unos 33 µm,
   que deja todas las cabezas por debajo del límite del navegador (``weblab.MAX_VOXELS``);
4. la guarda como NRRD comprimido (uint8, 0/1, vóxel en mm en la cabecera) con su SHA-256;
5. ejecuta en CPython la misma operación que ejecutará el navegador (``weblab.execute("3d.mascara")``) y guarda su
   registro como referencia.

Este script no mide nada por su cuenta: el recuento de vóxeles nativos es una comprobación de que el recorte no pierde
máscara (debe coincidir con el de H33), y todas las medidas son del motor.

Salida: ``results/estadios/files/*.nrrd`` (fuera de git) y ``portal/estadios.json`` (en git, sin rutas locales).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import h33, weblab  # noqa: E402

TARGET_MM = 0.033            # vóxel común aproximado tras engrosar (k entero por cabeza)
STAGE = {"E125": "E12.5", "E135": "E13.5", "E145": "E14.5", "E155": "E15.5", "E165": "E16.5", "E175": "E17.5",
         "E185": "E18.5"}
# Lo que dice el readme de GigaDB 100862: máscaras de condensaciones mesenquimatosas (E12.5 y E13.5) y de cartílago.
TISSUE = {h: ("condensaciones mesenquimatosas y cartílago de la cápsula nasal" if h in ("E125", "E135")
              else "cartílago de la cápsula nasal") for h in STAGE}
SOURCE = {"conjunto": "Matula et al. 2021, atlas de microtomografía del desarrollo craneal del ratón",
          "doi": "10.5524/100862", "licencia": "CC0 1.0",
          "atribucion": "Matula J, Tesarova M, Zikmund T, Kaucka M, Adameyko I, Kaiser J (2021). GigaScience Database.",
          "segmentacion": "manual (publicada con el conjunto)", "organismo": "Mus musculus",
          "modalidad": "micro-TC con ácido fosfotúngstico; solo se descargaron las máscaras, no las imágenes"}
CAVEATS = [
    "Diseño transversal: cada estadio es un embrión distinto, uno por estadio. No es el seguimiento de un mismo "
    "embrión y, con n = 1 por estadio, no se puede estimar la variabilidad entre individuos.",
    "La categoría anotada cambia: en E12.5 y E13.5 la máscara incluye condensaciones mesenquimatosas; desde E14.5, "
    "cartílago. Parte de la diferencia entre estadios puede venir de la anotación, no de la biología.",
    "Escala: las máscaras se engrosan a unos 33–36 µm (factor entero por cabeza, porque el vóxel original va de 2,6 a "
    "6 µm). Las estructuras de menos de unos dos vóxeles se pierden y β₀, β₁ y β₂ dependen de la escala (véase H33). "
    "El volumen nativo, contado a resolución completa, permite ver cuánto cambia el volumen al engrosar.",
    "Edad en días embrionarios (E) según el conjunto; no son estadios de Carnegie ni de Theiler.",
    "Análisis descriptivo, sin hipótesis preregistrada. Investigación y educación; no es una medida clínica.",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def nrrd_bytes(mask: np.ndarray, voxel_mm: float) -> bytes:
    """NRRD 0004 con datos uint8 comprimidos (gzip); el primer eje varía más rápido, como lee ``formats.read_nrrd``."""
    nx, ny, nz = mask.shape
    head = ("NRRD0004\n# GEOVIDA: máscara engrosada de Matula et al. 2021 (CC0 1.0)\n".encode("utf-8")
            + (f"type: uint8\ndimension: 3\nspace: 3D-right-handed\nsizes: {nx} {ny} {nz}\n"
               f"space directions: ({voxel_mm!r},0,0) (0,{voxel_mm!r},0) (0,0,{voxel_mm!r})\n"
               "space units: \"mm\" \"mm\" \"mm\"\nspace origin: (0,0,0)\nencoding: gzip\n\n").encode("ascii"))
    body = gzip.compress(np.asarray(mask, np.uint8).ravel(order="F").tobytes(), compresslevel=9, mtime=0)
    return head + body


def coarse_head(tar: Path, scan: dict, k: int) -> tuple[np.ndarray, int]:
    """Recorte de la caja de H33, rellenado con ceros hasta un múltiplo de k, y engrosado ×k.

    Sin margen añadido: ``measure`` y ``topology`` ya rodean la máscara de ceros antes de medir, y un margen haría que
    E18.5 superara el límite de vóxeles del navegador."""
    lo, hi = np.array(scan["box_lo"]), np.array(scan["box_hi"])
    ext = hi - lo + 1
    ext = ext + (-ext) % k                                          # múltiplo de k en los tres ejes
    z0, r0, c0 = (int(v) for v in lo)
    nz, nr, nc = (int(v) for v in ext)
    packed: dict[int, np.ndarray] = {}
    native = 0
    for z, a in h33.iter_slices(tar):
        if not z0 <= z < z0 + nz:
            native += int(np.count_nonzero(a))                      # debe ser 0: la caja de H33 contiene toda la máscara
            continue
        crop = np.zeros((nr, nc), dtype=bool)
        r1, c1 = max(r0, 0), max(c0, 0)
        sub = a[r1:r0 + nr, c1:c0 + nc] > 0
        crop[r1 - r0:r1 - r0 + sub.shape[0], c1 - c0:c1 - c0 + sub.shape[1]] = sub
        native += int(np.count_nonzero(a))
        packed[z] = np.packbits(crop, axis=None)
    out = np.zeros((nz // k, nr // k, nc // k), dtype=bool)
    for i in range(nz // k):
        slab = np.zeros((k, nr, nc), dtype=bool)
        for j in range(k):
            p = packed.get(z0 + i * k + j)
            if p is not None:
                slab[j] = np.unpackbits(p, count=nr * nc).reshape(nr, nc).astype(bool)
        out[i] = h33.coarsen(slab, k)[0]
    return out, native


def build(data: Path, out: Path) -> dict:
    scan = json.loads((ROOT / "results" / "h33" / "scan.json").read_text(encoding="utf-8"))
    files = out / "files"
    files.mkdir(parents=True, exist_ok=True)
    rows = []
    for head in h33.HEADS:
        tar = data / f"{head}_Masks.tar.gz"
        digest = sha256(tar)
        if digest != scan["files"][f"{head}_Masks.tar.gz"]["sha256"]:
            raise SystemExit(f"{tar.name}: no es el archivo que analizó H33 (SHA-256 distinto)")
        vx = h33.read_voxel_mm(data / f"{head}_info.txt")
        s = scan["heads"][head]
        k = max(1, round(TARGET_MM / vx))
        mask, native = coarse_head(tar, s, k)
        if native != s["values"]["1"]:
            raise SystemExit(f"{head}: {native} vóxeles de máscara frente a {s['values']['1']} en H33")
        if mask.size > weblab.MAX_VOXELS:
            raise SystemExit(f"{head}: {mask.shape} supera el límite del navegador")
        voxel = k * vx
        payload = nrrd_bytes(mask, voxel)
        name = f"matula2021_{head}.nrrd"
        (files / name).write_bytes(payload)
        ref = weblab.execute("3d.mascara", {}, payload, name)["record"]
        if ref.get("status") != "ok":
            raise SystemExit(f"{head}: el motor no midió la referencia: {ref.get('errors')}")
        rows.append({
            "id": f"matula2021-{head}", "estadio": STAGE[head], "tejido": TISSUE[head],
            "archivo_original": tar.name, "sha256_original": digest,
            "voxel_nativo_mm": vx, "factor_engrosado": k, "voxel_mm": voxel, "forma": list(mask.shape),
            "n_voxeles_nativos": native, "volumen_nativo_mm3": native * vx ** 3,
            "derivado": {"archivo": f"files/{name}", "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)},
            "referencia_cpython": {"id": ref["id"], "resultado": ref["result"], "entorno": ref["entorno"],
                                   "version": ref["version"]},
        })
        print(f"{head}: k={k} vóxel {voxel:.4f} mm forma {mask.shape} {len(payload) / 1024:.0f} KiB", flush=True)
    return {
        "version": 1, "fase": "Fase 6: comparación entre estadios",
        "generador": {"script": "scripts/build_estadios.py", "git_blob": weblab_blob(ROOT / "scripts" / "build_estadios.py"),
                      "operacion_navegador": "weblab 3d.mascara (measure.measure_mask)",
                      "engrosado": "h33.coarsen (fracción del bloque k³ ≥ 0,5)", "voxel_objetivo_mm": TARGET_MM},
        "fuente": SOURCE, "avisos": CAVEATS, "estadios": rows,
    }


def weblab_blob(path: Path) -> str:
    from geovida.provenance import git_blob_sha
    return git_blob_sha(path.read_bytes())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "external" / "matula2021" / "raw")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "estadios")
    a = ap.parse_args(argv)
    cat = build(a.data, a.out)
    text = json.dumps(cat, ensure_ascii=False, indent=1) + "\n"
    (a.out / "catalogo.json").write_text(text, encoding="utf-8", newline="\n")
    (ROOT / "portal" / "estadios.json").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(cat['estadios'])} estadios → portal/estadios.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
