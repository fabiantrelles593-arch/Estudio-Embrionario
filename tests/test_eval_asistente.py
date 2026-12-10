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


def test_coverage_matches_the_portal_rule():
    assert "/ N <= 0.1" in TEMPLATE and "coverage(qt, hits[0]) < D.abstainC" in TEMPLATE
    P = [{"title": "A", "text": "licencia del motor", "type": "Doc", "path": "a"}] + \
        [{"title": f"R{i}", "text": "relleno comun", "type": "Doc", "path": None} for i in range(20)]
    idx = ea.Index(P)
    assert ea.coverage(idx, "¿licencia del motor?", P[0]) == 1.0
    assert ea.coverage(idx, "¿licencia de pollo?", P[0]) == 0.5


def test_threshold_in_the_portal_is_the_one_the_rule_chose_on_v1():
    res = json.loads((ROOT / "results" / "asistente" / "evaluacion_v2.json").read_text(encoding="utf-8"))
    assert ea_build_c() == res["c_elegido_con_v1"] == 0.3


def ea_build_c():
    spec = importlib.util.spec_from_file_location("pv2", ROOT / "scripts" / "portal_v2_build.py")
    pv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pv)
    return pv.ABSTAIN_C


def test_v2_result_document_matches_the_committed_numbers():
    res = json.loads((ROOT / "results" / "asistente" / "evaluacion_v2.json").read_text(encoding="utf-8"))
    doc = (ROOT / "docs" / "asistente" / "RESULTADOS_EVALUACION_V2.md").read_text(encoding="utf-8")
    old, new = res["v2_anterior"]["resumen"], res["v2_nuevo"]["resumen"]
    assert f"| Pasajes indexados | {old['pasajes']} | {new['pasajes']} |" in doc
    assert f"| **fuente@3 (de 16)** | {old['fuente@3']} | {new['fuente@3']} |" in doc
    assert f"| **Abstenciones correctas (de 5)** | {old['abstencion']} | {new['abstencion']} |" in doc
    assert f"| **Abstenciones falsas (de 16)** | {old['abstenciones_falsas']} | **{new['abstenciones_falsas']}** |" in doc
    assert f"| evidencia@8 | {old['evidencia@8']} | **{new['evidencia@8']}** |" in doc
