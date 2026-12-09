"""scripts/eval_asistente.py: el evaluador reproduce la búsqueda del portal v2 y mide sin tocar el conjunto."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("eval_asistente", ROOT / "scripts" / "eval_asistente.py")
ea = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ea)
TEMPLATE = (ROOT / "portal" / "v2" / "template.html").read_text(encoding="utf-8")


def test_stopwords_match_the_portal():
    js = re.search(r'const STOP = new Set\("([^"]+)"', TEMPLATE).group(1)
    assert set(js.split()) == ea.STOP


def test_guard_matches_the_portal():
    js = re.search(r"const GUARD = /(.+)/;", TEMPLATE).group(1)
    assert js == ea.GUARD.pattern


def test_ranking_formula_matches_the_portal():
    assert "boost * idf * f * 2.2 / (f + 1.2 * (.25 + .75 * d.len / IDX.avg))" in TEMPLATE
    assert "Math.log(1 + (N - IDX.df.get(w) + .5) / (IDX.df.get(w) + .5))" in TEMPLATE
    assert ".slice(0, 8)" in TEMPLATE and r"/^[a-z]{1,4}\d+[a-z]?$/" in TEMPLATE


def test_tokenizer_strips_accents_and_stopwords():
    assert ea.tok("¿Qué tamaño de vóxel tiene H27?") == ["tamano", "voxel", "tiene", "h27"]


def test_toy_index_ranks_the_matching_passage_first():
    P = [{"title": "Uno", "text": "vóxel de cincuenta micras", "type": "Doc", "path": "a"},
         {"title": "Dos", "text": "licencia CC BY", "type": "Doc", "path": "b"},
         {"title": "Portal", "text": "vóxel", "type": "Página del portal", "path": None}]
    hits = ea.Index(P).search("¿qué vóxel?")
    assert [h["path"] for h in hits] == ["a"]


def test_evaluation_covers_every_question_and_measures_abstention():
    out = ea.evaluate()
    qs = json.loads(ea.EVAL.read_text(encoding="utf-8"))["preguntas"]
    assert [r["id"] for r in out["filas"]] == [q["id"] for q in qs]
    for r in out["filas"]:
        assert ("abstencion" in r) == (r["tipo"] == "sin_respuesta")
    assert out["resumen"]["con_respuesta"] == 11


def test_committed_result_has_the_documented_summary():
    res = json.loads((ROOT / "results" / "asistente" / "evaluacion_v1.json").read_text(encoding="utf-8"))["resumen"]
    doc = (ROOT / "docs" / "asistente" / "RESULTADOS_EVALUACION_V1.md").read_text(encoding="utf-8")
    assert f"| fuente@k (11 preguntas) | {res['fuente@1']} | {res['fuente@3']} | {res['fuente@8']} |" in doc
    assert f"| evidencia@k (11 preguntas) | {res['evidencia@1']} | {res['evidencia@3']} | {res['evidencia@8']} |" in doc
    assert f"Fuente indexada: {res['fuente_indexada']} de 11" in doc and f"Abstención: {res['abstencion']} de 2" in doc
