"""TRACE-D: comparación preregistrada de la forma ventricular entre mutantes En1 y controles (protocolo en borrador).

Funciones puras para ``docs/trace/PREREGISTRO_TRACE_D_BORRADOR.md`` (versión 2: unidad embrión, puerta G0 de escala). Las constantes de ``PROTOCOL`` son las del
protocolo: cambiarlas después de abrir los resultados invalida el preregistro (``tests/test_trace_d.py`` las fija).

* ``stratified_auc``: probabilidad de que un mutante supere a un control del **mismo estrato** (estadio, o estadio y
  sesión), con empates a 0,5, sumando los pares de todos los estratos (estilo van Elteren). 0,5 = sin diferencia.
* ``permutation_test``: permuta el genotipo **dentro** de cada estrato; p bilateral sobre |AUC − 0,5|.
* ``bootstrap_ci``: remuestrea especímenes dentro de cada estrato y genotipo; intervalo de percentiles al 95 %.
* ``verdict``: regla de decisión fija; nunca dice «igual», solo «sin diferencia detectable» con su efecto mínimo.

Nada aquí lee imágenes ni genotipos: recibe una tabla con columnas ``estrato``, ``genotipo`` y el valor.
"""
from __future__ import annotations

import re
from statistics import NormalDist

import numpy as np
import pandas as pd

PROTOCOL = {
    "version": 2,
    "estadios": ("E12", "E12.5", "E13"),
    "medida_primaria": "fraccion_mayor_26",
    "medidas_secundarias": ("fraccion_mayor_6", "piezas_grandes_26", "voxeles"),
    "alfa": 0.05,
    "n_perm": 10000,
    "n_boot": 5000,
    "semilla": 20261203,
    "min_mutantes": 15,
    "tau": 0.10,
}

_LITTER = re.compile(r"^(\d{8})_")
_NAME = re.compile(r"^(?P<sesion>\d{8})_En1_E[\dp.]+_(?P<ext>(?:Ext?)_)?E(?P<num>\d+)(?P<letra>[a-z]?)", re.I)


def session_of(specimen: str) -> str:
    """Fecha inicial del nombre del volumen (sesión de imagen; aproximación a la camada, no verificada) o ''."""
    m = _LITTER.match(specimen.rsplit("/", 1)[-1])
    return m.group(1) if m else ""


def parse_specimen(stem: str) -> dict | None:
    """Sesión, modo, número de embrión y letra desde el nombre; None si no sigue el patrón.

    El modo forma parte de la identidad: el 19 jun 2017, el volumen en útero y el exteriorizado con el mismo número
    tienen genotipos distintos, así que los dos modos numeran por separado. La letra (a, b, c…) se toma como
    repetición de adquisición del mismo embrión; «sin letra» va antes que «a».
    """
    name = stem.rsplit("/", 1)[-1]
    m = _NAME.match(name)
    if not m:
        return None
    ext = bool(m["ext"]) or re.search(r"[_-]ext(?:_|$)", name, re.I) is not None   # prefijo «Ex_» o sufijo «_ext»
    return {"sesion": m["sesion"], "modo": "exteriorizado" if ext else "utero", "numero": int(m["num"]),
            "letra": m["letra"].lower()}


def embryo_key(stem: str) -> str:
    p = parse_specimen(stem)
    if p is None:
        return "nombre:" + stem.rsplit("/", 1)[-1]       # sin patrón: cuenta como embrión propio (declarado)
    return f"{p['sesion']}|{p['modo']}|E{p['numero']}"


def select_embryo_volumes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Un volumen por embrión y estadio (regla fija del protocolo v2).

    1. Un nombre que está en más de una carpeta de estadio se excluye: su estadio es ambiguo.
    2. Dentro de cada (estadio, embrión) se conserva la primera letra; a igualdad, el primer nombre en orden.
    Necesita las columnas ``especimen`` (ruta relativa) y ``estadio``.
    """
    d = df.copy()
    d["_stem"] = d["especimen"].str.rsplit("/", n=1).str[-1]
    stages = d.groupby("_stem")["estadio"].nunique()
    ambiguous = set(stages[stages > 1].index)
    d = d[~d["_stem"].isin(ambiguous)]
    d["embrion"] = d["_stem"].map(embryo_key)
    d["_letra"] = d["_stem"].map(lambda s: (parse_specimen(s) or {"letra": ""})["letra"])
    before = len(d)
    d = d.sort_values(["estadio", "embrion", "_letra", "_stem"]).drop_duplicates(["estadio", "embrion"])
    report = {"ambiguos_excluidos": sorted(ambiguous), "repeticiones_colapsadas": before - len(d),
              "sin_patron": int(d["embrion"].str.startswith("nombre:").sum())}
    return d.drop(columns=["_stem", "_letra"]).sort_index(), report


def largest_fraction(mask: np.ndarray) -> float:
    """Fracción de vóxeles en la pieza mayor (adyacencia 26); NaN si la máscara está vacía."""
    from scipy import ndimage
    lab, n = ndimage.label(np.asarray(mask, bool), structure=np.ones((3, 3, 3), bool))
    if n == 0:
        return float("nan")
    sizes = np.bincount(lab.ravel())[1:]
    return float(sizes.max() / sizes.sum())


def fraction_drift(mask: np.ndarray) -> float:
    """|ln(f×2 / f×1)| de la fracción de la pieza mayor al engrosar ×2 (block_mean, umbral 0,5, como el eje 5D).

    Infinito si el objeto se pierde al engrosar: cuenta como inestable, no se descarta.
    """
    from .scaleaxis import block_mean
    f1 = largest_fraction(mask)
    m2 = block_mean(np.asarray(mask, np.float32)) >= 0.5
    f2 = largest_fraction(m2)
    if not (np.isfinite(f1) and np.isfinite(f2)) or f1 <= 0 or f2 <= 0:
        return float("inf")
    return abs(float(np.log(f2 / f1)))


def g0_gate(drifts, tau: float = PROTOCOL["tau"]) -> dict:
    """Puerta G0 sin genotipo: la mediana de la deriva de la fracción al engrosar ×2 debe ser ≤ τ/2."""
    d = np.asarray(list(drifts), float)
    if d.size == 0:
        return {"passed": False, "n": 0, "mediana_deriva": float("nan"), "p90_deriva": float("nan"), "perdidos": 0}
    med = float(np.median(d))
    return {"passed": bool(med <= tau / 2), "n": int(d.size), "mediana_deriva": med,
            "p90_deriva": float(np.quantile(d, 0.9, method="higher")), "perdidos": int(np.isinf(d).sum()), "umbral": tau / 2}


def _u_by_stratum(values: np.ndarray, is_mut: np.ndarray, strata: np.ndarray) -> tuple[float, float]:
    u_sum = pairs = 0.0
    for s in np.unique(strata):
        sel = strata == s
        m, c = values[sel & is_mut], values[sel & ~is_mut]
        if len(m) == 0 or len(c) == 0:
            continue
        diff = m[:, None] - c[None, :]
        u_sum += float((diff > 0).sum() + 0.5 * (diff == 0).sum())
        pairs += len(m) * len(c)
    return u_sum, pairs


def stratified_auc(df: pd.DataFrame, value: str, strata: str = "estrato") -> float:
    """AUC estratificada (mutante frente a control); NaN si ningún estrato tiene de los dos grupos."""
    u, n = _u_by_stratum(df[value].to_numpy(float), (df["genotipo"] == "mutante").to_numpy(),
                         df[strata].astype(str).to_numpy())
    return u / n if n else float("nan")


def informative(df: pd.DataFrame, strata: str = "estrato") -> pd.DataFrame:
    """Solo los estratos con al menos un mutante y un control (los demás no aportan pares)."""
    g = df.groupby(strata)["genotipo"]
    keep = g.transform(lambda s: (s == "mutante").any() and (s == "control").any())
    return df[keep.astype(bool)]


def permutation_test(df: pd.DataFrame, value: str, strata: str = "estrato", n_perm: int = 10000,
                     seed: int = 0) -> dict:
    df = informative(df, strata)
    v = df[value].to_numpy(float)
    st = df[strata].astype(str).to_numpy()
    mut = (df["genotipo"] == "mutante").to_numpy()
    u, n = _u_by_stratum(v, mut, st)
    if not n:
        return {"auc": float("nan"), "p": float("nan"), "n_perm": 0}
    obs = u / n
    rng = np.random.default_rng(seed)
    idx = [np.flatnonzero(st == s) for s in np.unique(st)]
    extreme = 0
    for _ in range(n_perm):
        perm = mut.copy()
        for ix in idx:
            perm[ix] = rng.permutation(mut[ix])
        up, _ = _u_by_stratum(v, perm, st)
        extreme += abs(up / n - 0.5) >= abs(obs - 0.5) - 1e-12
    return {"auc": obs, "p": (1 + extreme) / (n_perm + 1), "n_perm": n_perm}


def bootstrap_ci(df: pd.DataFrame, value: str, strata: str = "estrato", n_boot: int = 5000, seed: int = 0,
                 level: float = 0.95) -> tuple[float, float]:
    df = informative(df, strata)
    if df.empty:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    groups = [g.index.to_numpy() for _, g in df.groupby([strata, "genotipo"])]
    aucs = []
    for _ in range(n_boot):
        take = np.concatenate([rng.choice(ix, size=len(ix), replace=True) for ix in groups])
        aucs.append(stratified_auc(df.loc[take], value, strata))
    lo, hi = np.nanpercentile(aucs, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return float(lo), float(hi)


def mde_auc(n_mut: int, n_ctl: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """AUC mínima detectable (aproximación normal con efecto de Cohen d; orientativa, no exacta)."""
    if n_mut < 1 or n_ctl < 1:
        return float("nan")
    z = NormalDist()
    d = (z.inv_cdf(1 - alpha / 2) + z.inv_cdf(power)) * (1 / n_mut + 1 / n_ctl) ** 0.5
    return z.cdf(d / 2 ** 0.5)


def verdict(p: float, ci: tuple[float, float], n_mut: int, alpha: float = PROTOCOL["alfa"],
            min_mut: int = PROTOCOL["min_mutantes"]) -> str:
    if n_mut < min_mut or not np.isfinite(p):
        return "no evaluable"
    excludes = ci[0] > 0.5 or ci[1] < 0.5
    if p < alpha and excludes:
        return "difiere"
    if p < alpha or excludes:
        return "no concluyente"
    return "sin diferencia detectable"


def analyze(df: pd.DataFrame, value: str, strata: str = "estrato", protocol: dict = PROTOCOL) -> dict:
    inf = informative(df, strata)
    n_mut = int((inf["genotipo"] == "mutante").sum())
    n_ctl = int((inf["genotipo"] == "control").sum())
    pt = permutation_test(df, value, strata, protocol["n_perm"], protocol["semilla"])
    ci = bootstrap_ci(df, value, strata, protocol["n_boot"], protocol["semilla"])
    return {"medida": value, "estratos": strata, "n_mutantes": n_mut, "n_controles": n_ctl, "auc": pt["auc"],
            "ic95": list(ci), "p": pt["p"], "auc_minima_detectable": mde_auc(n_mut, n_ctl),
            "veredicto": verdict(pt["p"], ci, n_mut, protocol["alfa"], protocol["min_mutantes"])}
