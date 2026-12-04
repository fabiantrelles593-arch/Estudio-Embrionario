"""Eje de escala de medición (v0.4): la misma imagen, medida otra vez más gruesa.

Cada imagen se degrada ×2 y ×4 (promedio de bloques, como un detector de píxel
más grande) y se vuelve a segmentar y medir con el mismo segmentador. Lo que
cambia entre escalas es un indicio de que la medida nativa no ha convergido. Es
una transferencia de ideas conocidas: el Grid Convergence Index de la mecánica
de fluidos computacional (Roache 1994), la convergencia multimalla de los
estimadores digitales (Coeurjolly, Lachaud y Roussillon 2012) y, en estadística,
SIMEX (Cook y Stefanski 1994). Aquí solo se puede engrosar, no refinar, y eso
cambia la lógica: una deriva pequeña es NECESARIA pero no SUFICIENTE.

Límites que el código no oculta:
* Un rasgo que la imagen nativa ya perdió es invisible a todas las escalas.
* El promedio de bloques reduce el ruido y no reproduce la PSF de una
  adquisición real a menor resolución.
* Los números de Betti son discretos: no se extrapolan, solo se comprueba si
  coinciden entre escalas.

En bioimagen «5D» ya significa x, y, z, canal y tiempo (OME-NGFF). Este eje no
es eso: es una dimensión de la MEDICIÓN, no del espécimen.
"""
from __future__ import annotations

import math
import warnings

import numpy as np

from .segment import segment
from .topology import betti_numbers

DRIFT_CAP = 2.0      # tope de |ln(V_k / V_0)|; también el valor si el objeto desaparece
N_LEVELS = 2


def block_mean(image: np.ndarray) -> np.ndarray:
    """Promedio de bloques 2×2×2 (se recorta el borde si el tamaño es impar)."""
    nx, ny, nz = (s // 2 * 2 for s in image.shape)
    c = image[:nx, :ny, :nz]
    return c.reshape(nx // 2, 2, ny // 2, 2, nz // 2, 2).mean(axis=(1, 3, 5))


def pyramid_levels(image: np.ndarray, spacing, segmenter: str,
                   mask0: np.ndarray | None = None, n_levels: int = N_LEVELS) -> list[dict]:
    """Volumen y Betti a la escala nativa y a ×2, ×4 (mismo segmentador)."""
    sp = tuple(float(s) for s in spacing)
    img = np.asarray(image)
    levels = []
    for k in range(n_levels + 1):
        factor = 2**k
        sp_k = tuple(s * factor for s in sp)
        if k > 0:
            if min(img.shape) < 2:                   # ya no queda rejilla que promediar
                levels.append({"factor": factor, "spacing": sp_k, "volume": 0.0,
                               "betti": (0, 0, 0)})
                continue
            img = block_mean(img)
        if k == 0 and mask0 is not None:
            mask = np.asarray(mask0, dtype=bool)
        elif img.max() == img.min():                  # imagen constante: Otsu no está definido
            mask = np.zeros(img.shape, dtype=bool)
        else:
            with warnings.catch_warnings():           # Otsu avisa con rejillas de 3 vóxeles
                warnings.simplefilter("ignore", UserWarning)
                mask = segment(segmenter, img, sp_k)
        levels.append({"factor": factor, "spacing": sp_k,
                       "volume": float(mask.sum() * np.prod(sp_k)),
                       "betti": betti_numbers(mask, 26).as_tuple()})
    return levels


def _signed_drift(v0: float, vk: float) -> float:
    if v0 <= 0:
        return math.nan
    if vk <= 0:
        return -DRIFT_CAP
    return float(np.clip(math.log(vk / v0), -DRIFT_CAP, DRIFT_CAP))


def scale_observables(image: np.ndarray, spacing, segmenter: str,
                      mask0: np.ndarray | None = None) -> dict:
    """Deriva del volumen entre escalas (``dv*`` con signo, ``u_v*`` absoluta) y
    acuerdo del triple de Betti (``a*`` = 1.0 si coincide con la escala nativa)."""
    levels = pyramid_levels(image, spacing, segmenter, mask0=mask0)
    base = levels[0]
    out = {}
    for k in (1, 2):
        d = _signed_drift(base["volume"], levels[k]["volume"])
        out[f"dv{k}"] = d
        out[f"u_v{k}"] = abs(d) if math.isfinite(d) else math.nan
        out[f"a{k}"] = float(base["volume"] > 0 and levels[k]["betti"] == base["betti"])
    return out

def mask_scale_profile(mask: np.ndarray, spacing, factors=(1, 2, 4)) -> dict:
    """Eje de escala sobre una **máscara** (ADR-007): se engrosa con ``block_mean`` y umbral 0,5 y se mide a cada
    escala volumen, superficie (marching cubes) y Betti (26/6).

    Añadido el 1 dic 2026 para estudiar la estabilidad por estructura sin resegmentar. No sustituye a
    ``scale_observables``, que resegmenta la imagen y es lo que usaron los estudios anteriores.
    Deriva = |ln(M_k / M_1)|; NaN si una de las dos medidas es 0 (objeto perdido al engrosar).
    """
    from .measure import _area_mc
    sp = np.asarray(spacing, dtype=float)
    cur, k, rows = np.asarray(mask, dtype=np.float32), 1, []
    for target in factors:
        while k < target:
            if min(cur.shape) < 2:
                break
            cur, k = block_mean(cur), k * 2
        m = cur >= 0.5
        vol = float(m.sum() * np.prod(sp * k))
        area = float(_area_mc(m, tuple(sp * k))) if m.any() else 0.0
        b = betti_numbers(m, 26)
        rows.append({"k": k, "volumen_mm3": vol, "superficie_mm2": area, "betti_26_6": [b.b0, b.b1, b.b2]})
    v1, a1, b1 = rows[0]["volumen_mm3"], rows[0]["superficie_mm2"], rows[0]["betti_26_6"]
    drift = lambda x, y: abs(math.log(y / x)) if x > 0 and y > 0 else math.nan  # noqa: E731
    for r in rows:
        r["deriva_volumen"] = drift(v1, r["volumen_mm3"])
        r["deriva_superficie"] = drift(a1, r["superficie_mm2"])
        r["betti_igual_nativo"] = r["betti_26_6"] == b1
        r["b0_igual_nativo"] = r["betti_26_6"][0] == b1[0]
    return {"niveles": rows}
