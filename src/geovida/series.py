"""Series temporales con identidad del espécimen: la base de datos del motor 4D (x, y, z, t).

Cuatro tipos de serie que no se deben confundir (AUDITORIA_V5 §2; orden V4.1 §5):

* ``longitudinal``: el **mismo** espécimen observado en dos o más tiempos;
* ``transversal``: especímenes distintos, cada uno observado una vez;
* ``pseudotiempo``: un orden temporal **estimado** sobre datos transversales;
* ``simulacion``: datos generados por un modelo.

``validate`` comprueba que el tipo declarado es compatible con los datos y se niega en los casos que llevan a
conclusiones falsas: llamar longitudinal a una serie sin especímenes repetidos, mezclar escalas de estadificación de
especies distintas (Carnegie es humana; Theiler, de ratón; Kimmel, de pez cebra) o presentar como observada una
serie simulada. ``growth_rates`` calcula tasas de crecimiento **por espécimen** solo si la serie es longitudinal; con
datos transversales devuelve la tendencia de la cohorte y la etiqueta como tal.

Este módulo no contiene datos: el proyecto no tiene hoy ninguna serie longitudinal real (H17 la espera).
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

KINDS = ("longitudinal", "transversal", "pseudotiempo", "simulacion")
STAGE_SYSTEMS = {"Carnegie": "Homo sapiens", "Theiler": "Mus musculus", "Kimmel": "Danio rerio"}
TIME_BASES = ("edad_embrionaria_dias", "edad_gestacional_dias", "horas_post_fecundacion", "dias_post_coito",
              "etapa_ordinal", "tiempo_simulado")


class SeriesError(ValueError):
    """La serie no es lo que dice ser."""


@dataclass(frozen=True)
class Observation:
    specimen_id: str
    t: float
    time_basis: str
    organism: str
    modality: str
    measures: dict = field(default_factory=dict)
    stage: str | None = None
    stage_system: str | None = None
    source: str = ""

    def __post_init__(self):
        if not self.specimen_id:
            raise SeriesError("cada observación necesita el identificador de su espécimen")
        if self.time_basis not in TIME_BASES:
            raise SeriesError(f"base temporal desconocida: {self.time_basis!r}; use una de {TIME_BASES}")
        if not math.isfinite(self.t):
            raise SeriesError(f"{self.specimen_id}: tiempo no finito")
        if self.stage_system is not None:
            if self.stage_system not in STAGE_SYSTEMS:
                raise SeriesError(f"escala de estadios desconocida: {self.stage_system!r}")
            if STAGE_SYSTEMS[self.stage_system] != self.organism:
                raise SeriesError(f"{self.specimen_id}: la escala {self.stage_system} es de "
                                  f"{STAGE_SYSTEMS[self.stage_system]}, no de {self.organism}")


@dataclass
class TemporalSeries:
    kind: str
    observations: list[Observation]
    description: str = ""

    def by_specimen(self) -> dict[str, list[Observation]]:
        out = defaultdict(list)
        for o in self.observations:
            out[o.specimen_id].append(o)
        return {k: sorted(v, key=lambda o: o.t) for k, v in out.items()}


def observed_structure(observations: list[Observation]) -> str:
    """Lo que dicen los datos, sin mirar la declaración: ``longitudinal``, ``transversal`` o ``mixta``."""
    counts = defaultdict(set)
    for o in observations:
        counts[o.specimen_id].add(o.t)
    repeated = sum(len(ts) >= 2 for ts in counts.values())
    if repeated == 0:
        return "transversal"
    return "longitudinal" if repeated == len(counts) else "mixta"


def validate(series: TemporalSeries) -> dict:
    """Devuelve un resumen si la serie es coherente; si no, ``SeriesError`` con el motivo."""
    if series.kind not in KINDS:
        raise SeriesError(f"tipo desconocido: {series.kind!r}; use uno de {KINDS}")
    obs = series.observations
    if not obs:
        raise SeriesError("serie vacía")
    bases = {o.time_basis for o in obs}
    if len(bases) > 1:
        raise SeriesError(f"bases temporales mezcladas: {sorted(bases)}; conviértalas antes a una sola")
    organisms = {o.organism for o in obs}
    if len(organisms) > 1:
        raise SeriesError(f"organismos mezclados en una serie: {sorted(organisms)}; las escalas no se convierten entre especies")
    seen = set()
    for o in obs:
        if (o.specimen_id, o.t) in seen:
            raise SeriesError(f"{o.specimen_id}: dos observaciones en el mismo tiempo {o.t}")
        seen.add((o.specimen_id, o.t))
    sim = [o for o in obs if o.time_basis == "tiempo_simulado" or o.source.startswith("simulación")]
    if series.kind == "simulacion" and len(sim) != len(obs):
        raise SeriesError("serie declarada simulada con observaciones que no vienen de una simulación")
    if series.kind != "simulacion" and sim:
        raise SeriesError("hay observaciones simuladas en una serie que no se declara simulada")
    structure = observed_structure(obs)
    if series.kind == "longitudinal" and structure != "longitudinal":
        raise SeriesError(f"serie declarada longitudinal, pero los datos son {structure}: "
                          "cada espécimen debe observarse al menos dos veces")
    if series.kind in ("transversal", "pseudotiempo") and structure != "transversal":
        raise SeriesError(f"serie declarada {series.kind}, pero hay especímenes repetidos ({structure}); "
                          "declárela longitudinal o separe las observaciones")
    sp = series.by_specimen()
    return {"tipo": series.kind, "estructura_observada": structure, "organismo": organisms.pop(),
            "base_temporal": bases.pop(), "especimenes": len(sp), "observaciones": len(obs),
            "tiempos_por_especimen_max": max(len(v) for v in sp.values()),
            "etiqueta": LABELS[series.kind]}


LABELS = {
    "longitudinal": "Seguimiento del mismo espécimen en el tiempo",
    "transversal": "Especímenes distintos, uno por tiempo: no es seguimiento",
    "pseudotiempo": "Orden temporal estimado sobre especímenes distintos: no es seguimiento",
    "simulacion": "Simulación: no es una secuencia observada",
}


def _slope(ts, ys) -> float:
    n = len(ts)
    mt, my = sum(ts) / n, sum(ys) / n
    sxx = sum((t - mt) ** 2 for t in ts)
    return sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / sxx if sxx else float("nan")


def growth_rates(series: TemporalSeries, measure: str = "volume") -> dict:
    """Pendiente de ln(medida) frente al tiempo.

    Longitudinal: una tasa por espécimen y su mediana. Cualquier otro tipo: una sola tendencia de cohorte, etiquetada,
    porque con un punto por espécimen no existe una tasa individual."""
    summary = validate(series)
    pts = [(o.specimen_id, o.t, o.measures.get(measure)) for o in series.observations]
    pts = [(s, t, v) for s, t, v in pts if v is not None and v > 0]
    if series.kind == "longitudinal":
        per = defaultdict(list)
        for s, t, v in pts:
            per[s].append((t, math.log(v)))
        rates = {s: _slope([p[0] for p in v], [p[1] for p in v]) for s, v in per.items() if len(v) >= 2}
        vals = sorted(r for r in rates.values() if math.isfinite(r))
        med = vals[len(vals) // 2] if len(vals) % 2 else (sum(vals[len(vals) // 2 - 1:len(vals) // 2 + 1]) / 2 if vals else float("nan"))
        return {**summary, "medida": measure, "tasas_por_especimen": rates, "tasa_mediana": med}
    if len({t for _, t, _ in pts}) < 2:
        return {**summary, "medida": measure, "tendencia_cohorte": float("nan"), "aviso": "menos de dos tiempos"}
    return {**summary, "medida": measure, "tendencia_cohorte": _slope([p[1] for p in pts], [math.log(p[2]) for p in pts]),
            "aviso": "Tendencia de la cohorte, no tasa individual: cada espécimen se observó una vez."}
