"""Laboratorio 6 — validación multiescala sobre especímenes reales (solo investigación y educación).

No añade matemática nueva: aplica el eje de escala que ya existe (``scaleaxis``: promedio de bloques 2×2×2, ×2 y ×4) a
los especímenes del visor y lo junta con el certificado. Responde a una pregunta técnica: **¿cuánto cambia una medida si
la misma imagen o la misma máscara se mide con vóxeles más grandes?**

* ``mask_axis``: la máscara (manual o propagada) engrosada ×2 y ×4 con ``scaleaxis.mask_scale_profile``: volumen,
  superficie, β y su deriva respecto a la escala inicial. Es el error geométrico y la estabilidad topológica que
  introduce la discretización.
* ``image_axis``: la imagen promediada ×2 y ×4, resegmentada y certificada con ``certificate.certify`` (mismos
  segmentadores y perfil que H11 y el laboratorio 7): volumen, β, luces y dominio a cada escala. Es el comportamiento
  del certificado al cambiar la resolución.
* ``dataset_drift``: la deriva ×2 ya guardada en los 231 perfiles de Qiu 2021, por estadio y estructura. La unidad es
  la exploración, no el embrión: la pregunta es sobre la medición, no sobre la biología.

La escala es una dimensión de la **medición**, no del espécimen: un vóxel más grande no es otro embrión, ni otro
estadio, ni una dimensión biológica. El promedio de bloques no reproduce una adquisición real a menor resolución, y un
rasgo que la imagen nativa ya perdió no aparece a ninguna escala.
"""
from __future__ import annotations

import math

import numpy as np

from .budget import traffic_light
from .certificate import certify, load_frozen
from .reliability import PROFILE, SEGMENTER_NAMES, SEGMENTERS, domain_report
from .scaleaxis import block_mean, mask_scale_profile

FACTORS = (1, 2, 4)
# Literal que ``profile.structure_features`` escribe cuando la topología cambia al engrosar ×2 (una prueba lo comprueba).
TOPOLOGY_SCALE_REASON = "cambia al engrosar ×2"


def _num(v):
    if v is None:
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def _log_ratio(v0, vk):
    return math.log(vk / v0) if v0 and vk and v0 > 0 and vk > 0 else None


def mask_axis(mask: np.ndarray, spacing, label_origin: str) -> dict:
    """La máscara a ×1, ×2 y ×4. Con etiquetas propagadas desde un atlas, β es del atlas: se marca así."""
    prof = mask_scale_profile(np.asarray(mask, bool), spacing, FACTORS)
    sp = [float(s) for s in spacing]
    rows = prof["niveles"]
    v1, a1 = rows[0]["volumen_mm3"], rows[0]["superficie_mm2"]
    out = []
    for r in rows:
        out.append({"k": int(r["k"]), "voxel_mm": [s * r["k"] for s in sp],
                    "volumen_mm3": _num(r["volumen_mm3"]), "superficie_mm2": _num(r["superficie_mm2"]),
                    "beta": [int(b) for b in r["betti_26_6"]],
                    "cambio_volumen": _log_ratio(v1, r["volumen_mm3"]),
                    "cambio_superficie": _log_ratio(a1, r["superficie_mm2"]),
                    "beta_igual_inicial": bool(r["betti_igual_nativo"])})
    return {"niveles": out, "topologia_es_evidencia": label_origin == "manual",
            **({} if label_origin == "manual" else {"topologia_nota": "Etiquetas propagadas desde un atlas por registro: "
                                                     "β es del atlas, no de este espécimen."})}


def _cert_row(c: dict, seg: str, ref_volume: float | None) -> dict:
    v, t = c["volume"], c["topology"]
    empty = v.get("reason") == "máscara vacía"
    env = c.get("envelopes", {})
    vol = _num(v["value"])
    return {"segmentador": seg, "segmentador_nombre": SEGMENTER_NAMES[seg],
            "volumen_mm3": vol,
            "diferencia_referencia": (vol - ref_volume) / ref_volume if ref_volume and vol is not None else None,
            "beta": [int(b) for b in t["betti"]],
            "luz_volumen": v["light"], "luz_volumen_sin_guardia": "rojo" if empty else traffic_light(v["p"]),
            "luz_topologia": t["light"], "luz_topologia_sin_guardia": "rojo" if empty else traffic_light(t["p"]),
            "dentro_volumen": bool(v["in_domain"]), "dentro_topologia": bool(t["in_domain"]),
            "fuera_volumen": domain_report(c.get("observables", {}), env.get("volume"))["fuera"] if not empty else ["máscara vacía"],
            "fuera_topologia": domain_report(c.get("observables", {}), env.get("topology"))["fuera"] if not empty else ["máscara vacía"]}


def image_axis(image: np.ndarray, spacing, ref_volume: float | None = None, frozen: dict | None = None,
               factors=FACTORS) -> list[dict]:
    """La imagen promediada a cada factor, certificada con cada segmentador."""
    frozen = load_frozen() if frozen is None else frozen
    img, k, sp0 = np.asarray(image, np.float32), 1, tuple(float(s) for s in spacing)
    levels = []
    for target in factors:
        while k < target:
            img, k = block_mean(img), k * 2
        sp = tuple(s * k for s in sp0)
        rows = [_cert_row(certify(img, sp, seg, PROFILE, frozen), seg, ref_volume) for seg in SEGMENTERS]
        levels.append({"k": k, "voxel_mm": list(sp), "forma": list(img.shape), "filas": rows})
    base = {r["segmentador"]: r["volumen_mm3"] for r in levels[0]["filas"]}
    for lv in levels:
        for r in lv["filas"]:
            r["cambio_volumen"] = _log_ratio(base[r["segmentador"]], r["volumen_mm3"])
    return levels


def certificate_summary(levels: list[dict]) -> dict:
    """Cuántas luces cambian de color al engrosar, y cuántas entran o salen del dominio."""
    first = {r["segmentador"]: r for r in levels[0]["filas"]}
    changes = []
    for lv in levels[1:]:
        for r in lv["filas"]:
            f = first[r["segmentador"]]
            for kind in ("volumen", "topologia"):
                if r[f"luz_{kind}"] != f[f"luz_{kind}"] or r[f"dentro_{kind}"] != f[f"dentro_{kind}"]:
                    changes.append({"k": lv["k"], "segmentador": r["segmentador"], "medida": kind,
                                    "luz": [f[f"luz_{kind}"], r[f"luz_{kind}"]],
                                    "dentro": [f[f"dentro_{kind}"], r[f"dentro_{kind}"]]})
    greens = sum(r[f"luz_{m}"] == "verde" for lv in levels for r in lv["filas"] for m in ("volumen", "topologia"))
    return {"cambios": changes, "verdes": greens}


def _quartiles(xs: list[float]) -> dict | None:
    xs = sorted(x for x in xs if x is not None and math.isfinite(x))
    if not xs:
        return None
    q = np.percentile(xs, [25, 50, 75])
    return {"n": len(xs), "q1": float(q[0]), "mediana": float(q[1]), "q3": float(q[2]), "max": float(xs[-1])}


def dataset_drift(profiles: list[dict], stages: tuple) -> list[dict]:
    """Deriva ×2 de volumen y superficie y estabilidad de β al engrosar ×2, por estadio y estructura (por exploración)."""
    out = []
    for st in stages:
        group = [p for p in profiles if p.get("estadio") == st]
        for sid in ("organismo", "ventriculos_cerebrales"):
            feats = [p["estructuras"][sid] for p in group if sid in p.get("estructuras", {})]
            if not feats:
                continue
            topo = [f["betti_26_6"] for f in feats]
            out.append({
                "estadio": st, "estructura": sid, "exploraciones": len(feats),
                "deriva_volumen_x2": _quartiles([f["volumen_mm3"].get("deriva_x2") for f in feats]),
                "deriva_superficie_x2": _quartiles([f["superficie_mm2"].get("deriva_x2") for f in feats]),
                "beta_estable_x2": sum(TOPOLOGY_SCALE_REASON not in (t.get("motivo") or "") for t in topo),
            })
    return out


def limits() -> list[str]:
    return [
        "La escala es una dimensión de la medición, no del espécimen: no es una dimensión biológica.",
        "El promedio de bloques reduce el ruido y no reproduce la PSF de una adquisición real a menor resolución.",
        "Solo se puede engrosar, no refinar: una deriva pequeña es necesaria, no suficiente, para fiarse de la medida.",
        "Un rasgo que la imagen inicial ya perdió no aparece a ninguna escala.",
        "La máscara manual es una anotación, no la verdad: la diferencia con ella es acuerdo, no error exacto.",
        "Solo investigación y educación: sin interpretación clínica.",
    ]

