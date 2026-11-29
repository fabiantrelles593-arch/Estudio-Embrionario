"""Contraste de geovida con SciPy (Procrustes) y con un recuento cúbico independiente (χ); versión corta del script."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "contraste_herramientas", Path(__file__).resolve().parents[1] / "scripts" / "contraste_herramientas.py")
ch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ch)


def test_procrustes_coincide_con_scipy():
    r = ch.c1(n_pairs=200)
    assert r["sin_reflexion"] > 0 and r["con_reflexion"] > 0
    assert r["cumple"], r


def test_euler_coincide_con_recuento_cubico():
    r = ch.c2(n_masks=60)
    assert r["cumple"], r
