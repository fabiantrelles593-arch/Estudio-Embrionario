"""Perfil morfo-topológico del espécimen (GEOVIDA-TRACE, propuesta D; Mandato V6.0 §6.5).

Un perfil reúne, por estructura anatómica, sus medidas **y si cada una es fiable**, según reglas fijadas aquí y
no ajustadas a ningún resultado:

* **Volumen y superficie:** fiables si su deriva al engrosar ×2 (``scaleaxis.mask_scale_profile``) es ≤ τ/2, la misma
  proporción que usa la luz verde de H27 (s_flip ≤ τ/2). τ es el umbral de fallo del estudio que use el perfil; por
  defecto, 10 %, el de H20, H25 y TRACE-B.
* **Topología (β0, β1, β2):** fiable solo si es igual con las dos adyacencias (``maskqc.estable_en_adyacencia``) **y**
  se conserva al engrosar ×2.
* **Derivados:** el cociente de volúmenes entre dos estructuras solo se calcula si los dos volúmenes son fiables.

Una medida no fiable no se borra: queda con su valor y el motivo. Comparar perfiles (``comparable``) exige la misma
especie, **la misma modalidad y el mismo origen de etiquetas**, y compara solo estructuras con el mismo identificador
del catálogo anatómico (homología declarada por el catálogo, no inferida), y solo las medidas fiables en los dos.

**Origen de las etiquetas** (añadido el 3 dic 2026 para MusMorph E15.5):
* ``manual``: dibujadas sobre el espécimen (p. ej. Qiu 2021).
* ``propagada_por_registro``: un atlas deformado sobre cada espécimen (p. ej. MusMorph). El registro deformable suele
  conservar la topología del atlas, así que **β0, β1 y β2 son del atlas, no del espécimen**: nunca se marcan fiables.
  El volumen sí varía entre especímenes (es morfometría basada en la deformación) y sigue la regla de escala.
"""
from __future__ import annotations

import math

from .anatomy import BY_ID

DEFAULT_TAU = 0.10
LABEL_ORIGINS = ("manual", "propagada_por_registro")


def _ok(v) -> bool:
    return v is not None and isinstance(v, (int, float)) and math.isfinite(v)


def structure_features(maskqc: dict, scale: dict, tau: float = DEFAULT_TAU, label_origin: str = "manual") -> dict:
    """Medidas de una estructura con su fiabilidad. ``scale`` = salida de ``mask_scale_profile``."""
    if label_origin not in LABEL_ORIGINS:
        raise ValueError(f"origen de etiquetas desconocido: {label_origin}; use uno de {LABEL_ORIGINS}")
    n1, n2 = scale["niveles"][0], scale["niveles"][1]
    lim = tau / 2
    feats = {}
    for name, key, dkey in (("volumen_mm3", "volumen_mm3", "deriva_volumen"), ("superficie_mm2", "superficie_mm2", "deriva_superficie")):
        d = n2[dkey]
        reliable = _ok(d) and d <= lim
        feats[name] = {"valor": n1[key], "deriva_x2": d, "fiable": reliable,
                       "motivo": None if reliable else f"deriva ×2 = {d:.3f} > τ/2 = {lim:.3f}" if _ok(d) else "objeto perdido al engrosar"}
    stable_adj = bool(maskqc.get("estable_en_adyacencia"))
    stable_scale = bool(n2["betti_igual_nativo"])
    reasons = [r for r, ok in (("cambia con la adyacencia (26/6 frente a 6/26)", stable_adj), ("cambia al engrosar ×2", stable_scale)) if not ok]
    if label_origin == "propagada_por_registro":
        reasons.insert(0, "topología heredada del atlas por registro: no es evidencia del espécimen")
    feats["betti_26_6"] = {"valor": n1["betti_26_6"], "fiable": not reasons, "motivo": "; ".join(reasons) or None}
    return feats


def build_profile(specimen: str, species: str, stage: str, structures: dict, tau: float = DEFAULT_TAU,
                  ratios: tuple = (("ventriculos_cerebrales", "organismo"),), modality: str = "desconocida",
                  label_origin: str = "manual") -> dict:
    """``structures`` = {id del catálogo: {"maskqc": ..., "escala": ...}}."""
    for sid in structures:
        if sid not in BY_ID:
            raise ValueError(f"estructura fuera del catálogo anatómico: {sid}")
    feats = {sid: structure_features(s["maskqc"], s["escala"], tau, label_origin) for sid, s in structures.items()}
    derived = {}
    for a, b in ratios:
        if a in feats and b in feats:
            va, vb = feats[a]["volumen_mm3"], feats[b]["volumen_mm3"]
            ok = va["fiable"] and vb["fiable"] and _ok(va["valor"]) and _ok(vb["valor"]) and vb["valor"] > 0
            derived[f"volumen_{a}_entre_{b}"] = {"valor": va["valor"] / vb["valor"] if ok else None, "fiable": ok,
                                                "motivo": None if ok else "algún volumen no es fiable"}
    n_feat = sum(len(f) for f in feats.values())
    n_ok = sum(v["fiable"] for f in feats.values() for v in f.values())
    return {"especimen": specimen, "especie": species, "estadio": stage, "modalidad": modality,
            "origen_etiquetas": label_origin, "tau": tau, "estructuras": feats,
            "derivados": derived, "fraccion_fiable": n_ok / n_feat if n_feat else math.nan}


def comparable(p: dict, q: dict) -> dict:
    """Medidas comparables entre dos perfiles: misma especie, modalidad y origen de etiquetas; mismo id de estructura;
    fiables en los dos. Perfiles antiguos sin esos campos cuentan como «desconocida» y «manual»."""
    if p["especie"] != q["especie"]:
        raise ValueError(f"perfiles de especies distintas ({p['especie']}, {q['especie']}): sin homología declarada no se comparan")
    for key, default, what in (("modalidad", "desconocida", "modalidades"), ("origen_etiquetas", "manual", "orígenes de etiquetas")):
        a, b = p.get(key, default), q.get(key, default)
        if a != b:
            raise ValueError(f"perfiles de {what} distintos ({a}, {b}): una diferencia mediría el instrumento, no la biología")
    out = {}
    for sid in sorted(set(p["estructuras"]) & set(q["estructuras"])):
        for name, fp in p["estructuras"][sid].items():
            fq = q["estructuras"][sid].get(name)
            if fq and fp["fiable"] and fq["fiable"]:
                out[f"{sid}.{name}"] = (fp["valor"], fq["valor"])
    return out
