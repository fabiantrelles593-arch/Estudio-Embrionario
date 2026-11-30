"""H28: réplica de la línea D. El certificado congelado de H27 sobre otros centros y equipos (Multicentre Fetal Biometry).

Preregistro: ``docs/h28/PREREGISTRO_H28.md``. Datos según ``docs/adr/ADR-006-datos-humanos-publicos.md``: el conjunto
(Di Vece et al. 2026, CC BY-NC-SA 4.0) vive en ``data/mcfb/`` y nunca entra en el repositorio. Solo investigación
metodológica.

Lo que este módulo NO hace: no entrena, no recalibra y no cambia nada de H27. La red, la envolvente de la guardia, los
umbrales y la regla de luz se leen del congelado de H27 (``results/h27/h27_frozen.json``) y se comprueban por huella.

Convenciones:
* solo cortes de cabeza de los subconjuntos FP y UCL; HC18 se excluye porque ya se usó en H27;
* referencia: HC = perímetro de Ramanujan de la elipse de semiejes OFD/2 y BPD/2, en mm;
* unidad de remuestreo: el sujeto (``SubjectID``), dentro de cada subconjunto.
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path

import numpy as np

from . import h27

SUBSETS = ("FP", "UCL")
EXCLUDED = ("HC18",)
TAU = h27.TAU
MIN_GREEN_TRAIN = 10                     # puerta T
DILATE_PX = 3                            # banda del comparador de entropía
LIGHT_RANK = {"verde": 0, "amarilla": 1, "roja": 2}

H27_FROZEN_SHA256 = "384e54a973e28ccf0f74b6bdae91abd274d6d112176093a4310bd47557898689"
H27_NET_SHA256 = "1bee0155ab395efcd972b7b323d7eb838d3efde62ccb08d426ab52702607ad8a"
H27_CODE_SHA256 = "b2601a45da5672affbb9bc5121d78ba62634389395b546c0969fdf4aaf91ae84"


# ------------------------------------------------------------------ anotaciones
def _f(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def _dist(r: dict, name: str) -> float:
    return math.hypot(_f(r[f"{name}_1_x"]) - _f(r[f"{name}_2_x"]), _f(r[f"{name}_1_y"]) - _f(r[f"{name}_2_y"]))


def mm_per_px(rate: float, rate_is_mm_per_px: bool) -> float:
    """Convierte ``px_to_mm_rate`` en mm por píxel. Su sentido se fija en G0 con el subconjunto HC18 (§3 del
    preregistro), no a ojo."""
    if not (rate == rate) or rate <= 0:
        return float("nan")
    return rate if rate_is_mm_per_px else 1.0 / rate


def subject_of(r: dict) -> str:
    """``SubjectID`` si existe; si está vacío (UCL), el número inicial del nombre (``020_2HC.jpeg`` → ``020``), según la
    convención de README-UCL.md."""
    sid = str(r.get("SubjectID", "") or "").strip()
    if sid:
        return sid
    m = re.match(r"^(\d+)_", Path(str(r["image_name"])).name)
    if not m:
        raise ValueError(f"sin sujeto: {r['image_name']}")
    return m.group(1)


def head_rows(path, subset: str, rate_is_mm_per_px: bool) -> list[dict]:
    """Filas de cabeza de un subconjunto con la HC de referencia. Una fila sin escala o sin puntos queda con NaN y
    se excluye después, contada."""
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            px = mm_per_px(_f(r.get("px_to_mm_rate")), rate_is_mm_per_px)
            bpd_px, ofd_px = _dist(r, "bpd"), _dist(r, "ofd")
            ok = all(v == v and v > 0 for v in (px, bpd_px, ofd_px))
            hc = h27.ramanujan(ofd_px / 2.0, bpd_px / 2.0) * px if ok else float("nan")
            out.append({"subset": subset, "image": r["image_name"], "group": f"{subset}:{subject_of(r)}",
                        "device": "Aloka" if str(r.get("Algo", "")).startswith("Aloka") else "GE",
                        "split": str(r.get("Split", "")).strip().lower(), "pixel_mm": px,
                        "bpd_mm": bpd_px * px if ok else float("nan"), "ofd_mm": ofd_px * px if ok else float("nan"),
                        "hc_ref_mm": hc})
    return out


# ------------------------------------------------------------------ comparador estándar (descriptivo)
def entropy_score(probs: list[np.ndarray]) -> float:
    """Entropía binaria media de la probabilidad promediada sobre los 4 volteos, en la unión de sus máscaras
    dilatada DILATE_PX píxeles. Es el comparador de confianza estándar del §5.4 del preregistro."""
    from scipy import ndimage as ndi
    p = np.mean(np.stack(probs), axis=0)
    band = np.zeros(p.shape, bool)
    for q in probs:
        band |= q >= 0.5
    if not band.any():
        return float("nan")
    band = ndi.binary_dilation(band, iterations=DILATE_PX)
    q = np.clip(p[band], 1e-6, 1 - 1e-6)
    return float(np.mean(-(q * np.log2(q) + (1 - q) * np.log2(1 - q))))


# ------------------------------------------------------------------ análisis
def corrected(rel_err: float, bias: float) -> float:
    """Error relativo tras quitar un sesgo multiplicativo constante: (1 + e) / (1 + b) − 1."""
    if not (rel_err == rel_err) or not (bias == bias):
        return float("nan")
    return (1.0 + rel_err) / (1.0 + bias) - 1.0


def convention_bias(train_cases: list[dict]) -> dict:
    """Sesgo de convención de calibre: mediana del error relativo de las verdes de la partición de entrenamiento.
    No evaluable con menos de MIN_GREEN_TRAIN verdes."""
    e = np.array([c["rel_err"] for c in train_cases if c["light"] == "verde"], float)
    e = e[np.isfinite(e)]
    if len(e) < MIN_GREEN_TRAIN:
        return {"bias": None, "n": int(len(e)), "verdict": "no evaluable"}
    return {"bias": float(np.median(e)), "n": int(len(e)), "verdict": "estimado"}


def gate_t(train_cases: list[dict]) -> dict:
    """Puerta T: al menos MIN_GREEN_TRAIN verdes en la partición de entrenamiento. Si no, no se abre la prueba."""
    n = sum(c["light"] == "verde" for c in train_cases)
    return {"n_green": int(n), "passed": bool(n >= MIN_GREEN_TRAIN)}


def coverage(cases: list[dict]) -> dict:
    n = len(cases)
    k = {l: sum(c["light"] == l for c in cases) for l in LIGHT_RANK}
    return {"n": n, **{f"n_{l}": v for l, v in k.items()}, "fraction_green": (k["verde"] / n) if n else float("nan")}


def without_guard(cases: list[dict]) -> dict:
    """Verdes que habría sin la guardia y cuántas fallan (como en H11)."""
    g = [c for c in cases if c["light_without_guard"] == "verde"]
    b = h27.fails([c["rel_err"] for c in g]) if g else np.array([], bool)
    return {"n_green": len(g), "n_fail": int(b.sum()), "fail": float(b.mean()) if g else float("nan")}


def aurc(scores, failures) -> float:
    """Área bajo la curva riesgo-cobertura (Zenk et al. 2025): se aceptan primero las puntuaciones más bajas; riesgo
    = fracción de fallos entre las aceptadas; se promedia sobre las n coberturas. Los NaN se ordenan al final."""
    s = np.asarray(scores, float)
    f = np.asarray(failures, bool)
    if len(s) == 0:
        return float("nan")
    s = np.where(np.isfinite(s), s, np.inf)
    order = np.argsort(s, kind="stable")
    cum = np.cumsum(f[order])
    return float(np.mean(cum / np.arange(1, len(s) + 1)))


def risk_coverage(cases: list[dict]) -> dict:
    """AURC de tres ordenaciones sobre los mismos fallos: luz (con s_flip para desempatar), solo s_flip y entropía."""
    f = h27.fails([c["rel_err"] for c in cases])
    light = [LIGHT_RANK[c["light"]] + (min(c["s_flip"], 0.999) if c["s_flip"] == c["s_flip"] else 0.999)
             for c in cases]
    return {"n": len(cases), "fail_rate": float(f.mean()) if len(f) else float("nan"),
            "aurc_light": aurc(light, f), "aurc_s_flip": aurc([c["s_flip"] for c in cases], f),
            "aurc_entropy": aurc([c["u_entropy"] for c in cases], f)}


def analyse(test_cases: list[dict], bias: float | None) -> dict:
    """Todo lo del §6 del preregistro sobre la prueba. Reutiliza las funciones de H27 sin cambiarlas."""
    out = {"coverage": coverage(test_cases), "H28b": h27.green_failure(test_cases),
           "H28c_sin_guardia": without_guard(test_cases), "H28d": h27.separation(test_cases),
           "H28e_riesgo_cobertura": risk_coverage(test_cases)}
    if bias is None:
        out["H28b_corregida"] = {"verdict": "no evaluable", "motivo": "sesgo no estimable (puerta del §5.3)"}
    else:
        cc = [{**c, "rel_err": corrected(c["rel_err"], bias)} for c in test_cases]
        out["H28b_corregida"] = {**h27.green_failure(cc), "bias": bias}
    out["por_subconjunto"] = {s: {"coverage": coverage([c for c in test_cases if c["subset"] == s]),
                                  "H28b": h27.green_failure([c for c in test_cases if c["subset"] == s])}
                              for s in SUBSETS}
    out["por_equipo"] = {d: coverage([c for c in test_cases if c.get("device") == d]) for d in ("GE", "Aloka")}
    return out
