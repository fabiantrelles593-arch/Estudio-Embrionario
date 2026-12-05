"""Etiquetas KOMP2 del atlas de cuerpo E15.5 (IMPC) y su correspondencia con el catálogo anatómico de GEOVIDA.

Los nombres vienen de la tabla de colores ``KOMP2.ctbl`` de SlicerMEMOS (BSD-2-Clause; Rolfe et al. 2023,
doi:10.1242/bio.059698). Las segmentaciones de MusMorph (FaceBase 3-JZA6, CC BY 4.0) usan los códigos 1–48 de la
misma tabla: se comprobó en P3 (``docs/PREREGISTRO_P3.md``).

``GROUPS`` une códigos en estructuras del catálogo (``geovida.anatomy``). Reglas:
* solo grupos cuyo significado es claro por el nombre de la etiqueta;
* lo dudoso queda fuera y declarado en ``AMBIGUOUS``, sin elegir una interpretación por comodidad;
* nada aquí afirma que las etiquetas sean correctas en un espécimen: son un atlas **propagado por registro**.
"""
from __future__ import annotations

import numpy as np

from .anatomy import BY_ID

LABELS: dict[int, str] = {
    1: "left_lung", 2: "cranial_lobe", 3: "middle_lobe", 4: "caudal_lobe", 5: "accessory_lobe",
    6: "left_kidney", 7: "right_kidney", 8: "stomach_wall", 9: "stomach_lumen",
    10: "medial_lobe_of_liver", 11: "left_lobe_of_liver", 12: "right_lobe_of_liver", 13: "caudate_lobe_of_liver",
    14: "left_adrenal", 15: "right_adrenal", 16: "rectum", 17: "bladder",
    18: "left_ventricle", 19: "right_ventricle", 20: "left_thymic_rudiment", 21: "right_thymic_rudiment",
    22: "third_ventricle", 23: "mesencephalic_vesicle", 24: "fourth_ventricle", 25: "cerebral_aqueduct",
    26: "left_lateral_ventricle", 27: "right_lateral_ventricle", 28: "right_olfactory_bulb", 29: "left_olfacotory_bulb",
    30: "right_thalamus", 31: "left_thalamus", 32: "right_hypothamalus", 33: "left_hypothalmus",
    34: "right_septal_area", 35: "left_septal_area", 36: "right_neopallial_cortex_and_amygdala",
    37: "left_neopallial_cortex_abd_amygdala", 38: "right_striatum", 39: "left_striatum",
    40: "right_ventricular_zone", 41: "left_ventricular_zone", 42: "pons", 43: "left_cerebellar_primordium_",
    44: "right_cerebellar_primordium", 45: "midbrain", 46: "medulla_oblongata", 47: "spinal_cord", 48: "vertebrae",
    49: "left_ventricle_chamber", 50: "right_ventricle_chamber",
}

# Pulmón: «cranial/middle/caudal/accessory lobe» son los lóbulos del pulmón derecho del ratón; «left_lung» es el
# izquierdo (un solo lóbulo). Que sean pulmonares y no hepáticos se deduce de que el hígado tiene sus lóbulos con
# nombre propio («…_of_liver»).
GROUPS: dict[str, tuple[int, ...]] = {
    "pulmones": (1, 2, 3, 4, 5),
    "rinones": (6, 7),
    "estomago": (8, 9),
    "higado": (10, 11, 12, 13),
    "glandulas_suprarrenales": (14, 15),
    "recto": (16,),
    "vejiga": (17,),
    "timo": (20, 21),
    "ventriculos_cerebrales": (22, 24, 25, 26, 27),
    "medula_espinal": (47,),
    "eje_vertebral": (48,),
    "ventriculos_cardiacos": (18, 19),
}

AMBIGUOUS: dict[int, str] = {
    23: "«mesencephalic_vesicle»: puede designar la cavidad mesencefálica (ventrículo) o la vesícula como región; "
        "fuera de ventriculos_cerebrales, que se informa también con ella como sensibilidad",
    18: "«left_ventricle» sin calificativo, en un atlas de cuerpo que llama «lateral_ventricle» a los cerebrales: se "
        "interpreta como ventrículo cardíaco (pared o cámara, no se sabe). Interpretación por nombre, no verificada",
    19: "«right_ventricle»: igual que 18",
}


def validate() -> None:
    used = [c for codes in GROUPS.values() for c in codes]
    if len(used) != len(set(used)):
        raise ValueError("un código KOMP2 está en dos grupos")
    for sid, codes in GROUPS.items():
        if sid not in BY_ID:
            raise ValueError(f"grupo fuera del catálogo anatómico: {sid}")
        if not set(codes) <= set(LABELS):
            raise ValueError(f"{sid}: código KOMP2 inexistente")
    if set(AMBIGUOUS) & set(GROUPS["ventriculos_cerebrales"]):
        raise ValueError("una etiqueta ambigua no puede estar en ventriculos_cerebrales")


def group_mask(seg: np.ndarray, sid: str, extra: tuple[int, ...] = ()) -> np.ndarray:
    """Máscara booleana de la estructura ``sid`` (unión de sus códigos, más ``extra`` para sensibilidades)."""
    return np.isin(np.asarray(seg), np.asarray(GROUPS[sid] + tuple(extra)))
