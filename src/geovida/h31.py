"""H31: umbral de estructura fijado de antemano para la guardia del certificado de H27 (``docs/h31/PREREGISTRO_H31_BORRADOR.md``,
aprobado por el autor el 3 dic 2026).

* ``threshold``: t = percentil 5 de rim_ratio en las máscaras de la red sobre las 594 imágenes de ajuste de HC18
  (los valores que H30 guardó en ``results/h30/envelope_struct.json``).
* ``envelope``: la envolvente de estructura de H31. El límite inferior de rim_ratio pasa a ser t; el superior de
  rim_ratio y la envolvente de axis_ratio son los de H30 sin cambios (§3 del preregistro: «la guardia nueva retira la
  verde si rim_ratio < t; axis_ratio se mantiene»).
* ``relight``: la luz nueva = luz de H27 con ``in_domain = guardia de H27 Y estructura de H31``. Mismos s_flip, s_fit,
  τ y umbrales que H27.
* ``gate_d``: puerta de desarrollo sobre Multicentre Fetal Biometry (ya usado): retención ≥ 90 % de las verdes de
  cabeza y retirada ≥ 50 % de las verdes de abdomen.
* ``eligible``: casos de prueba de ACOUSLIC-AI: los que no estaban en la muestra de H29 y cuyo sujeto tampoco.
* ``analyse``: H31a (fracción de imágenes anotadas de abdomen en verde) y H31b (cociente de verdes nueva / H27).
"""
from __future__ import annotations

import math

import numpy as np

from . import h27, h30

SEED = 20261203
PCT = 5                       # §3: percentil de las cabezas de diseño que fija t
GATE_RETENTION = 0.90         # §5, puerta D
GATE_REMOVAL = 0.50           # §5, puerta D
H31A_MAX, H31A_MAX_UPPER = 0.05, 0.08
H31B_MAX_UPPER = 0.50
MIN_IMAGES, MIN_CASES = 150, 100


def threshold(values: list[dict], pct: float = PCT) -> float:
    v = np.array([r["rim_ratio"] for r in values], float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        raise ValueError("sin valores de rim_ratio")
    return float(np.percentile(v, pct))


def envelope(env_h30: dict, t: float) -> dict:
    lo, hi = env_h30["rim_ratio"]
    if not t < hi:
        raise ValueError("el umbral no deja ningún intervalo")
    return {"rim_ratio": [float(t), float(hi)], "axis_ratio": list(env_h30["axis_ratio"])}


def relight(case: dict, env31: dict) -> dict:
    """Luz de H27 y luz de H31 para un caso con s_flip, s_fit, in_domain_h27, rim_ratio y axis_ratio."""
    ok = h30.inside({k: case.get(k) for k in h30.STRUCT_KEYS}, env31)
    return {"in_struct_h31": ok, "light_h27": h27.light(case["s_flip"], case["s_fit"], bool(case["in_domain_h27"])),
            "light": h27.light(case["s_flip"], case["s_fit"], bool(case["in_domain_h27"]) and ok)}


def gate_d(heads: list[dict], abdomens: list[dict], env31: dict) -> dict:
    def usable(rows):
        return [r for r in rows if not r.get("excluida")]
    hl = [relight(r, env31) for r in usable(heads)]
    al = [relight(r, env31) for r in usable(abdomens)]
    h_old = sum(x["light_h27"] == "verde" for x in hl)
    h_kept = sum(x["light_h27"] == "verde" and x["light"] == "verde" for x in hl)
    a_old = sum(x["light_h27"] == "verde" for x in al)
    a_new = sum(x["light"] == "verde" for x in al)
    ret = h_kept / h_old if h_old else math.nan
    rem = 1 - a_new / a_old if a_old else math.nan
    passed = ret == ret and rem == rem and ret >= GATE_RETENTION and rem >= GATE_REMOVAL
    return {"cabeza_verdes_h27": h_old, "cabeza_siguen_verdes": h_kept, "retencion": ret,
            "abdomen_verdes_h27": a_old, "abdomen_verdes_h31": a_new, "retirada": rem,
            "passed": bool(passed)}


def eligible(cases: list[dict], h29_sample: list[str]) -> list[dict]:
    """Casos con máscara y alguna imagen anotada, fuera de la muestra de H29 y sin sujetos compartidos con ella."""
    used = set(h29_sample)
    used_subjects = {c["subject"] for c in cases if c["uuid"] in used}
    out = []
    for c in cases:
        if "error" in c or c["uuid"] in used or c["subject"] in used_subjects:
            continue
        if any(a.get("frame") is not None for a in c.get("annotated", [])):
            out.append(c)
    return sorted(out, key=lambda c: c["uuid"])


def _ratio_ci(cases, n_boot=h27.N_BOOT, seed=SEED):
    def ratio(s):
        old = sum(c["light_h27"] == "verde" for c in s)
        return sum(c["light"] == "verde" for c in s) / old if old else float("nan")
    return ratio(cases), h27._boot_groups(cases, ratio, n_boot, seed)


def analyse(annotated: list[dict], unannotated: list[dict] | None = None) -> dict:
    n_cases = len({c["group"] for c in annotated})
    res = {"imagenes_anotadas": len(annotated), "casos": n_cases}
    if len(annotated) < MIN_IMAGES or n_cases < MIN_CASES:
        res.update({"H31a": {"verdict": "no evaluable"}, "H31b": {"verdict": "no evaluable"}})
        return res
    a = h30.green_share(annotated, "light", seed=SEED)
    a_old = h30.green_share(annotated, "light_h27", seed=SEED)
    ok_a = a["estimate"] <= H31A_MAX and a["ci"][1] <= H31A_MAX_UPPER
    res["H31a"] = {"h31": a, "h27": a_old, "verdict": "apoyada" if ok_a else "no apoyada"}
    if a_old["n_green"] == 0:
        res["H31b"] = {"verdict": "no evaluable", "motivo": "la guardia de H27 no dio ninguna verde"}
    else:
        est, ci = _ratio_ci(annotated)
        ok_b = ci[1] == ci[1] and ci[1] <= H31B_MAX_UPPER
        res["H31b"] = {"cociente": est, "ci": ci, "verdes_h27": a_old["n_green"], "verdes_h31": a["n_green"],
                       "verdict": "apoyada" if ok_b else "no apoyada"}
    if unannotated:
        res["H31d_sin_anotacion"] = {"n": len(unannotated),
                                     "verdes_h27": sum(c["light_h27"] == "verde" for c in unannotated),
                                     "verdes_h31": sum(c["light"] == "verde" for c in unannotated)}
    return res
