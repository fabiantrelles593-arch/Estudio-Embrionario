"""Laboratorio 5 de GEOVIDA 2.0: modelos morfológicos sintéticos.

**MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL.** Nada de este módulo es un embrión, una imagen
experimental ni una evidencia biológica. Las formas son objetos matemáticos en una rejilla adimensional (paso h = 1);
ninguna salida se expresa en milímetros.

Tres modelos, elegidos porque cada uno tiene una pregunta matemática y una verdad con la que comprobarlo:

1. **Flujo por curvatura (level set).** El contorno avanza con velocidad igual a su curvatura (``φ_t = κ|∇φ|``).
   Verdades: un círculo cumple ``r² = r0² − 2t``; en un anillo el agujero se cierra en ``t = ri²/2`` y el área se
   conserva mientras existe; una curva cerrada simple nunca se divide antes de desaparecer (teorema de Grayson, 1987).
   La pregunta es si la discretización respeta esas verdades, también la topológica.
2. **Reacción-difusión de Gray-Scott.** Dos especies ``u`` y ``v`` con bordes sin flujo. Comprobaciones: sin reacción
   la masa total se conserva; el estado ``u = 1, v = 0`` es fijo; la misma semilla da el mismo patrón. La pregunta es
   cómo depende la topología del patrón umbralizado (β0, β1) de los parámetros ``F`` y ``k`` y del umbral.
3. **Deformación por un campo de desplazamiento.** ``T(x) = A(x − c) + c + a·(sin 2πy/λ, sin 2πx/λ)``. El área que
   predice el campo es ``∫ det J``; el área medida es la de ``T(forma)`` rasterizada. Coinciden mientras el campo no
   pliega (``det J > 0``); la pregunta es cómo se separan cuando pliega.

Los esquemas son explícitos y se niegan a correr fuera de su condición de estabilidad. Los métodos numéricos son los
estándar (Osher y Sethian 1988 para el level set; Pearson 1993 para Gray-Scott); la implementación es propia.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage as ndi

from .twod import betti_2d, measure_mask_2d

LABEL = "MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL"
UNITS = "unidades de rejilla (h = 1); no son milímetros"
MAX_N = 192
MAX_STEPS = 20000
DT_MAX_FLOW = 0.25          # φ_t = κ|∇φ| es parabólica con coeficiente ≤ 1: dt ≤ h²/4


class ModelError(ValueError):
    """Parámetros fuera del dominio del modelo; el mensaje dice cuál y por qué."""


def _check_n(n: int) -> int:
    n = int(n)
    if not 32 <= n <= MAX_N:
        raise ModelError(f"la rejilla debe tener entre 32 y {MAX_N} puntos por lado (se pidió {n})")
    return n


# --- 1. Flujo por curvatura -----------------------------------------------------------------------------------

FLOW_SHAPES = ("circulo", "anillo", "pesa")


def flow_initial(shape: str, n: int, r0: float = 40.0, ri: float = 16.0, neck: float = 6.0) -> tuple[np.ndarray, dict]:
    """Función de distancia con signo (negativa dentro) de la forma inicial y su verdad analítica.

    * ``circulo``: radio ``r0``; se extingue en ``r0²/2``.
    * ``anillo``: radios ``r0`` (exterior) e ``ri`` (agujero); el agujero se cierra en ``ri²/2``.
    * ``pesa``: dos discos de radio ``r0/2`` unidos por un cuello de anchura ``neck``; Grayson: β0 = 1 hasta el final.
    """
    n = _check_n(n)
    c = (n - 1) / 2
    y, x = np.mgrid[:n, :n].astype(float)
    if shape == "circulo":
        if not 2 <= r0 <= 0.45 * n:
            raise ModelError(f"r0 debe estar entre 2 y {0.45 * n:.0f} para que el círculo quepa")
        phi = np.hypot(x - c, y - c) - r0
        truth = {"forma": shape, "r0": r0, "t_extincion": r0**2 / 2, "ley": "r(t)² = r0² − 2t"}
    elif shape == "anillo":
        if not (2 <= ri < r0 - 2 and r0 <= 0.45 * n):
            raise ModelError("el anillo necesita 2 ≤ ri < r0 − 2 y r0 ≤ 0,45·n")
        r = np.hypot(x - c, y - c)
        phi = np.maximum(r - r0, ri - r)
        truth = {"forma": shape, "r0": r0, "ri": ri, "t_cierre_agujero": ri**2 / 2, "t_extincion": r0**2 / 2,
                 "ley": "el agujero se cierra en ri²/2; el área π(r0² − ri²) se conserva mientras existe"}
    elif shape == "pesa":
        R, d = r0 / 2, r0 * 0.9
        if not (1 <= neck < R and d + R <= 0.48 * n):
            raise ModelError("la pesa necesita 1 ≤ cuello < r0/2 y que los discos quepan (r0 ≤ 0,34·n)")
        d1 = np.hypot(x - (c - d), y - c) - R
        d2 = np.hypot(x - (c + d), y - c) - R
        qx, qy = np.abs(x - c) - d, np.abs(y - c) - neck / 2
        bar = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
        phi = np.minimum(np.minimum(d1, d2), bar)
        truth = {"forma": shape, "radio_discos": R, "separacion": 2 * d, "cuello": neck,
                 "ley": "Grayson (1987): una curva cerrada simple no se divide; β0 = 1 hasta la extinción"}
    else:
        raise ModelError(f"forma desconocida {shape!r}; use una de {FLOW_SHAPES}")
    return phi, truth


def _curvature_speed(phi: np.ndarray) -> np.ndarray:
    """κ|∇φ| con diferencias centradas y bordes replicados."""
    p = np.pad(phi, 1, mode="edge")
    c = p[1:-1, 1:-1]
    px = (p[1:-1, 2:] - p[1:-1, :-2]) / 2
    py = (p[2:, 1:-1] - p[:-2, 1:-1]) / 2
    pxx = p[1:-1, 2:] - 2 * c + p[1:-1, :-2]
    pyy = p[2:, 1:-1] - 2 * c + p[:-2, 1:-1]
    pxy = (p[2:, 2:] - p[2:, :-2] - p[:-2, 2:] + p[:-2, :-2]) / 4
    return (pxx * py**2 - 2 * px * py * pxy + pyy * px**2) / (px**2 + py**2 + 1e-12)


def _area(phi: np.ndarray) -> float:
    """Área de {φ < 0} con fracción de píxel (Heaviside lineal de anchura 1; φ es casi una distancia)."""
    return float(np.clip(0.5 - phi, 0.0, 1.0).sum())


def curvature_flow(phi0: np.ndarray, t_end: float, dt: float = 0.2, samples: int = 120, frames: int = 6) -> dict:
    """Evoluciona ``φ_t = κ|∇φ|`` hasta ``t_end`` y registra área, β0 y β1 de ``{φ < 0}``.

    Devuelve la historia (``t``, ``area``, ``b0``, ``b1``), los cambios de topología y ``frames`` máscaras para
    dibujar. La topología usa la adyacencia (8, 4) de ``twod.betti_2d``.
    """
    if not 0 < dt <= DT_MAX_FLOW:
        raise ModelError(f"dt = {dt} fuera de la condición de estabilidad 0 < dt ≤ {DT_MAX_FLOW} (h = 1)")
    if t_end <= 0:
        raise ModelError("t_final debe ser positivo")
    steps = int(math.ceil(t_end / dt))
    if steps > MAX_STEPS:
        raise ModelError(f"{steps} pasos superan el límite de {MAX_STEPS}; reduzca t_final o aumente dt")
    dt = t_end / steps
    every = max(1, steps // samples)
    frame_at = {int(round(i * steps / max(1, frames - 1))) for i in range(frames)}
    phi = np.array(phi0, dtype=float)
    hist = {"t": [], "area": [], "b0": [], "b1": []}
    events, shots, last = [], [], None
    for s in range(steps + 1):
        m = phi < 0
        if s % every == 0 or s == steps or s in frame_at:
            b = betti_2d(m)
            if s % every == 0 or s == steps:
                hist["t"].append(s * dt)
                hist["area"].append(_area(phi))
                hist["b0"].append(b.b0)
                hist["b1"].append(b.b1)
            if last is not None and (b.b0, b.b1) != last:
                events.append({"t": s * dt, "de": list(last), "a": [b.b0, b.b1]})
            last = (b.b0, b.b1)
            if s in frame_at:
                shots.append({"t": s * dt, "mascara": m.copy()})
        if s < steps:
            phi = phi + dt * _curvature_speed(phi)
    return {"historia": hist, "eventos_topologicos": events, "fotogramas": shots, "pasos": steps, "dt": dt,
            "nota_eventos": f"los cambios de (β0, β1) se buscan cada {every} pasos (Δt = {every * dt:.3g})"}


def flow_check(truth: dict, run: dict) -> dict:
    """Compara la ejecución con su verdad analítica: error de r² (círculo), tiempo de cierre y conservación del área
    (anillo), divisiones espurias (pesa)."""
    h = run["historia"]
    t, area, b0, b1 = (np.asarray(h[k], dtype=float) for k in ("t", "area", "b0", "b1"))
    out: dict = {"forma": truth["forma"]}
    if truth["forma"] == "circulo":
        r2_true = truth["r0"] ** 2 - 2 * t
        ok = r2_true > 0.25 * truth["r0"] ** 2          # se evalúa hasta que queda un cuarto del r0² inicial
        r2_meas = area / math.pi
        rel = np.abs(r2_meas[ok] - r2_true[ok]) / r2_true[ok]
        out.update(r2_error_relativo_max=float(rel.max()), r2_error_relativo_medio=float(rel.mean()),
                   tramo=f"t ≤ {0.375 * truth['r0'] ** 2:.4g} (r² ≥ r0²/4)")
    elif truth["forma"] == "anillo":
        closed = np.where(b1 == 0)[0]
        t_close = float(t[closed[0]]) if closed.size else None
        # el cierre ocurre entre la última muestra con agujero y la primera sin él: se da ese intervalo
        out["t_cierre_intervalo"] = [float(t[closed[0] - 1]), t_close] if closed.size and closed[0] > 0 else None
        alive = t < 0.8 * truth["t_cierre_agujero"]
        a0 = math.pi * (truth["r0"] ** 2 - truth["ri"] ** 2)
        out.update(t_cierre_medido=t_close, t_cierre_teorico=truth["t_cierre_agujero"],
                   t_cierre_error_relativo=None if t_close is None else abs(t_close - truth["t_cierre_agujero"]) / truth["t_cierre_agujero"],
                   area_deriva_relativa_max=float(np.abs(area[alive] - a0).max() / a0),
                   tramo_area="t < 0,8·ri²/2")
    else:
        live = area > 0
        out.update(b0_maximo=int(b0[live].max()) if live.any() else 0,
                   division_espuria=bool(live.any() and b0[live].max() > 1),
                   lectura="β0 > 1 contradice a Grayson: sería un artefacto de la discretización, no un fenómeno")
    return out


# --- 2. Reacción-difusión de Gray-Scott -----------------------------------------------------------------------

GS_DU, GS_DV = 0.16, 0.08


def _laplacian(a: np.ndarray) -> np.ndarray:
    """Laplaciano de 5 puntos con bordes sin flujo (reflejo): su suma sobre la rejilla es 0."""
    p = np.pad(a, 1, mode="edge")
    return p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * a


def gray_scott_initial(n: int, seed: int, seed_frac: float = 0.12) -> tuple[np.ndarray, np.ndarray]:
    """``u = 1, v = 0`` con un cuadrado central perturbado (``u = 0,5``, ``v = 0,25``) y ruido uniforme ±0,02."""
    n = _check_n(n)
    rng = np.random.default_rng(int(seed))
    u, v = np.ones((n, n)), np.zeros((n, n))
    h = max(2, int(round(seed_frac * n / 2)))
    sl = slice(n // 2 - h, n // 2 + h)
    u[sl, sl], v[sl, sl] = 0.5, 0.25
    u += rng.uniform(-0.02, 0.02, u.shape)
    v += rng.uniform(-0.02, 0.02, v.shape)
    return np.clip(u, 0, 1), np.clip(v, 0, 1)


def gray_scott(u: np.ndarray, v: np.ndarray, F: float, k: float, steps: int, dt: float = 1.0,
               du: float = GS_DU, dv: float = GS_DV, react: bool = True, samples: int = 60, frames: int = 6,
               thresholds=(0.2, 0.25, 0.3)) -> dict:
    """Euler explícito de ``u_t = Du∇²u − uv² + F(1 − u)``, ``v_t = Dv∇²v + uv² − (F + k)v``.

    Registra la masa de ``u`` y ``v`` y, para cada umbral, β0 y β1 de ``{v > umbral}``: si la topología cambia con el
    umbral, el patrón no tiene una topología estable a esa resolución.
    """
    if not (0 <= F <= 0.1 and 0 <= k <= 0.1):
        raise ModelError("F y k deben estar en [0; 0,1], el rango estudiado por Pearson (1993)")
    if dt * 4 * max(du, dv) > 1:
        raise ModelError(f"dt·4·D = {dt * 4 * max(du, dv):.3g} > 1: el esquema explícito sería inestable")
    steps = int(steps)
    if not 1 <= steps <= MAX_STEPS:
        raise ModelError(f"los pasos deben estar entre 1 y {MAX_STEPS}")
    u, v = np.array(u, dtype=float), np.array(v, dtype=float)
    every = max(1, steps // samples)
    frame_at = {int(round(i * steps / max(1, frames - 1))) for i in range(frames)}
    hist: dict = {"t": [], "masa_u": [], "masa_v": [], **{f"b0@{th:g}": [] for th in thresholds},
                  **{f"b1@{th:g}": [] for th in thresholds}}
    shots = []
    for s in range(steps + 1):
        if s % every == 0 or s == steps:
            hist["t"].append(s * dt)
            hist["masa_u"].append(float(u.sum()))
            hist["masa_v"].append(float(v.sum()))
            for th in thresholds:
                b = betti_2d(v > th)
                hist[f"b0@{th:g}"].append(b.b0)
                hist[f"b1@{th:g}"].append(b.b1)
        if s in frame_at:
            shots.append({"t": s * dt, "v": v.copy()})
        if s < steps:
            r = u * v * v if react else 0.0
            fu = F * (1 - u) if react else 0.0
            fv = (F + k) * v if react else 0.0
            u, v = u + dt * (du * _laplacian(u) - r + fu), v + dt * (dv * _laplacian(v) + r - fv)
    final = {f"{th:g}": {"b0": hist[f"b0@{th:g}"][-1], "b1": hist[f"b1@{th:g}"][-1]} for th in thresholds}
    stable = len({(f["b0"], f["b1"]) for f in final.values()}) == 1
    return {"historia": hist, "fotogramas": shots, "u": u, "v": v, "topologia_final": final,
            "topologia_estable_frente_al_umbral": stable, "pasos": steps, "dt": dt}


# --- 3. Deformación por un campo de desplazamiento ------------------------------------------------------------

DEFORM_SHAPES = ("circulo", "elipse", "anillo")


def _shape_inside(shape: str, x, y, c: float, r: float):
    rr2 = ((x - c) / r) ** 2 + ((y - c) / r) ** 2
    if shape == "circulo":
        return rr2 <= 1
    if shape == "elipse":
        return ((x - c) / r) ** 2 + ((y - c) / (0.6 * r)) ** 2 <= 1
    return (rr2 <= 1) & (rr2 >= 0.45 ** 2)


def _shape_boundary(shape: str, c: float, r: float, m: int = 2048) -> list[np.ndarray]:
    """Contornos orientados (exterior antihorario, agujero horario) como polígonos densos."""
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    if shape == "elipse":
        return [np.stack([c + r * np.cos(a), c + 0.6 * r * np.sin(a)], 1)]
    outer = np.stack([c + r * np.cos(a), c + r * np.sin(a)], 1)
    if shape == "circulo":
        return [outer]
    return [outer, np.stack([c + 0.45 * r * np.cos(a[::-1]), c + 0.45 * r * np.sin(a[::-1])], 1)]


def _shape_area(shape: str, r: float) -> float:
    return math.pi * r * r * {"circulo": 1.0, "elipse": 0.6, "anillo": 1 - 0.45**2}[shape]


def deformation(shape: str, n: int, radius: float, sx: float = 1.0, sy: float = 1.0, shear: float = 0.0,
                angle_deg: float = 0.0, amp: float = 0.0, wavelength: float = 32.0, supersample: int = 4) -> dict:
    """Aplica ``T`` a la forma y compara tres áreas:

    * ``area_inicial``: la analítica de la forma;
    * ``area_campo``: ``∫ det J`` sobre la forma (cuadratura con ``supersample²`` puntos por píxel);
    * ``area_contorno``: la del polígono ``T(∂forma)`` por la fórmula del área de Gauss (con signo);
    * ``area_imagen``: la de la máscara rasterizada de ``T(forma)``: lo que mediría una imagen.

    ``area_campo`` y ``area_contorno`` son la misma integral por dos caminos (Green); ``area_imagen`` solo coincide
    con ellas si ``T`` no pliega la forma (``min det J > 0``).
    """
    n = _check_n(n)
    if shape not in DEFORM_SHAPES:
        raise ModelError(f"forma desconocida {shape!r}; use una de {DEFORM_SHAPES}")
    if not 4 <= radius <= 0.3 * n:
        raise ModelError(f"el radio debe estar entre 4 y {0.3 * n:.0f} para que la forma deformada quepa")
    if not (0.25 <= sx <= 2.5 and 0.25 <= sy <= 2.5 and abs(shear) <= 1.5):
        raise ModelError("escalas en [0,25; 2,5] y cizalla |s| ≤ 1,5")
    if not (0 <= amp <= 0.25 * n and 4 <= wavelength <= 4 * n):
        raise ModelError("amplitud en [0; n/4] y longitud de onda en [4; 4n]")
    c = (n - 1) / 2
    th = math.radians(angle_deg)
    rot = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    A = rot @ np.array([[sx, shear], [0.0, sy]])
    w = 2 * math.pi / wavelength

    def T(px, py):
        dx, dy = px - c, py - c
        return (c + A[0, 0] * dx + A[0, 1] * dy + amp * np.sin(w * py),
                c + A[1, 0] * dx + A[1, 1] * dy + amp * np.sin(w * px))

    # ∫ det J: J = A + [[0, a·w·cos(w y)], [a·w·cos(w x), 0]]
    s = int(supersample)
    g = (np.arange(n * s) + 0.5) / s - 0.5
    gx, gy = np.meshgrid(g, g)
    ins = _shape_inside(shape, gx, gy, c, radius)
    j01 = A[0, 1] + amp * w * np.cos(w * gy)
    j10 = A[1, 0] + amp * w * np.cos(w * gx)
    det = A[0, 0] * A[1, 1] - j01 * j10
    area_field = float(det[ins].sum() / s**2)
    det_min = float(det[ins].min())

    area_contour, polys = 0.0, []
    for b in _shape_boundary(shape, c, radius):
        X, Y = T(b[:, 0], b[:, 1])
        area_contour += 0.5 * float(np.sum(X * np.roll(Y, -1) - np.roll(X, -1) * Y))
        polys.append((X, Y))
    # Imagen de T(forma): la unión de las celdas de 1/s de lado alcanzadas por los subpíxeles transformados, con un
    # cierre de una celda para tapar los huecos que deja el estiramiento. Es la región que vería una imagen: si T
    # pliega, las zonas superpuestas cuentan una vez (por eso el área medida se separa de ∫ det J).
    X, Y = T(gx[ins], gy[ins])
    ix, iy = np.floor((X + 0.5) * s).astype(int), np.floor((Y + 0.5) * s).astype(int)
    keep = (ix >= 0) & (ix < n * s) & (iy >= 0) & (iy < n * s)
    fine = np.zeros((n * s, n * s), dtype=bool)
    fine[iy[keep], ix[keep]] = True
    fine = ndi.binary_closing(fine, structure=np.ones((3, 3)), border_value=0) | fine
    lost = int((~keep).sum())
    mask = fine.reshape(n, s, n, s).mean(axis=(1, 3)) >= 0.5
    m0 = ins.reshape(n, s, n, s).mean(axis=(1, 3)) >= 0.5
    before, after = measure_mask_2d(m0, 1.0), measure_mask_2d(mask, 1.0)
    return {"forma": shape, "A": A.tolist(), "det_A": float(np.linalg.det(A)),
            "area_inicial": _shape_area(shape, radius), "area_campo": area_field, "area_contorno": area_contour,
            "area_imagen": float(fine.sum() / s**2), "det_J_min": det_min, "pliega": det_min <= 0,
            "subpixeles_fuera_de_la_rejilla": lost,
            "medidas_antes": before, "medidas_despues": after,
            "mascara_antes": m0, "mascara_despues": mask, "contornos": [[x.tolist(), y.tolist()] for x, y in polys]}
