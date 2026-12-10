"""Contraste numérico de geovida con implementaciones independientes (P1, comparación de herramientas, 29 nov 2026).

Criterios fijados ANTES de ejecutar (docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md §4):

C1. Procrustes. Para pares de configuraciones aleatorias SIN reflexión óptima, la distancia completa de geovida al
    cuadrado (d_F² = sin² ρ) coincide con la «disparity» de ``scipy.spatial.procrustes`` con |dif| < 1e-10.
    En pares donde la mejor superposición es una reflexión, scipy (que admite reflexiones) da una disparidad MENOR
    o igual que geovida (que las excluye); se cuenta cuántos casos hay, no es un fallo.
C2. Característica de Euler. Para máscaras 3D aleatorias, χ de ``geovida.topology.betti_numbers`` es idéntico al χ
    calculado aquí contando celdas de un complejo cúbico, sin scikit-image:
      - conectividad 26: unión de cubos cerrados (una celda está si algún vóxel que la contiene está);
      - conectividad 6: complejo de vóxeles como vértices (una celda está si todos sus vóxeles están).
    Cero discrepancias en todas las máscaras.

Solo usa dependencias ya instaladas (NumPy, SciPy). Ejecutar desde la raíz del repositorio:
    python scripts/contraste_herramientas.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.spatial import procrustes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from geovida import landmarks as lm  # noqa: E402
from geovida.topology import betti_numbers  # noqa: E402

SEED = 20261129


# ------------------------------------------------------------------ C1
def c1(n_pairs: int = 2000) -> dict:
    rng = np.random.default_rng(SEED)
    max_dif, n_same, n_reflex, reflex_ok = 0.0, 0, 0, True
    for _ in range(n_pairs):
        k, m = int(rng.integers(4, 30)), int(rng.choice([2, 3]))
        a = rng.normal(size=(k, m))
        b = a + rng.normal(scale=float(rng.uniform(0.01, 1.0)), size=(k, m))
        if rng.random() < 0.25:                      # a veces, una copia en espejo con ruido
            b[:, 0] *= -1
        g = lm.procrustes_distances(a, b)["full"] ** 2
        _, _, disp = procrustes(a, b)
        za, zb = lm.preshape(a), lm.preshape(b)
        u, _, vt = np.linalg.svd(zb.T @ za)
        if np.linalg.det(u @ vt) < 0:                # la superposición óptima sin restricción es una reflexión
            n_reflex += 1
            reflex_ok &= disp <= g + 1e-12
        else:
            n_same += 1
            max_dif = max(max_dif, abs(g - disp))
    return {"pares": n_pairs, "sin_reflexion": n_same, "max_dif": float(max_dif),
            "con_reflexion": n_reflex, "scipy_menor_o_igual": bool(reflex_ok),
            "cumple": bool(max_dif < 1e-10 and reflex_ok)}


# ------------------------------------------------------------------ C2
# Rejilla doble: la celda en la posición p tiene dimensión igual al número de coordenadas impares de p.
_BOX = np.ones((3, 3, 3), bool)


def _signed_count(cells: np.ndarray) -> int:
    idx = np.zeros(cells.shape, int)
    for ax in range(3):
        idx = idx + (np.arange(cells.shape[ax]) % 2).reshape([-1 if a == ax else 1 for a in range(3)])
    return int(np.where(cells, (-1) ** idx, 0).sum())


def _chi_closed_cubes(fg: np.ndarray) -> int:
    """χ de la unión de cubos unidad cerrados de los vóxeles (conectividad 26 del primer plano).

    Vóxel (i, j, k) → posición (2i+1, 2j+1, 2k+1); una celda está si la contiene algún cubo, es decir, si hay un
    vóxel a distancia de Chebyshev ≤ 1 en la rejilla doble.
    """
    from scipy import ndimage as ndi
    g = np.zeros(tuple(2 * s + 1 for s in fg.shape), bool)
    g[1::2, 1::2, 1::2] = fg
    return _signed_count(ndi.binary_dilation(g, structure=_BOX))


def _chi_voxel_complex(fg: np.ndarray) -> int:
    """χ del complejo con los vóxeles como vértices (conectividad 6): una celda está si todos sus vóxeles están.

    Vóxel (i, j, k) → posición (2i, 2j, 2k); las posiciones que no son vértices son neutras (True) en la erosión.
    """
    from scipy import ndimage as ndi
    g = np.ones(tuple(2 * s - 1 for s in fg.shape), bool)
    g[::2, ::2, ::2] = fg
    return _signed_count(ndi.binary_erosion(g, structure=_BOX, border_value=1))


def c2(n_masks: int = 600) -> dict:
    rng = np.random.default_rng(SEED + 1)
    bad = {6: 0, 26: 0}
    for _ in range(n_masks):
        shape = tuple(int(s) for s in rng.integers(3, 14, size=3))
        fg = rng.random(shape) < float(rng.uniform(0.1, 0.9))
        if rng.random() < 0.3:                       # suavizar a veces para obtener túneles y cavidades grandes
            from scipy import ndimage as ndi
            fg = ndi.binary_opening(fg)
        bad[26] += betti_numbers(fg, 26).chi != _chi_closed_cubes(fg)
        bad[6] += betti_numbers(fg, 6).chi != _chi_voxel_complex(fg)
    # casos construidos: toro sólido (χ = 0) y esfera hueca (χ = 2) en ambas conectividades
    torus = np.zeros((7, 7, 3), bool); torus[1:6, 1:6, 1] = True; torus[3, 3, 1] = False
    shell = np.ones((5, 5, 5), bool); shell[2, 2, 2] = False
    known = {"toro": (torus, 0), "esfera_hueca": (shell, 2)}
    known_ok = all(_chi_closed_cubes(m) == x and _chi_voxel_complex(m) == x and betti_numbers(m, 26).chi == x
                   and betti_numbers(m, 6).chi == x for m, x in known.values())
    return {"mascaras": n_masks, "discrepancias_26": int(bad[26]), "discrepancias_6": int(bad[6]),
            "casos_conocidos_ok": bool(known_ok), "cumple": bool(bad[26] == 0 and bad[6] == 0 and known_ok)}


if __name__ == "__main__":
    import scipy
    r1, r2 = c1(), c2()
    print(f"numpy {np.__version__}, scipy {scipy.__version__}, semilla {SEED}")
    print("C1 Procrustes:", r1)
    print("C2 Euler:", r2)
    sys.exit(0 if (r1["cumple"] and r2["cumple"]) else 1)
