"""Contraste de ``topomargin`` con la persistencia cúbica de GUDHI (29 nov 2026).

Pregunta: ¿da ``geovida.topomargin.topological_margin`` los mismos márgenes que una implementación independiente de
homología persistente? GUDHI se usa solo aquí y en la prueba correspondiente (extra opcional ``geovida[tda]``).

Construcción independiente: complejo cúbico de GUDHI con los vóxeles de la distancia con signo (``_signed_distance``)
como celdas de dimensión máxima y filtración f = −sdf. En la convención de GUDHI una cara entra con el primer vóxel
que la contiene, así que el subnivel {f ≤ t} es la unión de cubos cerrados: la conectividad 26 de geovida. Los
números de Betti de un nivel t salen de los pares de persistencia: b_k(t) = #{(nacimiento, muerte) de dimensión k
con nacimiento ≤ t < muerte}. Correspondencias exactas en coma flotante:
  - máscara original {sdf > 0}       →  t = −0 menos un ulp  (−sdf < 0);
  - erosión  {sdf > L}               →  t = nextafter(−L, −∞);
  - dilatación {sdf ≥ −L}            →  t = L;
con L = s · h_min · (1 + 1e-6) para cada s de ``MARGIN_GRID``, igual que en ``topomargin``.

Criterios fijados ANTES de ejecutar:
  G1. En cada máscara y en cada nivel (original y los 4 desfases en cada sentido), el triple de Betti de GUDHI es
      idéntico al de ``geovida.topology.betti_numbers`` (conectividad 26). Cero discrepancias.
  G2. ``tau_dil`` y ``tau_ero`` de ``topological_margin`` son idénticos a los recalculados con los Betti de GUDHI en la
      misma rejilla. Cero discrepancias.
  G3. Descriptivo, no es criterio de aceptación: ``topomargin`` solo mira los puntos de la rejilla. Con el diagrama
      completo se cuenta en cuántos sentidos (máscara × dilatación/erosión) hay un evento topológico ANTES del margen
      informado que la rejilla no ve (un rasgo que aparece y desaparece entre dos desfases).

Máscaras: 300 campos aleatorios suavizados y umbralizados (lados de 10 a 22 vóxeles; espaciados (1, 1, 1),
(2, 1, 1) o (1.5, 0.7, 0.7)) más un toro sólido y una esfera hueca. Semilla 20261130.

Ejecutar desde la raíz del repositorio (necesita ``pip install gudhi``):
    python scripts/contraste_gudhi_topomargin.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from geovida import topomargin as tm  # noqa: E402
from geovida.topology import betti_numbers  # noqa: E402

SEED = 20261130
SPACINGS = ((1.0, 1.0, 1.0), (2.0, 1.0, 1.0), (1.5, 0.7, 0.7))


def _pairs(sdf: np.ndarray) -> list[tuple[int, float, float]]:
    import gudhi
    cc = gudhi.CubicalComplex(top_dimensional_cells=-sdf)
    cc.compute_persistence(homology_coeff_field=2, min_persistence=-1.0)
    return [(int(d), float(b), float(e)) for d, (b, e) in cc.persistence()]


def _betti_at(pairs, t: float) -> tuple[int, int, int]:
    out = [0, 0, 0]
    for d, b, e in pairs:
        if d <= 2 and b <= t < e:
            out[d] += 1
    return tuple(out)


def _levels(hmin: float, erode: bool) -> list[tuple[float, float]]:
    """(s, t de GUDHI) para cada desfase de la rejilla."""
    res = []
    for s in tm.MARGIN_GRID:
        lv = s * hmin * (1.0 + tm._EPS)
        res.append((s, float(np.nextafter(-lv, -np.inf)) if erode else lv))
    return res


def _margin(base, seq) -> float:
    tol = 0.0
    for s, b in seq:
        if b != base:
            return tol
        tol = s
    return tol


def check_mask(mask: np.ndarray, spacing) -> dict:
    sp = np.asarray(spacing, float)
    sdf = tm._signed_distance(mask, sp)
    hmin = float(sp.min())
    pairs = _pairs(sdf)
    base_g = _betti_at(pairs, float(np.nextafter(-0.0, -np.inf)))
    base_v = betti_numbers(mask, 26).as_tuple()
    disc = int(base_g != base_v)
    margins_g, transient = {}, 0
    for erode, key in ((False, "tau_dil"), (True, "tau_ero")):
        seq = []
        for s, t in _levels(hmin, erode):
            bg = _betti_at(pairs, t)
            bv = betti_numbers(tm._shifted(sdf, hmin, s, erode), 26).as_tuple()
            disc += int(bg != bv)
            seq.append((s, bg))
        margins_g[key] = _margin(base_g, seq)
        # G3: ¿hay algún nacimiento o muerte entre el nivel 0 y el margen informado (rejilla) que la rejilla no ve?
        lv = margins_g[key] * hmin * (1.0 + tm._EPS)
        if lv > 0:
            ev = [x for _, b, e in pairs for x in (b, e) if math.isfinite(x)]
            hit = any((-lv < x < 0) if erode else (0 < x <= lv) for x in ev)
            transient += int(hit)
    margins_v = tm.topological_margin(mask, sp, 26)
    margin_disc = int(margins_v["tau_dil"] != margins_g["tau_dil"]) + int(margins_v["tau_ero"] != margins_g["tau_ero"])
    return {"betti_disc": disc, "margin_disc": margin_disc, "transient": transient,
            "margins": margins_v}


def _masks(n: int):
    rng = np.random.default_rng(SEED)
    for _ in range(n):
        shape = tuple(int(s) for s in rng.integers(10, 23, size=3))
        field = ndi.gaussian_filter(rng.normal(size=shape), sigma=float(rng.uniform(1.0, 2.5)))
        mask = field > np.quantile(field, float(rng.uniform(0.4, 0.8)))
        if mask.any():
            yield mask, SPACINGS[int(rng.integers(len(SPACINGS)))]
    torus = np.zeros((15, 15, 7), bool)
    yy, xx = np.mgrid[:15, :15]
    r = np.hypot(yy - 7, xx - 7)
    torus[:, :, 2:5] = ((r >= 3) & (r <= 6))[:, :, None]
    shell = np.zeros((13, 13, 13), bool)
    zz, yy, xx = np.mgrid[:13, :13, :13]
    rr = np.sqrt((zz - 6) ** 2 + (yy - 6) ** 2 + (xx - 6) ** 2)
    shell[(rr >= 3) & (rr <= 5.5)] = True
    yield torus, (1.0, 1.0, 1.0)
    yield shell, (1.0, 1.0, 1.0)


def run(n: int = 300) -> dict:
    tot = {"mascaras": 0, "niveles": 0, "betti_disc": 0, "margin_disc": 0, "sentidos_con_evento_no_visto": 0}
    for mask, sp in _masks(n):
        r = check_mask(mask, sp)
        tot["mascaras"] += 1
        tot["niveles"] += 1 + 2 * len(tm.MARGIN_GRID)
        tot["betti_disc"] += r["betti_disc"]
        tot["margin_disc"] += r["margin_disc"]
        tot["sentidos_con_evento_no_visto"] += r["transient"]
    tot["cumple_G1"] = tot["betti_disc"] == 0
    tot["cumple_G2"] = tot["margin_disc"] == 0
    return tot


def exploratorio_g3(n: int = 300) -> dict:
    """EXPLORATORIO, no preregistrado (añadido tras ver G3): de los sentidos con eventos antes del margen, ¿en cuántos
    cambia de verdad el triple de Betti en algún nivel intermedio? Los Betti solo cambian en los eventos, así que
    evaluarlos en cada evento cubre todo el intervalo. G3 contaba también pares de persistencia cero."""
    con_eventos = con_cambio = 0
    for mask, sp in _masks(n):
        sp = np.asarray(sp, float)
        sdf = tm._signed_distance(mask, sp)
        hmin = float(sp.min())
        pairs = _pairs(sdf)
        base = _betti_at(pairs, float(np.nextafter(-0.0, -np.inf)))
        m = tm.topological_margin(mask, sp, 26)
        for erode, key in ((False, "tau_dil"), (True, "tau_ero")):
            lv = m[key] * hmin * (1.0 + tm._EPS)
            if lv <= 0:
                continue
            ev = {x for _, b, e in pairs for x in (b, e)
                  if math.isfinite(x) and ((-lv < x < 0) if erode else (0 < x <= lv))}
            if ev:
                con_eventos += 1
                con_cambio += int(any(_betti_at(pairs, x) != base for x in ev))
    return {"sentidos_con_eventos": con_eventos, "sentidos_con_cambio_real_de_betti": con_cambio}


if __name__ == "__main__":
    import gudhi
    res = run()
    print(f"gudhi {gudhi.__version__}, numpy {np.__version__}, semilla {SEED}")
    print(res)
    print("Exploratorio (no preregistrado):", exploratorio_g3())
    sys.exit(0 if (res["cumple_G1"] and res["cumple_G2"]) else 1)
