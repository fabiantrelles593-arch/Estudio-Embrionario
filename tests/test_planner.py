"""Planificador de análisis y resúmenes técnicos (``geovida.planner``, bloque VIII)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

from geovida import planner, weblab

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_combination_has_a_plan_with_a_known_state():
    plans = planner.all_plans()
    expected = sum(len(planner.SCALES_FOR[d]) for d in planner.SOURCES) * len(planner.OBJECTIVES)
    assert len(plans) == expected == len({p["clave"] for p in plans})
    for p in plans:
        assert p["estado"] in ("disponible", "no_disponible")
        assert p["alcance"] == planner.NOT_CLINICAL
        if p["estado"] == "disponible":
            assert p["pasos"] and p["bloqueo"] is None
        else:
            assert not p["pasos"] and p["bloqueo"], p["clave"]


def test_operations_pages_and_sources_exist():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    pages = set(re.findall(r'<section class="view" data-view="([a-z0-9-]+)"', tpl))
    assert "planificador" in pages
    assert set(planner.PAGES) <= pages
    for p in planner.all_plans():
        for s in p["pasos"]:
            assert s["pagina"] in planner.PAGES
            if s["operacion"] is not None:
                assert s["operacion"] in weblab.OPS, s
            for m in s["modulos"]:
                assert (ROOT / "src" / "geovida" / f"{m}.py").is_file(), m
        for f in p["fuentes"]:
            assert (ROOT / f).is_file(), f
        for text in filter(None, [p["bloqueo"], p["alternativa"]]):
            for fn in re.findall(r"geovida\.(\w+)\.(\w+)\(", text):
                mod = __import__(f"geovida.{fn[0]}", fromlist=[fn[1]])
                assert hasattr(mod, fn[1]), fn


def test_unknown_scale_never_promises_millimetres():
    assert "escala" in planner.plan("forma", "propios_3d", "desconocida")["bloqueo"]
    for p in planner.all_plans():
        if p["escala"] == "desconocida":
            assert p["estado"] == "no_disponible", p["clave"]
            assert "mm" not in " ".join(p["limites"] + p["comprobaciones"])


def test_honest_refusals():
    assert planner.plan("crecimiento", "catalogo")["estado"] == "disponible"
    assert any("longitudinal" in x for x in planner.plan("crecimiento", "catalogo")["limites"])
    assert planner.plan("grupos", "ninguno")["estado"] == "no_disponible"
    seg2d = planner.plan("segmentacion", "propios_2d", "conocida")
    assert seg2d["estado"] == "disponible" and seg2d["pasos"][0]["operacion"] == "2d.acuerdo"
    assert any("no es exactitud" in x for x in seg2d["limites"])
    assert planner.plan("segmentacion", "propios_2d", "desconocida")["estado"] == "no_disponible"
    seg3d = planner.plan("segmentacion", "propios_3d", "conocida")
    assert seg3d["estado"] == "disponible" and seg3d["pasos"][0]["operacion"] == "3d.acuerdo"
    assert any("no es exactitud" in x for x in seg3d["limites"])
    assert planner.plan("segmentacion", "propios_3d", "desconocida")["estado"] == "no_disponible"
    assert planner.plan("sintetico", "catalogo")["estado"] == "no_disponible"
    for p in planner.all_plans():
        if p["datos"] == "ninguno" and p["estado"] == "disponible":
            assert any("sintétic" in x or "simulación" in x for x in p["limites"]), p["clave"]


def test_plan_rejects_bad_choices():
    with pytest.raises(ValueError):
        planner.plan("diagnostico", "catalogo")
    with pytest.raises(ValueError):
        planner.plan("forma", "propios_2d")      # falta decir si se conoce la escala
    with pytest.raises(ValueError):
        planner.plan("forma", "catalogo", "desconocida")


def test_summary_is_extractive_and_keeps_evidence_groups_apart():
    s = planner.technical_summary(REGISTRY, "motor", "cert")
    by_id = {e["id"]: e for e in REGISTRY["estudios"]}
    assert s["n"] == sum(e["motor"] == "cert" for e in REGISTRY["estudios"]) == sum(x["n"] for x in s["secciones"])
    for sec in s["secciones"]:
        assert {e["grupo"] for e in REGISTRY["estudios"] if e["id"] in {x["id"] for x in sec["estudios"]}} == {sec["grupo"]}
        for x in sec["estudios"]:
            src = by_id[x["id"]]
            assert x["resumen"] == src["resumen"] and x["doc"] == src["doc"] and x["estado"] == src["estado"]
    with pytest.raises(ValueError):
        planner.technical_summary(REGISTRY, "especie", "humano")


def test_versioned_payload_matches_the_code():
    build = _load("build_planificador", "scripts/build_planificador.py")
    assert (ROOT / "portal" / "planificador.json").read_text(encoding="utf-8") == build.render(), \
        "portal/planificador.json está desactualizado: ejecute scripts/build_planificador.py"
