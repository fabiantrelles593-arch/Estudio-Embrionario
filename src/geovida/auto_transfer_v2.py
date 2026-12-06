"""MT-F (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md): segundo intento de transferencia automática de
los landmarks 17–22 entre atlas, con el control sintético como primera etapa.

Solo cambia el registro respecto de MT-E (``geovida.auto_transfer``, que se reutiliza sin cambios): E18.5 reducido ×2
(rejilla de 0,108 mm, la de E15.5 ×4) y cuatro candidatos K1–K4 (§3.3). Aquí están las constantes fijadas, la
configuración de cada candidato, la puerta de memoria G0-m y el orden de las etapas. Solo datos animales publicados
(MusMorph/IMPC, CC BY 4.0).
"""
from __future__ import annotations

import sys

from geovida import auto_transfer as at

SEED_BASE = 20261210                       # §3.3: semillas nuevas, sin solapar con las de MT-E (20261205–20261209)
N_SEEDS = 5
SEEDS = tuple(SEED_BASE + k for k in range(N_SEEDS))
FACTORS = {"E15.5": 4, "E18.5": 2}         # §3.1: los dos atlas a 0,108 mm
TARGET_SPACING_MM = 0.108
MEMORY_LIMIT_BYTES = int(2.5 * 1024 ** 3)  # G0-m: pico del proceso ≤ 2,5 GB
MEMCHECK_SEED = 0                          # el registro de prueba de G0-m no usa ninguna semilla del estudio

# §3.3. Cada configuración es una llamada a ``register_head``; la afín se comparte entre sus dos mallas.
CONFIGS = {
    "base": {"affine_iterations": 200, "bspline_iterations": 50, "bspline_levels": (2, 1), "bspline_sigmas": (1, 0)},
    "converge": {"affine_iterations": 1000, "bspline_iterations": 300, "bspline_levels": (4, 2, 1),
                 "bspline_sigmas": (2, 1, 0)},
}
CANDIDATES = {"K1": ("base", 4), "K2": ("base", 8), "K3": ("converge", 4), "K4": ("converge", 8)}
MESHES = (4, 8)


def candidates_of(config: str) -> dict[int, str]:
    """{malla: candidato} de una configuración."""
    return {mesh: k for k, (c, mesh) in CANDIDATES.items() if c == config}


def configs_for(candidates) -> list[str]:
    """Configuraciones que hay que ejecutar para cubrir ``candidates`` (en el orden de ``CONFIGS``)."""
    need = {CANDIDATES[k][0] for k in candidates}
    return [c for c in CONFIGS if c in need]


def gate_memory(peak_bytes: float) -> dict:
    return {"gate": "G0-m", "peak_bytes": float(peak_bytes), "limit_bytes": MEMORY_LIMIT_BYTES,
            "passed": bool(peak_bytes <= MEMORY_LIMIT_BYTES)}


def check_spacing(spacing_mm, tol: float = 1e-3) -> bool:
    """§3.1: la rejilla de cada atlas reducido debe ser de 0,108 mm en los tres ejes."""
    return all(abs(float(s) - TARGET_SPACING_MM) <= tol for s in spacing_mm)


def gate_synthetic(qsim: dict) -> dict:
    """G1-s de MT-E sin cambios, sobre K1–K4."""
    return at.gate_synthetic(qsim)


def stage_r_candidates(g_s: dict) -> list[str]:
    """Etapa R solo para los candidatos que pasaron G1-s (§4); vacía = parar sin tocar el par real."""
    return [k for k in CANDIDATES if g_s["items"].get(k, {}).get("passed")]


def verdicts(qs, rs) -> dict:
    """§5: los criterios de MT-E, con los nombres de MT-F."""
    v = at.verdicts(qs, rs)
    return {"MT-F1": v["MT-E1"], "MT-F2": v["MT-E2"]}


def peak_memory_bytes() -> float:
    """Pico de memoria del proceso actual (Windows: PeakWorkingSetSize; otros: ru_maxrss)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            raise OSError("GetProcessMemoryInfo falló")
        return float(pmc.PeakWorkingSetSize)
    import resource
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return float(r if sys.platform == "darwin" else r * 1024)
