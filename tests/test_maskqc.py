"""Control topológico de máscaras (geovida.maskqc) con casos construidos de topología conocida."""
import numpy as np
import pytest

from geovida import maskqc


def ball(n=40, r=12, c=None):
    c = c or (n / 2,) * 3
    z, y, x = np.mgrid[:n, :n, :n]
    return (x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2 <= r * r


def test_clean_ball_is_one_piece_and_stable():
    q = maskqc.topology_qc(ball())
    assert q["una_pieza_26"] and q["estable_en_adyacencia"] and q["betti_26_6"] == [1, 0, 0]
    assert q["fraccion_mayor_26"] == 1.0 and q["piezas_diminutas_26"] == 0


def test_corner_touching_voxel_changes_count_with_adjacency():
    m = ball()
    idx = np.argwhere(m)
    corner = idx[idx.sum(axis=1).argmax()] + 1          # vóxel que toca la bola solo por un vértice
    m[tuple(corner)] = True
    q = maskqc.topology_qc(m)
    assert q["componentes_26"] == 1 and q["componentes_6"] == 2 and not q["estable_en_adyacencia"]


def test_tiny_islands_are_counted_and_dropped_only_for_the_calculation():
    m = ball()
    m[1, 1, 1] = m[1, 1, 30] = True
    before = m.copy()
    q = maskqc.topology_qc(m)
    assert q["componentes_26"] == 3 and q["piezas_diminutas_26"] == 2 and q["voxeles_en_diminutas_26"] == 2
    assert q["betti_26_6_sin_diminutas"][0] == 1
    assert np.array_equal(m, before)                     # la máscara no se modifica


def test_cavity_is_reported_as_b2():
    m = ball(r=14) & ~ball(r=5)
    q = maskqc.topology_qc(m)
    assert q["betti_26_6"] == [1, 0, 1]


def test_empty_mask_and_summary():
    assert maskqc.topology_qc(np.zeros((5, 5, 5), bool))["vacia"]
    rows = [maskqc.topology_qc(ball()), maskqc.topology_qc(ball(r=14) & ~ball(r=5))]
    s = maskqc.summarize(rows)
    assert s["n"] == 2 and s["una_pieza_26"] == 1.0 and s["mediana_b2_26"] == pytest.approx(0.5)
