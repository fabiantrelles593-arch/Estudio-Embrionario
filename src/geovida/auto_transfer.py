"""MT-E (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS.md): transferencia automática de los landmarks 17–22
entre los dos atlas por registro de imagen, con control positivo sintético (G1-s) y referencias apartadas (G1-r).

Reutiliza sin cambios ``atlas_effect`` (registro de cabeza, afín de landmarks, transferencia) y
``manual_landmarks`` (sustitución de filas, q, r). Lo nuevo es la inicialización que no lee los landmarks objetivo
ni las referencias, la deformación sintética de G1-s y las puertas y veredictos de MT-E. Solo datos animales
publicados (MusMorph/IMPC, CC BY 4.0).
"""
from __future__ import annotations

import math

import numpy as np

from geovida import atlas_anchor as aa
from geovida import atlas_effect as ae
from geovida import manual_landmarks as ml

TARGETS = ml.TARGETS                      # 17–22
REFERENCES = (10, 15, 9, 8)               # las de MT-D (§3.1 de su preregistro), apartadas de la inicialización
SEED_BASE = 20261205
N_SEEDS = 5
SEEDS = tuple(SEED_BASE + k for k in range(N_SEEDS))
MESHES = (None, 4, 8)                     # C1 afín, C2 B-spline 4³, C3 B-spline 8³ (MT-A v3)
CANDIDATES = {None: "C1", 4: "C2", 8: "C3"}
DIRECTIONS = (("E15.5", "E18.5"), ("E18.5", "E15.5"))   # (fija, móvil): se transfieren los landmarks de la fija
REF_FACTOR = 0.5                          # G1-r: mediana ≤ 0,5 · mediana de |aᵢ| en 17–22
STAGES = aa.STAGES


def direction_key(fixed: str, moving: str) -> str:
    return f"{fixed}->{moving}"


def init_rows(refs, pool: int = ml.REFERENCE_POOL) -> list[int]:
    """§3.2: los landmarks 1–16 menos las referencias (12 si hay 4)."""
    r = {int(i) for i in refs}
    return [i for i in range(1, pool + 1) if i not in r]


def initial_affine(fixed22: np.ndarray, moving22: np.ndarray, refs) -> np.ndarray:
    """Afín 4 × 4 fija → móvil por mínimos cuadrados sobre ``init_rows``; no lee 17–22 ni las referencias."""
    rows = [i - 1 for i in init_rows(refs)]
    return ae.landmark_affine(np.asarray(fixed22, float)[rows], np.asarray(moving22, float)[rows])


def apply_affine(m: np.ndarray, pts: np.ndarray) -> np.ndarray:
    m = np.asarray(m, float)
    return np.asarray(pts, float) @ m[:3, :3].T + m[:3, 3]


def synthetic_vectors(own22: np.ndarray, other22: np.ndarray, refs) -> np.ndarray:
    """G1-s: vᵢ (6, 3) en mm del atlas propio. Los landmarks 17–22 del otro atlas, llevados al marco del propio con la
    afín del §3.2 (otro → propio), menos los del propio."""
    to_own = initial_affine(other22, own22, refs)
    t = [i - 1 for i in TARGETS]
    return apply_affine(to_own, np.asarray(other22, float)[t]) - np.asarray(own22, float)[t]


def _tps_field(src: np.ndarray, disp: np.ndarray, grid: np.ndarray) -> np.ndarray:
    from scipy.interpolate import RBFInterpolator
    f = RBFInterpolator(np.asarray(src, float), np.asarray(disp, float), kernel="thin_plate_spline", degree=1)
    out = np.empty((len(grid), 3))
    for s in range(0, len(grid), 200_000):
        out[s:s + 200_000] = f(grid[s:s + 200_000])
    return out


def synthetic_moving(arr: np.ndarray, affine, own22: np.ndarray, v: np.ndarray) -> dict:
    """Imagen móvil de G1-s. Se busca Φ (fija → móvil) con Φ(Mᵢ) = Mᵢ + vᵢ en 17–22 y Φ = identidad en los otros 16
    landmarks y en las 8 esquinas del volumen. La móvil es la fija remuestreada con W = Φ⁻¹, una spline de placa
    delgada que lleva Mᵢ + vᵢ → Mᵢ: móvil(x) = fija(W(x)). Devuelve la imagen de SimpleITK, el campo y el mínimo del
    determinante jacobiano de W (descriptivo: > 0 si no hay pliegues)."""
    sitk = ae._sitk()
    arr = np.asarray(arr, np.float32)
    a = np.asarray(affine, float)
    own22 = np.asarray(own22, float)
    t = [i - 1 for i in TARGETS]
    others = [i for i in range(len(own22)) if i not in t]
    shape = arr.shape
    corners = np.array([[i, j, k] for i in (0, shape[0] - 1) for j in (0, shape[1] - 1) for k in (0, shape[2] - 1)],
                       float) @ a[:3, :3].T + a[:3, 3]
    src = np.vstack([own22[t] + v, own22[others], corners])
    disp = np.vstack([-np.asarray(v, float), np.zeros((len(others) + 8, 3))])
    grid = ae._voxel_centres_world(shape, a)
    w = _tps_field(src, disp, grid).reshape(*shape, 3)
    jac = jacobian_min(w, a)
    img = ae.to_sitk(arr, a)
    # ITK espera el campo en el orden de su rejilla (z, y, x) = NumPy (i, j, k): el mismo orden que to_sitk.
    field = sitk.GetImageFromArray(np.ascontiguousarray(w, dtype=np.float64), isVector=True)
    field.CopyInformation(img)
    tx = sitk.DisplacementFieldTransform(field)
    moving = sitk.Resample(img, img, tx, sitk.sitkLinear, 0.0, sitk.sitkFloat32)
    return {"image": moving, "fixed": img, "jacobian_min": jac, "transform": tx}


def jacobian_min(w: np.ndarray, affine) -> float:
    """Mínimo de det(I + ∂w/∂x) en la rejilla (derivadas centrales en mm del mundo)."""
    a = np.asarray(affine, float)
    inv = np.linalg.inv(a[:3, :3])                 # ∂índice/∂x
    g = np.stack([np.stack(np.gradient(w[..., c], axis=(0, 1, 2)), axis=-1) for c in range(3)], axis=-2)
    j = g @ inv + np.eye(3)                        # (…, componente, x)
    return float(np.linalg.det(j).min())


def q_synthetic(transferred: np.ndarray, own_targets: np.ndarray, v: np.ndarray) -> float:
    """q_sim = Σᵢ⟨T(Mᵢ) − Mᵢ, vᵢ⟩ / Σᵢ|vᵢ|² sobre 17–22."""
    u = np.asarray(transferred, float) - np.asarray(own_targets, float)
    v = np.asarray(v, float)
    return float((u * v).sum() / (v * v).sum())


def gate_synthetic(qsim: dict) -> dict:
    """G1-s por candidato: mediana de las semillas de q_sim en [0,75; 1,25] en los dos atlas.
    ``qsim[candidato][atlas]`` = lista de q_sim (una por semilla; NaN si el registro falló)."""
    out = {}
    for cand, by_atlas in qsim.items():
        meds = {st: float(np.median(v)) if np.all(np.isfinite(v)) else math.nan for st, v in by_atlas.items()}
        ok = all(math.isfinite(m) and ml.Q_LOW <= m <= ml.Q_HIGH for m in meds.values())
        out[cand] = {"median_q_sim": meds, "values": by_atlas, "passed": bool(ok)}
    return {"gate": "G1-s", "items": out, "passed": any(v["passed"] for v in out.values())}


def tangent_ref_error(atlas22: dict, stage: str, refs, transferred_refs: np.ndarray, mean: np.ndarray) -> np.ndarray:
    """Error de las referencias transferidas al atlas ``stage``, en el espacio tangente de MT-C: el atlas con sus filas
    de referencia sustituidas, menos el original, en esas filas (un valor por referencia)."""
    t0 = aa.project_to_tangent(atlas22[stage], mean).reshape(-1, 3)
    t1 = aa.project_to_tangent(ml.replace_rows(atlas22[stage], refs, transferred_refs), mean).reshape(-1, 3)
    r = [int(i) - 1 for i in refs]
    return np.linalg.norm(t1[r] - t0[r], axis=1)


def target_norms(a: np.ndarray) -> np.ndarray:
    return np.linalg.norm(np.asarray(a, float).reshape(-1, 3)[[i - 1 for i in TARGETS]], axis=1)


def gate_references(ref_err: dict, a: np.ndarray) -> dict:
    """G1-r por candidato. ``ref_err[candidato][dirección]`` = lista (una por semilla) de la mediana de las 4
    referencias. Pasa si la mediana de las semillas ≤ 0,5 · mediana |aᵢ| (17–22) en los dos sentidos."""
    limit = REF_FACTOR * float(np.median(target_norms(a)))
    out = {}
    for cand, by_dir in ref_err.items():
        meds = {k: float(np.median(v)) if np.all(np.isfinite(v)) else math.inf for k, v in by_dir.items()}
        out[cand] = {"median_over_seeds": meds, "values": by_dir,
                     "passed": bool(all(m <= limit for m in meds.values()))}
    return {"gate": "G1-r", "limit": limit, "items": out, "passed": any(v["passed"] for v in out.values())}


def select_candidate(g_s: dict, g_r: dict) -> dict:
    """Entre los candidatos que pasan G1-s y G1-r, el de menor mediana de los 10 errores (5 semillas × 2 sentidos)
    de las referencias. No usa q."""
    apt = [c for c in g_r["items"] if g_r["items"][c]["passed"] and g_s["items"].get(c, {}).get("passed")]
    if not apt:
        return {"gate": "Selección", "apt": [], "chosen": None, "passed": False}
    score = {c: float(np.median([x for v in g_r["items"][c]["values"].values() for x in v])) for c in apt}
    chosen = min(apt, key=lambda c: (score[c], c))
    return {"gate": "Selección", "apt": apt, "score": score, "chosen": chosen, "passed": True}


def transferred_difference(atlas22: dict, fixed: str, transferred_targets: np.ndarray, mean: np.ndarray) -> np.ndarray:
    """**a**ᵃᵘᵗ: en el atlas móvil (el que no es ``fixed``) se sustituyen 17–22 por los puntos transferidos."""
    moving = [s for s in STAGES if s != fixed][0]
    t = [i - 1 for i in TARGETS]
    pts = {fixed: np.asarray(atlas22[fixed], float)[t], moving: np.asarray(transferred_targets, float)}
    return ml.manual_atlas_difference(atlas22, pts, mean)


def verdicts(qs, rs) -> dict:
    """§5: MT-E1 sobre los 10 q (todos en [0,75; 1,25] → reproducida; todos ≤ 0,50 → no reproducida) y MT-E2 sobre
    los 10 r (criterio de MT-B1 con el mínimo y el máximo)."""
    qs, rs = np.asarray(qs, float), np.asarray(rs, float)
    if len(qs) == 0 or not np.all(np.isfinite(qs)):
        e1 = "no evaluable"
    else:
        e1 = ml.verdict_mtd1(float(qs.min()), float(qs.max()))
    e2 = "no evaluable" if len(rs) == 0 or not np.all(np.isfinite(rs)) else aa.verdict_mtb1(float(rs.min()),
                                                                                              float(rs.max()))
    return {"MT-E1": e1, "MT-E2": e2}
