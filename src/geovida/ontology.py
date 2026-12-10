"""Ontología del desarrollo por especie (Mandato V6.0 §4.2): sistemas de estadios y convenciones temporales.

Cada especie tiene su propio sistema; **no hay conversión automática entre especies** (``compare_stages`` se niega).
Una comparación entre especies tiene que justificarse por homología anatómica o criterios de desarrollo documentados.

* Humano: estadios de Carnegie 1–23 (``geovida.atlas``, fuente UNSW/Streeter) para el periodo embrionario; el periodo
  fetal se describe por edad gestacional obstétrica (desde la última menstruación), no por Carnegie.
* Ratón: estadios de Theiler TS1–TS28. **Las edades de cada TS no se incluyen**: no hay en el repositorio una fuente
  verificada para transcribirlas. Los conjuntos usados (Qiu 2021, MusMorph) usan la notación E (días post coito),
  que se registra como convención temporal propia, no como estadio de Theiler.
* Pez cebra: periodos de Kimmel et al. 1995 (*Dev Dyn* 203:253–310), en horas post fecundación a 28,5 °C.
  **[PV]** rangos transcritos de memoria del artículo; contrastarlos con el texto antes de usarlos en un análisis.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import atlas

TIME_CONVENTIONS = {
    "edad_postfecundacion_dias": "días desde la fecundación",
    "edad_postovulatoria_dias": "días desde la ovulación (base de la tabla de Carnegie usada)",
    "edad_gestacional_dias": "días desde la última menstruación (obstétrica) = postovulatoria + 14",
    "dias_post_coito": "días desde el coito o el tapón vaginal (notación E del ratón)",
    "horas_post_fecundacion": "horas desde la fecundación (pez cebra, a 28,5 °C)",
}


@dataclass(frozen=True)
class StageSystem:
    name: str
    species: str
    stages: tuple[str, ...]
    convention: str
    source: str
    ages: dict = field(default_factory=dict)      # estadio → (min, max) en la convención; vacío si no hay fuente
    notes: str = ""


CARNEGIE = StageSystem(
    "Carnegie", "Homo sapiens", tuple(f"CS{s.number}" for s in atlas.CARNEGIE), "edad_postovulatoria_dias", atlas.SOURCE,
    {f"CS{s.number}": (s.age_days_lo, s.age_days_hi) for s in atlas.CARNEGIE},
    "Periodo embrionario (hasta ~8 semanas tras la fecundación). No describe el periodo fetal.")
THEILER = StageSystem(
    "Theiler", "Mus musculus", tuple(f"TS{i}" for i in range(1, 29)), "dias_post_coito",
    "Theiler K. The House Mouse: Atlas of Embryonic Development (Springer, 1989)", {},
    "Edades por estadio no transcritas: falta una fuente verificada en el repositorio.")
KIMMEL = StageSystem(
    "Kimmel", "Danio rerio", ("cigoto", "segmentacion", "blastula", "gastrula", "segmentacion_somitica", "faringula",
                              "eclosion", "larva_temprana"), "horas_post_fecundacion",
    "Kimmel et al. 1995, Dev Dyn 203:253–310 [PV: rangos por contrastar]",
    {"cigoto": (0, 0.75), "segmentacion": (0.75, 2.25), "blastula": (2.25, 5.25), "gastrula": (5.25, 10),
     "segmentacion_somitica": (10, 24), "faringula": (24, 48), "eclosion": (48, 72), "larva_temprana": (72, None)})

SYSTEMS = {s.name: s for s in (CARNEGIE, THEILER, KIMMEL)}
SPECIES_SYSTEMS = {"Homo sapiens": ("Carnegie",), "Mus musculus": ("Theiler",), "Danio rerio": ("Kimmel",)}


class OntologyError(ValueError):
    pass


@dataclass(frozen=True)
class StageRecord:
    """Un espécimen situado en el desarrollo, con su convención explícita (Mandato V6.0 §4.2)."""
    species: str
    stage: str | None
    system: str | None
    age: float | None
    convention: str
    source: str
    modality: str
    resolution_mm: tuple | None = None
    segmentation_reference: str = ""
    evidence: str = ""

    def __post_init__(self):
        if self.convention not in TIME_CONVENTIONS:
            raise OntologyError(f"convención temporal desconocida: {self.convention!r}")
        if self.system is not None:
            sys_ = SYSTEMS.get(self.system)
            if sys_ is None:
                raise OntologyError(f"sistema de estadios desconocido: {self.system!r}")
            if sys_.species != self.species:
                raise OntologyError(f"{self.system} es de {sys_.species}; no se aplica a {self.species}")
            if self.stage not in sys_.stages:
                raise OntologyError(f"{self.stage!r} no es un estadio de {self.system}")
        if self.species == "Homo sapiens" and self.convention == "dias_post_coito":
            raise OntologyError("la notación E (días post coito) es de ratón, no humana")
        if not self.source:
            raise OntologyError("cada registro necesita su fuente")


def gestational_from_postovulatory(days: float) -> float:
    """Edad gestacional obstétrica = edad postovulatoria + 14 días (convención de ``geovida.atlas``)."""
    return days + atlas.CLINICAL_OFFSET_DAYS


def compare_stages(a: StageRecord, b: StageRecord):
    """Compara dos registros solo si son de la misma especie y convención. Entre especies no hay equivalencia
    temporal automática: hace falta una correspondencia por homología documentada."""
    if a.species != b.species:
        raise OntologyError(f"sin equivalencia temporal automática entre {a.species} y {b.species}: "
                            "documente la homología anatómica que justifique la comparación")
    if a.convention != b.convention:
        raise OntologyError(f"convenciones distintas ({a.convention} y {b.convention}): conviértalas antes")
    if a.age is None or b.age is None:
        raise OntologyError("falta la edad en uno de los registros")
    return b.age - a.age
