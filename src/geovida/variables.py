"""Diccionario de variables del motor (fase 2 de la hoja de ruta, auditoría v4 §9): definición, unidades, supuestos,
límites y una comprobación ejecutable por variable.

Cada entrada nombra la función que produce la variable y la clave con la que aparece en su salida. La comprobación
llama de verdad a esa función sobre un objeto con valor conocido (analítico o por construcción) y compara. Así, si
alguien renombra una clave, cambia unidades o rompe un estimador, la comprobación falla en la CI y el documento
``docs/DICCIONARIO_VARIABLES.md`` (generado por ``scripts/variables_doc.py``) deja de coincidir con el código.

Convención de unidades: el motor no convierte unidades. «u» es la unidad en la que viene el tamaño del vóxel
(``spacing``); en los estudios es siempre milímetros, de modo que u³ = mm³ y u² = mm².

Las tolerancias de las comprobaciones son de **software** (¿hace la función lo que dice?), no de validación
científica: los sesgos medidos de cada estimador están en el documento de evidencia que cita cada entrada.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass(frozen=True)
class Check:
    obtained: float
    expected: float
    rel_tol: float = 0.0
    abs_tol: float = 1e-9

    @property
    def passed(self) -> bool:
        return math.isclose(self.obtained, self.expected, rel_tol=self.rel_tol, abs_tol=self.abs_tol)


@dataclass(frozen=True)
class Variable:
    key: str              # clave en la salida de ``function``
    function: str         # «módulo:función» dentro de geovida
    definition: str
    units: str
    assumptions: str
    limits: str
    evidence: str         # documento con la evidencia (ruta desde la raíz del repositorio)
    check_text: str       # qué comprueba ``check``, en palabras
    check: Callable[[], Check]


# --- objetos con valor conocido ---------------------------------------------------------------------------------------

def _grid(n: int) -> np.ndarray:
    c = (n - 1) / 2.0
    return np.indices((n, n, n)).astype(float) - c


def _ball(radius_vox: float, n: int) -> np.ndarray:
    x, y, z = _grid(n)
    return x * x + y * y + z * z <= radius_vox * radius_vox


def _cube(side: int, pad: int = 2) -> np.ndarray:
    m = np.zeros((side + 2 * pad,) * 3, dtype=bool)
    m[pad:pad + side, pad:pad + side, pad:pad + side] = True
    return m


def _torus(big: float = 8.0, small: float = 3.0) -> np.ndarray:
    n = int(2 * (big + small) + 6)
    x, y, z = _grid(n)
    return (np.sqrt(x * x + y * y) - big) ** 2 + z * z <= small * small


def _shell() -> np.ndarray:
    return _ball(8, 22) & ~_ball(5, 22)


def _two_balls(gap_vox: int, radius: int = 5) -> np.ndarray:
    """Dos bolas con ``gap_vox`` vóxeles vacíos entre ellas a lo largo de x."""
    b = _ball(radius, 2 * radius + 1)
    n = 2 * b.shape[0] + gap_vox + 6
    m = np.zeros((n, b.shape[1] + 6, b.shape[2] + 6), dtype=bool)
    m[3:3 + b.shape[0], 3:-3, 3:-3] = b
    s = 3 + b.shape[0] + gap_vox
    m[s:s + b.shape[0], 3:-3, 3:-3] = b
    return m


# --- comprobaciones ---------------------------------------------------------------------------------------------------

def _mm(mask, spacing, key):
    from .measure import measure_mask
    return measure_mask(mask, spacing)[key]


def _check_volume() -> Check:
    return Check(_mm(_cube(4), (0.5, 1.0, 2.0), "volume"), 64 * 0.5 * 1.0 * 2.0)


def _check_area_faces() -> Check:
    return Check(_mm(_cube(4), (0.5, 0.5, 0.5), "area_faces"), 6 * 16 * 0.25)


def _check_area_sdf() -> Check:
    return Check(_mm(_ball(10, 26), (0.1, 0.1, 0.1), "area_sdf"), 4 * math.pi * 1.0 ** 2, rel_tol=0.06)


def _check_area_mc() -> Check:
    return Check(_mm(_ball(10, 26), (0.1, 0.1, 0.1), "area_mc"), 4 * math.pi * 1.0 ** 2, rel_tol=0.10)


def _check_d_mean() -> Check:
    return Check(_mm(_ball(10, 26), (0.1, 0.1, 0.1), "d_mean"), 1.0 / 4, rel_tol=0.10)


def _check_b1_26() -> Check:
    return Check(_mm(_torus(), (1, 1, 1), "b1_26"), 1)


def _check_b2_26() -> Check:
    return Check(_mm(_shell(), (1, 1, 1), "b2_26"), 1)


def _check_b0_26() -> Check:
    return Check(_mm(_two_balls(3), (1, 1, 1), "b0_26"), 2)


def _check_chi_26() -> Check:
    return Check(_mm(_shell(), (1, 1, 1), "chi_26"), 2)


def _check_b0_6() -> Check:
    m = np.zeros((5, 5, 5), dtype=bool)
    m[1, 1, 1] = m[2, 2, 2] = True          # unidos solo por un vértice: 1 pieza con 26, 2 con 6
    return Check(_mm(m, (1, 1, 1), "b0_6"), 2)


def _check_dice() -> Check:
    from .measure import dice
    a = np.zeros((10, 10, 10), dtype=bool)
    b = a.copy()
    a[:, :, :6] = True                      # 600 vóxeles
    b[:, :, 4:] = True                      # 600 vóxeles; comparten 200
    return Check(dice(a, b), 2 * 200 / 1200)


def _two_points() -> tuple[np.ndarray, np.ndarray]:
    a = np.zeros((9, 5, 5), dtype=bool)
    b = a.copy()
    a[2, 2, 2] = True
    b[5, 2, 2] = True                      # un vóxel cada una, a 3 vóxeles de distancia en x
    return a, b


def _check_hd95() -> Check:
    from .measure import surface_distance_stats
    return Check(surface_distance_stats(*_two_points(), (0.5, 1.0, 1.0))["hd95"], 1.5)


def _check_msd() -> Check:
    from .measure import surface_distance_stats
    return Check(surface_distance_stats(*_two_points(), (0.5, 1.0, 1.0))["msd"], 1.5)


def _check_tau_ero() -> Check:
    from .topomargin import topological_margin
    return Check(topological_margin(_ball(10, 26), (1, 1, 1))["tau_ero"], 2.0)


def _check_tau_dil() -> Check:
    from .topomargin import topological_margin
    return Check(topological_margin(_two_balls(4), (1, 1, 1))["tau_dil"], 1.0)


def _check_u_v1() -> Check:
    from .scaleaxis import scale_observables
    img = _ball(16, 48).astype(np.float32)
    return Check(scale_observables(img, (1, 1, 1), "otsu")["u_v1"], 0.0, abs_tol=0.05)


def _check_a1() -> Check:
    from .scaleaxis import scale_observables
    img = _ball(16, 48).astype(np.float32)
    return Check(scale_observables(img, (1, 1, 1), "otsu")["a1"], 1.0)


def _check_deriva_volumen() -> Check:
    from .scaleaxis import mask_scale_profile
    m = np.zeros((32, 32, 32), dtype=bool)
    m[8:24, 8:24, 8:24] = True             # cubo alineado con los bloques: el engrosamiento lo conserva exacto
    return Check(mask_scale_profile(m, (1, 1, 1))["niveles"][2]["deriva_volumen"], 0.0)


def _check_snr_hat() -> Check:
    from .domain import domain_observables
    rng = np.random.default_rng(0)
    m = _ball(8, 40)
    img = 10.0 * m + rng.normal(0.0, 1.0, m.shape)
    return Check(domain_observables(img, m, (1, 1, 1), area=1.0)["snr_hat"], 10.0, rel_tol=0.10)


def _check_edge_width() -> Check:
    from .domain import domain_observables
    m = _ball(8, 40)
    return Check(domain_observables(m.astype(float), m, (1, 1, 1), area=1.0)["edge_width"], 0.0)


def _check_d_over_hgeo() -> Check:
    from .budget import feature_value
    return Check(feature_value({"d_mean": 2.0}, (0.5, 1.0, 2.0)), 2.0)


def _check_centroid_size() -> Check:
    from .landmarks import centroid_size
    sq = np.array([[1, 1], [1, -1], [-1, -1], [-1, 1]], dtype=float) + 7.0
    return Check(centroid_size(sq), 2 * math.sqrt(2))


def _check_rho() -> Check:
    from .landmarks import procrustes_distances
    a = np.array([[0, 0, 0], [3, 0, 0], [0, 2, 0], [0, 0, 1], [1, 1, 1]], dtype=float)
    t = math.radians(40)
    r = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    b = 2.5 * a @ r.T + 4.0                # misma forma: girada, escalada y trasladada
    return Check(procrustes_distances(a, b)["rho"], 0.0, abs_tol=1e-6)


def _check_feret() -> Check:
    from .biometry import feret_length_mm
    m = np.zeros((12, 20), dtype=bool)
    m[4:8, 5:15] = True                    # 4 × 10 píxeles
    return Check(feret_length_mm(m, 0.5), math.hypot(10, 4) * 0.5)


def _check_gap() -> Check:
    from .biometry import gap_thickness_mm
    m = np.zeros((15, 15), dtype=bool)
    m[3:12, 3:12] = True
    m[5:10, 5:10] = False                  # hueco cuadrado de 5 píxeles
    return Check(gap_thickness_mm(m, 0.2), 5 * 0.2)


def _check_brier() -> Check:
    from .metrics import brier
    return Check(brier([0.8, 0.3], [1, 0]), (0.2 ** 2 + 0.3 ** 2) / 2)


# --- el diccionario ---------------------------------------------------------------------------------------------------

_MM = "geovida.measure:measure_mask"
_REF = "docs/COMPARACION_REFERENCIA.md"

VARIABLES: tuple[Variable, ...] = (
    Variable("volume", _MM, "Volumen de la máscara: número de vóxeles por el volumen del vóxel", "u³",
             "La máscara es la segmentación que se quiere medir; vóxel rectangular (anisótropo admitido)",
             "Hereda todo el error de la segmentación; no corrige el efecto de volumen parcial", _REF,
             "Cubo de 4³ vóxeles con vóxel 0,5 × 1 × 2 → 64 u³ exactos", _check_volume),
    Variable("area_sdf", _MM, "Superficie (estimador principal): marching cubes sobre la distancia con signo, "
             "suavizada 0,5 vóxel", "u²", "Frontera a medio paso entre centros de vóxel",
             "Sesgo de ≈ +3 % a resolución fina; objetos de pocos vóxeles, peor", _REF,
             "Bola de radio 10 vóxeles (1 u) → 4π u², a ±6 %", _check_area_sdf),
    Variable("area_mc", _MM, "Superficie por marching cubes sobre la máscara suavizada (σ = 1 vóxel)", "u²",
             "Igual que area_sdf", "Encoge los objetos pequeños (−64 % a 4 vóxeles); se conserva como referencia",
             "docs/RESULTADOS_V02.md", "Bola de radio 10 vóxeles (1 u) → 4π u², a ±10 %", _check_area_mc),
    Variable("area_faces", _MM, "Superficie ingenua: caras de vóxel expuestas", "u²", "—",
             "Sesgo conocido de ≈ +50 % en esferas; solo como referencia", "docs/RESULTADOS.md",
             "Cubo de 4³ vóxeles con vóxel 0,5 → 6 · 16 · 0,25 = 24 u² exactos", _check_area_faces),
    Variable("d_mean", _MM, "Profundidad media interior: media de la distancia a la frontera sobre los vóxeles del "
             "objeto", "u", "Frontera a medio paso del centro del vóxel de borde",
             "No usa ningún estimador de área; en una bola de radio r vale ≈ r/4", "docs/RESULTADOS_V03.md",
             "Bola de radio 1 u (10 vóxeles) → 0,25 u, a ±10 %", _check_d_mean),
    Variable("b0_26", _MM, "β0: número de componentes conexas (primer plano 26, fondo 6)", "adimensional (entero)",
             "Par de adyacencias (26, 6), el principal preregistrado; la máscara se rodea de fondo",
             "Depende del par de adyacencias; un hilo de un vóxel puede unir o separar", _REF,
             "Dos bolas separadas por 3 vóxeles vacíos → 2", _check_b0_26),
    Variable("b1_26", _MM, "β1: número de túneles (asas), β1 = β0 + β2 − χ", "adimensional (entero)",
             "Igual que b0_26", "Igual que b0_26", _REF, "Toro sólido (R = 8, r = 3 vóxeles) → 1", _check_b1_26),
    Variable("b2_26", _MM, "β2: número de cavidades cerradas", "adimensional (entero)", "Igual que b0_26",
             "Igual que b0_26", _REF, "Cáscara esférica (radios 5 y 8 vóxeles) → 1", _check_b2_26),
    Variable("chi_26", _MM, "Característica de Euler χ = β0 − β1 + β2", "adimensional (entero)", "Igual que b0_26",
             "Igual que b0_26", _REF, "Cáscara esférica → 2", _check_chi_26),
    Variable("b0_6", _MM, "β0 con el par (6, 26); igual para b1_6, b2_6 y chi_6", "adimensional (entero)",
             "Par de adyacencias secundario", "Se informa para ver si la topología depende del par elegido", _REF,
             "Dos vóxeles que solo se tocan por un vértice → 2 (con 26 serían 1)", _check_b0_6),
    Variable("dice", "geovida.measure:dice", "Coeficiente de Dice entre dos máscaras: 2|A∩B| / (|A| + |B|)",
             "adimensional (0–1)", "Mismas rejillas", "1 si ambas están vacías; insensible a dónde está el error",
             "docs/RESULTADOS_V02.md", "Dos bloques de 600 vóxeles que comparten 200 → 1/3", _check_dice),
    Variable("hd95", "geovida.measure:surface_distance_stats", "Percentil 95 de la distancia simétrica entre "
             "superficies", "u", "Superficie = vóxeles de borde (erosión con fondo)", "NaN si una máscara está vacía",
             "docs/RESULTADOS_V02.md", "Dos vóxeles sueltos a 3 vóxeles de 0,5 u en x → 1,5 u", _check_hd95),
    Variable("msd", "geovida.measure:surface_distance_stats", "Distancia media simétrica entre superficies", "u",
             "Igual que hd95", "Igual que hd95", "docs/RESULTADOS_V02.md",
             "Dos vóxeles sueltos a 3 vóxeles de 0,5 u en x → 1,5 u", _check_msd),
    Variable("tau_ero", "geovida.topomargin:topological_margin", "Margen topológico al erosionar: mayor desfase de la "
             "rejilla (0,6; 1; 1,5; 2) que conserva el triple de Betti", "múltiplos del vóxel más fino",
             "Filtración por distancia euclídea con signo; adyacencia (26, 6)",
             "Censurado en 2,0 («al menos»); 0,0 si ya el primer desfase cambia la topología",
             "docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md",
             "Bola de radio 10 vóxeles → 2,0 (censurado)", _check_tau_ero),
    Variable("tau_dil", "geovida.topomargin:topological_margin", "Margen topológico al dilatar (como tau_ero)",
             "múltiplos del vóxel más fino", "Igual que tau_ero", "Igual que tau_ero",
             "docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md",
             "Dos bolas separadas por 4 vóxeles vacíos: se funden al dilatar 1,5 vóxeles → 1,0", _check_tau_dil),
    Variable("u_v1", "geovida.scaleaxis:scale_observables", "Deriva absoluta del volumen al engrosar ×2 y "
             "resegmentar: |ln(V₂/V₁)| (u_v2: ×4)", "adimensional (log)",
             "Engrosar = promedio de bloques 2×2×2; mismo segmentador a cada escala",
             "Tope 2,0; el promedio de bloques no imita una adquisición real; solo se puede engrosar",
             "docs/RESULTADOS_V04.md", "Bola nítida de radio 16 vóxeles con Otsu → ≤ 0,05", _check_u_v1),
    Variable("a1", "geovida.scaleaxis:scale_observables", "Acuerdo del triple de Betti entre la escala nativa y ×2 "
             "(a2: ×4)", "0 o 1", "Igual que u_v1", "Los Betti son discretos: solo se compara si coinciden",
             "docs/RESULTADOS_V04.md", "Bola nítida de radio 16 vóxeles con Otsu → 1", _check_a1),
    Variable("deriva_volumen", "geovida.scaleaxis:mask_scale_profile", "Deriva del volumen de una máscara engrosada "
             "(promedio de bloques y umbral 0,5) frente a la nativa: |ln(V_k/V_1)|", "adimensional (log)",
             "No resegmenta la imagen (ADR-007)", "NaN si el objeto se pierde al engrosar",
             "docs/adr/ADR-007-significado-5D.md", "Cubo de 16³ alineado con los bloques, k = 4 → 0 exacto",
             _check_deriva_volumen),
    Variable("snr_hat", "geovida.domain:domain_observables", "Contraste (media dentro − mediana del fondo lejano) "
             "dividido por el ruido del fondo lejano (MAD × 1,4826)", "adimensional",
             "Objeto más brillante que el fondo; fondo lejano a más de 3 vóxeles finos",
             "Tope 1000; NaN sin contraste positivo o con menos de 30 vóxeles de fondo lejano",
             "docs/RESULTADOS_V04.md", "Bola de intensidad 10 con ruido gaussiano σ = 1 → 10, a ±10 %",
             _check_snr_hat),
    Variable("edge_width", "geovida.domain:domain_observables", "Grosor de la banda de transición del borde (vóxeles "
             "con intensidad entre el 25 % y el 75 % del contraste) dividido por el área", "vóxeles finos",
             "Igual que snr_hat", "Crece con el desenfoque; es una alarma, no un estimador de la PSF",
             "docs/RESULTADOS_V04.md", "Borde perfectamente nítido → 0", _check_edge_width),
    Variable("d_over_hgeo", "geovida.budget:feature_value", "Variable del semáforo de volumen: d_mean / h_geo, con "
             "h_geo = (h_x·h_y·h_z)^(1/3)", "vóxeles", "d_mean de measure_mask",
             "NaN si d_mean no es positiva; los umbrales se calibraron con imágenes sintéticas",
             "docs/RESULTADOS_V03.md", "d_mean = 2 u con vóxel 0,5 × 1 × 2 (h_geo = 1) → 2", _check_d_over_hgeo),
    Variable("centroid_size", "geovida.landmarks:centroid_size", "Tamaño del centroide: raíz de la suma de "
             "distancias al cuadrado de los landmarks a su centroide", "unidades de las coordenadas",
             "Configuración (k, m) con k ≥ 3 landmarks en m = 2 o 3 dimensiones", "No informa de la forma",
             "docs/onto_map/RESULTADOS_P4.md", "Cuadrado de lado 2 → 2√2", _check_centroid_size),
    Variable("rho", "geovida.landmarks:procrustes_distances", "Distancia de Procrustes ρ (riemanniana) entre dos "
             "formas, sin reflexiones", "radianes (0–π/2)", "Misma lista de landmarks homólogos en ambas",
             "Solo compara configuraciones con correspondencia; no dice qué landmark cambia",
             "docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md",
             "Una configuración contra sí misma girada, escalada y trasladada → 0", _check_rho),
    Variable("feret_length_mm", "geovida.biometry:feret_length_mm", "Diámetro máximo de Feret del mayor componente "
             "2D, medido entre esquinas de píxel", "mm (si el píxel está en mm)", "Píxel cuadrado",
             "0 si la máscara está vacía; solo el mayor componente", "docs/RESULTADOS_V05.md",
             "Rectángulo de 4 × 10 píxeles de 0,5 → √116 · 0,5", _check_feret),
    Variable("gap_thickness_mm", "geovida.biometry:gap_thickness_mm", "Grosor del mayor hueco interior: "
             "2·max(EDT) − 1 píxeles", "mm (si el píxel está en mm)", "Píxel cuadrado; hueco cerrado",
             "Un hueco abierto al exterior no cuenta (0)", "docs/RESULTADOS_V05.md",
             "Hueco cuadrado de 5 píxeles de 0,2 → 1,0", _check_gap),
    Variable("brier", "geovida.metrics:brier", "Puntuación de Brier: media de (p − y)²", "adimensional (0–1)",
             "y binaria", "Mezcla calibración y discriminación", "docs/RESULTADOS_V03.md",
             "p = (0,8; 0,3), y = (1; 0) → 0,065", _check_brier),
)


def run_checks() -> list[tuple[Variable, Check]]:
    return [(v, v.check()) for v in VARIABLES]
