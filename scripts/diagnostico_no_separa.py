"""Diagnóstico del defecto de «no separa» (TAMANO_MUESTRAL_SEPARACION.md §4), reproducible (29 nov 2026).

Motivo: la nota del 26 nov daba «140 de 144 "no separa" tenían 0 fallos entre los no verdes» a partir de una ejecución
auxiliar que no quedó en el repositorio. Este script la rehace con semilla fija, la misma regla
(``power_separation.verdict``) y el mismo número de simulaciones que la tabla principal (1000 por celda).

Para cada tamaño del escenario nulo (5 % / 5 %) cuenta: simulaciones, veredictos «no separa» y, de ellos, cuántos tenían
0 fallos entre los no verdes. Simulación pura: no lee datos.

Uso: python scripts/diagnostico_no_separa.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import power_separation as ps  # noqa: E402

SEED = 20261129
SIZES = (40, 200)


def diagnose(n: int, n_sim: int, rng: np.random.Generator, p: float = 0.05) -> dict:
    no_sep = zero_fail = 0
    for _ in range(n_sim):
        green = rng.random(n) < ps.GREEN_FRACTION
        bad = rng.random(n) < p
        if ps.verdict(green, bad, rng) == "no separa":
            no_sep += 1
            zero_fail += int(not (bad & ~green).any())
    return {"casos": n, "simulaciones": n_sim, "no_separa": no_sep, "no_separa_sin_fallos_en_no_verdes": zero_fail}


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    for n in SIZES:
        print(diagnose(n, 1000, rng), flush=True)
