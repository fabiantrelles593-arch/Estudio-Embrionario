"""Informe de resultados de H31, generado de forma determinista a partir de ``results/h31/h31_test.json``.

    python scripts/report_h31.py [--out docs/h31/RESULTADOS_H31.md]

Escrito y publicado el 4 dic 2026, **antes** de la medida única: la redacción de cada veredicto, las tablas y los
límites quedan fijados sin haber visto ningún número de la prueba. El informe no se edita a mano después; si hay que
añadir algo, va en una sección aparte y fechada.

No toca ``scripts/run_h31.py`` ni ``src/geovida/h31.py`` (sus huellas están en el congelado).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "h31"
DOC = ROOT / "docs" / "h31" / "RESULTADOS_H31.md"
FROZEN_SHA = "29c6a9f8a6b372928c792d511c0bf593e849076ff5d97e17b417af7a7043ceae"
N_CASES_PLANNED = 234
T = 1.1278                      # §9 del preregistro
AXIS = (0.6895, 0.9146)

# Redacción fijada de antemano para cada combinación de veredictos (H31a, H31b).
CONCLUSION = {
    ("apoyada", "apoyada"): "**H31 apoyada.** En barridos de abdomen nuevos, la guardia de estructura con el umbral fijado "
                            "de antemano dejó pocas verdes y retiró al menos la mitad de las que daba la guardia de H27.",
    ("apoyada", "no apoyada"): "**H31a apoyada, H31b no apoyada.** Quedan pocas verdes, pero no se puede asegurar que la "
                               "guardia nueva retire al menos la mitad de las de H27: el IC del cociente supera 0,50.",
    ("no apoyada", "apoyada"): "**H31a no apoyada, H31b apoyada.** La guardia nueva retira más de la mitad de las verdes "
                               "de H27, pero las que quedan siguen por encima del criterio fijado (≤ 5 % con IC ≤ 8 %).",
    ("no apoyada", "no apoyada"): "**H31 no apoyada.** La guardia de estructura no bastó en datos nuevos. Es un resultado "
                                  "negativo y se informa igual que uno positivo.",
}


def pct(x) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f} %".replace(".", ",")


def num(x, d=2) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}".replace(".", ",")


def ci(c, f=pct) -> str:
    return f"{f(c[0])} – {f(c[1])}" if c else "—"


def removed_by(annotated: list[dict]) -> dict:
    """Descriptivo: entre las verdes de H27, por qué índice las retira la guardia nueva."""
    out = {"verdes_h27": 0, "siguen": 0, "rim_bajo": 0, "axis_fuera": 0, "rim_alto": 0, "sin_indice": 0}
    for c in annotated:
        if c.get("light_h27") != "verde":
            continue
        out["verdes_h27"] += 1
        if c.get("light") == "verde":
            out["siguen"] += 1
            continue
        rim, axis = c.get("rim_ratio"), c.get("axis_ratio")
        if rim is None or axis is None or rim != rim or axis != axis:
            out["sin_indice"] += 1
        elif rim < T:
            out["rim_bajo"] += 1
        elif not AXIS[0] <= axis <= AXIS[1]:
            out["axis_fuera"] += 1
        else:
            out["rim_alto"] += 1
    return out


def render(data: dict, headers: dict | None = None) -> str:
    res = data["resultado"]
    a, b = res.get("H31a", {}), res.get("H31b", {})
    missing = res.get("faltan", [])
    L = ["# Resultados de H31: umbral de estructura fijado de antemano (línea D)", "",
         "> Generado por `scripts/report_h31.py` a partir de `results/h31/h31_test.json`. La redacción se fijó y se publicó "
         "antes de la medida (4 dic 2026). **Solo investigación metodológica:** no es cribado, diagnóstico ni ayuda "
         "clínica, y el semáforo no es un diagnóstico.", "",
         f"- **Preregistro:** `docs/h31/PREREGISTRO_H31_BORRADOR.md` (aprobado el 3 dic 2026).",
         f"- **Congelado:** `{data.get('congelado_sha256', '—')}`"
         + ("" if data.get("congelado_sha256") == FROZEN_SHA else " **(NO coincide con el del preregistro)**"),
         "- **Medida única:** `run_h31.py test` se ejecutó una sola vez; no se repite.", ""]

    L += ["## 1. Datos y evaluabilidad", "",
          "| | Valor | Criterio |", "|---|---|---|",
          f"| Casos con imágenes | {res.get('casos', 0)} de {N_CASES_PLANNED} previstos | ≥ 100 |",
          f"| Imágenes anotadas | {res.get('imagenes_anotadas', 0)} | ≥ 150 |",
          f"| Casos que faltan | {len(missing)} | — |", ""]
    if missing:
        L += [f"**Aviso:** faltaban {len(missing)} casos al medir. El resultado vale para los casos medidos y no se "
              "completa después: la prueba no se repite.", ""]
    if headers is not None:
        L += [f"Cabeceras comprobadas antes de medir: {headers.get('n', 0)} archivos; claves no esperadas: "
              f"{', '.join(headers.get('claves_no_esperadas', [])) or 'ninguna'}.", ""]

    if a.get("verdict") == "no evaluable":
        L += ["## 2. Veredicto", "", "**H31 no evaluable:** no se alcanzó el mínimo de imágenes o de casos (§5). "
              "No se interpreta ningún número.", ""]
    else:
        h31, h27 = a["h31"], a["h27"]
        L += ["## 2. H31a (primaria): imágenes anotadas de abdomen en verde", "",
              "Toda verde en un abdomen es una etiqueta equivocada: el certificado es de circunferencia cefálica.", "",
              "| Guardia | Verdes | Proporción | IC 95 % (bootstrap por caso) |", "|---|---|---|---|",
              f"| H27 (antigua) | {h27['n_green']} de {h27['n']} | {pct(h27['estimate'])} | {ci(h27['ci'])} |",
              f"| **H31 (nueva)** | **{h31['n_green']} de {h31['n']}** | **{pct(h31['estimate'])}** | **{ci(h31['ci'])}** |", "",
              f"Criterio: estimación ≤ 5 % y límite superior ≤ 8 %. **H31a: {a['verdict']}.**", ""]
        L += ["## 3. H31b (coprimaria): cociente de verdes nueva / H27", ""]
        if b.get("verdict") == "no evaluable":
            L += [f"**No evaluable:** {b.get('motivo', 'sin verdes con la guardia de H27')}.", ""]
        else:
            L += [f"Cociente {num(b['cociente'])} ({b['verdes_h31']} de {b['verdes_h27']}), IC 95 % {ci(b['ci'], num)}. "
                  f"Criterio: límite superior ≤ 0,50. **H31b: {b['verdict']}.**", ""]
        L += ["## 4. Conclusión", "", CONCLUSION.get((a["verdict"], b.get("verdict")),
                                                      f"H31a {a['verdict']}; H31b {b.get('verdict')}."), ""]

    rb = removed_by(data.get("anotadas", []))
    L += ["## 5. Descriptivo (no confirmatorio)", "",
          "**Por qué se retiran las verdes de H27** (imágenes anotadas):", "",
          "| Verdes con H27 | Siguen verdes | rim_ratio < t | axis_ratio fuera | rim_ratio por encima | Sin índice |",
          "|---|---|---|---|---|---|",
          f"| {rb['verdes_h27']} | {rb['siguen']} | {rb['rim_bajo']} | {rb['axis_fuera']} | {rb['rim_alto']} | {rb['sin_indice']} |", ""]
    d = res.get("H31d_sin_anotacion")
    if d:
        L += [f"**H31d, imágenes sin anotación** del mismo barrido: {d['n']} imágenes; verdes con H27 {d['verdes_h27']}, "
              f"con H31 {d['verdes_h31']}.", ""]
    L += ["**H31c, retención de cabezas:** no hay cabezas nuevas. La única cifra es la de la puerta D, sobre datos ya "
          "usados (94,4 %, preregistro §9).", ""]

    L += ["## 6. Predicciones hechas antes de calcular (§7)", "",
          "| Predicción | Probabilidad dada | Resultado |", "|---|---|---|",
          "| Pasa la puerta D | 60 % | Sí (3 dic 2026) |",
          f"| H31a apoyada | 55 % | {a.get('verdict', '—')} |",
          f"| H31b apoyada | 50 % | {b.get('verdict', '—')} |", ""]

    L += ["## 7. Lo que no se puede concluir", "",
          "- Nada sobre la circunferencia abdominal ni sobre el uso clínico.",
          "- Nada sobre la retención de cabezas en datos nuevos.",
          "- Un solo país (Sierra Leona) y un solo equipo (Telemed MicrUs Pro-C60S), con barridos a ciegas.",
          "- Una verde retirada no significa que la medida fuera mala, sino que la estructura no parece una cabeza.",
          "- Las imágenes de ACOUSLIC-AI (CC BY-NC-SA 4.0) se quedan fuera del repositorio (ADR-006); aquí solo hay "
          "números agregados.", ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DOC))
    a = ap.parse_args(argv)
    src = OUT / "h31_test.json"
    if not src.exists():
        raise SystemExit("falta results/h31/h31_test.json: primero la medida única")
    data = json.loads(src.read_text(encoding="utf-8"))
    hp = OUT / "headers.json"
    headers = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else None
    Path(a.out).write_text(render(data, headers), encoding="utf-8", newline="\n")
    print(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
