"""H34 (docs/h34/PREREGISTRO_H34_BORRADOR.md): incluye la puerta G1 (control sintético) del §4."""
import math

import numpy as np

from geovida import h34


def test_constants_match_preregistration():
    assert (h34.K0_PRIMARY, h34.K0_SECONDARY, h34.WINDOW) == (2, 4, 64)
    assert (h34.N_BOOT, h34.SEED) == (2000, 20261208)
    assert (h34.MIN_PER_CLASS, h34.MIN_HEADS_PER_CLASS, h34.MIN_SIGNAL) == (30, 4, 10)
    assert h34.G1_DELTA_MIN == 0.2 and h34.MEMORY_LIMIT_BYTES == int(2.5e9)
    assert h34.HEADS == ("E145", "E155", "E165", "E175", "E185")


def test_gate_g1_phantom_passes():
    g = h34.gate_phantom()
    assert g["passed"] and g["n_error"] > 0 and g["n_S"] > 0


def test_delta_r_and_sens_spec():
    assert h34.delta_r([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0
    assert h34.delta_r([1, 0, 1, 0], [1, 1, 0, 0]) == 0.0
    assert math.isnan(h34.delta_r([1, 0], [1, 1]))
    assert h34.sens_spec([1, 1, 0, 0], [1, 0, 0, 1]) == (0.5, 0.5)


def test_margin_empty_and_ball():
    assert h34.margin(np.zeros((8, 8, 8), bool)) == 0.0
    x, y, z = np.indices((24, 24, 24)) - 11.5
    assert h34.margin(x * x + y * y + z * z <= 64) == 2.0


def test_window_rows_hole_closed_by_coarsening():
    m = np.zeros((64, 64, 64), dtype=bool)
    m[20:24, 8:56, 8:56] = True                          # lámina de 4 vóxeles
    m[20:24, 31:33, 31:33] = False                       # agujero de 2 × 2: túnel nativo
    rows = {r["k0"]: r for r in h34.window_rows(m, "x")}
    assert rows[2]["betti_1"] == [1, 1, 0]
    assert rows[2]["betti_k0"] == [1, 0, 0] and rows[2]["error"]   # ×2 cierra el agujero
    assert not rows[2]["S"]                                         # ×4 tampoco lo ve: fallo silencioso
    assert 0.0 <= rows[2]["m"] <= 2.0


def test_statistics_and_gates():
    rng = np.random.default_rng(0)
    rows = []
    for h in "abcde":
        for _ in range(60):
            s = bool(rng.random() < 0.3)
            err = bool(rng.random() < (0.8 if s else 0.1))
            rows.append({"head": h, "k0": 2, "error": err, "S": s, "m": rng.choice([0.0, 0.6, 1.0, 2.0])})
    st = h34.statistics(rows, 2)
    assert st["delta_R"]["value"] > 0.5 and st["verdicts"]["H34a"] and st["verdicts"]["H34b"]
    assert st["n_windows"] == 300
    assert h34.gate_counts(rows, 2)["passed"] and h34.gate_signal(rows, 2)["passed"]
    assert not h34.gate_signal([r for r in rows if not r["S"]], 2)["passed"]
