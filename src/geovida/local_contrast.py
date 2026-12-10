"""Contraste local de la imagen alrededor de puntos del mundo (MT-K, docs/morpho_trace/PREREGISTRO_CONTRASTE_LOCAL.md).

Medida descriptiva de la imagen, sin registro y sin colocar ningún punto:

* **G** (principal): mediana del módulo del gradiente gaussiano en una esfera de radio ρ (mm) alrededor del punto,
  dividida por la mediana del gradiente en el tejido (vóxeles por encima del umbral de Otsu) de todo el volumen dado.
* **R** (secundaria): (P90 − P10 de la intensidad en la esfera) / (P99 − P1 de la intensidad en el tejido).

Las dos son adimensionales y no cambian si las intensidades se multiplican por una constante positiva y se les suma
otra (puerta G1 del §4). Las esferas y el gradiente se calculan en mm con la afín índice→mundo, así que valen para
rejillas con ejes permutados o vóxeles distintos por eje.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

TARGETS = (17, 18, 19, 20, 21, 22)
COMPARISON = tuple(range(1, 17))
RADII_MM = (0.3, 0.5, 0.8)
PRIMARY_RADIUS_MM = 0.5
SIGMA_MM = 0.108
N_RANDOM = 500
SEED = 20261206
MEMORY_LIMIT_BYTES = int(2.5e9)
MAX_EXCLUDED_TARGETS = 1          # G0-s: más de 1 de los 17–22 fuera en un atlas → no evaluable

LOW, SIMILAR_LO, SIMILAR_HI, HIGH = 0.67, 0.80, 1.25, 1.50
CLASSES = ("menos contraste", "similar", "más contraste", "intermedio")


def spacing_of(affine) -> np.ndarray:
    """Paso en mm de cada eje del arreglo (norma de cada columna de la afín)."""
    return np.linalg.norm(np.asarray(affine, float)[:3, :3], axis=0)


def gradient_magnitude(arr: np.ndarray, affine, sigma_mm: float = SIGMA_MM) -> np.ndarray:
    """|∇(G_σ * I)| en unidades de intensidad por mm, con σ en mm (float32)."""
    a = np.asarray(arr, np.float32)
    sp = spacing_of(affine)
    sig = [sigma_mm / s for s in sp]
    acc = np.zeros(a.shape, np.float32)
    for ax in range(3):
        order = [1 if i == ax else 0 for i in range(3)]
        g = ndi.gaussian_filter(a, sigma=sig, order=order, output=np.float32, mode="nearest")
        g /= np.float32(sp[ax])
        acc += g * g
        del g
    return np.sqrt(acc, out=acc)


def tissue_mask(arr: np.ndarray) -> np.ndarray:
    from skimage.filters import threshold_otsu
    a = np.asarray(arr)
    return a > threshold_otsu(a)


def world_to_index(points, affine) -> np.ndarray:
    inv = np.linalg.inv(np.asarray(affine, float))
    return np.atleast_2d(np.asarray(points, float)) @ inv[:3, :3].T + inv[:3, 3]


def sphere_fits(shape, affine, center, radius_mm: float) -> bool:
    """¿Cabe entera en el arreglo la esfera de radio ``radius_mm`` (G0-s)?"""
    c = world_to_index(center, affine)[0]
    h = radius_mm / spacing_of(affine)
    return bool(np.all(c - h >= -0.5) and np.all(c + h <= np.asarray(shape) - 0.5))


def sphere_index(shape, affine, center, radius_mm: float) -> tuple[tuple[slice, ...], np.ndarray]:
    """Ventana de índices y máscara de los vóxeles cuyo centro está a ≤ ``radius_mm`` del punto."""
    a = np.asarray(affine, float)
    c = world_to_index(center, a)[0]
    h = np.ceil(radius_mm / spacing_of(a)).astype(int) + 1
    ci = np.round(c).astype(int)
    lo = np.clip(ci - h, 0, None)
    hi = np.minimum(ci + h + 1, np.asarray(shape))
    if np.any(hi <= lo):
        raise ValueError("la esfera no corta el volumen")
    grid = np.stack(np.meshgrid(*[np.arange(l, u) for l, u in zip(lo, hi)], indexing="ij"), axis=-1).astype(float)
    world = grid @ a[:3, :3].T + a[:3, 3]
    m = np.linalg.norm(world - np.asarray(center, float), axis=-1) <= radius_mm
    if not m.any():
        raise ValueError("ningún vóxel dentro de la esfera")
    return tuple(slice(int(l), int(u)) for l, u in zip(lo, hi)), m


class ImageStats:
    """Gradiente, tejido y normalizadores de un volumen, calculados una vez."""

    def __init__(self, arr: np.ndarray, affine, sigma_mm: float = SIGMA_MM):
        self.arr = np.asarray(arr, np.float32)
        self.affine = np.asarray(affine, float)
        self.grad = gradient_magnitude(self.arr, self.affine, sigma_mm)
        self.tissue = tissue_mask(self.arr)
        if not self.tissue.any():
            raise ValueError("el umbral de Otsu no deja tejido")
        self.grad_tissue_median = float(np.median(self.grad[self.tissue]))
        p1, p99 = np.percentile(self.arr[self.tissue], [1, 99])
        self.intensity_range = float(p99 - p1)
        if self.grad_tissue_median <= 0 or self.intensity_range <= 0:
            raise ValueError("tejido sin gradiente o sin rango de intensidad")

    def fits(self, center, radius_mm: float) -> bool:
        return sphere_fits(self.arr.shape, self.affine, center, radius_mm)

    def g(self, center, radius_mm: float) -> float:
        sl, m = sphere_index(self.arr.shape, self.affine, center, radius_mm)
        return float(np.median(self.grad[sl][m]) / self.grad_tissue_median)

    def r(self, center, radius_mm: float) -> float:
        sl, m = sphere_index(self.arr.shape, self.affine, center, radius_mm)
        p10, p90 = np.percentile(self.arr[sl][m], [10, 90])
        return float((p90 - p10) / self.intensity_range)

    def random_tissue_points(self, n: int = N_RANDOM, seed: int = SEED, radius_mm: float = max(RADII_MM)) -> np.ndarray:
        """``n`` centros de vóxeles de tejido (mundo, mm) cuya esfera mayor cabe entera, elegidos con la semilla."""
        sp = spacing_of(self.affine)
        h = np.ceil(radius_mm / sp).astype(int)
        inner = np.zeros_like(self.tissue)
        sl = tuple(slice(int(k), int(s - k)) for k, s in zip(h, self.arr.shape))
        inner[sl] = self.tissue[sl]
        idx = np.argwhere(inner)
        if len(idx) < n:
            raise ValueError(f"solo {len(idx)} vóxeles de tejido válidos para {n} puntos")
        pick = idx[np.random.default_rng(seed).choice(len(idx), size=n, replace=False)]
        return pick.astype(float) @ self.affine[:3, :3].T + self.affine[:3, 3]


def measure(stats: ImageStats, points: dict[int, np.ndarray], radii=RADII_MM, n_random: int = N_RANDOM,
            seed: int = SEED) -> dict:
    """G y R de cada landmark y de los puntos al azar, para cada radio. Un landmark cuya esfera mayor no cabe queda
    fuera (``excluded``) y no entra en ninguna mediana."""
    rmax = max(radii)
    out = {"landmarks": {}, "excluded": [], "grad_tissue_median": stats.grad_tissue_median,
           "intensity_range": stats.intensity_range, "shape": list(stats.arr.shape),
           "spacing_mm": spacing_of(stats.affine).tolist()}
    for k, p in sorted(points.items()):
        if not stats.fits(p, rmax):
            out["excluded"].append(int(k))
            continue
        out["landmarks"][str(int(k))] = {f"{r:g}": {"G": stats.g(p, r), "R": stats.r(p, r)} for r in radii}
    rnd = stats.random_tissue_points(n_random, seed, rmax)
    out["random"] = {f"{r:g}": {"G": [stats.g(p, r) for p in rnd], "R": [stats.r(p, r) for p in rnd]} for r in radii}
    return out


def group_median(m: dict, group, radius_mm: float, key: str = "G") -> float:
    vals = [m["landmarks"][str(k)][f"{radius_mm:g}"][key] for k in group if str(k) in m["landmarks"]]
    return float(np.median(vals)) if vals else float("nan")


def classify(ratio: float) -> str:
    if not np.isfinite(ratio):
        return "intermedio"
    if ratio <= LOW:
        return "menos contraste"
    if SIMILAR_LO <= ratio <= SIMILAR_HI:
        return "similar"
    if ratio >= HIGH:
        return "más contraste"
    return "intermedio"


def robust_class(ratios_by_radius: dict) -> str | None:
    """La clase si es la misma con todos los radios y no es «intermedio»; si no, None."""
    cl = {classify(v) for v in ratios_by_radius.values()}
    return cl.pop() if len(cl) == 1 and "intermedio" not in cl else None


def gate_spheres(per_stage: dict) -> dict:
    exc = {st: [k for k in m["excluded"] if k in TARGETS] for st, m in per_stage.items()}
    return {"excluded_targets": exc, "passed": all(len(v) <= MAX_EXCLUDED_TARGETS for v in exc.values())}


def percentile_in(values, x: float) -> float:
    v = np.asarray(values, float)
    return float(100.0 * np.mean(v <= x))


def summarize(per_stage: dict, radii=RADII_MM, young: str = "E15.5", old: str = "E18.5") -> dict:
    """Q1 (17–22 / 1–16 en cada atlas), Q2 (17–22 de E18.5 / de E15.5), clases y veredictos MT-K1–K3."""
    out = {}
    for key in ("G", "R"):
        q1 = {st: {f"{r:g}": group_median(per_stage[st], TARGETS, r, key) / group_median(per_stage[st], COMPARISON, r, key)
                   for r in radii} for st in (young, old)}
        q2 = {f"{r:g}": group_median(per_stage[old], TARGETS, r, key) / group_median(per_stage[young], TARGETS, r, key)
              for r in radii}
        pct = {st: {grp: {f"{r:g}": percentile_in(per_stage[st]["random"][f"{r:g}"][key],
                                                  group_median(per_stage[st], g, r, key)) for r in radii}
                        for grp, g in (("17-22", TARGETS), ("1-16", COMPARISON))} for st in (young, old)}
        out[key] = {
            "Q1": q1, "Q2": q2,
            "Q1_class": {st: {r: classify(v) for r, v in q1[st].items()} for st in q1},
            "Q2_class": {r: classify(v) for r, v in q2.items()},
            "Q1_robust": {st: robust_class(q1[st]) for st in q1},
            "Q2_robust": robust_class(q2),
            "percentile_vs_random": pct,
        }
    g = out["G"]
    out["verdicts"] = {
        "MT-K1": g["Q1_robust"][old] == "menos contraste",
        "MT-K2": g["Q2_robust"] == "menos contraste",
        "MT-K3": g["Q1_robust"][young] == "menos contraste",
    }
    return out


def phantom(shape=(64, 64, 64), spacing_mm: float = 0.108, radius_mm: float = 2.0, noise: float = 0.05,
            seed: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Esfera de bordes nítidos (1) sobre fondo uniforme (0) con ruido gaussiano. Devuelve (arr, afín, centro)."""
    aff = np.diag([spacing_mm] * 3 + [1.0])
    c_idx = (np.asarray(shape) - 1) / 2.0
    grid = np.stack(np.meshgrid(*[np.arange(s) for s in shape], indexing="ij"), axis=-1).astype(float)
    d = np.linalg.norm((grid - c_idx) * spacing_mm, axis=-1)
    arr = (d <= radius_mm).astype(np.float32)
    arr += np.random.default_rng(seed).normal(0.0, noise, arr.shape).astype(np.float32)
    return arr, aff, c_idx * spacing_mm


def gate_phantom(radius_mm: float = PRIMARY_RADIUS_MM) -> dict:
    """Puerta G1: (a) G en el borde ≥ 2 × G en el interior; (b) G y R cambian < 1 % con I → 3·I + 5."""
    arr, aff, c = phantom()
    edge = c + np.array([2.0, 0.0, 0.0])
    s1 = ImageStats(arr, aff)
    s2 = ImageStats(3.0 * arr + 5.0, aff)
    g_edge, g_in = s1.g(edge, radius_mm), s1.g(c, radius_mm)
    rel = []
    for p in (edge, c):
        for f in ("g", "r"):
            v1, v2 = getattr(s1, f)(p, radius_mm), getattr(s2, f)(p, radius_mm)
            rel.append(abs(v2 - v1) / max(abs(v1), 1e-12))
    a_ok = g_edge >= 2.0 * g_in
    b_ok = max(rel) < 0.01
    return {"G_edge": g_edge, "G_interior": g_in, "max_relative_change": float(max(rel)),
            "a_passed": bool(a_ok), "b_passed": bool(b_ok), "passed": bool(a_ok and b_ok)}
