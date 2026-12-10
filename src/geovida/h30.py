"""H30: un índice de ESTRUCTURA para la guardia del certificado de H27.

Preregistro: ``docs/h30/PREREGISTRO_H30.md``. Motivo: en H29 el certificado se abstuvo ante abdómenes por la
inestabilidad de la medida, no porque la guardia reconociera otra estructura (``docs/h29/RESULTADOS_H29.md`` §4).

La guardia de H27 mira la imagen (tamaño de píxel, contraste, brillo del abanico). Este módulo añade dos índices que
miran si lo segmentado **se parece a una cabeza de HC18**:

* ``rim_ratio``: mediana de la intensidad en el anillo interior de la máscara (la máscara menos su erosión de
  2·RIM_MM = 3 mm), dividida por la mediana del interior (la máscara erosionada 3·RIM_MM = 4,5 mm). En HC18 la elipse va
  por el contorno externo del cráneo, así que el hueso, hiperecogénico, cae dentro de ese anillo: en una cabeza el borde
  es más brillante que el cerebro;
* ``axis_ratio``: semieje menor / semieje mayor de la elipse ajustada.

Su envolvente (percentiles 1–99 %) se calcula **solo** con las máscaras de la red sobre las 594 imágenes de ajuste de
HC18, como la envolvente de H27 (desviación D4 de su preregistro). La red, los umbrales y la regla de luz de H27 no
cambian: la luz nueva es la de H27 con ``in_domain = guardia de H27 Y guardia de estructura``.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from . import h27

RIM_MM = 1.5
STRUCT_KEYS = ("rim_ratio", "axis_ratio")
SEED = 20261202
MAX_FEMUR_GREEN = 0.05          # H30a: estimación
MAX_FEMUR_GREEN_UPPER = 0.10    # H30a: límite superior del IC 95 %
MIN_RETENTION = 0.90            # H30b: fracción de las verdes antiguas que siguen verdes


def struct_indices(gray: np.ndarray, mask: np.ndarray | None, pixel_mm: float) -> dict:
    """Índices de estructura de una máscara. NaN si no se pueden calcular (nunca dan verde)."""
    nan = {"rim_ratio": float("nan"), "axis_ratio": float("nan")}
    if mask is None or not np.asarray(mask, bool).any() or not (pixel_mm == pixel_mm) or pixel_mm <= 0:
        return nan
    m = np.asarray(mask, bool)
    g = np.asarray(gray, float)
    r = max(1, int(round(RIM_MM / pixel_mm)))
    band = m & ~ndi.binary_erosion(m, iterations=2 * r)
    inner = ndi.binary_erosion(m, iterations=3 * r)
    out = dict(nan)
    if band.sum() >= 10 and inner.sum() >= 10:
        mi = float(np.median(g[inner]))
        out["rim_ratio"] = float(np.median(g[band]) / mi) if mi > 0 else float("inf")
    try:
        e = h27.hc_from_mask(m, pixel_mm)
        a, b = max(e["a"], e["b"]), min(e["a"], e["b"])
        out["axis_ratio"] = float(b / a) if a > 0 else float("nan")
    except (ValueError, Exception):
        pass
    return out


def fit_envelope(rows: list[dict]) -> dict:
    """Percentiles 1–99 % de cada índice de estructura (solo valores finitos)."""
    env = {}
    for k in STRUCT_KEYS:
        v = np.array([r[k] for r in rows], float)
        v = v[np.isfinite(v)]
        env[k] = [float(np.percentile(v, 1)), float(np.percentile(v, 99))]
    return env


def inside(ind: dict, env: dict) -> bool:
    for k in STRUCT_KEYS:
        v = ind.get(k)
        if v is None or not np.isfinite(v) or not (env[k][0] <= v <= env[k][1]):
            return False
    return True


def lights(s_flip: float, s_fit: float, in_domain_h27: bool, in_struct: bool) -> dict:
    """Luz de H27 (guardia antigua) y luz nueva (guardia antigua y de estructura). Mismos umbrales y regla."""
    return {"light": h27.light(s_flip, s_fit, in_domain_h27 and in_struct),
            "light_h27": h27.light(s_flip, s_fit, in_domain_h27)}


# ------------------------------------------------------------------ anotaciones de abdomen y fémur (Multicentre Fetal Biometry)
def anatomy_rows(path, subset: str, anatomy: str) -> list[dict]:
    """Filas de un CSV de abdomen o fémur. Abdomen: referencia = perímetro de Ramanujan de semiejes TAD/2 y APAD/2.
    Fémur: sin referencia de circunferencia (toda verde es falsa). Escala en mm por píxel (fijada en G0 de H28)."""
    import csv
    from . import h28
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            px = h28.mm_per_px(h28._f(r.get("px_to_mm_rate")), True)
            sid = str(r.get("SubjectID") or r.get("Patient") or "").strip()
            row = {"subset": subset, "anatomy": anatomy, "image": r["image_name"],
                   "group": f"{subset}:{sid or h28.subject_of({'SubjectID': '', 'image_name': r['image_name']})}",
                   "split": str(r.get("Split", "")).strip().lower(), "pixel_mm": px, "ref_mm": float("nan")}
            if anatomy == "Abdomen":
                t, a = h28._dist(r, "tad"), h28._dist(r, "apad")
                if all(v == v and v > 0 for v in (px, t, a)):
                    row["ref_mm"] = h27.ramanujan(t / 2.0, a / 2.0) * px
            out.append(row)
    return out


# ------------------------------------------------------------------ análisis
def green_share(cases: list[dict], key: str = "light", n_boot: int = h27.N_BOOT, seed: int = SEED) -> dict:
    """Fracción de casos en verde con su IC 95 % (bootstrap por grupo)."""
    f = [c[key] == "verde" for c in cases]
    est = float(np.mean(f)) if f else float("nan")
    ci = h27._boot_groups(cases, lambda s: float(np.mean([c[key] == "verde" for c in s])) if s else float("nan"),
                          n_boot, seed)
    return {"n": len(cases), "n_green": int(sum(f)), "estimate": est, "ci": ci}


def femur_verdict(cases: list[dict]) -> dict:
    """H30a: en cortes de fémur toda verde es falsa (no hay circunferencia cefálica que medir)."""
    new = green_share(cases, "light")
    old = green_share(cases, "light_h27")
    ok = new["estimate"] == new["estimate"] and new["estimate"] <= MAX_FEMUR_GREEN and new["ci"][1] <= MAX_FEMUR_GREEN_UPPER
    return {"nueva": new, "h27": old, "verdict": "apoyada" if ok else "no apoyada"}


def retention(cases: list[dict]) -> dict:
    """H30b: de las verdes con la guardia de H27, qué fracción sigue verde con la nueva; y fallo entre las nuevas verdes."""
    old = [c for c in cases if c["light_h27"] == "verde"]
    kept = [c for c in old if c["light"] == "verde"]
    frac = len(kept) / len(old) if old else float("nan")
    gf = h27.green_failure(cases)
    ok = frac == frac and frac >= MIN_RETENTION and gf["verdict"] == "apoyada"
    return {"verdes_h27": len(old), "siguen_verdes": len(kept), "retencion": frac, "fallo_verdes_nuevas": gf,
            "verdict": "apoyada" if ok else "no apoyada"}


def abdomen_summary(cases: list[dict]) -> dict:
    """Descriptivo: verdes y verdes falsas en cortes de abdomen con la guardia antigua y la nueva (referencia: elipse de
    TAD y APAD)."""
    out = {}
    for key in ("light_h27", "light"):
        g = [c for c in cases if c[key] == "verde"]
        f = h27.fails([c["rel_err"] for c in g]) if g else np.array([], bool)
        out[key] = {"n": len(cases), "n_green": len(g), "n_false_green": int(f.sum())}
    return out
