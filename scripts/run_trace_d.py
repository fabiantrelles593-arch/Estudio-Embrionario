"""TRACE-D v2: forma ventricular, mutantes En1 frente a controles (docs/trace/PREREGISTRO_TRACE_D_BORRADOR.md).

    python scripts/run_trace_d.py counts                 # recuentos por estrato y genotipo, tras la regla de embrión
    python scripts/run_trace_d.py g0  --sha <SHA-256>    # puerta de escala SIN genotipo (protocolo aprobado)
    python scripts/run_trace_d.py run --sha <SHA-256>    # análisis, una sola vez, solo si G0 pasó con el mismo SHA

``counts`` no calcula ninguna medida. ``g0`` y ``run`` se niegan si el protocolo no dice «Estado: APROBADO» o si el
SHA-256 no coincide con el archivo. ``run`` exige además ``g0.json`` superado con el mismo SHA y que no existan
resultados previos. Lee ``results/maskqc/qiu_rows.jsonl``, las máscaras de ``data/external/ieee_qiu2021/nii`` (solo
en ``g0``) y el genotipo de ``data/external/ieee_qiu2021/clasificacion_meta/``. Salida en ``results/trace_d/``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import trace_d  # noqa: E402

PROTOCOL_DOC = ROOT / "docs" / "trace" / "PREREGISTRO_TRACE_D_BORRADOR.md"
ROWS = ROOT / "results" / "maskqc" / "qiu_rows.jsonl"
META = ROOT / "data" / "external" / "ieee_qiu2021" / "clasificacion_meta"
QIU = ROOT / "data" / "external" / "ieee_qiu2021" / "nii"
OUT = ROOT / "results" / "trace_d"


def genotype_table(meta: Path = META) -> tuple[set, set]:
    mutants = set((meta / "mutant_image_names.txt").read_text(encoding="utf-8").split())
    in_cls = set((meta / "classification_stems.txt").read_text(encoding="utf-8").split())
    return mutants, in_cls


def cases(rows_path: Path = ROWS, meta: Path = META, stages=trace_d.PROTOCOL["estadios"]) -> pd.DataFrame:
    """Máscaras de ventrículos aceptadas de los estadios del protocolo, con genotipo; desconocidos fuera.

    Todavía sin la regla de embrión: ``select_embryo_volumes`` se aplica en ``protocol_cases``.
    """
    mutants, in_cls = genotype_table(meta)
    out = []
    for line in Path(rows_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("estructura") != "ventriculos" or r.get("estado") != "ok" or r.get("estadio") not in stages:
            continue
        stem = r["mascara"].rsplit("/", 1)[-1].replace("_BV_labels.nii", "")
        g = "mutante" if stem in mutants else "control" if stem in in_cls else "desconocido"
        if g == "desconocido":
            continue
        p = trace_d.parse_specimen(stem) or {"modo": "desconocido"}
        out.append({"especimen": r["mascara"], "estadio": r["estadio"], "sesion": trace_d.session_of(stem),
                    "modo": p["modo"], "nombre_mut": "mut" in stem.lower(),
                    "genotipo": g, "fraccion_mayor_26": r["fraccion_mayor_26"],
                    "fraccion_mayor_6": r["fraccion_mayor_6"],
                    "piezas_grandes_26": r["componentes_26"] - r["piezas_diminutas_26"], "voxeles": r["voxeles"]})
    df = pd.DataFrame(out)
    if not df.empty:
        df["estrato"] = df["estadio"]
        df["estrato_sesion"] = df["estadio"] + "|" + df["sesion"]
    return df


def protocol_cases(rows_path: Path = ROWS, meta: Path = META) -> tuple[pd.DataFrame, dict]:
    return trace_d.select_embryo_volumes(cases(rows_path, meta))


def approved_sha(doc: Path | None = None) -> str:
    doc = doc or PROTOCOL_DOC
    text = doc.read_text(encoding="utf-8")
    if "Estado: APROBADO" not in text:
        raise SystemExit("El protocolo no está aprobado por el autor: no se abre ningún resultado")
    return hashlib.sha256(doc.read_bytes()).hexdigest()


def _check_sha(given: str) -> str:
    sha = approved_sha()
    if given != sha:
        raise SystemExit(f"SHA-256 no coincide con el protocolo actual ({sha}): no se abre ningún resultado")
    return sha


def cmd_counts(a) -> int:
    df, rep = protocol_cases()
    print(df.groupby(["estadio", "genotipo"]).size().unstack(fill_value=0).to_string())
    print("regla de embrión:", json.dumps(rep, ensure_ascii=False))
    print("sesiones con mutantes y controles en el mismo estadio:",
          int(trace_d.informative(df, "estrato_sesion")["estrato_sesion"].nunique()))
    return 0


def cmd_g0(a) -> int:
    sha = _check_sha(a.sha)
    from geovida import realdata
    df, rep = protocol_cases()
    drifts = []
    for rel in df["especimen"]:                 # sin genotipo: solo la ruta de cada máscara
        lab, _, _ = realdata.load_volume(QIU / rel)
        drifts.append(trace_d.fraction_drift(lab > 0))
    out = {"protocolo_sha256": sha, "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "regla_embrion": rep,
           **trace_d.g0_gate(drifts)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "g0.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def cmd_run(a) -> int:
    sha = _check_sha(a.sha)
    g0p = OUT / "g0.json"
    if not g0p.exists():
        raise SystemExit("Falta G0: el protocolo exige la puerta de escala antes del análisis")
    g0 = json.loads(g0p.read_text(encoding="utf-8"))
    if g0.get("protocolo_sha256") != sha:
        raise SystemExit("G0 se hizo con otro protocolo: repetir G0 con el aprobado")
    if (OUT / "resultados.json").exists():
        raise SystemExit("Los resultados ya existen: el protocolo permite abrirlos una sola vez")
    P = trace_d.PROTOCOL
    res = {"protocolo_sha256": sha, "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "protocolo": P, "g0": g0}
    if not g0.get("passed"):
        res["veredicto"] = "no evaluable (G0 no superada)"
    else:
        df, rep = protocol_cases()
        res.update({
            "regla_embrion": rep,
            "primaria": trace_d.analyze(df, P["medida_primaria"], "estrato"),
            "sensibilidad_sesion": trace_d.analyze(df, P["medida_primaria"], "estrato_sesion"),
            "sensibilidad_sin_exteriorizados": trace_d.analyze(df[df["modo"] != "exteriorizado"],
                                                               P["medida_primaria"], "estrato"),
            "secundarias": [trace_d.analyze(df, m, "estrato") for m in P["medidas_secundarias"]],
            "descriptivo_sin_mut_en_nombre": trace_d.analyze(df[~df["nombre_mut"]], P["medida_primaria"], "estrato"),
        })
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float) + "\n",
                                         encoding="utf-8", newline="\n")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("counts")
    for name in ("g0", "run"):
        sub.add_parser(name).add_argument("--sha", required=True)
    a = ap.parse_args(argv)
    return {"counts": cmd_counts, "g0": cmd_g0, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
