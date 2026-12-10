"""scripts/pyodide_probe.py: la sonda que se ejecuta igual en CPython y en Pyodide (entrega E)."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
_spec = importlib.util.spec_from_file_location("pyodide_probe", ROOT / "scripts" / "pyodide_probe.py")
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)


def test_probe_runs_without_human_images_and_recovers_known_topology():
    out = pp.probe(None)
    assert "2d_hc18_anotacion" not in out
    assert [out["3d_esfera"][k] for k in ("b0_26", "b1_26", "b2_26")] == [1, 0, 0]
    assert [out["3d_esfera_hueca"][k] for k in ("b0_26", "b1_26", "b2_26")] == [1, 0, 1]
    assert [out["3d_toro"][k] for k in ("b0_26", "b1_26", "b2_26")] == [1, 1, 0]
    assert out["5d_escala"]["status"] == "ok" and len(out["5d_escala"]["niveles"]) == 3
    assert abs(out["2d_disco"]["circularidad"] - 1) < 0.02


def test_probe_is_deterministic():
    assert pp.compare(pp.probe(None), pp.probe(None)) == []


def test_compare_reports_real_differences_and_ignores_the_environment():
    a = {"entorno": {"python": "3.13"}, "x": 1.0, "b": [1, 0, 0], "s": "ok"}
    assert pp.compare(a, {"entorno": {"python": "3.14"}, "x": 1.0 + 1e-9, "b": [1, 0, 0], "s": "ok"}) == []
    assert pp.compare(a, {"entorno": {}, "x": 1.1, "b": [1, 1, 0], "s": "ok"}) == ["/b[1]: 0 frente a 1", "/x: 1.0 frente a 1.1"]


def test_lab_page_loads_pyodide_only_from_the_pinned_cdn_and_sends_nothing():
    page = (ROOT / "portal" / "pyodide_lab" / "index.html").read_text(encoding="utf-8")
    assert 'const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";' in page
    assert "method:" not in page and "POST" not in page and "localStorage" not in page
    for m in ("demo_runs", "measure", "topology", "twod", "scaleaxis", "segment", "h27"):
        assert f'"{m}"' in page and (ROOT / "src" / "geovida" / f"{m}.py").exists()
