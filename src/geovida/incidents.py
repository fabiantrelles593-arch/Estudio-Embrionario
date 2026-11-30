"""Registro estructurado de incidencias del software (mandato v3, §6.1).

Cada incidencia es una línea JSON en ``results/incidencias.jsonl`` (o en la ruta indicada), con los campos que pide
el mandato: identificador, módulo, entrada, parámetros, mensaje, estado, versión, resultado esperado y obtenido,
y condiciones de reproducción. La categoría debe ser una de ``CATEGORIES``.

No sustituye a ``docs/ERRATA.md``, que recoge errores ya entendidos y corregidos. Sirve para registrar fallos en el
momento en que ocurren, con lo necesario para reproducirlos.
"""
from __future__ import annotations

import json
import platform
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

CATEGORIES = (
    "lectura", "formato", "orientación", "calibración espacial", "resolución", "intensidad", "segmentación",
    "geometría", "topología", "estadística", "integración", "memoria", "visualización",
)
STATES = ("abierta", "reproducida", "corregida", "no reproducible", "descartada")


@dataclass
class Incident:
    module: str
    category: str
    message: str
    input_ref: str = ""                 # identificador o hash de la entrada; nunca datos personales
    parameters: dict = field(default_factory=dict)
    expected: str = ""
    obtained: str = ""
    reproduce: str = ""                 # orden o pasos para reproducirla
    state: str = "abierta"
    incident_id: str = ""
    version: str = ""
    timestamp: str = ""
    environment: dict = field(default_factory=dict)

    def validate(self) -> None:
        if self.category not in CATEGORIES:
            raise ValueError(f"categoría desconocida: {self.category!r}; usa una de {CATEGORIES}")
        if self.state not in STATES:
            raise ValueError(f"estado desconocido: {self.state!r}; usa uno de {STATES}")
        if not self.module or not self.message:
            raise ValueError("hacen falta el módulo y el mensaje")


def _version() -> str:
    try:
        from geovida import __version__
        return __version__
    except Exception:
        return "desconocida"


def record(incident: Incident, path="results/incidencias.jsonl") -> Incident:
    """Valida, completa (id, versión, fecha, entorno) y añade la incidencia al registro."""
    incident.validate()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = sum(1 for _ in p.open(encoding="utf-8")) if p.exists() else 0
    incident.incident_id = incident.incident_id or f"INC-{n + 1:04d}"
    incident.version = incident.version or _version()
    incident.timestamp = incident.timestamp or time.strftime("%Y-%m-%dT%H:%M:%S")
    incident.environment = incident.environment or {"python": platform.python_version(),
                                                    "sistema": platform.system()}
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(incident), ensure_ascii=False) + "\n")
    return incident


def load(path="results/incidencias.jsonl") -> list[Incident]:
    p = Path(path)
    if not p.exists():
        return []
    return [Incident(**json.loads(line)) for line in p.open(encoding="utf-8") if line.strip()]


def from_calibration(issues, *, module: str, input_ref: str, path="results/incidencias.jsonl") -> list[Incident]:
    """Registra como incidencias los errores de ``geovida.calibcheck`` (los avisos no)."""
    out = []
    for i in issues:
        if i.severity == "error":
            out.append(record(Incident(module=module, category=i.category, message=i.message, input_ref=input_ref,
                                       parameters=i.detail, expected="imagen y máscara coherentes",
                                       obtained=i.message), path))
    return out
