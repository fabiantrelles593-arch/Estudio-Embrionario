"""H33 (línea A): ¿anticipa la deriva entre escalas el error de una máscara experta engrosada?

Preregistro: ``docs/h33/PREREGISTRO_H33_BORRADOR.md`` (aprobado el 7 dic 2026). Datos: máscaras manuales de la cápsula
nasal de Matula et al. 2021 (GigaDB 10.5524/100862, CC0), leídas corte a corte desde el tar sin extraerlo.

Definiciones (§3 del preregistro):

* engrosar ×k = fracción de unos en cada bloque k³ ≥ 0,5, que es lo mismo que aplicar ``scaleaxis.block_mean`` log₂k
  veces y umbral 0,5 (``mask_scale_profile``); aquí se hace por lonchas para no superar la memoria (G0-m);
* ventanas de 64 vóxeles nativos en una rejilla fija; entran las que tienen entre el 1 % y el 99 % de máscara;
* E = |ln(V_k₀/V_1)|; error alto si E > ln 1,10; D = |ln(V_2k₀/V_k₀)|; T = −d_mean a escala k₀ (en vóxeles de k₀);
* Betti (26, 6) dentro de la ventana a k = 1, k₀ y 2k₀;
* IC por bootstrap de especímenes (2000 réplicas, semilla 20261207).

Precisiones de implementación fijadas antes de medir (nota del 7 dic en §11 del preregistro): E = 2,0 si V_k₀ = 0;
D = 0 si V_k₀ = V_2k₀ = 0 (no queda nada que observar a esa escala); T = 0 si la ventana no tiene máscara a k₀.
"""
from __future__ import annotations

import io
import math
import re
import tarfile
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from .topology import betti_numbers

K0_PRIMARY, K0_SECONDARY = 2, 4
WINDOW = 64
FRAC_MIN, FRAC_MAX = 0.01, 0.99
HIGH_ERROR = math.log(1.10)
CAP = 2.0
N_BOOT = 2000
SEED = 20261207
MIN_PER_CLASS = 30           # G0-n
MIN_HEADS_PER_CLASS = 4      # G0-n
MIN_HEADS = 5                # G0-f, G0-i
IDENTICAL_MAX = 0.20         # G0-i
MEMORY_LIMIT_BYTES = int(2.5e9)
G1_AUC_MIN = 0.8
HEADS = ("E125", "E135", "E145", "E155", "E165", "E175", "E185")
# G0-f (7 dic, tras ``scan``): todas las pilas tienen un solo valor no nulo (1). El readme dice que las máscaras incluyen
# condensaciones mesenquimales en E12.5 y E13.5; con una sola etiqueta no se pueden separar del cartílago.
G0F_EXCLUDED = {h: "una sola etiqueta que junta condensaciones mesenquimales y cartílago (readme)" for h in ("E125", "E135")}

_NUM = re.compile(r"_(\d+)\.tif{1,2}$", re.IGNORECASE)


# --- lectura ----------------------------------------------------------------------------------------------------------

def read_voxel_mm(info_path) -> float:
    """``voxel size [mm] x a y b z c`` → a (exige isótropo)."""
    nums = [float(v) for v in re.findall(r"[xyz]\s+([0-9.]+)", Path(info_path).read_text(errors="replace"))]
    if len(nums) != 3 or max(nums) - min(nums) > 1e-12:
        raise ValueError(f"vóxel no isótropo o ilegible en {info_path}: {nums}")
    return nums[0]


def iter_slices(tar_path):
    """(número de corte, arreglo 2D) en el orden del archivo, sin extraer nada a disco."""
    import tifffile
    with tarfile.open(tar_path, "r:gz") as t:
        for m in t:
            if not m.isfile():
                continue
            hit = _NUM.search(m.name)
            if hit is None:
                continue
            data = t.extractfile(m).read()
            yield int(hit.group(1)), tifffile.imread(io.BytesIO(data))


def scan(tar_path) -> dict:
    """Primera pasada (G0-f): valores presentes, forma, caja de la máscara y cortes vacíos."""
    values: dict[int, int] = {}
    shape, lo, hi, idx, nonempty = None, None, None, [], 0
    for z, a in iter_slices(tar_path):
        idx.append(z)
        if shape is None:
            shape = a.shape
        elif a.shape != shape:
            raise ValueError(f"corte {z} con forma {a.shape} distinta de {shape}")
        u, c = np.unique(a, return_counts=True)
        for v, n in zip(u.tolist(), c.tolist()):
            values[v] = values.get(v, 0) + n
        nz = np.argwhere(a > 0)
        if len(nz):
            nonempty += 1
            p = np.array([z, *nz.min(axis=0)])
            q = np.array([z, *nz.max(axis=0)])
            lo = p if lo is None else np.minimum(lo, p)
            hi = q if hi is None else np.maximum(hi, q)
    idx.sort()
    return {"n_slices": len(idx), "first": idx[0], "last": idx[-1], "contiguous": idx == list(range(idx[0], idx[-1] + 1)),
            "slice_shape": list(shape), "values": {str(k): v for k, v in sorted(values.items())},
            "nonempty_slices": nonempty, "box_lo": None if lo is None else lo.tolist(),
            "box_hi": None if hi is None else hi.tolist()}


def crop_box(box_lo, box_hi, first: int, full_shape, window: int = WINDOW):
    """Caja (en índices del volumen, eje 0 = corte − first) ampliada a múltiplos de ``window`` y dentro del volumen
    si cabe; si no cabe, se rellena con ceros al cargar."""
    lo = np.array(box_lo) - np.array([first, 0, 0])
    hi = np.array(box_hi) - np.array([first, 0, 0]) + 1
    size = -(-(hi - lo) // window) * window
    start = lo - (size - (hi - lo)) // 2
    return start.astype(int), size.astype(int)


def load_crop(tar_path, first: int, start, size) -> np.ndarray:
    """Máscara booleana (valor > 0) recortada a [start, start + size); lo que cae fuera del volumen es 0."""
    out = np.zeros(tuple(size), dtype=bool)
    for z, a in iter_slices(tar_path):
        i = z - first - start[0]
        if not 0 <= i < size[0]:
            continue
        ys, xs = slice(max(start[1], 0), min(start[1] + size[1], a.shape[0])), \
            slice(max(start[2], 0), min(start[2] + size[2], a.shape[1]))
        out[i, ys.start - start[1]:ys.stop - start[1], xs.start - start[2]:xs.stop - start[2]] = a[ys, xs] > 0
    return out


# --- escala ------------------------------------------------------------------------------------------------------------

def coarsen(mask: np.ndarray, k: int) -> np.ndarray:
    """Engrosamiento ×k (fracción del bloque k³ ≥ 0,5), por lonchas de k planos. Las dimensiones deben ser múltiplo de k."""
    if k == 1:
        return np.asarray(mask, dtype=bool).copy()
    nx, ny, nz = mask.shape
    if nx % k or ny % k or nz % k:
        raise ValueError(f"forma {mask.shape} no divisible por {k}")
    out = np.empty((nx // k, ny // k, nz // k), dtype=bool)
    half = 0.5 * k ** 3
    for i in range(nx // k):
        slab = mask[i * k:(i + 1) * k].reshape(k, ny // k, k, nz // k, k)
        out[i] = slab.sum(axis=(0, 2, 4), dtype=np.int32) >= half
    return out


def identical_fraction(mask: np.ndarray) -> dict:
    """G0-i: fracción de cortes idénticos a su vecino, entre pares de cortes no vacíos, por eje."""
    out = {}
    for ax in range(3):
        m = np.moveaxis(mask, ax, 0)
        same = pairs = 0
        prev = m[0]
        for i in range(1, m.shape[0]):
            cur = m[i]
            if prev.any() and cur.any():
                pairs += 1
                same += bool(np.array_equal(prev, cur))
            prev = cur
        out[str(ax)] = same / pairs if pairs else math.nan
    return out


def interior_depth(mask: np.ndarray, block: int = 128, margin: int = 32) -> np.ndarray:
    """Distancia euclídea (en vóxeles) de cada vóxel de la máscara al fondo más cercano, igual que
    ``ndi.distance_transform_edt`` sobre el arreglo entero, pero por bloques con margen para no superar la memoria.

    En un bloque ampliado el fondo es un subconjunto del total, así que la distancia calculada nunca es menor que la
    verdadera; si no supera el margen, el fondo más cercano está dentro de la ampliación y el valor es exacto. Si en
    algún vóxel la supera, ese bloque se repite con el doble de margen.
    """
    m = np.asarray(mask, dtype=bool)
    out = np.zeros(m.shape, dtype=np.float32)
    for i0 in range(0, m.shape[0], block):
        for j0 in range(0, m.shape[1], block):
            for l0 in range(0, m.shape[2], block):
                core = (slice(i0, min(i0 + block, m.shape[0])), slice(j0, min(j0 + block, m.shape[1])),
                        slice(l0, min(l0 + block, m.shape[2])))
                if not m[core].any():
                    continue
                mg = margin
                while True:
                    ext = tuple(slice(max(s.start - mg, 0), min(s.stop + mg, n)) for s, n in zip(core, m.shape))
                    sub = m[ext]
                    full = all(e.start == 0 and e.stop == n for e, n in zip(ext, m.shape))
                    d = ndi.distance_transform_edt(sub) if (~sub).any() else np.full(sub.shape, np.inf)
                    inner = d[tuple(slice(s.start - e.start, s.stop - e.start) for s, e in zip(core, ext))]
                    if full or (np.isfinite(inner).all() and inner.max() <= mg):
                        break
                    mg *= 2
                out[core] = inner
    return out


def _log_ratio(a: float, b: float) -> float:
    """|ln(a/b)| con tope; ``nan`` si b es 0."""
    if b <= 0:
        return math.nan
    if a <= 0:
        return CAP
    return min(abs(math.log(a / b)), CAP)


def window_rows(native: np.ndarray, voxel: float, head: str, k0s=(K0_PRIMARY, K0_SECONDARY),
                window: int = WINDOW) -> list[dict]:
    """Una fila por ventana con frontera y por k₀: E, D, T y los tres triples de Betti."""
    levels = {1: native}
    for k in sorted({k for k0 in k0s for k in (k0, 2 * k0)}):
        levels[k] = coarsen(native, k)
    depth = {}
    for k0 in k0s:
        c = levels[k0]
        depth[k0] = (interior_depth(c) - 0.5) * c if c.any() else np.zeros(c.shape, np.float32)
    rows = []
    n = [s // window for s in native.shape]
    for i in range(n[0]):
        for j in range(n[1]):
            for l in range(n[2]):
                w = native[i * window:(i + 1) * window, j * window:(j + 1) * window, l * window:(l + 1) * window]
                frac = float(w.mean())
                if not FRAC_MIN <= frac <= FRAC_MAX:
                    continue
                v1 = float(w.sum()) * voxel ** 3
                b1 = betti_numbers(w, 26).as_tuple()
                for k0 in k0s:
                    def sub(k):
                        s = window // k
                        return levels[k][i * s:(i + 1) * s, j * s:(j + 1) * s, l * s:(l + 1) * s]
                    wk, w2 = sub(k0), sub(2 * k0)
                    vk = float(wk.sum()) * (k0 * voxel) ** 3
                    v2 = float(w2.sum()) * (2 * k0 * voxel) ** 3
                    e = CAP if vk <= 0 else min(abs(math.log(vk / v1)), CAP)
                    d = 0.0 if vk <= 0 and v2 <= 0 else (CAP if vk <= 0 else _log_ratio(v2, vk))
                    s = window // k0
                    dw = depth[k0][i * s:(i + 1) * s, j * s:(j + 1) * s, l * s:(l + 1) * s]
                    t = -float(dw[wk].mean()) if wk.any() else 0.0
                    bk, b2 = betti_numbers(wk, 26).as_tuple(), betti_numbers(w2, 26).as_tuple()
                    rows.append({"head": head, "k0": k0, "window": [i, j, l], "frac": frac, "E": e, "high": e > HIGH_ERROR,
                                 "D": d, "T": t, "betti_1": list(b1), "betti_k0": list(bk), "betti_2k0": list(b2),
                                 "agree_native": bk == b1, "agree_coarse": bk == b2})
    return rows


# --- estadística -------------------------------------------------------------------------------------------------------

def auc(score, label) -> float:
    """AUC de Mann–Whitney (empates = 1/2); ``nan`` si falta una de las dos clases."""
    s = np.asarray(score, float)
    y = np.asarray(label, bool)
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return math.nan
    ranks = _rankdata(np.concatenate([pos, neg]))
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def _rankdata(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x), float)
    xs = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def ppv_gain(agree_coarse, agree_native) -> float:
    """P(coincide con el nativo | coincide entre k₀ y 2k₀) − P(coincide con el nativo)."""
    c = np.asarray(agree_coarse, bool)
    a = np.asarray(agree_native, bool)
    if len(a) == 0 or not c.any():
        return math.nan
    return float(a[c].mean() - a.mean())


def statistics(rows: list[dict], k0: int) -> dict:
    """H33a, H33b y H33c con IC por bootstrap de especímenes."""
    rs = [r for r in rows if r["k0"] == k0]
    heads = sorted({r["head"] for r in rs})
    by = {h: [r for r in rs if r["head"] == h] for h in heads}

    def stats(sel):
        y = [r["high"] for r in sel]
        a_d = auc([r["D"] for r in sel], y)
        a_t = auc([r["T"] for r in sel], y)
        return a_d, a_t, a_d - a_t, ppv_gain([r["agree_coarse"] for r in sel], [r["agree_native"] for r in sel])

    point = stats(rs)
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(len(heads), size=len(heads), replace=True)
        boots.append(stats([r for p in pick for r in by[heads[p]]]))
    b = np.array(boots, float)

    def ci(col):
        v = b[:, col][np.isfinite(b[:, col])]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [math.nan, math.nan]

    names = ("auc_D", "auc_T", "auc_D_minus_T", "ppv_gain")
    out = {n: {"value": point[i], "ci95": ci(i)} for i, n in enumerate(names)}
    out["n_windows"] = len(rs)
    out["n_high"] = int(sum(r["high"] for r in rs))
    out["heads"] = heads
    out["verdicts"] = {"H33a": out["auc_D"]["ci95"][0] > 0.5, "H33b": out["auc_D_minus_T"]["ci95"][0] > 0,
                       "H33c": out["ppv_gain"]["ci95"][0] > 0}
    return out


def gate_counts(rows: list[dict], k0: int) -> dict:
    """G0-n: ventanas de error alto y bajo y en cuántas cabezas hay de cada una (sin mirar D ni T)."""
    rs = [r for r in rows if r["k0"] == k0]
    hi = [r for r in rs if r["high"]]
    lo = [r for r in rs if not r["high"]]
    h_hi, h_lo = len({r["head"] for r in hi}), len({r["head"] for r in lo})
    return {"k0": k0, "high": len(hi), "low": len(lo), "heads_high": h_hi, "heads_low": h_lo,
            "passed": len(hi) >= MIN_PER_CLASS and len(lo) >= MIN_PER_CLASS
            and h_hi >= MIN_HEADS_PER_CLASS and h_lo >= MIN_HEADS_PER_CLASS}


# --- G1: control sintético ---------------------------------------------------------------------------------------------

def phantom_slabs(seed: int = 0, n_side: int = 4, window: int = WINDOW) -> np.ndarray:
    """Rejilla de ventanas, cada una con una lámina inclinada de grosor conocido (1–12 vóxeles) y posición al azar."""
    rng = np.random.default_rng(seed)
    out = np.zeros((window * n_side,) * 3, dtype=bool)
    g = np.indices((window,) * 3).astype(np.float32)
    for i in range(n_side):
        for j in range(n_side):
            for l in range(n_side):
                t = rng.uniform(1.0, 12.0)
                nrm = rng.normal(size=3)
                nrm /= np.linalg.norm(nrm)
                c = window / 2 + rng.uniform(-4, 4)
                dist = nrm[0] * (g[0] - c) + nrm[1] * (g[1] - c) + nrm[2] * (g[2] - c)
                out[i * window:(i + 1) * window, j * window:(j + 1) * window, l * window:(l + 1) * window] = \
                    np.abs(dist) <= t / 2
    return out


def gate_phantom(seed: int = 0) -> dict:
    rows = window_rows(phantom_slabs(seed), 1.0, "fantoma", k0s=(K0_PRIMARY,))
    a = auc([r["D"] for r in rows], [r["high"] for r in rows])
    return {"auc_D": a, "n": len(rows), "n_high": int(sum(r["high"] for r in rows)), "passed": a >= G1_AUC_MIN}
