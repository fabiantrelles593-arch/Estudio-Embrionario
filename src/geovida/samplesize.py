"""Planificación de tamaño muestral para comparar volúmenes de órganos entre dos grupos (p. ej. mutantes frente a
controles de MusMorph), a partir de la variación **medida** entre controles.

Modelo: volumen log-normal con el mismo coeficiente de variación (CV) en los dos grupos; prueba t bilateral sobre
log(volumen), aproximación normal. La desviación típica en escala logarítmica es σ = √(ln(1 + CV²)).

* ``detectable_ratio``: cociente de volúmenes (mutante / control) detectable con la potencia pedida.
* ``n_required``: mutantes necesarios para detectar un cociente dado con ``n_ctl`` controles.

Planificación, no resultado: el CV de controles de un atlas propagado mezcla biología, edad dentro de la etapa
nominal y error de registro (``docs/trace/RESULTADOS_PERFILES_MUSMORPH.md``).
"""
from __future__ import annotations

import math

from scipy.stats import norm


def log_sd(cv: float) -> float:
    if cv <= 0:
        raise ValueError("el CV debe ser positivo")
    return math.sqrt(math.log1p(cv * cv))


def detectable_ratio(cv: float, n_mut: int, n_ctl: int, alpha: float = 0.05, power: float = 0.80, n_tests: int = 1) -> float:
    """Cociente > 1 detectable (el de reducción es su inverso). ``n_tests`` aplica Bonferroni a ``alpha``."""
    if n_mut < 2 or n_ctl < 2:
        raise ValueError("hacen falta al menos 2 por grupo")
    z = norm.ppf(1 - alpha / n_tests / 2) + norm.ppf(power)
    return math.exp(z * log_sd(cv) * math.sqrt(1 / n_mut + 1 / n_ctl))


def n_required(cv: float, ratio: float, n_ctl: int, alpha: float = 0.05, power: float = 0.80, n_tests: int = 1,
               n_max: int = 100_000) -> int | None:
    """Mutantes mínimos para detectar ``ratio`` (≠ 1). ``None`` si ni con infinitos mutantes basta con esos controles."""
    if ratio <= 0 or ratio == 1:
        raise ValueError("el cociente debe ser positivo y distinto de 1")
    d = abs(math.log(ratio))
    z = norm.ppf(1 - alpha / n_tests / 2) + norm.ppf(power)
    q = (d / (z * log_sd(cv))) ** 2                         # hace falta 1/n_mut + 1/n_ctl ≤ q
    rest = q - 1 / n_ctl
    if rest <= 0:
        return None
    n = max(2, math.ceil(1 / rest - 1e-9))
    return n if n <= n_max else None
