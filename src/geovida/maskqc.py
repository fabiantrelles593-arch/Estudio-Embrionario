"""Control topológico de máscaras de referencia (Mandato V6.0 §11.4): ¿sirve su topología como verdad?

Una máscara manual puede tener un volumen excelente y una topología que no significa nada: islas de pocos vóxeles,
piezas que solo se tocan por una arista o un vértice (y cambian de número con la adyacencia), o cavidades de un
vóxel. ``topology_qc`` lo describe **sin modificar la máscara**:

* componentes con adyacencia 26 y 6: número, tamaño de la mayor y fracción del volumen que contiene;
* piezas «diminutas» (< ``min_voxels``) y el volumen que suman;
* números de Betti con las dos convenciones (26/6 y 6/26) y si coinciden (``estable_en_adyacencia``);
* Betti tras descartar, solo para el cálculo, las piezas diminutas (sensibilidad, no limpieza).

Sirve para decidir si un estudio puede usar la topología de unas máscaras como referencia. No juzga la anatomía.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .topology import betti_numbers

MIN_VOXELS = 27          # una pieza menor que un cubo de 3 × 3 × 3 vóxeles no se puede medir con sentido

_STRUCT = {26: np.ones((3, 3, 3), bool), 6: ndi.generate_binary_structure(3, 1)}


def components(mask: np.ndarray, connectivity: int) -> np.ndarray:
    """Tamaños (en vóxeles) de las componentes, de mayor a menor."""
    lab, n = ndi.label(np.asarray(mask, bool), structure=_STRUCT[connectivity])
    if n == 0:
        return np.zeros(0, int)
    return np.sort(np.bincount(lab.ravel())[1:])[::-1]


def drop_small(mask: np.ndarray, min_voxels: int, connectivity: int = 26) -> np.ndarray:
    lab, n = ndi.label(np.asarray(mask, bool), structure=_STRUCT[connectivity])
    if n == 0:
        return np.asarray(mask, bool).copy()
    sizes = np.bincount(lab.ravel())
    keep = sizes >= min_voxels
    keep[0] = False
    return keep[lab]


def topology_qc(mask: np.ndarray, min_voxels: int = MIN_VOXELS) -> dict:
    m = np.asarray(mask, bool)
    total = int(m.sum())
    out = {"voxeles": total, "min_voxeles_pieza": min_voxels}
    if total == 0:
        out.update(vacia=True)
        return out
    for conn in (26, 6):
        s = components(m, conn)
        tiny = s[s < min_voxels]
        out[f"componentes_{conn}"] = int(len(s))
        out[f"fraccion_mayor_{conn}"] = float(s[0] / total)
        out[f"piezas_diminutas_{conn}"] = int(len(tiny))
        out[f"voxeles_en_diminutas_{conn}"] = int(tiny.sum())
    b26, b6 = betti_numbers(m, 26), betti_numbers(m, 6)
    out["betti_26_6"] = [b26.b0, b26.b1, b26.b2]
    out["betti_6_26"] = [b6.b0, b6.b1, b6.b2]
    out["estable_en_adyacencia"] = out["betti_26_6"] == out["betti_6_26"]
    clean = drop_small(m, min_voxels, 26)
    bc = betti_numbers(clean, 26)
    out["betti_26_6_sin_diminutas"] = [bc.b0, bc.b1, bc.b2]
    out["una_pieza_26"] = out["componentes_26"] == 1
    return out


def summarize(rows: list[dict]) -> dict:
    """Resumen de varias máscaras: proporciones y medianas (las filas vacías o rechazadas se cuentan aparte)."""
    ok = [r for r in rows if r.get("voxeles", 0) > 0]
    if not ok:
        return {"n": 0}
    med = lambda k: float(np.median([r[k] for r in ok]))  # noqa: E731
    return {"n": len(ok),
            "una_pieza_26": float(np.mean([r["una_pieza_26"] for r in ok])),
            "estable_en_adyacencia": float(np.mean([r["estable_en_adyacencia"] for r in ok])),
            "una_pieza_tras_quitar_diminutas": float(np.mean([r["betti_26_6_sin_diminutas"][0] == 1 for r in ok])),
            "mediana_componentes_26": med("componentes_26"), "mediana_componentes_6": med("componentes_6"),
            "mediana_fraccion_mayor_26": med("fraccion_mayor_26"),
            "mediana_b1_26": float(np.median([r["betti_26_6"][1] for r in ok])),
            "mediana_b2_26": float(np.median([r["betti_26_6"][2] for r in ok]))}
