"""Inventario de módulos del motor (Mandato V6.0 §2.2): función, pruebas que lo importan, evidencia y estado.

    python scripts/inventory.py [--out docs/INVENTARIO_MODULOS.md]

El estado se asigna con una regla explícita, no a mano módulo por módulo:
* sin ninguna prueba que lo importe → «Implementado»;
* con pruebas → «Implementado y probado»;
* los niveles superiores (contrastado, validado con datos sintéticos, evaluado con datos biológicos o humanos
  públicos, exploratorio, bloqueado) solo con una entrada en ``EVIDENCE``, que cita el documento que lo respalda.
``tests/test_inventory.py`` comprueba que cada documento citado existe.
"""
from __future__ import annotations

import argparse
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "geovida"

STATES = ("Implementado", "Implementado y probado", "Contrastado con referencia independiente", "Validado con datos sintéticos",
          "Evaluado con datos biológicos", "Evaluado con datos humanos públicos", "Exploratorio", "En desarrollo",
          "Propuesto", "Bloqueado por falta de datos o evidencia")

# módulo: (estado, entrada, salida, documento que respalda el estado)
EVIDENCE = {
    "measure": ("Contrastado con referencia independiente", "máscara 3D + vóxel", "volumen, superficie, Betti", "docs/COMPARACION_REFERENCIA.md"),
    "topology": ("Contrastado con referencia independiente", "máscara 3D", "β0, β1, β2, χ", "docs/COMPARACION_REFERENCIA.md"),
    "topomargin": ("Contrastado con referencia independiente", "máscara", "margen topológico", "docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md"),
    "profile": ("Exploratorio", "controles de máscara y de escala por estructura", "perfil con fiabilidad por medida", "docs/trace/RESULTADOS_PERFILES_QIU.md"),
    "komp2": ("Evaluado con datos biológicos", "segmentación KOMP2 propagada", "máscaras de 12 estructuras del catálogo", "docs/trace/RESULTADOS_PERFILES_MUSMORPH.md"),
    "trace_b_power": ("Validado con datos sintéticos", "escenarios del piloto o casos reales remuestreados", "potencia de H-B1 por tamaño", "docs/trace/POTENCIA_TRACE_B_D6.md"),
    "samplesize": ("Validado con datos sintéticos", "CV de controles, n por grupo", "cambio de volumen detectable, n necesario", "docs/trace/RESULTADOS_PERFILES_MUSMORPH.md"),
    "vent_signals": ("Evaluado con datos biológicos", "filas de H25 (ventrículos)", "8 señales, AURC con IC por embrión, suelo de discretización", "docs/trace/RESULTADOS_SENALES_VENTRICULOS.md"),
    "h31": ("Evaluado con datos humanos públicos", "barridos de abdomen (234 casos nuevos)", "umbral de estructura fijado de antemano", "docs/h31/RESULTADOS_H31.md"),
    "trace_d": ("Evaluado con datos biológicos", "máscaras de ventrículos con genotipo", "AUC estratificada (no concluyente, frágil)", "docs/trace/RESULTADOS_TRACE_D.md"),
    "maskqc": ("Evaluado con datos biológicos", "máscara", "componentes, piezas diminutas, Betti con dos adyacencias", "docs/maskqc/RESULTADOS_QIU_MASCARAS.md"),
    "formats": ("Contrastado con referencia independiente", "archivo NRRD o MetaImage", "volumen, vóxel en mm, afín, unidades", "docs/AUDITORIA_V6_2026-12-01.md"),
    "reference": ("Contrastado con referencia independiente", "máscara", "estimadores de referencia", "docs/COMPARACION_REFERENCIA.md"),
    "phantoms": ("Validado con datos sintéticos", "parámetros", "fantoma con verdad analítica", "docs/RESULTADOS.md"),
    "twod": ("Validado con datos sintéticos", "imagen 2D + píxel", "máscara, área, perímetro, HC, Betti", "docs/RESULTADOS_V02.md"),
    "scaleaxis": ("Validado con datos sintéticos", "imagen o máscara + vóxel", "deriva y Betti por escala", "docs/RESULTADOS_V04.md"),
    "traj4d": ("Validado con datos sintéticos", "cohorte simulada", "trayectoria, sesgo, varianza", "docs/RESULTADOS.md"),
    "growth": ("Validado con datos sintéticos", "serie simulada", "tasa de crecimiento con semáforo", "docs/RESULTADOS_V03.md"),
    "certificate": ("Validado con datos sintéticos", "imagen + vóxel", "luz y señales", "docs/RESULTADOS_V04.md"),
    "domain": ("Validado con datos sintéticos", "índices de imagen", "dentro / fuera de dominio", "docs/RESULTADOS_V04.md"),
    "chainguard": ("Validado con datos sintéticos", "imagen 2D", "detección de cadena pantalla-impresión", "docs/RESULTADOS_V10.md"),
    "h27": ("Evaluado con datos humanos públicos", "ecografía 2D (HC18)", "HC, s_flip, s_fit, luz", "docs/h27/RESULTADOS_H27.md"),
    "h28": ("Evaluado con datos humanos públicos", "ecografía 2D (otros centros)", "luz y fallo entre verdes", "docs/h28/RESULTADOS_H28.md"),
    "h29": ("Evaluado con datos humanos públicos", "barridos de abdomen", "abstención", "docs/h29/RESULTADOS_H29.md"),
    "h30": ("Evaluado con datos humanos públicos", "fémur y abdomen", "índice de estructura", "docs/h30/RESULTADOS_H30.md"),
    "h11": ("Evaluado con datos biológicos", "ecografía 3D de ratón", "luz (0 verdes: no evaluable)", "docs/h11/RESULTADOS_H11.md"),
    "h20": ("Evaluado con datos biológicos", "ecografía 3D de ratón", "señales de la red", "docs/h20/RESULTADOS_H20.md"),
    "h25": ("Evaluado con datos biológicos", "ventrículos de ratón", "luz con guardia sin signo", "docs/h25/RESULTADOS_H25.md"),
    "contentcheck": ("Evaluado con datos biológicos", "imagen + máscara (micro-TC)", "máscara desplazada sí/no", "docs/e3/RESULTADOS_E3.md"),
    "p3": ("Evaluado con datos biológicos", "micro-TC de ratón (MusMorph)", "fracción técnica de la varianza", "docs/p3/RESULTADOS_P3.md"),
    "onto_map": ("Evaluado con datos biológicos", "landmarks MusMorph", "ángulo alometría-desarrollo (negativo)", "docs/onto_map/RESULTADOS_P4.md"),
    "real2d": ("Exploratorio", "una ecografía 2D con escala", "CRL (n = 1)", "docs/RESULTADOS_V08.md"),
    "demo_runs": ("Exploratorio", "muestras HC18 y Qiu 2021", "registros de ejecución trazables", "docs/AUDITORIA_V5_2026-12-01.md"),
    "manual_landmarks": ("Bloqueado por falta de datos o evidencia", "anotación manual", "MT-D (sin anotar)", "docs/morpho_trace/PREREGISTRO_ANOTACION_MANUAL.md"),
    "auto_transfer": ("Validado con datos sintéticos", "transferencia por registro entre atlas", "MT-E no evaluable: falla el control sintético G1-s en E18.5", "docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS.md"),
    "auto_transfer_v2": ("Validado con datos sintéticos", "transferencia por registro entre atlas (2.º intento)", "MT-F no evaluable: falla G1-s en E18.5; se cierra la vía SimpleITK", "docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS_v2.md"),
    "h26": ("Bloqueado por falta de datos o evidencia", "volúmenes de otro lote", "réplica (sin datos)", "docs/h26/PREREGISTRO_H26_BORRADOR.md"),
}


def summary(path: Path) -> str:
    doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    first = doc.strip().splitlines()[0] if doc.strip() else "(sin docstring)"
    return first.replace("|", "/")


def tests_for(module: str) -> list[str]:
    pat = re.compile(rf"(from geovida(\.{module})? import[^\n]*\b{module}\b|from geovida\.{module} import|import geovida\.{module}\b)")
    return sorted(p.name for p in (ROOT / "tests").glob("test_*.py") if pat.search(p.read_text(encoding="utf-8", errors="ignore")))


def rows() -> list[dict]:
    out = []
    for p in sorted(SRC.glob("*.py")):
        if p.name == "__init__.py":
            continue
        m = p.stem
        t = tests_for(m)
        if m in EVIDENCE:
            state, inp, outp, doc = EVIDENCE[m]
        else:
            state, inp, outp, doc = ("Implementado y probado" if t else "Implementado"), "ver docstring", "ver docstring", ""
        out.append({"modulo": m, "funcion": summary(p), "entrada": inp, "salida": outp, "pruebas": t, "evidencia": doc, "estado": state})
    return out


def markdown(rs: list[dict]) -> str:
    from collections import Counter
    cnt = Counter(r["estado"] for r in rs)
    lines = ["# Inventario de módulos del motor `geovida`", "",
             "> Generado por `scripts/inventory.py`. Regla de estado en su docstring: sin pruebas → Implementado; con "
             "pruebas → Implementado y probado; niveles superiores solo con documento citado. **Una prueba de software "
             "no es validación biológica ni clínica.**", "",
             f"**{len(rs)} módulos.** " + " · ".join(f"{s}: {cnt[s]}" for s in STATES if cnt[s]), "",
             "| Módulo | Función científica | Entrada | Salida | Pruebas | Evidencia | Estado |", "|---|---|---|---|---|---|---|"]
    for r in rs:
        tests = ", ".join(f"`{t}`" for t in r["pruebas"][:3]) + (f" (+{len(r['pruebas']) - 3})" if len(r["pruebas"]) > 3 else "") or "—"
        lines.append(f"| `{r['modulo']}` | {r['funcion']} | {r['entrada']} | {r['salida']} | {tests} | "
                     f"{('`' + r['evidencia'] + '`') if r['evidencia'] else '—'} | {r['estado']} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "INVENTARIO_MODULOS.md"))
    a = ap.parse_args(argv)
    rs = rows()
    Path(a.out).write_text(markdown(rs), encoding="utf-8", newline="\n")
    print(a.out, len(rs), "módulos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
