"""H37 (docs/h37/PREREGISTRO_H37_BORRADOR.md): validar la cadena de medida de ``real2d`` en ecografía real (HC18).

``real2d`` mide la longitud máxima (Feret) del objeto brillante dentro de una región de interés (ROI), con la escala
declarada y el segmentador ``smoothed_otsu``. Su calibración es solo de simulación y hasta ahora se probó en una
única imagen real. HC18 trae, para 999 cortes de cabeza fetal, el tamaño de píxel y la elipse de referencia dibujada
por un ecografista. Ninguna parte de ``real2d`` se ajustó con HC18.

* Referencia: eje mayor de la elipse ajustada a la anotación, 2·max(a, b)·píxel (mm).
* Entrada a ``real2d``: la imagen, la escala del CSV y una ROI = caja de la elipse de referencia ampliada un 15 %
  por cada lado (simula la caja que daría una persona).
* Medida: la que la herramienta usa como resultado (mediana de las filas dentro de la caja calibrada; si no hay
  ninguna, la nativa), igual que ``measure_roi(...)["dating_formula"]["crl_mm_used"]``.
* Error relativo e = (medida − referencia) / referencia.
"""
from __future__ import annotations

import math

import numpy as np

from . import h27
from . import real2d as r2

SEED = 20261211
N_BOOT = 2000
ROI_MARGIN = 0.15
SENS_MARGINS = (0.05, 0.30)
TOL = 0.05              # umbral de la mediana de |e|
REF_TOL = 0.02          # G0-ref: |HC ajustada − HC del CSV| / HC del CSV
REF_MIN_FRAC = 0.95
MIN_N = 500             # G0-n
MIN_GROUPS = 300


def reference(outline: np.ndarray, pixel_mm: float) -> dict:
    e = h27.hc_from_outline(outline, pixel_mm)
    return {**e, "ref_len_mm": 2.0 * max(e["a"], e["b"]) * pixel_mm}


def roi_from_ellipse(e: dict, shape, margin: float = ROI_MARGIN) -> dict:
    """Caja alineada que contiene la elipse, ampliada ``margin`` × su tamaño por cada lado y recortada a la imagen."""
    th = math.radians(e["angle"])
    a, b = e["a"], e["b"]
    dx = math.hypot(a * math.cos(th), b * math.sin(th))
    dy = math.hypot(a * math.sin(th), b * math.cos(th))
    mx, my = 2 * dx * margin, 2 * dy * margin
    raw = (e["cx"] - dx - mx, e["cy"] - dy - my, e["cx"] + dx + mx, e["cy"] + dy + my)
    h, w = shape[:2]
    x0, y0 = max(0, int(math.floor(raw[0]))), max(0, int(math.floor(raw[1])))
    x1, y1 = min(w, int(math.ceil(raw[2]))), min(h, int(math.ceil(raw[3])))
    clipped = raw[0] < 0 or raw[1] < 0 or raw[2] > w or raw[3] > h
    return {"roi": (x0, y0, x1, y1), "clipped": bool(clipped)}


def measure_case(gray: np.ndarray, outline: np.ndarray, pixel_mm: float, models: dict,
                 margin: float = ROI_MARGIN) -> dict:
    ref = reference(outline, pixel_mm)
    box = roi_from_ellipse(ref, gray.shape, margin)
    res = r2.measure_roi(gray, box["roi"], r2.Scale(float(pixel_mm), "declarada", 0.0), models)
    in_box = [r for r in res["rows"] if r.get("in_box") and r["measured_mm"]]
    measured = res["dating_formula"]["crl_mm_used"]
    return {"ref_len_mm": ref["ref_len_mm"], "hc_fit_mm": ref["hc_mm"], "roi": list(box["roi"]),
            "roi_clipped": box["clipped"], "measured_mm": float(measured),
            "native_mm": float(res["native"]["length_mm"]), "n_rows_in_box": len(in_box),
            "qc": {k: v for k, v in res["qc"].items() if isinstance(v, (int, float, bool, str))},
            "rel_err": (float(measured) - ref["ref_len_mm"]) / ref["ref_len_mm"],
            "rel_err_native": (float(res["native"]["length_mm"]) - ref["ref_len_mm"]) / ref["ref_len_mm"]}


def _boot_groups(cases: list[dict], stat, n_boot: int, seed: int) -> np.ndarray:
    groups: dict = {}
    for c in cases:
        groups.setdefault(c["group"], []).append(c)
    keys = list(groups)
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for i in range(n_boot):
        pick = rng.integers(0, len(keys), len(keys))
        out[i] = stat([c for k in pick for c in groups[keys[k]]])
    return out


def _median_abs(cases, key="rel_err"):
    return float(np.median(np.abs([c[key] for c in cases])))


def statistics(cases: list[dict], n_boot: int = N_BOOT, seed: int = SEED, key: str = "rel_err") -> dict:
    e = np.array([c[key] for c in cases], dtype=float)
    boots = _boot_groups(cases, lambda cs: _median_abs(cs, key), n_boot, seed)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    sd = float(e.std(ddof=1)) if len(e) > 1 else float("nan")
    return {"n": int(len(e)), "n_groups": len({c["group"] for c in cases}),
            "median_abs": _median_abs(cases, key), "ci95": [float(lo), float(hi)],
            "within_5pc": float(np.mean(np.abs(e) <= 0.05)), "within_10pc": float(np.mean(np.abs(e) <= 0.10)),
            "bias_mean": float(e.mean()), "loa95": [float(e.mean() - 1.96 * sd), float(e.mean() + 1.96 * sd)]}


def verdict(lo: float, hi: float, tol: float = TOL) -> str:
    if hi <= tol:
        return "apoyada"
    if lo > tol:
        return "rechazada"
    return "no concluyente"


def gate_reference(cases: list[dict]) -> dict:
    d = np.array([abs(c["hc_fit_mm"] - c["hc_csv_mm"]) / c["hc_csv_mm"] for c in cases])
    frac = float(np.mean(d <= REF_TOL)) if len(d) else 0.0
    return {"frac_within": frac, "median": float(np.median(d)) if len(d) else None, "passed": frac >= REF_MIN_FRAC}


def gate_counts(cases: list[dict]) -> dict:
    n, g = len(cases), len({c["group"] for c in cases})
    return {"n": n, "n_groups": g, "passed": n >= MIN_N and g >= MIN_GROUPS}


def phantom(major_mm: float = 60.0, minor_mm: float = 48.0, pixel_mm: float = 0.15, wall_mm: float = 3.0,
            shape=(540, 800), angle_deg: float = 20.0, seed: int = 0):
    """Corte sintético: anillo brillante (cráneo) de borde exterior conocido sobre moteado; devuelve imagen y contorno."""
    rng = np.random.default_rng(seed)
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, cy, th = w / 2, h / 2, math.radians(angle_deg)
    u = (xx - cx) * math.cos(th) + (yy - cy) * math.sin(th)
    v = -(xx - cx) * math.sin(th) + (yy - cy) * math.cos(th)
    a, b = major_mm / 2 / pixel_mm, minor_mm / 2 / pixel_mm
    t = wall_mm / pixel_mm
    r_out = (u / a) ** 2 + (v / b) ** 2
    r_in = (u / (a - t)) ** 2 + (v / (b - t)) ** 2
    ring = (r_out <= 1) & (r_in > 1)
    img = 40 + 15 * rng.rayleigh(1.0, size=shape) + 160 * ring
    from scipy import ndimage as ndi
    img = np.clip(ndi.gaussian_filter(img, 1.0), 0, 255).astype(np.uint8)
    outline = (ring & ~ndi.binary_erosion(r_out <= 1)).astype(np.uint8) * 255
    return img, outline


def gate_g1(models: dict, tol: float = 0.05) -> dict:
    """G1: en tres cortes sintéticos, |e| ≤ 5 % con la misma cadena que la prueba."""
    errs = []
    for i, (M, m, px) in enumerate(((60.0, 48.0, 0.15), (35.0, 28.0, 0.10), (95.0, 80.0, 0.20))):
        img, out = phantom(M, m, px, seed=i)
        errs.append(measure_case(img, out, px, models)["rel_err"])
    return {"rel_err": [round(e, 4) for e in errs], "passed": bool(max(abs(e) for e in errs) <= tol)}
