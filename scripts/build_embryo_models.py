"""Mallas ligeras de embriones humanos de referencia para el portal (mandato web V10, §20.3).

Fuente: NIH 3D, entradas 3DPX-016950 a 016955, «Carnegie Human Embryo Stage 12/14/16/18/20/23», licencia CC BY 4.0
(verificada en la ficha de cada entrada el 9 dic 2026). Son segmentaciones de embriones de la Carnegie Collection of
Embryology (Human Developmental Anatomy Center, National Museum of Health and Medicine) publicadas por NIH 3D. Descarga
autorizada por el autor el 9 dic 2026. Los STL originales NO se guardan en el repositorio; se guarda solo la malla
simplificada (obra derivada permitida por CC BY 4.0, con atribución).

No son datos de GEOVIDA ni se han medido con sus motores: el portal las rotula como «modelo de referencia anatómica».
Las unidades de los STL no están declaradas, así que el portal no muestra escala ni medidas sobre ellas.

Simplificación: soldadura de vértices y agrupamiento en rejilla (vertex clustering) hasta unas N caras; los vértices
se cuantizan a 16 bits dentro de la caja envolvente. Es determinista.

Uso: python scripts/build_embryo_models.py <carpeta con stage12.stl ... stage23.stl> [--faces 9000]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "portal" / "models" / "carnegie_nih3d.json"

ENTRIES = {  # estadio: (entrada NIH 3D, versión)
    12: ("3DPX-016955", "3.01"), 14: ("3DPX-016954", "3.02"), 16: ("3DPX-016953", "3.02"),
    18: ("3DPX-016952", "3.03"), 20: ("3DPX-016951", "3.02"), 23: ("3DPX-016950", "3.02"),
}


def read_binary_stl(path: Path) -> np.ndarray:
    """Devuelve un array (n, 3, 3) de triángulos. Solo STL binario (comprobado por el tamaño)."""
    raw = path.read_bytes()
    n = int.from_bytes(raw[80:84], "little")
    if len(raw) != 84 + 50 * n:
        raise ValueError(f"{path.name}: no es un STL binario coherente ({len(raw)} bytes, {n} triángulos)")
    rec = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].astype(np.float64)


def cluster(tris: np.ndarray, cell: float) -> tuple[np.ndarray, np.ndarray]:
    lo = tris.reshape(-1, 3).min(0)
    keys = np.floor((tris.reshape(-1, 3) - lo) / cell).astype(np.int64)
    uniq, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    pts = tris.reshape(-1, 3)
    verts = np.zeros((len(uniq), 3)); np.add.at(verts, inv, pts)
    verts /= np.bincount(inv, minlength=len(uniq))[:, None]
    f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    _, keep = np.unique(np.sort(f, axis=1), axis=0, return_index=True)
    f = f[np.sort(keep)]
    used = np.unique(f); remap = -np.ones(len(verts), dtype=np.int64); remap[used] = np.arange(len(used))
    return verts[used], remap[f]


def simplify(tris: np.ndarray, target: int) -> tuple[np.ndarray, np.ndarray, float]:
    ext = float((tris.reshape(-1, 3).max(0) - tris.reshape(-1, 3).min(0)).max())
    lo, hi = ext / 2000, ext / 10
    best = None
    for _ in range(30):
        mid = (lo * hi) ** 0.5
        v, f = cluster(tris, mid)
        if len(f) > target:
            lo = mid
        else:
            hi = mid; best = (v, f, mid)
    if best is None:
        v, f = cluster(tris, hi); best = (v, f, hi)
    return best


def encode(verts: np.ndarray, faces: np.ndarray) -> dict:
    lo, hi = verts.min(0), verts.max(0)
    q = np.round((verts - lo) / np.where(hi > lo, hi - lo, 1) * 65535).astype("<u2")
    return {"n": int(len(verts)), "m": int(len(faces)), "lo": [round(float(x), 5) for x in lo], "hi": [round(float(x), 5) for x in hi],
            "v": base64.b64encode(q.tobytes()).decode(), "f": base64.b64encode(faces.astype("<u2" if len(verts) < 65536 else "<u4").tobytes()).decode(),
            "f32": len(verts) >= 65536}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--faces", type=int, default=9000)
    a = ap.parse_args(argv)
    models = []
    for stage, (entry, ver) in ENTRIES.items():
        path = a.folder / f"stage{stage}.stl"
        tris = read_binary_stl(path)
        v, f, cell = simplify(tris, a.faces)
        models.append({"stage": stage, "entry": entry, "version": ver, "url": f"https://3d.nih.gov/entries/{entry}/{ver}",
                       "sourceTriangles": int(len(tris)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "cell": round(cell, 6), **encode(v, f)})
        print(f"estadio {stage}: {len(tris)} → {len(f)} caras, {len(v)} vértices", file=sys.stderr)
    doc = {"_fuente": "NIH 3D (3d.nih.gov), entradas 3DPX-016950 a 016955, CC BY 4.0. Segmentaciones de embriones de la Carnegie "
                      "Collection of Embryology (Human Developmental Anatomy Center, National Museum of Health and Medicine). "
                      "Mallas simplificadas por GEOVIDA (scripts/build_embryo_models.py); no son datos de GEOVIDA. Unidades no declaradas.",
           "licencia": "CC BY 4.0", "licenciaUrl": "https://creativecommons.org/licenses/by/4.0/", "models": models}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(OUT, OUT.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
