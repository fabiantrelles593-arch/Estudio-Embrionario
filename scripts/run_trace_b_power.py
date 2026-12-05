"""Decisión D-6 de TRACE-B: potencia del estudio confirmatorio (opción A) según el número de embriones nuevos.

    python scripts/run_trace_b_power.py            # ≈ 10–20 min
    python scripts/run_trace_b_power.py --reps 50  # prueba rápida

Escenarios, fijados antes de ejecutar (3 dic 2026). Los parámetros salen del piloto exploratorio
(``docs/trace/RESULTADOS_TRACE_B_EXPLORATORIO.md``):

* ``piloto``: fallo base 8,5 % (cuerpo) y 41,9 % (ventrículos); cociente AURC(s_flip) / fallo base 0,033/0,085 en el
  cuerpo y 0,340/0,419 en los ventrículos; s_flip en la misma escala en las dos estructuras.
* ``piloto_escala_x3``: igual, con la s_flip de los ventrículos en una escala 3 veces mayor (sensibilidad: la escala
  real de la señal en datos nuevos no se conoce).
* ``nulo_mezcla``: dos estructuras idénticas, fallo base 25 % y cociente 0,60 (punto medio): sin ventaja real.
* ``nulo_cuerpo``: dos estructuras idénticas a «cuerpo» del piloto.

* ``remuestreo_piloto``: sin modelo; los casos reales del piloto (145 medidas de 92 embriones, ya usados) se
  remuestrean por embrión, con calibración y prueba sacadas de mitades disjuntas (``trace_b_power.plasmode_study``).
  Conserva la relación real entre señales y error, incluida la deriva de estadio, pero es optimista.
* ``remuestreo_nulo``: igual, con las etiquetas de estructura barajadas: tasa de «apoyada» sin ventaja real.

Calibración: 92 embriones (los del piloto). Prueba: 30, 60, 100, 150, 200 y 300 embriones nuevos. 300 repeticiones
por celda, bootstrap de 1000, semilla 20261204. Salida: ``results/trace_b_power/potencia.json`` (fuera de git).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import trace_b_power as tp  # noqa: E402

N_CAL = 92
N_TEST = (30, 60, 100, 150, 200, 300)
SEED = 20261204


def scenarios() -> dict:
    rb = tp.calibrate_rho(0.085, 0.033 / 0.085)
    rv = tp.calibrate_rho(0.419, 0.340 / 0.419)
    rm = tp.calibrate_rho(0.25, 0.60)
    return {
        "piloto": (tp.StructureModel("cuerpo", 0.085, rb), tp.StructureModel("ventriculos", 0.419, rv)),
        "piloto_escala_x3": (tp.StructureModel("cuerpo", 0.085, rb), tp.StructureModel("ventriculos", 0.419, rv, 3.0)),
        "nulo_mezcla": (tp.StructureModel("cuerpo", 0.25, rm), tp.StructureModel("ventriculos", 0.25, rm)),
        "nulo_cuerpo": (tp.StructureModel("cuerpo", 0.085, rb), tp.StructureModel("ventriculos", 0.085, rb)),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--n-boot", type=int, default=1000)
    a = ap.parse_args(argv)
    out_dir = ROOT / "results" / "trace_b_power"
    out_dir.mkdir(parents=True, exist_ok=True)
    scn = scenarios()
    res = {"semilla": SEED, "n_cal": N_CAL, "reps": a.reps, "n_boot": a.n_boot,
           "modelos": {k: [m.__dict__ for m in v] for k, v in scn.items()}, "celdas": []}
    t0 = time.time()
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_trace_b", ROOT / "scripts" / "run_trace_b.py")
    rtb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rtb)
    pilot, _ = rtb.load_cases()
    res["piloto_casos"] = len(pilot)
    res["piloto_embriones"] = len({c["embryo"] for c in pilot})
    plan = [(k, v, None, False) for k, v in scn.items()] + [("remuestreo_piloto", None, pilot, False),
                                                           ("remuestreo_nulo", None, pilot, True)]
    for name, models, cases, null in plan:
        for i, n in enumerate(N_TEST):
            r = tp.power(models, N_CAL, n, reps=a.reps, seed=SEED + 1000 * i, n_boot=a.n_boot, cases=cases, null=null)
            r["escenario"] = name
            res["celdas"].append(r)
            print(f"{name:18s} n_test={n:4d}  apoyada={r['apoyada']:.3f}  no_evaluable={r['no_evaluable']:.3f}  "
                  f"dif_mediana={r['diferencia_mediana']:+.4f}  verdes {r['verdes_global_mediana']:.0f}/"
                  f"{r['verdes_por_estructura_mediana']:.0f}  · {time.time() - t0:.0f} s", flush=True)
            (out_dir / "potencia.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
