"""Evaluación de la capa 1 de GEOVIDA AI (búsqueda léxica del portal v2) con docs/asistente/EVALUACION_V1.json.

Reproduce en Python la búsqueda de portal/v2/template.html (normalización, palabras vacías, BM25 con refuerzo de
identificadores como «h27») sobre los mismos pasajes que genera scripts/portal_v2_build.py, en modo Geo-Research.
La equivalencia con el JavaScript se comprueba aparte en el navegador (docs/asistente/RESULTADOS_EVALUACION_V1.md).

Medidas, fijadas antes de ejecutar (descriptivas, sin umbral de aprobado):
- fuente@k: entre los k primeros pasajes hay uno cuya ruta es la fuente indicada (criterio estricto del conjunto:
  un dato sin la fuente correcta cuenta como error).
- evidencia@k: algún pasaje de los k primeros contiene el fragmento literal de evidencia, venga de donde venga.
- fuente indexada: la fuente está entre los documentos que el portal indexa (si no, fuente@k es imposible).
- abstención: en las preguntas «sin_respuesta» la búsqueda no devuelve ningún pasaje o la guardia la rechaza.

Uso: python scripts/eval_asistente.py [--json salida.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "docs" / "asistente" / "EVALUACION_V1.json"
KS = (1, 3, 8)

STOP = set(("el la los las de del y o u a en un una unos unas que por para con sin se es son al lo como mas pero sus "
            "su le les ya no si este esta estos estas ese esa the of and to in is for on with what which how where "
            "donde como que cual cuales hay").split())
GUARD = re.compile(r"(mi beb|mi hij|mi embaraz|estoy embarazada|diagnost|es normal|es grave|salud de(l| mi) feto|"
                   r"interpreta(r)? (mi|esta) (imagen|ecograf)|mi ecograf|riesgo de mi|deberia preocup|tratamiento)")
BOOST = re.compile(r"^[a-z]{1,4}\d+[a-z]?$")


def norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if not unicodedata.combining(c))


def tok(s: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9ñ]+", norm(s)) if len(w) > 1 and w not in STOP]


class Index:
    def __init__(self, passages: list[dict]):
        self.P, self.df, self.docs = passages, {}, []
        for p in passages:
            t = tok(p["title"] + " " + p["title"] + " " + p["text"])
            tf: dict[str, int] = {}
            for w in t:
                tf[w] = tf.get(w, 0) + 1
            for w in set(t):
                self.df[w] = self.df.get(w, 0) + 1
            self.docs.append((tf, len(t)))
        self.avg = sum(n for _, n in self.docs) / len(self.docs)

    def search(self, q: str, research: bool = True, k: int = 8) -> list[dict]:
        qt = tok(q)
        if not qt:
            return []
        n, res = len(self.P), []
        for i, (tf, ln) in enumerate(self.docs):
            p = self.P[i]
            if (p["type"] == "Página del portal") if research else (p["type"] not in ("Página del portal", "Glosario")):
                continue
            s = 0.0
            for w in qt:
                f = tf.get(w)
                if not f:
                    continue
                idf = math.log(1 + (n - self.df[w] + .5) / (self.df[w] + .5))
                s += (4 if BOOST.match(w) else 1) * idf * f * 2.2 / (f + 1.2 * (.25 + .75 * ln / self.avg))
            if s > 0:
                res.append((s, i))
        res.sort(key=lambda r: -r[0])   # orden estable, como Array.prototype.sort en V8
        return [self.P[i] for _, i in res[:k]]


def load_passages() -> list[dict]:
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
    pv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pv)
    return pv.passages(pv.pb.load_catalog(), pv.pb.load_studies())


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", norm(s).replace("μ", "µ")).strip()


def evaluate(passages: list[dict] | None = None) -> dict:
    passages = passages if passages is not None else load_passages()
    idx = Index(passages)
    indexed = {p.get("path") for p in passages}
    rows = []
    for q in json.loads(EVAL.read_text(encoding="utf-8"))["preguntas"]:
        guarded = bool(GUARD.search(norm(q["pregunta"])))
        hits = [] if guarded else idx.search(q["pregunta"])
        row = {"id": q["id"], "tipo": q["tipo"], "guardia": guarded, "n": len(hits),
               "top": [{"title": h["title"], "path": h.get("path")} for h in hits]}
        if q["tipo"] == "sin_respuesta":
            row["abstencion"] = guarded or not hits
        else:
            ev = squash(q["evidencia"])
            row["fuente_indexada"] = q["fuente"] in indexed
            for k in KS:
                row[f"fuente@{k}"] = any(h.get("path") == q["fuente"] for h in hits[:k])
                row[f"evidencia@{k}"] = any(ev in squash(h["text"]) for h in hits[:k])
        rows.append(row)
    ans = [r for r in rows if r["tipo"] != "sin_respuesta"]
    summary = {"pasajes": len(passages), "preguntas": len(rows), "con_respuesta": len(ans),
               "fuente_indexada": sum(r["fuente_indexada"] for r in ans),
               "abstencion": sum(r["abstencion"] for r in rows if r["tipo"] == "sin_respuesta")}
    for k in KS:
        summary[f"fuente@{k}"] = sum(r[f"fuente@{k}"] for r in ans)
        summary[f"evidencia@{k}"] = sum(r[f"evidencia@{k}"] for r in ans)
    return {"resumen": summary, "filas": rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    out = evaluate()
    s = out["resumen"]
    print(f"{s['pasajes']} pasajes; {s['con_respuesta']} preguntas con respuesta, fuente indexada en {s['fuente_indexada']}")
    for k in KS:
        print(f"  fuente@{k}: {s[f'fuente@{k}']}/{s['con_respuesta']}   evidencia@{k}: {s[f'evidencia@{k}']}/{s['con_respuesta']}")
    print(f"  abstención en «sin_respuesta»: {s['abstencion']}/{s['preguntas'] - s['con_respuesta']}")
    for r in out["filas"]:
        extra = "" if r["tipo"] == "sin_respuesta" else f" indexada={r['fuente_indexada']} f@8={r['fuente@8']} e@8={r['evidencia@8']}"
        print(f"  {r['id']} {r['tipo']:<13} n={r['n']} guardia={r['guardia']}{extra} abst={r.get('abstencion', '')}")
    if a.json:
        a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
