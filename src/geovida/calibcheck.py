"""Comprobación de la calibración espacial de un volumen y de su máscara (mandato v3, §6.2).

Responde, antes de medir nada, a estas preguntas:
* ¿El espaciado es finito y positivo? ¿Qué anisotropía tiene?
* ¿La imagen y la máscara tienen la misma forma, el mismo espaciado, el mismo origen y la misma dirección de ejes?
* ¿La afín es invertible y su orientación coincide?
* ¿Hay unidades espaciales declaradas? Si no, no se informa en mm.

Alcance: comprueba la coherencia de las **cabeceras** (forma, espaciado, origen, dirección y unidades). **No** detecta
una máscara cuyo contenido está desplazado respecto a la imagen aunque las cabeceras coincidan. Así eran los
desajustes D3 y D5 de P3 (hasta 24 vóxeles y giros de unos 4°), que se midieron por registro rígido en
``geovida.p3_data``. Para el contenido hace falta esa comprobación por registro; este módulo cubre el paso previo,
que hasta ahora no se comprobaba de forma sistemática.

Cada problema lleva una categoría de ``geovida.incidents.CATEGORIES``. Funciona con formas y afines (NumPy), sin
leer archivos; ``check_files`` es una envoltura opcional con nibabel.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

TOL_SPACING_REL = 1e-4      # diferencia relativa admitida en el espaciado
TOL_ORIGIN_VOX = 0.5        # desplazamiento de origen admitido, en vóxeles del menor espaciado
TOL_DIRECTION_DEG = 0.5     # diferencia de dirección de ejes admitida
ANISOTROPY_WARN = 3.0       # se avisa por encima de esta razón entre el mayor y el menor espaciado


@dataclass
class Issue:
    category: str
    severity: str          # "error" impide medir; "aviso" se registra y se informa
    message: str
    detail: dict = field(default_factory=dict)


def spacing_from_affine(affine) -> np.ndarray:
    a = np.asarray(affine, float)
    return np.linalg.norm(a[:3, :3], axis=0)


def direction_from_affine(affine) -> np.ndarray:
    a = np.asarray(affine, float)
    sp = spacing_from_affine(a)
    return a[:3, :3] / np.where(sp > 0, sp, 1.0)


def check_spacing(spacing, units: str | None = "mm") -> list[Issue]:
    sp = np.asarray(spacing, float)
    out = []
    if sp.ndim != 1 or len(sp) not in (2, 3):
        return [Issue("formato", "error", f"espaciado con dimensión inesperada: {sp.shape}")]
    if not np.all(np.isfinite(sp)) or np.any(sp <= 0):
        return [Issue("calibración espacial", "error", f"espaciado no finito o no positivo: {sp.tolist()}")]
    ratio = float(sp.max() / sp.min())
    if ratio > ANISOTROPY_WARN:
        out.append(Issue("resolución", "aviso", f"anisotropía {ratio:.2f} > {ANISOTROPY_WARN}",
                         {"spacing": sp.tolist(), "ratio": ratio}))
    if not units:
        out.append(Issue("calibración espacial", "error",
                         "sin unidades espaciales declaradas: las medidas deben darse en vóxeles, no en mm"))
    return out


def check_affine(affine) -> list[Issue]:
    a = np.asarray(affine, float)
    if a.shape != (4, 4) or not np.all(np.isfinite(a)):
        return [Issue("formato", "error", f"afín no válida: forma {a.shape}")]
    if abs(np.linalg.det(a[:3, :3])) < 1e-12:
        return [Issue("orientación", "error", "afín singular: no se puede pasar de índice a mundo")]
    return check_spacing(spacing_from_affine(a))


def check_pair(img_shape, img_affine, mask_shape, mask_affine) -> list[Issue]:
    """Compara imagen y máscara. Lista vacía: son coherentes."""
    out = check_affine(img_affine) + [Issue(i.category, i.severity, "máscara: " + i.message, i.detail)
                                       for i in check_affine(mask_affine)]
    if any(i.severity == "error" for i in out):
        return out
    if tuple(img_shape)[:3] != tuple(mask_shape)[:3]:
        out.append(Issue("integración", "error", "imagen y máscara con forma distinta",
                         {"imagen": list(img_shape), "mascara": list(mask_shape)}))
    ia, ma = np.asarray(img_affine, float), np.asarray(mask_affine, float)
    si, sm = spacing_from_affine(ia), spacing_from_affine(ma)
    rel = np.abs(si - sm) / si
    if np.any(rel > TOL_SPACING_REL):
        out.append(Issue("calibración espacial", "error", "espaciado distinto en imagen y máscara",
                         {"imagen": si.tolist(), "mascara": sm.tolist()}))
    d = np.linalg.norm(ia[:3, 3] - ma[:3, 3]) / si.min()
    if d > TOL_ORIGIN_VOX:
        out.append(Issue("calibración espacial", "error", f"origen desplazado {d:.2f} vóxeles",
                         {"imagen": ia[:3, 3].tolist(), "mascara": ma[:3, 3].tolist()}))
    di, dm = direction_from_affine(ia), direction_from_affine(ma)
    cosang = np.clip(np.sum(di * dm, axis=0), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    if np.any(ang > TOL_DIRECTION_DEG):
        out.append(Issue("orientación", "error", f"dirección de ejes distinta (máx. {ang.max():.2f}°)",
                         {"angulos_grados": ang.tolist()}))
    return out


def summary(issues: list[Issue]) -> dict:
    return {"ok": not any(i.severity == "error" for i in issues), "n_errores": sum(i.severity == "error" for i in issues),
            "n_avisos": sum(i.severity == "aviso" for i in issues),
            "problemas": [{"categoria": i.category, "gravedad": i.severity, "mensaje": i.message, **i.detail}
                          for i in issues]}


def check_files(image_path, mask_path) -> dict:
    """Envoltura con nibabel para NIfTI y MINC. Solo lee cabeceras."""
    import nibabel as nib
    im, mk = nib.load(str(image_path)), nib.load(str(mask_path))
    units = None
    try:
        units = im.header.get_xyzt_units()[0]
    except Exception:          # MINC u otros formatos: las unidades no vienen en la misma cabecera
        units = "mm"
    issues = check_pair(im.shape, im.affine, mk.shape, mk.affine)
    if units in (None, "unknown"):
        issues += check_spacing(spacing_from_affine(im.affine), units=None)
    return summary(issues)
