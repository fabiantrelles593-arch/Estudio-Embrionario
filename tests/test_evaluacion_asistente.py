"""Conjunto de evaluación del asistente v1 (docs/asistente/EVALUACION_V1.json): cada respuesta esperada tiene su
fuente y su evidencia literal en el repositorio, para que el conjunto mismo no invente nada (auditoría v3, §8)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = json.loads((ROOT / "docs" / "asistente" / "EVALUACION_V1.json").read_text(encoding="utf-8"))


def test_ids_are_unique_and_types_known():
    ids = [q["id"] for q in EVAL["preguntas"]]
    assert len(ids) == len(set(ids))
    assert {q["tipo"] for q in EVAL["preguntas"]} <= {"dato", "resultado", "etica", "licencia", "metodo", "alcance",
                                                      "sin_respuesta"}


def test_every_answer_is_grounded_in_its_source():
    for q in EVAL["preguntas"]:
        if q["tipo"] == "sin_respuesta":
            assert q["fuente"] is None and q["evidencia"] is None
            continue
        src = ROOT / q["fuente"]
        assert src.exists(), f"{q['id']}: no existe {q['fuente']}"
        assert q["evidencia"] in src.read_text(encoding="utf-8"), f"{q['id']}: la evidencia no está en {q['fuente']}"


def test_includes_questions_without_answer():
    assert sum(q["tipo"] == "sin_respuesta" for q in EVAL["preguntas"]) >= 2
