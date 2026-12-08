"""Inspección de la cabecera de un solo volumen, antes de fijar puertas sobre él (lección de H35).

H35 (``docs/h35/RESULTADOS_H35.md``) quedó no evaluable porque el atlas de LAMA no declaraba su vóxel: la cabecera
tenía direcciones identidad y ninguna unidad, y los 14 µm solo estaban en la descripción del repositorio. Nadie miró
la cabecera antes de preregistrar. Este módulo responde, leyendo **solo la cabecera** y sin tocar las intensidades:

* forma, vóxel tal como está escrito y si hay unidades declaradas;
* si el vóxel parece un **valor por defecto**: todos los ejes valen exactamente 1, sin unidades. Es lo que escriben
  muchas herramientas cuando no se les da un espaciado (pynrrd, nibabel, ITK), y no es una calibración;
* si un vóxel esperado (por ejemplo el de la descripción publicada) queda **confirmado**, **contradicho** o **no
  confirmable** con lo que dice el archivo.

Formatos: los de ``calibcheck.read_header`` (NIfTI, MINC, NRRD y MetaImage). No modifica ningún archivo.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import calibcheck

PLACEHOLDER = "voxel_por_defecto"
EXPECT_CONFIRMED, EXPECT_CONTRADICTED, EXPECT_UNCONFIRMABLE = "confirmado", "contradicho", "no confirmable"


def is_placeholder(spacing, units_declared: bool) -> bool:
    """Vóxel de exactamente 1 en todos los ejes y sin unidades: casi seguro un valor por defecto."""
    sp = np.asarray(spacing, float)
    return (not units_declared) and sp.size > 0 and bool(np.all(sp == 1.0))


def compare_expected(spacing_mm, units_declared: bool, expect_um: float, tol_um: float) -> str:
    """Contrasta un vóxel esperado (µm, isótropo) con la cabecera. Sin unidades declaradas no se puede confirmar."""
    if not units_declared:
        return EXPECT_UNCONFIRMABLE
    um = np.asarray(spacing_mm, float) * 1000.0
    return EXPECT_CONFIRMED if bool(np.all(np.abs(um - expect_um) <= tol_um)) else EXPECT_CONTRADICTED


def inspect(path, expect_um: float | None = None, tol_um: float | None = None) -> dict:
    """Ficha de la cabecera de ``path``. ``tol_um`` por defecto: el 5 % de ``expect_um``."""
    p = Path(path)
    try:
        shape, affine, declared = calibcheck.read_header(p)
    except Exception as exc:       # una cabecera ilegible se informa, no se oculta
        return {"archivo": p.name, "legible": False, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    issues = calibcheck.check_affine(affine)
    sp = calibcheck.spacing_from_affine(affine)
    if not declared:
        issues += [i for i in calibcheck.check_spacing(sp, units=None) if i.code == calibcheck.NO_UNITS]
    placeholder = is_placeholder(sp, declared)
    if placeholder:
        issues.append(calibcheck.Issue(
            "calibración espacial", "aviso",
            "vóxel de 1 en todos los ejes y sin unidades: parece un valor por defecto, no una calibración",
            {"espaciado": sp.tolist()}, PLACEHOLDER))
    out = {"archivo": p.name, "legible": True, "forma": [int(s) for s in shape],
           "espaciado_cabecera": [float(s) for s in sp], "unidades_declaradas": bool(declared),
           "espaciado_um": [float(s) * 1000.0 for s in sp] if declared else None,
           "direcciones_identidad": bool(np.allclose(calibcheck.direction_from_affine(affine), np.eye(3))),
           "voxel_por_defecto": placeholder, **calibcheck.summary(issues)}
    if expect_um is not None:
        tol = 0.05 * expect_um if tol_um is None else tol_um
        out["esperado"] = {"um": float(expect_um), "tolerancia_um": float(tol),
                           "veredicto": compare_expected(sp, declared, expect_um, tol)}
    return out
