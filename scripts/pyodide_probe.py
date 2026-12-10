"""Sonda de equivalencia: el mismo código de geovida, en CPython y en Pyodide (navegador), con las mismas entradas.

Entrega E de la plataforma (docs/portal/PLATAFORMA_V8_AUDITORIA_Y_ARQUITECTURA.md §4.3, opción B). La sonda llama a
funciones del motor sin cambiarlas:

- 2D: ``demo_runs.morphometry_2d`` sobre un disco sintético y, si se da, sobre la anotación de HC18 rellenada con
  ``h27.filled_from_outline`` (imagen pública CC BY 4.0, leída de la copia local; no se sube a ningún sitio);
- 3D: ``measure.measure_mask`` (volumen, superficie por marching cubes, Betti) sobre una esfera, una esfera hueca y
  un toro voxelizados, con su topología conocida;
- 5D: ``demo_runs.run_scale`` (eje de escala de ADR-007) sobre la esfera.

La red de H27 (PyTorch) no está en Pyodide, así que la medida desde la imagen ecográfica no entra en la sonda: solo
la morfometría de una máscara.

Uso nativo: python scripts/pyodide_probe.py [--hc18 data/hc18/training_set/004_HC_Annotation.png] [--json salida]
En el navegador: portal/pyodide_lab/index.html carga este archivo y llama a ``probe()``.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HC18_PIXEL_MM = 0.0612398400539   # 004_HC en data/hc18/raw/training_set_pixel_size_and_HC.csv (HC 59,81 mm)


def _ball(n=48, r=18.0):
    z, y, x = np.mgrid[:n, :n, :n] - (n - 1) / 2
    return x**2 + y**2 + z**2 <= r**2


def _shell(n=48, r=18.0, r_in=10.0):
    z, y, x = np.mgrid[:n, :n, :n] - (n - 1) / 2
    d = x**2 + y**2 + z**2
    return (d <= r**2) & (d > r_in**2)


def _torus(n=48, R=13.0, r=6.0):
    z, y, x = np.mgrid[:n, :n, :n] - (n - 1) / 2
    return (np.sqrt(x**2 + y**2) - R) ** 2 + z**2 <= r**2


def _disk(n=200, r=70.0):
    y, x = np.mgrid[:n, :n] - (n - 1) / 2
    return x**2 + y**2 <= r**2


def _round(x):
    if isinstance(x, (np.floating, np.integer)):
        x = x.item()
    if isinstance(x, float):
        return None if not math.isfinite(x) else float(f"{x:.10g}")
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    return x


def probe(hc18_annotation_png: bytes | None = None, pixel_mm: float = HC18_PIXEL_MM) -> dict:
    import io

    import numpy, scipy, skimage   # noqa: E401 - versiones en el registro
    from geovida import demo_runs, measure

    out = {"entorno": {"python": sys.version.split()[0], "numpy": numpy.__version__, "scipy": scipy.__version__,
                       "scikit-image": skimage.__version__, "plataforma": sys.platform}}
    out["2d_disco"] = demo_runs.morphometry_2d(_disk(), 0.1)
    if hc18_annotation_png is not None:
        from PIL import Image
        from geovida import h27
        ref = h27.filled_from_outline(np.asarray(Image.open(io.BytesIO(hc18_annotation_png)).convert("L")))
        out["2d_hc18_anotacion"] = demo_runs.morphometry_2d(ref, pixel_mm)
    for name, m in (("3d_esfera", _ball()), ("3d_esfera_hueca", _shell()), ("3d_toro", _torus())):
        out[name] = measure.measure_mask(m, (0.05, 0.05, 0.05))
    rec, _ = demo_runs.run_scale(_ball(), (0.05, 0.05, 0.05), {"fuente": "esfera sintética, 48³, r = 18 vóxeles"})
    out["5d_escala"] = {"status": rec["status"], "errores": rec["errors"], "niveles": rec["result"].get("niveles")}
    return _round(out)


def compare(a: dict, b: dict, rel: float = 1e-6, path: str = "") -> list[str]:
    """Diferencias entre dos salidas de la sonda: enteros y textos iguales; reales con tolerancia relativa ``rel``."""
    diffs = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k == "entorno" and not path:
                continue
            if k not in a or k not in b:
                diffs.append(f"{path}/{k}: falta en una de las dos")
            else:
                diffs += compare(a[k], b[k], rel, f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diffs += compare(x, y, rel, f"{path}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)) or isinstance(b, float) and isinstance(a, (int, float)):
        if not math.isclose(a, b, rel_tol=rel, abs_tol=1e-12):
            diffs.append(f"{path}: {a} frente a {b}")
    elif a != b:
        diffs.append(f"{path}: {a!r} frente a {b!r}")
    return diffs


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hc18", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / "src"))
    out = probe(a.hc18.read_bytes() if a.hc18 else None)
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if a.json:
        a.json.write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
