"""Simulación de potencia de TRACE-B (decisión D-6 del borrador): ¿cuántos embriones **nuevos** hacen falta?

Diseño simulado (opción A del borrador, confirmatoria):

* los umbrales se ajustan en un conjunto de calibración de ``n_cal`` embriones (los datos ya existentes) con
  ``trace_b.fit_global`` y ``trace_b.fit_per_structure``;
* se evalúan una sola vez en ``n_test`` embriones nuevos;
* H-B1 se decide con la regla del borrador: **apoyada** si el límite inferior del IC 95 % (bootstrap por embrión) de
  la diferencia de fallo entre verdes (global − por estructura) es > 0 y la cobertura por estructura no baja más de
  10 puntos; **no evaluable** si algún brazo tiene menos de 20 verdes o de 15 embriones con verde.

Modelo generativo (sintético; sus parámetros vienen del estudio exploratorio, que es lo que un piloto sirve para dar):

* error latente z ~ N(0, 1); |error relativo| = τ·exp(σ·(z − c)), con c = Φ⁻¹(1 − p): la estructura falla
  (|error| > τ) con probabilidad p;
* s_flip = escala·exp(½·(ρ·z + √(1−ρ²)·w)), w ~ N(0, 1): ρ fija cuánto anticipa la señal el error. Se calibra
  para reproducir el cociente AURC / fallo base observado (``calibrate_rho``);
* deriva ~ U(0; 0,02), sin información; todos los casos dentro del dominio.

Es un modelo, no un dato: la potencia que da depende de que las señales nuevas se parezcan a las del piloto.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from . import trace_b

TAU = 0.10
SIGMA = 0.8
MIN_GREEN, MIN_EMB_GREEN, MAX_COV_DROP = 20, 15, 0.10


@dataclass(frozen=True)
class StructureModel:
    name: str
    base_fail: float      # p: probabilidad de |error| > τ
    rho: float            # correlación latente entre s_flip y el error
    scale: float = 1.0    # escala de s_flip


def simulate_cases(models: tuple[StructureModel, ...], n_emb: int, rng: np.random.Generator, prefix: str = "E") -> list[dict]:
    """Un caso por estructura y embrión, con el formato de ``geovida.trace_b``."""
    cases = []
    for e in range(n_emb):
        for m in models:
            z, w = rng.standard_normal(2)
            c = norm.ppf(1 - m.base_fail)
            err = TAU * math.exp(SIGMA * (z - c)) * (1 if rng.random() < 0.5 else -1)
            sf = m.scale * math.exp(0.5 * (m.rho * z + math.sqrt(1 - m.rho ** 2) * w))
            cases.append({"embryo": f"{prefix}{e}", "structure": m.name, "s_flip": sf, "drift": rng.uniform(0, 0.02),
                          "in_domain": True, "rel_err": err})
    return cases


def expected_aurc_ratio(base_fail: float, rho: float, n: int = 200_000, seed: int = 0) -> float:
    """AURC de s_flip dividida por el fallo base (1 ≈ azar; menor = la señal anticipa el error)."""
    rng = np.random.default_rng(seed)
    z, w = rng.standard_normal((2, n))
    fails = z > norm.ppf(1 - base_fail)
    risk = rho * z + math.sqrt(1 - rho ** 2) * w
    return trace_b.aurc(risk, fails) / fails.mean()


def calibrate_rho(base_fail: float, target_ratio: float, tol: float = 1e-3) -> float:
    """ρ en [0; 0,995] cuyo cociente AURC / fallo base es ``target_ratio`` (bisección; la función es decreciente)."""
    lo, hi = 0.0, 0.995
    if target_ratio >= expected_aurc_ratio(base_fail, lo):
        return lo
    if target_ratio <= expected_aurc_ratio(base_fail, hi):
        return hi
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if expected_aurc_ratio(base_fail, mid) > target_ratio:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _per_embryo(cases, green, fails):
    emb = np.array([c["embryo"] for c in cases])
    ids, inv = np.unique(emb, return_inverse=True)
    k = len(ids)
    n = np.bincount(inv, minlength=k).astype(float)
    g = np.bincount(inv, weights=green.astype(float), minlength=k)
    gf = np.bincount(inv, weights=(green & fails).astype(float), minlength=k)
    return n, g, gf


def bootstrap_compare(cases, green_global, green_struct, tau=TAU, n_boot=1000, rng=None) -> dict:
    """Lo mismo que ``trace_b.compare`` (bootstrap emparejado por embrión), vectorizado con pesos multinomiales.

    Remuestrear embriones con reemplazo equivale a darle a cada uno un peso multinomial; con ese peso, el fallo entre
    verdes es Σ w·(verdes que fallan) / Σ w·verdes. Mismo estimador, mucho más rápido para miles de repeticiones."""
    rng = rng or np.random.default_rng(0)
    fails = trace_b._fails(cases, tau)
    n, g1, f1 = _per_embryo(cases, green_global, fails)
    _, g2, f2 = _per_embryo(cases, green_struct, fails)
    k = len(n)
    W = rng.multinomial(k, np.full(k, 1 / k), size=n_boot).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = (W @ f1) / (W @ g1) - (W @ f2) / (W @ g2)
        cov = (W @ g2 - W @ g1) / (W @ n)
    d = d[np.isfinite(d)]
    point = trace_b.false_green(fails, green_global) - trace_b.false_green(fails, green_struct)
    return {"diferencia": point,
            "ic95_diferencia": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))] if d.size else [math.nan, math.nan],
            "diferencia_cobertura": float(green_struct.mean() - green_global.mean()),
            "ic95_cobertura": [float(np.percentile(cov, 2.5)), float(np.percentile(cov, 97.5))],
            "verdes_global": int(green_global.sum()), "verdes_por_estructura": int(green_struct.sum()),
            "embriones_verde_global": int((g1 > 0).sum()), "embriones_verde_por_estructura": int((g2 > 0).sum())}


def decide(r: dict) -> str:
    """Regla de H-B1 del borrador (§3 y §4)."""
    for arm in ("global", "por_estructura"):
        if r[f"verdes_{arm}"] < MIN_GREEN or r[f"embriones_verde_{arm}"] < MIN_EMB_GREEN:
            return "no evaluable"
    lo = r["ic95_diferencia"][0]
    if math.isfinite(lo) and lo > 0 and r["diferencia_cobertura"] >= -MAX_COV_DROP:
        return "apoyada"
    return "no apoyada"


def one_study(models, n_cal: int, n_test: int, rng: np.random.Generator, target=0.05, n_boot=1000) -> dict:
    cal = simulate_cases(models, n_cal, rng, "C")
    test = simulate_cases(models, n_test, rng, "T")
    gg = trace_b.lights(test, trace_b.fit_global(cal, TAU, target))
    gs = trace_b.lights(test, trace_b.fit_per_structure(cal, TAU, target))
    r = bootstrap_compare(test, gg, gs, TAU, n_boot, rng)
    r["veredicto"] = decide(r)
    return r


def _draw_embryos(by_emb: dict, ids: list, n: int, rng, prefix: str) -> list[dict]:
    """``n`` embriones con reemplazo de ``ids``; cada copia recibe un id nuevo para que el bootstrap la trate aparte."""
    out = []
    for j, e in enumerate(rng.choice(len(ids), n, replace=True)):
        out += [{**c, "embryo": f"{prefix}{j}"} for c in by_emb[ids[e]]]
    return out


def plasmode_study(cases: list[dict], n_cal: int, n_test: int, rng, null: bool = False, target=0.05, n_boot=1000) -> dict:
    """Remuestreo de casos reales («plasmode»): los embriones del piloto se reparten al azar en dos mitades
    disjuntas; la calibración se remuestrea de una y la prueba de la otra. Con ``null=True`` las etiquetas de
    estructura se barajan antes, de modo que calibrar por estructura no puede tener ventaja real.

    Optimista: los embriones «nuevos» son copias de los del piloto, así que la variación entre conjuntos de datos
    reales queda infraestimada."""
    if null:
        labels = rng.permutation([c["structure"] for c in cases])
        cases = [{**c, "structure": s} for c, s in zip(cases, labels)]
    by_emb: dict = {}
    for c in cases:
        by_emb.setdefault(c["embryo"], []).append(c)
    ids = list(by_emb)
    perm = [ids[i] for i in rng.permutation(len(ids))]
    half = len(perm) // 2
    cal = _draw_embryos(by_emb, perm[:half], n_cal, rng, "C")
    test = _draw_embryos(by_emb, perm[half:], n_test, rng, "T")
    gg = trace_b.lights(test, trace_b.fit_global(cal, TAU, target))
    gs = trace_b.lights(test, trace_b.fit_per_structure(cal, TAU, target))
    r = bootstrap_compare(test, gg, gs, TAU, n_boot, rng)
    r["veredicto"] = decide(r)
    return r


def power(models, n_cal: int, n_test: int, reps: int = 300, seed: int = 20261204, n_boot: int = 1000,
          cases: list[dict] | None = None, null: bool = False) -> dict:
    """Proporción de veredictos en ``reps`` estudios simulados: paramétricos (``models``) o por remuestreo de
    ``cases`` reales (``models=None``)."""
    rng = np.random.default_rng(seed)
    if models is None:
        out = [plasmode_study(cases, n_cal, n_test, rng, null=null, n_boot=n_boot) for _ in range(reps)]
    else:
        out = [one_study(models, n_cal, n_test, rng, n_boot=n_boot) for _ in range(reps)]
    v = [o["veredicto"] for o in out]
    diffs = np.array([o["diferencia"] for o in out], float)
    return {"n_cal": n_cal, "n_test": n_test, "reps": reps,
            "apoyada": v.count("apoyada") / reps, "no_apoyada": v.count("no apoyada") / reps,
            "no_evaluable": v.count("no evaluable") / reps,
            "diferencia_mediana": float(np.nanmedian(diffs)) if np.isfinite(diffs).any() else math.nan,
            "verdes_global_mediana": float(np.median([o["verdes_global"] for o in out])),
            "verdes_por_estructura_mediana": float(np.median([o["verdes_por_estructura"] for o in out]))}
