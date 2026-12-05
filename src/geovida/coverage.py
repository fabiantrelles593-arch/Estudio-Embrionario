"""Matriz de cobertura biológica (Mandato V6.0 §4.3 y §15.3): qué hay, qué está a medias y qué no tiene datos.

Cada fila dice qué conjunto la respalda (``dataset`` = id de ``portal/catalogo.json``) o ``None`` si no hay datos.
Las filas sin datos son explícitas: una etapa sin datos es investigación futura, no un hueco que rellenar.
``markdown()`` genera ``docs/COBERTURA_BIOLOGICA.md``.
"""
from __future__ import annotations

from dataclasses import dataclass

from .anatomy import BY_ID

STATES = ("Medido por el proyecto", "Disponible, no medido", "Parcial", "Sin datos")


@dataclass(frozen=True)
class Row:
    species: str
    phase: str
    stages: str
    modality: str
    whole_organism: str
    structures: tuple[str, ...]
    reference: str
    dataset: str | None
    state: str
    notes: str = ""


ROWS: tuple[Row, ...] = (
    Row("Homo sapiens", "Preimplantación (cigoto–blastocisto)", "CS1–CS4", "—", "No", (), "—", None, "Sin datos",
        "Requiere microscopía de embriones; no hay conjunto con licencia compatible identificado"),
    Row("Homo sapiens", "Implantación, gastrulación, neurulación", "CS5–CS12", "—", "No", (), "—", None, "Sin datos",
        "Colecciones históricas (p. ej. Carnegie, Kyoto) sin acceso verificado"),
    Row("Homo sapiens", "Organogénesis", "CS13–CS23", "—", "No", (), "—", None, "Sin datos",
        "Atlas 3D publicados (fichas en docs/estado_del_arte) sin datos descargados con licencia verificada"),
    Row("Homo sapiens", "Periodo fetal, cabeza", "Los tres trimestres (sin edad por imagen)", "Ecografía 2D", "No",
        ("contorno_craneal_hc",), "Anotación de los autores (elipse)", "hc18", "Medido por el proyecto", "H27"),
    Row("Homo sapiens", "Periodo fetal, cabeza, abdomen y fémur", "14–40 semanas", "Ecografía 2D", "No",
        ("contorno_craneal_hc", "abdomen_seccion_ac", "femur"), "Anotación de los autores", "mcfb", "Medido por el proyecto",
        "H28, H30; CC BY-NC-SA: sin redistribución"),
    Row("Homo sapiens", "Periodo fetal, abdomen (barrido a ciegas)", "No incluidos", "Ecografía 2D", "No",
        ("abdomen_seccion_ac",), "Anotación de los autores", "acouslic", "Medido por el proyecto", "H29, fuera de propósito"),
    Row("Mus musculus", "Preimplantación a gastrulación", "TS1–TS12", "—", "No", (), "—", None, "Sin datos"),
    Row("Mus musculus", "Organogénesis media", "E10–E14.5 (días post coito)", "Ecografía 3D de alta frecuencia",
        "Sí (máscara de cuerpo)", ("organismo", "ventriculos_cerebrales"), "Segmentación manual publicada", "qiu2021",
        "Medido por el proyecto", "H11–H25; 48 de 231 máscaras de cuerpo no pasan la comprobación de cabeceras (0 de ventrículos); "
        "su topología fina no sirve como verdad (docs/maskqc/RESULTADOS_QIU_MASCARAS.md)"),
    Row("Mus musculus", "Organogénesis tardía", "E15.5 y E18.5", "Micro-TC", "Sí (imagen)", ("craneo",),
        "Landmarks de los autores", "musmorph_impc", "Medido por el proyecto",
        "P3, ONTO-MAP, MORPHO-TRACE: landmarks craneales"),
    Row("Mus musculus", "Organogénesis tardía, multiórgano", "E15.5 (80 controles C57BL/6N)", "Micro-TC con yodo",
        "No (12 órganos y estructuras)", ("pulmones", "rinones", "estomago", "higado", "glandulas_suprarrenales", "recto",
                                          "vejiga", "timo", "ventriculos_cerebrales", "medula_espinal", "eje_vertebral",
                                          "ventriculos_cardiacos"),
        "Atlas KOMP2 propagado por registro", "musmorph_impc", "Medido por el proyecto",
        "Solo descriptivo: volumen fiable en 10 de 12; topología heredada del atlas, nunca fiable; sin mutantes "
        "(docs/trace/RESULTADOS_PERFILES_MUSMORPH.md)"),
    Row("Mus musculus", "Organogénesis tardía, multiórgano", "E15.5", "Micro-TC (modelo de segmentación)", "Sí",
        (), "Modelo MEMOS", "memos_pesos", "Disponible, no medido", "Pesos sin licencia declarada: solo uso local"),
    Row("Danio rerio", "Todo el desarrollo", "Periodos de Kimmel", "—", "No", (), "—", None, "Sin datos",
        "No hay datos ni experimentos registrados en el proyecto"),
)


def validate(rows=ROWS, catalog_ids: set | None = None) -> None:
    for r in rows:
        if r.state not in STATES:
            raise ValueError(f"estado desconocido: {r.state}")
        if (r.dataset is None) != (r.state == "Sin datos"):
            raise ValueError(f"{r.phase}: «Sin datos» si y solo si no hay conjunto")
        if catalog_ids is not None and r.dataset is not None and r.dataset not in catalog_ids:
            raise ValueError(f"{r.phase}: conjunto {r.dataset} no está en el catálogo")
        for s in r.structures:
            if s not in BY_ID:
                raise ValueError(f"{r.phase}: estructura {s} no está en el catálogo anatómico")


def markdown(rows=ROWS) -> str:
    lines = ["# Matriz de cobertura biológica", "",
             "> Generada desde `geovida.coverage`. Una fila «Sin datos» es investigación futura, no un hueco a "
             "rellenar con resultados artificiales. Las especies no se convierten entre sí.", "",
             "| Especie | Etapa | Estadios | Modalidad | Organismo completo | Estructuras | Referencia | Conjunto | Estado | Notas |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        st = ", ".join(BY_ID[s].name for s in r.structures) or "—"
        lines.append(f"| *{r.species}* | {r.phase} | {r.stages} | {r.modality} | {r.whole_organism} | {st} | {r.reference} | "
                     f"{('`' + r.dataset + '`') if r.dataset else '—'} | {r.state} | {r.notes} |")
    return "\n".join(lines) + "\n"
