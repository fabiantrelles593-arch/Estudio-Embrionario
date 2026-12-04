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

Cada problema lleva una categoría de ``geovida.incidents.CATEGORIES`` y un código estable (``Issue.code``). Funciona
con formas y afines (NumPy), sin leer archivos; ``read_header``, ``check_pair_files`` y ``check_files`` son envolturas
con nibabel (NIfTI) y ``geovida.minc`` (MINC) que solo leen cabeceras.

``gate`` es el paso que usan los lectores de pares (``geovida.realdata.load_pair``, paso E1 de
``docs/AUDITORIA_V3_2026-11-29.md``): registra **todos** los errores como incidencias y se niega a seguir salvo que el
análisis admita de forma explícita esos códigos (p. ej. la sensibilidad ``_rs`` de H11).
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
    code: str = ""         # identificador estable para admitir un problema de forma explícita (ver ``gate``)


# Códigos de ``Issue.code``
SPACING_INVALID = "espaciado_no_valido"
ANISOTROPY = "anisotropia"
NO_UNITS = "sin_unidades"
AFFINE_INVALID = "afin_no_valida"
SHAPE_MISMATCH = "forma_distinta"
SPACING_MISMATCH = "espaciado_distinto"
ORIGIN_MISMATCH = "origen_distinto"
DIRECTION_MISMATCH = "direccion_distinta"
READ_ERROR = "lectura"


class CalibrationError(ValueError):
    """Un par imagen–máscara con errores de cabecera no admitidos. ``issues`` guarda la lista completa."""

    def __init__(self, message: str, issues: list):
        super().__init__(message)
        self.issues = issues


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
        return [Issue("formato", "error", f"espaciado con dimensión inesperada: {sp.shape}", code=SPACING_INVALID)]
    if not np.all(np.isfinite(sp)) or np.any(sp <= 0):
        return [Issue("calibración espacial", "error", f"espaciado no finito o no positivo: {sp.tolist()}",
                      code=SPACING_INVALID)]
    ratio = float(sp.max() / sp.min())
    if ratio > ANISOTROPY_WARN:
        out.append(Issue("resolución", "aviso", f"anisotropía {ratio:.2f} > {ANISOTROPY_WARN}",
                         {"spacing": sp.tolist(), "ratio": ratio}, code=ANISOTROPY))
    if not units:
        out.append(Issue("calibración espacial", "error",
                         "sin unidades espaciales declaradas: las medidas deben darse en vóxeles, no en mm",
                         code=NO_UNITS))
    return out


def check_affine(affine) -> list[Issue]:
    a = np.asarray(affine, float)
    if a.shape != (4, 4) or not np.all(np.isfinite(a)):
        return [Issue("formato", "error", f"afín no válida: forma {a.shape}", code=AFFINE_INVALID)]
    if abs(np.linalg.det(a[:3, :3])) < 1e-12:
        return [Issue("orientación", "error", "afín singular: no se puede pasar de índice a mundo",
                      code=AFFINE_INVALID)]
    return check_spacing(spacing_from_affine(a))


def check_pair(img_shape, img_affine, mask_shape, mask_affine) -> list[Issue]:
    """Compara imagen y máscara. Lista vacía: son coherentes."""
    out = check_affine(img_affine) + [Issue(i.category, i.severity, "máscara: " + i.message, i.detail, i.code)
                                       for i in check_affine(mask_affine)]
    if any(i.severity == "error" for i in out):
        return out
    if tuple(img_shape)[:3] != tuple(mask_shape)[:3]:
        out.append(Issue("integración", "error", "imagen y máscara con forma distinta: no coinciden",
                         {"imagen": list(img_shape), "mascara": list(mask_shape)}, SHAPE_MISMATCH))
    ia, ma = np.asarray(img_affine, float), np.asarray(mask_affine, float)
    si, sm = spacing_from_affine(ia), spacing_from_affine(ma)
    rel = np.abs(si - sm) / si
    if np.any(rel > TOL_SPACING_REL):
        out.append(Issue("calibración espacial", "error", "espaciado (tamaño de vóxel) distinto en imagen y máscara",
                         {"imagen": si.tolist(), "mascara": sm.tolist()}, SPACING_MISMATCH))
    d = np.linalg.norm(ia[:3, 3] - ma[:3, 3]) / si.min()
    if d > TOL_ORIGIN_VOX:
        out.append(Issue("calibración espacial", "error", f"origen desplazado {d:.2f} vóxeles",
                         {"imagen": ia[:3, 3].tolist(), "mascara": ma[:3, 3].tolist()}, ORIGIN_MISMATCH))
    di, dm = direction_from_affine(ia), direction_from_affine(ma)
    cosang = np.clip(np.sum(di * dm, axis=0), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    if np.any(ang > TOL_DIRECTION_DEG):
        out.append(Issue("orientación", "error", f"dirección de ejes distinta (máx. {ang.max():.2f}°)",
                         {"angulos_grados": ang.tolist()}, DIRECTION_MISMATCH))
    return out


def summary(issues: list[Issue]) -> dict:
    return {"ok": not any(i.severity == "error" for i in issues), "n_errores": sum(i.severity == "error" for i in issues),
            "n_avisos": sum(i.severity == "aviso" for i in issues),
            "problemas": [{"categoria": i.category, "gravedad": i.severity, "mensaje": i.message, **i.detail}
                          for i in issues]}


def read_header(path) -> tuple[tuple[int, ...], np.ndarray, bool]:
    """Forma, afín índice→mundo y si la cabecera declara unidades espaciales. No lee intensidades.

    MINC pasa por ``geovida.minc.minc_header``, que ya rechaza unidades distintas de mm. Si el archivo MINC no
    declara unidades en sus dimensiones, ese lector asume mm (convención de MINC); se trata como declarado, igual que
    hasta ahora en ``check_files``.
    """
    from .minc import MINC_SUFFIXES, minc_header
    if str(path).lower().endswith(MINC_SUFFIXES):
        shape, affine, _ = minc_header(path)
        return tuple(shape), np.asarray(affine, float), True
    from . import formats
    if formats.is_supported(path):              # NRRD y MetaImage: unidades solo si el archivo las declara
        shape, affine, declared = formats.header(path)
        return tuple(shape), np.asarray(affine, float), declared
    import nibabel as nib
    im = nib.load(str(path))
    try:
        unit = im.header.get_xyzt_units()[0]
    except Exception:          # formatos sin ese campo
        unit = None
    return tuple(int(s) for s in im.shape), np.asarray(im.affine, float), unit not in (None, "unknown")


def check_pair_files(image_path, mask_path, declared_units: str | None = None) -> list[Issue]:
    """Compara las cabeceras de imagen y máscara (NIfTI o MINC).

    ``declared_units``: si la cabecera de la imagen no declara unidades pero la **fuente publicada** sí (p. ej.
    Qiu et al. 2021, §III: vóxel de 50 µm), se pasa aquí con su cita. El problema baja de error a aviso y la cita
    queda en el detalle. Sin ella, la falta de unidades es un error.
    """
    try:
        ish, iaf, iunits = read_header(image_path)
        msh, maf, _ = read_header(mask_path)
    except Exception as exc:   # una cabecera ilegible es una incidencia de lectura, no se oculta
        return [Issue("lectura", "error", f"{type(exc).__name__}: {str(exc)[:200]}", code=READ_ERROR)]
    issues = check_pair(ish, iaf, msh, maf)
    if not iunits:
        if declared_units:
            issues.append(Issue("calibración espacial", "aviso",
                                "sin unidades en la cabecera; se usan las de la fuente publicada",
                                {"fuente": declared_units}, NO_UNITS))
        else:
            issues += [i for i in check_spacing(spacing_from_affine(iaf), units=None) if i.code == NO_UNITS]
    return issues


def check_files(image_path, mask_path, declared_units: str | None = None) -> dict:
    """Resumen de ``check_pair_files``. Solo lee cabeceras."""
    return summary(check_pair_files(image_path, mask_path, declared_units))


def gate(issues: list[Issue], *, allow=(), incidents=None, module: str = "", input_ref: str = "") -> list[Issue]:
    """Paso obligatorio antes de medir un par.

    * Si ``incidents`` es una ruta, **todos** los errores (admitidos o no) se registran ahí con
      ``geovida.incidents.from_calibration``: ningún par con error de cabecera entra en un análisis sin dejar rastro.
    * Si queda algún error cuyo código no está en ``allow``, lanza ``CalibrationError``.
    Devuelve la lista de problemas, para guardarla junto al resultado.
    """
    errors = [i for i in issues if i.severity == "error"]
    if errors and incidents is not None:
        from .incidents import from_calibration
        from_calibration(errors, module=module or "geovida.calibcheck", input_ref=input_ref, path=incidents)
    blocking = [i for i in errors if i.code not in set(allow)]
    if blocking:
        raise CalibrationError(f"{input_ref}: imagen y máscara no coinciden en la cabecera: "
                               + "; ".join(i.message for i in blocking), issues)
    return issues
