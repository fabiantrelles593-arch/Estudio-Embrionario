"""Bloque IX: el informe de investigación de 13 apartados (geovida.report) a partir de registros reales del motor."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from geovida import report, weblab

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def records():
    out = []
    for op, params, kind in weblab.PARITY_CASES:
        data, fn = weblab._case_bytes(kind) if kind else (None, None)
        if kind == "png_imagen_y_etiquetas":
            continue
        if params.get("sha256_tira") == "auto":
            params = {**params, "sha256_tira": weblab._sha(data)}
        out.append(weblab.execute(op, params, data, fn)["record"])
    return out


def _section(md: str, n: int) -> str:
    return md.split(f"\n## {n}. ")[1].split("\n## ")[0]


def test_every_operation_of_the_engine_has_a_method_sheet():
    assert set(report.METHODS) == set(weblab.OPS)
    for op, m in report.METHODS.items():
        assert {"pregunta", "procedimiento", "formulas", "limitaciones", "referencias", "incertidumbre"} <= set(m), op
        assert set(m["referencias"]) <= set(report.REF), op


def test_report_has_the_thirteen_sections_in_order(records):
    for rec in records:
        md = report.markdown(rec)
        assert re.findall(r"^## (\d+)\. (.+)$", md, re.M) == [(str(i + 1), t) for i, t in enumerate(report.TITLES)]


def test_report_only_restates_the_record(records):
    rec = next(r for r in records if r["module"] == "weblab.3d.fantoma")
    md = report.markdown(rec)
    assert rec["id"] in _section(md, 1) and rec["started"] in _section(md, 1)
    assert rec["input"]["sha256"] in _section(md, 3) and "ninguno: sintético" in _section(md, 3)
    for name, blob in rec["version"].items():
        assert f"| {name} | {blob} |" in _section(md, 13)
    assert rec["entorno"]["numpy"] in _section(md, 13)
    assert "find-object" in _section(md, 13)
    assert report.record_sha256(rec) in _section(md, 1)
    assert report.markdown(rec) == md                 # determinista sin fecha de informe
    assert "Fecha del informe | 2026-12-14T10:00:00Z" in report.markdown(rec, "2026-12-14T10:00:00Z")


def test_abstentions_rejections_and_errors_are_kept_with_their_status(records):
    cert = next(r for r in records if r["status"] == "abstiene")
    assert "Abstención" in _section(report.markdown(cert), 8)
    rejected = weblab.execute("3d.fantoma", {})["record"]
    md = report.markdown(rejected)
    assert "No evaluable" in _section(md, 8) and "falta el grosor t" in _section(md, 8)
    assert report.NOT_RECORDED in _section(md, 1)     # sin identificador: se dice, no se inventa
    err = {"module": "weblab.2d.mascara", "status": "error", "errors": ["ValueError: x\ntraza"], "result": {}}
    assert "Error de cálculo" in _section(report.markdown(err), 8) and "ValueError: x" in report.markdown(err)


def test_graph_data_are_series_not_triples(records):
    scale = next(r for r in records if r["module"].startswith("weblab.5d.escala"))
    g = _section(report.markdown(scale), 9)
    assert "**niveles** (3 filas)" in g and "| k |" in g
    cert = next(r for r in records if r["module"] == "weblab.cert.fantoma")
    assert "no produce series" in _section(report.markdown(cert), 9)


def test_synthetic_models_carry_their_label_and_equation(records):
    rd = next(r for r in records if r["module"].startswith("weblab.sint.rd"))
    md = report.markdown(rd)
    assert "MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL" in _section(md, 11)
    assert "Pearson JE (1993)" in _section(md, 12)
    flow = next(r for r in records if r["module"].startswith("weblab.sint.flujo"))
    assert "Declarada en el registro (ecuacion)" in _section(report.markdown(flow), 5)


def test_report_never_claims_clinical_use(records):
    for rec in records:
        md = report.markdown(rec).lower()
        assert "no es un informe clínico" in md
        assert "diagnóstico:" not in md and "recomendación clínica" not in md


def test_cli_writes_the_report_next_to_the_record(records, tmp_path):
    path = tmp_path / "registro.json"
    path.write_text(json.dumps(records[0], ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "informe.py"), str(path)], check=True, capture_output=True)
    md = (tmp_path / "registro.informe.md").read_text(encoding="utf-8")
    assert md.count("\n## ") == 13 and "Fecha del informe" in md


def test_the_lab_asks_python_for_the_report():
    tpl = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")
    assert "report.markdown(_rec" in tpl and "Informe de investigación (13 apartados)" in tpl
    assert "# Informe de ejecución GEOVIDA" not in tpl        # el informe ya no se escribe en JavaScript
    assert "report" in weblab.BROWSER_MODULES
