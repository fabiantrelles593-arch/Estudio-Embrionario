"""Catálogo anatómico jerárquico (Mandato V6.0 §5): organismo → región → sistema → órgano → subestructura.

Cada estructura tiene un identificador estable, un nivel y un padre. Un vocabulario, no una afirmación de que el
proyecto pueda segmentarla: qué se ha medido realmente lo dice ``geovida.coverage``.

Estado de observación de una estructura en un espécimen (``OBSERVATION``): que una estructura no se vea **no
significa que falte**. ``no_observable`` (la modalidad o la etapa no la muestra), ``no_evaluable`` (se ve pero la
calidad no permite medirla) y ``no_segmentado`` (nadie la ha delimitado) son estados distintos de ``ausente``, que
solo puede afirmar una anotación experta.
"""
from __future__ import annotations

from dataclasses import dataclass

LEVELS = ("organismo", "region", "sistema", "organo", "subestructura", "segmentacion_local")
OBSERVATION = ("observado", "no_observable", "no_evaluable", "no_segmentado", "ausente_segun_anotacion_experta")


@dataclass(frozen=True)
class Structure:
    id: str
    name: str
    level: str
    parent: str | None


_S = Structure
CATALOG: tuple[Structure, ...] = (
    _S("organismo", "Organismo completo", "organismo", None),
    _S("cabeza", "Región cefálica", "region", "organismo"),
    _S("tronco", "Tronco", "region", "organismo"),
    _S("extremidades", "Extremidades", "region", "organismo"),
    _S("sn", "Sistema nervioso", "sistema", "organismo"),
    _S("tubo_neural", "Tubo neural", "organo", "sn"),
    _S("encefalo", "Encéfalo", "organo", "sn"),
    _S("ventriculos_cerebrales", "Ventrículos cerebrales", "subestructura", "encefalo"),
    _S("medula_espinal", "Médula espinal", "organo", "sn"),
    _S("cv", "Sistema cardiovascular", "sistema", "organismo"),
    _S("corazon", "Corazón", "organo", "cv"),
    _S("cavidades_cardiacas", "Cavidades cardíacas", "subestructura", "corazon"),
    _S("vasculatura", "Vasculatura visible", "organo", "cv"),
    _S("me", "Sistema musculoesquelético", "sistema", "organismo"),
    _S("somitas", "Somitas", "organo", "me"),
    _S("eje_vertebral", "Eje vertebral", "organo", "me"),
    _S("craneo", "Cráneo", "organo", "me"),
    _S("contorno_craneal_hc", "Contorno craneal en el plano de la circunferencia cefálica", "segmentacion_local", "craneo"),
    _S("femur", "Fémur", "organo", "me"),
    _S("esbozos_extremidades", "Esbozos de extremidades", "organo", "me"),
    _S("faringeo", "Arcos faríngeos", "subestructura", "cabeza"),
    _S("resp", "Sistema respiratorio", "sistema", "organismo"),
    _S("pulmones", "Pulmones", "organo", "resp"),
    _S("dig", "Sistema digestivo", "sistema", "organismo"),
    _S("intestino_primitivo", "Intestino primitivo", "organo", "dig"),
    _S("higado", "Hígado", "organo", "dig"),
    _S("abdomen_seccion_ac", "Sección abdominal en el plano de la circunferencia abdominal", "segmentacion_local", "tronco"),
    _S("ug", "Sistema urogenital", "sistema", "organismo"),
    _S("rinones", "Riñones", "organo", "ug"),
    # Añadidas el 3 dic 2026 para las etiquetas KOMP2 de MusMorph E15.5 (geovida.komp2).
    _S("ventriculos_cardiacos", "Ventrículos cardíacos", "subestructura", "corazon"),
    _S("estomago", "Estómago", "organo", "dig"),
    _S("recto", "Recto", "organo", "dig"),
    _S("vejiga", "Vejiga urinaria", "organo", "ug"),
    _S("endo", "Sistema endocrino", "sistema", "organismo"),
    _S("glandulas_suprarrenales", "Glándulas suprarrenales", "organo", "endo"),
    _S("linf", "Sistema linfoide", "sistema", "organismo"),
    _S("timo", "Timo (esbozos)", "organo", "linf"),
)
BY_ID = {s.id: s for s in CATALOG}


class AnatomyError(ValueError):
    pass


def validate_catalog(catalog=CATALOG) -> None:
    ids = [s.id for s in catalog]
    if len(ids) != len(set(ids)):
        raise AnatomyError("identificadores repetidos")
    by = {s.id: s for s in catalog}
    roots = [s for s in catalog if s.parent is None]
    if len(roots) != 1 or roots[0].level != "organismo":
        raise AnatomyError("debe haber una única raíz: el organismo")
    for s in catalog:
        if s.level not in LEVELS:
            raise AnatomyError(f"{s.id}: nivel desconocido {s.level}")
        if s.parent is not None:
            if s.parent not in by:
                raise AnatomyError(f"{s.id}: padre inexistente {s.parent}")
            if LEVELS.index(by[s.parent].level) >= LEVELS.index(s.level):
                raise AnatomyError(f"{s.id}: su padre {s.parent} no es de un nivel superior")
    for s in catalog:                                       # sin ciclos
        seen, cur = set(), s
        while cur.parent is not None:
            if cur.id in seen:
                raise AnatomyError(f"ciclo en {s.id}")
            seen.add(cur.id)
            cur = by[cur.parent]


def lineage(structure_id: str) -> list[str]:
    """Del organismo a la estructura: ``['organismo', 'sn', 'encefalo', 'ventriculos_cerebrales']``."""
    if structure_id not in BY_ID:
        raise AnatomyError(f"estructura desconocida: {structure_id}")
    out, cur = [], BY_ID[structure_id]
    while cur is not None:
        out.append(cur.id)
        cur = BY_ID.get(cur.parent) if cur.parent else None
    return out[::-1]


def observation(structure_id: str, state: str, reason: str = "") -> dict:
    """Registro de observación. Cualquier estado distinto de «observado» exige un motivo."""
    if structure_id not in BY_ID:
        raise AnatomyError(f"estructura desconocida: {structure_id}")
    if state not in OBSERVATION:
        raise AnatomyError(f"estado desconocido: {state}; use uno de {OBSERVATION}")
    if state != "observado" and not reason:
        raise AnatomyError(f"{structure_id}: «{state}» necesita un motivo (no ver no es lo mismo que faltar)")
    return {"estructura": structure_id, "linaje": lineage(structure_id), "estado": state, "motivo": reason}
