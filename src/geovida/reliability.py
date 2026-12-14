"""Laboratorio 7 — ficha de fiabilidad técnica de cada espécimen del visor (solo investigación y educación).

No añade matemática nueva: **junta** lo que ya calculan cinco módulos del motor y dice, por espécimen, qué respondió cada
uno y por qué otro no pudo responder.

* ``certificate.certify`` (que lleva dentro ``domain.in_domain``): la luz del volumen y de la topología de una
  segmentación automática de la imagen, con los modelos congelados de H9 y el perfil declarado ``realistic``, el mismo
  de H11. Se registra también la luz **sin** la guardia de dominio, para que se vea qué habría dicho el semáforo solo.
* ``domain``: los dos índices de la imagen (``snr_hat``, ``edge_width``) frente a la envolvente de calibración, con el
  índice que queda fuera.
* ``agreement.compare_masks``: el acuerdo de esa segmentación automática con la máscara manual publicada, solo cuando
  la máscara es una anotación sobre el propio espécimen y su cabecera coincide con la de la imagen.
* ``topomargin.critical_sites``: dónde es más frágil la topología de la referencia manual (primer cambio al erosionar y
  al dilatar), en vóxeles de la imagen original.
* ``chainguard``: se evalúa si aplica. Está calibrado para imágenes 2D de biometría que pasaron por pantalla, impresión
  y foto; los volúmenes del visor son 3D y no pasaron por esa cadena, así que **no aplica** y se dice por qué.

Una abstención (fuera del dominio, sin imagen, sin referencia) es un resultado válido y se publica con su motivo.
Nada de esto decide si una imagen se muestra: el visor la enseña siempre. No hay interpretación clínica.
"""
from __future__ import annotations

import math

import numpy as np

from .agreement import compare_masks
from .budget import traffic_light
from .certificate import LIMITS, certify, load_frozen
from .domain import DOMAIN_COLUMNS
from .measure import measure_mask
from .segment import segment
from .topomargin import critical_sites

SEGMENTERS = ("global", "otsu", "smoothed_otsu")     # los tres de H11
PROFILE = "realistic"                                # perfil declarado en H11 (no se elige mirando resultados)
SEGMENTER_NAMES = {"global": "Umbral global", "otsu": "Otsu", "smoothed_otsu": "Otsu tras suavizado gaussiano"}

CHAINGUARD_NOT_APPLICABLE = (
    "No aplica: la guardia de cadena (H16) se calibró con imágenes 2D de biometría que pasaron por pantalla, "
    "impresión y foto. Estos son volúmenes 3D leídos del archivo original; aplicarla daría un número sin significado "
    "establecido.")

# Resultado ya publicado, no una regla nueva: en ecografía real, una luz verde de topología del certificado v0.4 no
# coincidió nunca con la referencia manual (docs/h11/RESULTADOS_H11.md §7 y RESULTADOS_H12R.md §5).
H11E_TOPOLOGY_NOTE = (
    "Aviso de H11: en ecografía 3D real de Qiu 2021, las 49 luces verdes de topología del cuerpo que dio este mismo "
    "certificado (sensibilidad de vóxel, 48 embriones) tuvieron todas un triple β distinto del de la máscara manual; "
    "H11e quedó «no apoyada» (docs/h11/RESULTADOS_H12R.md §5). Una luz verde de topología en esta modalidad no es "
    "fiable, aunque la imagen pase la guardia de dominio.")

MODULES = (
    {"modulo": "certificate", "papel": "Luz del volumen y de la topología de una segmentación automática, con los "
     "modelos congelados de H9 (perfil «realistic», como H11)."},
    {"modulo": "domain", "papel": "¿Se parece la imagen a las de la calibración? Fuera de la envolvente no hay luz "
     "verde."},
    {"modulo": "agreement", "papel": "Acuerdo de la segmentación automática con la máscara manual, si existe una "
     "adecuada."},
    {"modulo": "topomargin", "papel": "Dónde cambia primero la topología de la referencia manual al erosionarla o "
     "dilatarla."},
    {"modulo": "chainguard", "papel": "Guardia de cadena de captura para biometría 2D."},
)


def _num(v):
    if v is None:
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def sites(cs: dict | None) -> dict | None:
    """Los sitios críticos de ``topomargin`` con nombres de campo en español (el visor solo los muestra)."""
    if cs is None:
        return None

    def one(s):
        if s is None:
            return None
        c = s.get("centroid_vox")
        return {"tipo": s["kind"], "desfase_voxeles": _num(s["offset_vox"]),
                "beta_antes": [int(b) for b in s["betti_before"]], "beta_despues": [int(b) for b in s["betti_after"]],
                "centroide_voxel": None if c is None else [float(x) for x in c]}
    return {"erosion": one(cs.get("erosion")), "dilatacion": one(cs.get("dilation"))}


def domain_report(observables: dict, envelope: dict | None) -> dict:
    """Cada índice de dominio con su rango de calibración y si cae dentro."""
    if envelope is None:
        return {"envolvente": None, "indices": [], "fuera": list(DOMAIN_COLUMNS)}
    rows, out = [], []
    for c in DOMAIN_COLUMNS:
        v = _num(observables.get(c))
        lo, hi = (float(x) for x in envelope[c])
        inside = v is not None and lo - 1e-12 <= v <= hi + 1e-12
        rows.append({"indice": c, "valor": v, "min": lo, "max": hi, "dentro": inside,
                     **({} if v is not None else {"motivo": "no medible en esta imagen"})})
        if not inside:
            out.append(c)
    return {"indices": rows, "fuera": out}


def certificate_rows(image: np.ndarray, spacing, frozen: dict | None = None) -> list[dict]:
    """Una fila por segmentador: luces con y sin guardia, dominio y sitios críticos de la segmentación automática."""
    frozen = load_frozen() if frozen is None else frozen
    rows = []
    for seg in SEGMENTERS:
        c = certify(image, spacing, seg, PROFILE, frozen)
        v, t = c["volume"], c["topology"]
        obs = c.get("observables", {})
        env = c.get("envelopes", {})
        rows.append({
            "segmentador": seg, "segmentador_nombre": SEGMENTER_NAMES[seg], "perfil_declarado": PROFILE,
            "volumen": {"valor_mm3": _num(v["value"]), "p": _num(v["p"]), "luz": v["light"],
                        "luz_sin_guardia": traffic_light(v["p"]) if v.get("reason") != "máscara vacía" else "rojo",
                        "dentro_dominio": bool(v["in_domain"]), "motivo": v.get("reason") or None},
            "topologia": {"beta": [int(b) for b in t["betti"]], "p": _num(t["p"]), "luz": t["light"],
                          "luz_sin_guardia": traffic_light(t["p"]) if t.get("reason") != "máscara vacía" else "rojo",
                          "dentro_dominio": bool(t["in_domain"]), "motivo": t.get("reason") or None,
                          "sitios_criticos": sites(t.get("critical_sites"))},
            "dominio_volumen": domain_report(obs, env.get("volume")),
            "dominio_topologia": domain_report(obs, env.get("topology")),
        })
    return rows


def agreement_rows(image: np.ndarray, spacing, reference: np.ndarray) -> list[dict]:
    """Acuerdo de cada segmentación automática (medida) con la referencia manual (``agreement``: b = referencia)."""
    ref = np.asarray(reference, bool)
    out = []
    for seg in SEGMENTERS:
        m = compare_masks(segment(seg, image, spacing), ref, spacing=spacing)
        out.append({"segmentador": seg, "segmentador_nombre": SEGMENTER_NAMES[seg], **{k: _num(m[k]) for k in
                                           ("dice", "iou", "size_diff_rel", "hd95_pooled", "assd")},
                    "volumen_medido_mm3": _num(m["size_a"]), "volumen_referencia_mm3": _num(m["size_b"])})
    return out


def reference_margin(reference: np.ndarray, spacing) -> dict:
    """Topología de la referencia manual y su primer cambio al erosionar y al dilatar (``topomargin``)."""
    ref = np.asarray(reference, bool)
    meas = measure_mask(ref, spacing)
    return {"beta_26": [int(meas["b0_26"]), int(meas["b1_26"]), int(meas["b2_26"])],
            "sitios_criticos": sites(critical_sites(ref, spacing))}


def verdict(cert: list[dict] | None, reason_without_image: str | None = None) -> dict:
    """Resumen de la ficha. Abstenerse no es un error: es lo que el certificado debe hacer fuera de su dominio."""
    if not cert:
        return {"estado": "abstencion", "motivo": reason_without_image or "sin imagen de intensidades",
                "verdes_con_guardia": 0, "verdes_sin_guardia": 0}
    green = sum(r[k]["luz"] == "verde" for r in cert for k in ("volumen", "topologia"))
    green_raw = sum(r[k]["luz_sin_guardia"] == "verde" for r in cert for k in ("volumen", "topologia"))
    inside = sum(r[k]["dentro_dominio"] for r in cert for k in ("volumen", "topologia"))
    if inside == 0:
        return {"estado": "abstencion", "motivo": "la imagen cae fuera del dominio de calibración con los tres "
                "segmentadores: no hay luz verde", "verdes_con_guardia": green, "verdes_sin_guardia": green_raw}
    return {"estado": "evaluado", "motivo": f"{inside} de {2 * len(cert)} luces dentro del dominio",
            "verdes_con_guardia": green, "verdes_sin_guardia": green_raw}


def annotate(rec: dict, modality_is_qiu_ultrasound: bool) -> dict:
    """Añade el aviso de H11e si la ficha publica una luz verde de topología en la ecografía de Qiu (sin cambiar la luz)."""
    greens = [r["segmentador"] for r in rec.get("certificado") or [] if r["topologia"]["luz"] == "verde"]
    if greens and modality_is_qiu_ultrasound:
        rec["aviso_topologia"] = {"segmentadores_con_verde": greens, "texto": H11E_TOPOLOGY_NOTE}
    return rec


def limits() -> list[str]:
    return list(LIMITS) + [
        "Los modelos del certificado se calibraron con imágenes sintéticas (H9); en ecografía 3D real H11 encontró "
        "0 % de imágenes dentro del dominio.",
        "La máscara manual es una anotación de una persona, no la verdad: se mide acuerdo, no error exacto.",
        "Esta ficha no decide si una imagen se muestra, ni dice nada sobre el embrión: evalúa una medida técnica."]
