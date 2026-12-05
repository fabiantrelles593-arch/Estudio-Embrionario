"""H29: prueba de estrés de la guardia. El certificado congelado de H27 (cabeza, HC18) ante barridos a ciegas de abdomen
con sonda de bajo coste y operadores novatos (ACOUSLIC-AI, Sierra Leona).

Preregistro: ``docs/h29/PREREGISTRO_H29.md``. Datos según ``docs/adr/ADR-006-datos-humanos-publicos.md``: el conjunto
(ACOUSLIC-AI, CC BY-NC-SA 4.0) vive en ``data/acouslic/`` y nunca entra en el repositorio. Solo investigación
metodológica.

Es un uso deliberadamente FUERA del propósito del certificado (se diseñó para la cabeza en planos elegidos por
ecografistas). Lo que se pone a prueba es si la luz verde sigue siendo fiable o si el certificado se abstiene; no se
afirma que mida la circunferencia abdominal.

Convenciones:
* 840 imágenes por caso = 6 barridos de 140 (barrido k: imágenes 140·(k−1) a 140·k − 1);
* máscara: 0 fondo, 1 plano óptimo, 2 plano subóptimo; tamaño de píxel fijo de 0,28 mm;
* referencia: circunferencia de la elipse ajustada a la máscara de la imagen elegida (como H27, Ramanujan con semiejes).
"""
from __future__ import annotations

import zlib

import numpy as np

from . import h27, h28

PIXEL_MM = 0.28
FRAMES_PER_SWEEP = 140
N_SWEEPS = 6
SEED = 20261201
N_CASES = 60
N_UNANNOTATED_PER_CASE = 6
TAU = h27.TAU


# ------------------------------------------------------------------ MetaImage (.mha) desde bytes
def read_mha(raw: bytes) -> tuple[dict, np.ndarray]:
    """Cabecera y volumen de un .mha con datos en el mismo archivo (``ElementDataFile = LOCAL``). Devuelve el
    volumen como [z, y, x]. Solo MET_UCHAR, que es lo que usa ACOUSLIC-AI."""
    end = raw.find(b"ElementDataFile")
    if end < 0:
        raise ValueError("no es un .mha con datos locales")
    nl = raw.find(b"\n", end)
    head = {}
    for line in raw[:nl].decode("ascii", "replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            head[k.strip()] = v.strip()
    if head.get("ElementDataFile") != "LOCAL":
        raise ValueError("datos fuera del archivo")
    if head.get("ElementType") != "MET_UCHAR":
        raise ValueError(f"tipo no admitido: {head.get('ElementType')}")
    dims = [int(x) for x in head["DimSize"].split()]
    data = raw[nl + 1:]
    if head.get("CompressedData", "False").lower() == "true":
        data = zlib.decompress(data)
    n = int(np.prod(dims))
    if len(data) < n:
        raise ValueError("datos incompletos")
    return head, np.frombuffer(data, np.uint8, count=n).reshape(dims[::-1])


def inflate(path) -> bytes:
    """Contenido de un miembro guardado como flujo deflate crudo (``.deflate``)."""
    with open(path, "rb") as f:
        return zlib.decompress(f.read(), -15)


def header_only(path, n: int = 4096) -> dict:
    """Solo la cabecera de un ``.deflate`` de .mha, descomprimiendo los primeros bytes (no lee la imagen)."""
    d = zlib.decompressobj(-15)
    with open(path, "rb") as f:
        raw = d.decompress(f.read(n), n)
    out = {}
    for line in raw.split(b"ElementDataFile")[0].decode("ascii", "replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


# ------------------------------------------------------------------ selección de imágenes
def sweep_of(frame: int) -> int:
    return frame // FRAMES_PER_SWEEP + 1


def frame_labels(mask: np.ndarray) -> np.ndarray:
    """Etiqueta máxima de cada imagen (0, 1 o 2), sin contar píxeles: 1 = óptimo, 2 = subóptimo."""
    m = mask.reshape(mask.shape[0], -1)
    has1 = (m == 1).any(axis=1)
    has2 = (m == 2).any(axis=1)
    return np.where(has1, 1, np.where(has2, 2, 0)).astype(np.int8)


def annotated_frame(labels: np.ndarray, sweep: int) -> int | None:
    """Imagen elegida de un barrido: la mediana (por índice) de las imágenes óptimas; si no hay, de las subóptimas."""
    lo, hi = (sweep - 1) * FRAMES_PER_SWEEP, sweep * FRAMES_PER_SWEEP
    seg = labels[lo:hi]
    for lab in (1, 2):
        idx = np.nonzero(seg == lab)[0]
        if len(idx):
            return int(lo + idx[(len(idx) - 1) // 2])
    return None


def unannotated_frames(labels: np.ndarray, rng: np.random.Generator) -> list[int]:
    """Una imagen sin anotación por barrido, al azar (si el barrido tiene alguna)."""
    out = []
    for s in range(1, N_SWEEPS + 1):
        lo, hi = (s - 1) * FRAMES_PER_SWEEP, s * FRAMES_PER_SWEEP
        idx = np.nonzero(labels[lo:hi] == 0)[0]
        if len(idx):
            out.append(int(lo + rng.choice(idx)))
    return out


def reference_circumference(mask_frame: np.ndarray) -> float:
    """Circunferencia (mm) de la elipse ajustada a la máscara anotada de una imagen (etiquetas 1 o 2)."""
    return float(h27.hc_from_mask(mask_frame > 0, PIXEL_MM)["hc_mm"])


def sample_cases(case_ids: list[str], seed: int = SEED, n: int = N_CASES) -> list[str]:
    """Muestra de casos por permutación con semilla, sobre la lista ordenada de identificadores."""
    ids = sorted(case_ids)
    rng = np.random.default_rng(seed)
    return [ids[i] for i in rng.permutation(len(ids))[:n]]


# ------------------------------------------------------------------ análisis
def false_green_share(cases: list[dict], n_boot: int = h27.N_BOOT, seed: int = SEED) -> dict:
    """Riesgo a cobertura completa: fracción de TODAS las imágenes anotadas que salen en verde y fallan; IC por caso.
    Es la cifra que importa si la luz verde se usara sin mirar."""
    f = [c["light"] == "verde" and bool(h27.fails([c["rel_err"]])[0]) for c in cases]
    est = float(np.mean(f)) if f else float("nan")
    ci = h27._boot_groups(cases, lambda s: float(np.mean([c["light"] == "verde" and bool(h27.fails([c["rel_err"]])[0])
                                                          for c in s])) if s else float("nan"), n_boot, seed)
    return {"n": len(cases), "n_false_green": int(sum(f)), "estimate": est, "ci": ci}


def guard_breakdown(cases: list[dict], env: dict) -> dict:
    """Cuántos casos quedan fuera de la envolvente por cada índice de la guardia (NaN cuenta como fuera)."""
    out = {"n": len(cases), "fuera_de_dominio": sum(not c["in_domain"] for c in cases)}
    for k in h27.GUARD_KEYS:
        lo, hi = env[k]
        out[k] = sum(1 for c in cases if not (c.get(f"g_{k}") == c.get(f"g_{k}") and lo <= c[f"g_{k}"] <= hi))
    return out


def analyse(annotated: list[dict], unannotated: list[dict], env: dict) -> dict:
    return {"H29a_cobertura": h28.coverage(annotated),
            "H29b": h27.green_failure(annotated),
            "H29b_verdes_falsos_sobre_total": false_green_share(annotated),
            "H29c_sin_guardia": h28.without_guard(annotated),
            "H29d": h27.separation(annotated),
            "H29e_sin_anotacion": h28.coverage(unannotated),
            "H29f_guardia": {"anotadas": guard_breakdown(annotated, env),
                             "sin_anotacion": guard_breakdown(unannotated, env)},
            "riesgo_cobertura": h28.risk_coverage(annotated)}
