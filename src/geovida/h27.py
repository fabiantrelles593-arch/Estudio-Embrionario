"""H27: el protocolo de luz por caso en ecografía 2D humana (HC18). Partición, medida de la elipse y guardia.

Preregistro: ``docs/h27/PREREGISTRO_H27_BORRADOR.md``. Datos según ``docs/adr/ADR-006-datos-humanos-publicos.md``: las
imágenes viven en ``data/hc18/`` y nunca entran en el repositorio. Solo investigación metodológica.

Convenciones:
* grupo de exploración = número inicial del archivo (``010_HC.png`` y ``010_2HC.png`` → 10);
* HC = perímetro de la elipse por la aproximación de Ramanujan con **semiejes** (``cv2.fitEllipse`` devuelve ejes
  completos: hay que dividirlos entre 2; la v1.0 de ACOUSLIC-AI cometió ese error).
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

SEED = 20261130
FRACTIONS = {"ajuste": 0.6, "calibracion": 0.2, "prueba": 0.2}
TAU = 0.05
RING_MM = 5.0
_NAME = re.compile(r"^(\d{3})_(\d?)HC\.png$")


# ------------------------------------------------------------------ datos
def group_of(filename: str) -> int:
    m = _NAME.match(Path(filename).name)
    if not m:
        raise ValueError(f"nombre inesperado: {filename}")
    return int(m.group(1))


def read_csv(path) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"filename": r["filename"], "pixel_mm": float(r["pixel size(mm)"]),
                         "hc_mm": float(r["head circumference (mm)"]), "group": group_of(r["filename"])})
    return rows


def partition(rows: list[dict], seed: int = SEED) -> dict:
    """Reparto por grupo de exploración, estratificado por terciles de la HC de referencia del grupo (la de su primera
    imagen por orden de nombre). Devuelve ``{grupo: conjunto}``."""
    first = {}
    for r in sorted(rows, key=lambda r: r["filename"]):
        first.setdefault(r["group"], r["hc_mm"])
    groups = sorted(first)
    hc = np.array([first[g] for g in groups])
    cuts = np.quantile(hc, [1 / 3, 2 / 3])
    stratum = np.digitize(hc, cuts)
    rng = np.random.default_rng(seed)
    out = {}
    for s in range(3):
        members = [g for g, st in zip(groups, stratum) if st == s]
        members = [members[i] for i in rng.permutation(len(members))]
        n = len(members)
        n_fit, n_cal = round(n * FRACTIONS["ajuste"]), round(n * FRACTIONS["calibracion"])
        for i, g in enumerate(members):
            out[g] = "ajuste" if i < n_fit else ("calibracion" if i < n_fit + n_cal else "prueba")
    return out


# ------------------------------------------------------------------ elipse
def ramanujan(a: float, b: float) -> float:
    """Perímetro de una elipse de semiejes a y b (segunda aproximación de Ramanujan)."""
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def fit_ellipse(points_xy: np.ndarray) -> dict:
    """Elipse por mínimos cuadrados (OpenCV) a puntos (x, y) en píxeles; semiejes en píxeles."""
    import cv2
    pts = np.asarray(points_xy, dtype=np.float32).reshape(-1, 1, 2)
    if len(pts) < 5:
        raise ValueError("hacen falta al menos 5 puntos")
    (cx, cy), (d1, d2), ang = cv2.fitEllipse(pts)
    return {"cx": cx, "cy": cy, "a": d1 / 2.0, "b": d2 / 2.0, "angle": ang}


def hc_from_outline(outline: np.ndarray, pixel_mm: float) -> dict:
    """HC (mm) de una anotación de HC18: imagen con el contorno de la elipse dibujado (píxeles > 0)."""
    ys, xs = np.nonzero(outline > 0)
    e = fit_ellipse(np.column_stack([xs, ys]))
    return {**e, "hc_mm": ramanujan(e["a"], e["b"]) * pixel_mm}


def filled_from_outline(outline: np.ndarray) -> np.ndarray:
    return ndi.binary_fill_holes(outline > 0)


def hc_from_mask(mask: np.ndarray, pixel_mm: float) -> dict:
    """HC (mm) de una máscara rellena: elipse ajustada a su contorno (componente mayor, huecos rellenos)."""
    import cv2
    m = np.asarray(mask, bool)
    lab, n = ndi.label(m)
    if n == 0:
        raise ValueError("máscara vacía")
    sizes = ndi.sum(m, lab, range(1, n + 1))
    m = ndi.binary_fill_holes(lab == (1 + int(np.argmax(sizes))))
    cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=len).reshape(-1, 2)
    e = fit_ellipse(c)
    return {**e, "hc_mm": ramanujan(e["a"], e["b"]) * pixel_mm, "mask": m}


def ellipse_mask(shape, e: dict) -> np.ndarray:
    import cv2
    img = np.zeros(shape, np.uint8)
    cv2.ellipse(img, ((e["cx"], e["cy"]), (2 * e["a"], 2 * e["b"]), e["angle"]), 1, -1)
    return img.astype(bool)


def s_fit(mask: np.ndarray, e: dict) -> float:
    """1 − IoU entre la máscara y su elipse ajustada rellena."""
    em = ellipse_mask(mask.shape, e)
    inter = np.logical_and(mask, em).sum()
    union = np.logical_or(mask, em).sum()
    return float(1.0 - inter / union) if union else float("nan")


# ------------------------------------------------------------------ guardia
def guard_indices(gray: np.ndarray, mask: np.ndarray, pixel_mm: float) -> dict:
    """Índices de la guardia (§6 del preregistro). NaN si no se pueden calcular."""
    g = np.asarray(gray, float)
    m = np.asarray(mask, bool)
    ring_px = max(1, int(round(RING_MM / pixel_mm)))
    ring = ndi.binary_dilation(m, iterations=ring_px) & ~m
    fan = g > 5
    ring &= fan
    if m.sum() == 0 or ring.sum() < 10 or fan.sum() == 0:
        return {"pixel_mm": pixel_mm, "contrast_abs": float("nan"), "fan_mean": float("nan")}
    sd = g[ring].std()
    contrast = abs(g[m].mean() - g[ring].mean()) / sd if sd > 0 else float("nan")
    return {"pixel_mm": pixel_mm, "contrast_abs": float(contrast), "fan_mean": float(g[fan].mean())}
