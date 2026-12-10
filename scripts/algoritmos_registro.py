"""Registro de algoritmos de geovida descubierto por inspección del código (Mandato V11 §3).

No se redacta a mano: lee cada módulo de ``src/geovida`` con ``ast`` y anota, por función o clase pública, su
primera línea de documentación, los archivos de ``tests/`` que importan el módulo y si el laboratorio web la ejecuta
(``geovida.weblab`` la llama directamente o a través de ``demo_runs``). Los scripts ``scripts/run_*.py`` y
``scripts/analyze_*.py`` se listan como pipelines de investigación.

Uso: python scripts/algoritmos_registro.py   (escribe docs/software/REGISTRO_ALGORITMOS.json y .md)
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "geovida"
sys.path.insert(0, str(ROOT / "src"))


def _doc1(node) -> str:
    d = ast.get_docstring(node) or ""
    return d.strip().splitlines()[0].strip() if d.strip() else ""


def _calls(tree) -> set[str]:
    """Nombres llamados como ``modulo.funcion`` o importados con ``from .modulo import funcion``."""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module:
            for a in n.names:
                out.add(f"{n.module.lstrip('.')}.{a.name}")
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            out.add(f"{n.value.id}.{n.attr}")
    return out


def build() -> dict:
    from geovida import weblab

    tests = {p.name: p.read_text(encoding="utf-8", errors="replace") for p in sorted((ROOT / "tests").glob("test_*.py"))}
    web_calls = _calls(ast.parse((SRC / "weblab.py").read_text(encoding="utf-8")))
    web_calls |= {f"demo_runs.{f}" for f in ("morphometry_2d", "run_scale", "surface_mesh", "run")}
    web_calls |= {"measure.measure_mask", "twod.measure_mask_2d", "scaleaxis.block_mean"}   # usadas por demo_runs
    modules, n_items = [], 0
    for path in sorted(SRC.glob("*.py")):
        name = path.stem
        if name == "__init__":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        pat = re.compile(rf"(from geovida import [^\n]*\b{name}\b|from geovida\.{name} import|geovida\.{name}\b|import geovida\.{name})")
        tfiles = sorted(t for t, txt in tests.items() if pat.search(txt))
        items = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                kind = "clase" if isinstance(node, ast.ClassDef) else "función"
                args = [a.arg for a in node.args.args] if isinstance(node, ast.FunctionDef) else []
                items.append({"nombre": node.name, "tipo": kind, "argumentos": args, "linea": node.lineno, "doc": _doc1(node),
                              "web": f"{name}.{node.name}" in web_calls or name == "weblab"})
        n_items += len(items)
        web = name in weblab.BROWSER_MODULES
        group = ("estudio" if re.fullmatch(r"h\d+|p3|p3_data|fi1s|trace_[a-z_]+|onto_map|komp2|auto_transfer(_v2)?", name)
                 else "web" if name == "weblab" else "general")
        modules.append({"modulo": name, "archivo": f"src/geovida/{name}.py", "doc": _doc1(tree), "grupo": group,
                        "en_el_navegador": web, "pruebas": tfiles, "elementos": items})
    scripts = []
    for p in sorted((ROOT / "scripts").glob("*.py")):
        if re.match(r"(run|analyze|calibrate|build|evaluate|freeze|prereg|pilot)_", p.name):
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
            scripts.append({"script": f"scripts/{p.name}", "doc": _doc1(tree)})
    return {"_fuente": "Generado por scripts/algoritmos_registro.py a partir del código; no se edita a mano.",
            "modulos": modules, "pipelines": scripts,
            "resumen": {"modulos": len(modules), "elementos_publicos": n_items,
                        "modulos_en_el_navegador": sum(m["en_el_navegador"] for m in modules),
                        "elementos_llamados_por_el_laboratorio_web": sum(i["web"] for m in modules for i in m["elementos"]),
                        "modulos_sin_pruebas_que_los_importen": [m["modulo"] for m in modules if not m["pruebas"]],
                        "pipelines": len(scripts), "operaciones_web": sorted(weblab.OPS)}}


GROUP_ES = {"general": "Algoritmos de uso general y herramientas", "estudio": "Módulos de estudios preregistrados (pipelines de investigación)",
            "web": "Laboratorio web"}


def markdown(reg: dict) -> str:
    r = reg["resumen"]
    out = ["# Registro de algoritmos de geovida", "", f"> {reg['_fuente']}", "",
           f"- Módulos: {r['modulos']}; funciones y clases públicas: {r['elementos_publicos']}.",
           f"- En el navegador (Pyodide): {r['modulos_en_el_navegador']} módulos; {r['elementos_llamados_por_el_laboratorio_web']} elementos llamados directamente por el laboratorio web.",
           f"- Operaciones del laboratorio web: {', '.join(r['operaciones_web'])}.",
           f"- Pipelines de investigación (scripts): {r['pipelines']}.",
           f"- Módulos que ninguna prueba importa directamente: {', '.join(r['modulos_sin_pruebas_que_los_importen']) or 'ninguno'}.", ""]
    for g in ("general", "estudio", "web"):
        mods = [m for m in reg["modulos"] if m["grupo"] == g]
        out += [f"## {GROUP_ES[g]} ({len(mods)})", "", "| Módulo | Qué hace | Navegador | Pruebas | Elementos públicos |", "|---|---|---|---|---|"]
        for m in mods:
            els = ", ".join(("**" + i["nombre"] + "**") if i["web"] else i["nombre"] for i in m["elementos"]) or "—"
            out.append(f"| `{m['modulo']}` | {m['doc'].replace('|', '/')} | {'sí' if m['en_el_navegador'] else 'no'} | {len(m['pruebas'])} | {els} |")
        out.append("")
    out += ["En negrita, los elementos que el laboratorio web ejecuta.", "", "## Pipelines de investigación", "",
            "| Script | Qué hace |", "|---|---|"] + [f"| `{s['script']}` | {s['doc'].replace('|', '/')} |" for s in reg["pipelines"]]
    return "\n".join(out) + "\n"


def main() -> int:
    reg = build()
    d = ROOT / "docs" / "software"
    d.mkdir(parents=True, exist_ok=True)
    (d / "REGISTRO_ALGORITMOS.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (d / "REGISTRO_ALGORITMOS.md").write_text(markdown(reg), encoding="utf-8", newline="\n")
    print(json.dumps(reg["resumen"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
