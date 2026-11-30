"""Comprobación del **contenido** imagen–máscara: ¿la máscara cae sobre la anatomía de su imagen? (paso E3).

``geovida.calibcheck`` compara las cabeceras. Este módulo mira el contenido, porque una máscara puede estar desplazada
o girada respecto a su imagen con cabeceras idénticas. Así eran los desajustes D3 y D5 de P3 (MusMorph): hasta unos
24 vóxeles y giros de unos 4°. Allí se midieron contra otro segmentador (MEMOS). Aquí se miden **contra la propia
imagen**, sin segmentador de referencia.

Criterio
--------
Para cada traslación entera ``t`` de la máscara de etiquetas se calcula la **varianza de la intensidad dentro de cada
clase** (cada etiqueta y el fondo), sumada sobre las clases. Una máscara bien colocada separa tejidos de intensidad
distinta, así que esa suma es mínima en la traslación que la alinea con la imagen. Es el criterio de Otsu aplicado
a un registro por traslación. Con transformadas de Fourier cuesta dos correlaciones por etiqueta.

* Búsqueda gruesa en una rejilla reducida (``coarse``), con traslaciones de hasta ``max_shift`` vóxeles nativos.
* Refinamiento exhaustivo de ±``refine`` vóxeles en una rejilla más fina (``fine``).
* ``t`` se expresa en vóxeles nativos y en mm, con el convenio de ``np.roll``: ``np.roll(mascara, t)`` alinea la
  máscara con la imagen, el mismo que ``best_translation`` en ``scripts/p3_memos.py``.

Límites
-------
* Solo traslaciones: un giro aparece como una traslación media y una reducción de varianza menor.
* Mide alineamiento con la intensidad, no corrección anatómica: si dos tejidos vecinos tienen la misma intensidad,
  el criterio no distingue entre ellos.
* La resolución de la traslación es la de la rejilla fina (``fine`` vóxeles nativos).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .calibcheck import Issue

CONTENT_OFFSET = "contenido_desplazado"
THRESHOLD_VOX = 4.0        # convención de D5 de P3: el doble del refinamiento de ±2 vóxeles de D3


# --- Lectura reducida (los volúmenes de micro-TC no caben enteros en memoria) ----------------------------------

def _blocks(arr: np.ndarray, f: int) -> np.ndarray:
    s = [d // f * f for d in arr.shape]
    a = arr[: s[0], : s[1], : s[2]].astype(np.float32, copy=False)
    return a.reshape(s[0] // f, f, s[1] // f, f, s[2] // f, f).mean(axis=(1, 3, 5), dtype=np.float32)


def read_reduced(path, factor: int, labels: bool = False) -> tuple[np.ndarray, tuple[float, float, float]]:
    """Volumen reducido ``factor`` veces por eje, leído por losas. Intensidades: media de bloques. Etiquetas:
    el vóxel de la esquina de cada bloque, redondeado (vecino más cercano, sin mezclar etiquetas).
    """
    from .minc import MINC_SUFFIXES, minc_header, minc_slabs
    if str(path).lower().endswith(MINC_SUFFIXES):
        shape, affine, _ = minc_header(path)
        spacing = tuple(float(v) for v in np.linalg.norm(np.asarray(affine)[:3, :3], axis=0))
        slabs = minc_slabs(path, factor * max(1, 32 // factor))
    else:
        import nibabel as nib
        im = nib.load(str(path))
        shape = im.shape[:3]
        spacing = tuple(float(z) for z in im.header.get_zooms()[:3])
        step = factor * max(1, 32 // factor)
        slabs = ((i0, np.asarray(im.dataobj[i0:min(i0 + step, shape[0])], dtype=np.float32))
                 for i0 in range(0, shape[0], step))
    parts = []
    for _, slab in slabs:
        n = slab.shape[0] // factor * factor
        if n == 0:
            continue
        slab = slab[:n]
        if labels:
            parts.append(np.rint(slab[::factor, ::factor, ::factor][:, : shape[1] // factor, : shape[2] // factor])
                         .astype(np.int32))
        else:
            parts.append(_blocks(slab, factor))
    return np.concatenate(parts, axis=0), tuple(s * factor for s in spacing)


# --- Criterio ------------------------------------------------------------------------------------------------

def _xcorr(a_fft: np.ndarray, b: np.ndarray, shape) -> np.ndarray:
    """c[t] = Σ_x a[x] · b[x − t]  (= Σ a · roll(b, t)), con circularidad."""
    return np.fft.irfftn(a_fft * np.conj(np.fft.rfftn(b)), s=shape, axes=(0, 1, 2))


def within_class_cost(image: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """Suma de varianzas dentro de clase (sin normalizar) para **todas** las traslaciones circulares de ``labels``.

    ``cost[t] = Σ_clases [S2_c(t) − S1_c(t)² / n_c]``, con ``S1_c(t) = Σ I · 1[roll(labels, t) = c]`` y
    ``S2_c`` igual con I². El fondo (etiqueta 0) se obtiene por diferencia, sin correlación propia.
    """
    img = np.asarray(image, np.float64)
    img = (img - img.mean()) / (img.std() or 1.0)
    shape = img.shape
    f1, f2 = np.fft.rfftn(img), np.fft.rfftn(img ** 2)
    tot1, tot2, ntot = float(img.sum()), float((img ** 2).sum()), img.size
    cost = np.zeros(shape)
    s1_fg = np.zeros(shape)
    s2_fg = np.zeros(shape)
    n_fg = 0
    for c in np.unique(labels):
        if c == 0:
            continue
        m = (labels == c).astype(np.float64)
        n = float(m.sum())
        s1, s2 = _xcorr(f1, m, shape), _xcorr(f2, m, shape)
        cost += s2 - s1 ** 2 / n
        s1_fg += s1
        s2_fg += s2
        n_fg += n
    n_bg = ntot - n_fg
    if n_bg > 0:
        cost += (tot2 - s2_fg) - (tot1 - s1_fg) ** 2 / n_bg
    return cost


def _cost_at(img: np.ndarray, codes: np.ndarray, t) -> float:
    """Varianza dentro de clase (sin normalizar) con ``codes`` (enteros 0..K−1) desplazados ``t``."""
    lab = np.roll(codes, tuple(int(v) for v in t), (0, 1, 2)).ravel()
    x = img.ravel()
    n = np.bincount(lab)
    s1 = np.bincount(lab, weights=x)
    s2 = np.bincount(lab, weights=x * x)
    keep = n > 0
    return float((s2[keep] - s1[keep] ** 2 / n[keep]).sum())


def best_offset(image: np.ndarray, labels: np.ndarray, max_shift: int | None = None) -> tuple[tuple[int, ...], dict]:
    """Traslación entera de ``labels`` que minimiza la varianza dentro de clase, en la rejilla dada."""
    cost = within_class_cost(image, labels)
    shape = np.array(cost.shape)
    if max_shift is not None:   # solo |t_i| ≤ max_shift en cada eje
        idx = np.indices(cost.shape)
        signed = np.where(idx > (shape // 2)[:, None, None, None], idx - shape[:, None, None, None], idx)
        cost = np.where(np.all(np.abs(signed) <= max_shift, axis=0), cost, np.inf)
    k = np.array(np.unravel_index(int(np.argmin(cost)), cost.shape))
    t = tuple(int(v) for v in np.where(k > shape // 2, k - shape, k))
    c0 = float(cost[0, 0, 0])
    return t, {"cost_zero": c0, "cost_best": float(cost[tuple(k)])}


def check_content(image_path, mask_path, *, coarse: int = 4, fine: int = 2, max_shift: int = 48,
                  refine: int = 2, threshold_vox: float = THRESHOLD_VOX) -> dict:
    """Desplazamiento del contenido de la máscara respecto a su imagen.

    1. Búsqueda gruesa a 1/``coarse`` con traslaciones de hasta ``max_shift`` vóxeles nativos por eje.
    2. Refinamiento a 1/``fine`` en ±``refine`` vóxeles de esa rejilla alrededor del grueso.
    Devuelve la traslación en vóxeles nativos y en mm, la reducción relativa de la varianza dentro de clase y,
    si la norma supera ``threshold_vox``, un ``Issue`` con código ``CONTENT_OFFSET``.
    """
    img_c, sp_c = read_reduced(image_path, coarse)
    lab_c, _ = read_reduced(mask_path, coarse, labels=True)
    n = [min(a, b) for a, b in zip(img_c.shape, lab_c.shape)]
    img_c, lab_c = img_c[: n[0], : n[1], : n[2]], lab_c[: n[0], : n[1], : n[2]]
    t_c, info_c = best_offset(img_c, lab_c, max_shift=max_shift // coarse)
    del img_c, lab_c
    img_f, sp_f = read_reduced(image_path, fine)
    lab_f, _ = read_reduced(mask_path, fine, labels=True)
    n = [min(a, b) for a, b in zip(img_f.shape, lab_f.shape)]
    img_f, lab_f = img_f[: n[0], : n[1], : n[2]], lab_f[: n[0], : n[1], : n[2]]
    img_f = (img_f - img_f.mean()) / (img_f.std() or 1.0)
    lab_f = np.unique(lab_f, return_inverse=True)[1].reshape(lab_f.shape).astype(np.int32)
    center = [round(v * coarse / fine) for v in t_c]
    r = range(-refine, refine + 1)
    best = (math.inf, tuple(center))
    for dz in r:
        for dy in r:
            for dx in r:
                t = (center[0] + dz, center[1] + dy, center[2] + dx)
                c = _cost_at(img_f, lab_f, t)
                if c < best[0]:
                    best = (c, t)
    c_zero = _cost_at(img_f, lab_f, (0, 0, 0))
    t_native = [int(v * fine) for v in best[1]]
    spacing = [s / fine for s in sp_f]
    norm = float(np.linalg.norm(t_native))
    out = {
        "image": Path(str(image_path)).name, "mask": Path(str(mask_path)).name,
        "offset_vox": t_native, "offset_mm": [round(v * s, 4) for v, s in zip(t_native, spacing)],
        "offset_norm_vox": round(norm, 2), "offset_norm_mm": round(float(np.linalg.norm(
            [v * s for v, s in zip(t_native, spacing)])), 4),
        "cost_reduction": round(1 - best[0] / c_zero, 4) if c_zero > 0 else 0.0,
        "coarse_offset_vox": [int(v * coarse) for v in t_c], "grid": {"coarse": coarse, "fine": fine},
        "threshold_vox": threshold_vox, "flagged": bool(norm > threshold_vox),
    }
    return out


def issues_from(result: dict) -> list[Issue]:
    """``Issue`` de ``calibcheck`` para el registro de incidencias (``calibcheck.gate``)."""
    if not result.get("flagged"):
        return []
    return [Issue("integración", "error",
                  f"contenido de la máscara desplazado {result['offset_norm_vox']} vóxeles "
                  f"({result['offset_norm_mm']} mm) respecto a la imagen",
                  {"offset_vox": result["offset_vox"], "cost_reduction": result["cost_reduction"]}, CONTENT_OFFSET)]
