"""Laboratorio 4 de GEOVIDA 2.0: comparación morfológica entre estadios con el embrión como unidad.

Parte de los perfiles de Qiu 2021 (``scripts/build_qiu_profiles.py``, ``geovida.profile``) y **solo describe**: no
decide ninguna hipótesis. Las reglas se fijan aquí, antes de mirar las cifras de este módulo:

* **Unidad: el embrión.** Varias exploraciones del mismo embrión (misma fecha, mismo estadio del nombre, mismo número
  ``E<n>``: ``E1a`` y ``E1b``, o el mismo nombre en dos particiones) cuentan una vez, con la mediana de sus valores
  fiables.
* **Posible camada: la fecha de adquisición.** Los embriones de una misma fecha probablemente comparten madre, así que
  no son independientes. Además del bootstrap por embrión se da un bootstrap por fecha (por conglomerados). Con menos de
  ``MIN_CLUSTERS`` (5) fechas en un estadio, ese intervalo no se calcula: con tan pocos conglomerados el bootstrap
  no tiene variabilidad que estimar. La fecha como camada es una suposición; el conjunto no declara las camadas.
* **Estadio:** el de la carpeta del conjunto. Si el nombre del archivo dice otro estadio (``E13p5`` en la carpeta E13),
  el embrión queda fuera del análisis principal, con su motivo: no se puede saber cuál de los dos es el correcto.
* **Solo controles.** Mutantes frente a controles ya se comparó con un preregistro propio (TRACE-D,
  ``docs/trace/RESULTADOS_TRACE_D.md``); aquí no se vuelve a decidir. La carpeta ``nii_hard`` mezcla estadios y queda
  fuera.
* **Solo medidas fiables** según ``geovida.profile``. Una estructura sin medir (por ejemplo, un cuerpo cuya cabecera
  se rechazó, ERRATA E34) no aporta valor; se cuenta en las exclusiones.
"""
from __future__ import annotations

import re
from collections import defaultdict

import numpy as np

SEED = 20261213
N_BOOT = 2000
# 5 y no 3: con 3 fechas solo hay 10 remuestreos distintos, y en los ventrículos de E10 el intervalo por fechas salió
# más estrecho que el de embriones, lo contrario de lo que debe pasar. Cambiado el 13 dic 2026 al ver ese resultado,
# antes de publicar nada; este laboratorio es descriptivo y no decide ninguna hipótesis.
MIN_CLUSTERS = 5
STAGE_ORDER = ("E10", "E11", "E11.5", "E12", "E12.5", "E13", "E14")

# (clave, etiqueta, ruta dentro del perfil, unidad)
MEASURES = (
    ("vol_cuerpo", "Volumen del cuerpo", ("estructuras", "organismo", "volumen_mm3"), "mm³"),
    ("sup_cuerpo", "Superficie del cuerpo", ("estructuras", "organismo", "superficie_mm2"), "mm²"),
    ("vol_ventriculos", "Volumen de los ventrículos", ("estructuras", "ventriculos_cerebrales", "volumen_mm3"), "mm³"),
    ("cociente", "Cociente ventrículos/cuerpo", ("derivados", "volumen_ventriculos_cerebrales_entre_organismo"), ""),
)
TOPOLOGY = (("organismo", "Cuerpo"), ("ventriculos_cerebrales", "Ventrículos"))

_DATE = re.compile(r"^(\d{8})_")
_STAGE_TOKEN = re.compile(r"^E(\d+)(p5|p)?$")
_EMBRYO_TOKEN = re.compile(r"^E(\d+)[a-z](?:[-_].*)?$")


def parse_name(specimen: str) -> dict:
    """Fecha, estadio del nombre y número de embrión de un nombre de Qiu 2021 (``…/20170320_En1_E11_E1a``).

    Lo que no se puede leer queda en ``None``; ``E14p`` (sin «5») no se interpreta.
    """
    name = specimen.rsplit("/", 1)[-1]
    m = _DATE.match(name)
    out = {"nombre": name, "fecha": m.group(1) if m else None, "estadio_nombre": None, "embrion": None}
    for tok in name.split("_")[1:]:
        s = _STAGE_TOKEN.match(tok)
        if s and out["estadio_nombre"] is None and out["embrion"] is None:
            suffix = s.group(2)
            out["estadio_nombre"] = {None: f"E{s.group(1)}", "p5": f"E{s.group(1)}.5"}.get(suffix, "ilegible")
            continue
        e = _EMBRYO_TOKEN.match(tok)
        if e and out["embrion"] is None:
            out["embrion"] = f"E{e.group(1)}"
    return out


def _get(profile: dict, path: tuple):
    node = profile
    for k in path:
        node = (node or {}).get(k)
    return node


def embryo_units(profiles: list[dict], genotype: str = "control") -> tuple[list[dict], dict]:
    """Agrupa los perfiles en embriones y devuelve ``(unidades, exclusiones)``.

    Cada unidad lleva su estadio, su fecha, las exploraciones que la forman, la mediana de cada medida fiable y su
    topología fiable. ``exclusiones`` cuenta, por motivo, los perfiles o embriones que no entran.
    """
    excl: dict[str, int] = defaultdict(int)
    groups: dict[tuple, list] = defaultdict(list)
    for p in profiles:
        if p.get("genotipo") != genotype:
            excl[f"genotipo {p.get('genotipo')}"] += 1
            continue
        if p["estadio"] not in STAGE_ORDER:
            excl[f"carpeta {p['estadio']} (mezcla estadios)" if p["estadio"] == "nii_hard" else f"estadio {p['estadio']} fuera de la serie"] += 1
            continue
        n = parse_name(p["especimen"])
        if n["fecha"] is None or n["embrion"] is None:
            excl["nombre sin fecha o sin número de embrión"] += 1
            continue
        if n["estadio_nombre"] != p["estadio"]:
            excl["estadio de la carpeta distinto del nombre del archivo"] += 1
            continue
        groups[(p["estadio"], n["fecha"], n["embrion"])].append((p, n))
    units = []
    for (stage, date, emb), items in sorted(groups.items()):
        vals = {}
        for key, _, path, _ in MEASURES:
            got = [float(m["valor"]) for p, _ in items if (m := _get(p, path)) and m.get("fiable") and m.get("valor") is not None]
            vals[key] = float(np.median(got)) if got else None
        topo = {}
        for sid, _ in TOPOLOGY:
            b = [tuple(m["valor"]) for p, _ in items if (m := _get(p, ("estructuras", sid, "betti_26_6")))]
            ok = [tuple(m["valor"]) for p, _ in items if (m := _get(p, ("estructuras", sid, "betti_26_6"))) and m.get("fiable")]
            topo[sid] = {"medida": bool(b), "fiable": ok[0] if ok and len(set(ok)) == 1 else None}
        units.append({"estadio": stage, "fecha": date, "embrion": emb,
                      "exploraciones": [n["nombre"] for _, n in items], "valores": vals, "topologia": topo})
    excl["exploraciones repetidas del mismo embrión (se unen)"] = sum(len(g) - 1 for g in groups.values())
    return units, dict(excl)


def _median_ci(values: np.ndarray, clusters: np.ndarray | None, rng: np.random.Generator) -> list[float] | None:
    """IC del 95 % de la mediana por bootstrap de percentiles; por conglomerados si se dan ``clusters``."""
    if values.size < 2:
        return None
    if clusters is None:
        idx = rng.integers(0, values.size, (N_BOOT, values.size))
        meds = np.median(values[idx], axis=1)
    else:
        labels = np.unique(clusters)
        if labels.size < MIN_CLUSTERS:
            return None
        members = [np.flatnonzero(clusters == c) for c in labels]
        meds = np.empty(N_BOOT)
        for b in range(N_BOOT):
            pick = rng.integers(0, labels.size, labels.size)
            meds[b] = np.median(values[np.concatenate([members[i] for i in pick])])
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return [float(lo), float(hi)]


def summarize(units: list[dict], seed: int = SEED) -> dict:
    """Por medida y estadio: n de embriones y de fechas, mediana, cuartiles, valores e intervalos de la mediana."""
    rng = np.random.default_rng(seed)
    out = {}
    for key, label, _, unit in MEASURES:
        rows = []
        for stage in STAGE_ORDER:
            us = [u for u in units if u["estadio"] == stage and u["valores"][key] is not None]
            n_total = sum(u["estadio"] == stage for u in units)
            v = np.array([u["valores"][key] for u in us])
            dates = np.array([u["fecha"] for u in us])
            row = {"estadio": stage, "n_embriones": len(us), "n_embriones_sin_medida_fiable": n_total - len(us),
                   "n_fechas": int(np.unique(dates).size) if us else 0,
                   "valores": [{"v": float(x), "fecha": d} for x, d in zip(v, dates)]}
            if us:
                q1, med, q3 = np.percentile(v, [25, 50, 75])
                row.update(mediana=float(med), q1=float(q1), q3=float(q3),
                           ic95_embrion=_median_ci(v, None, rng), ic95_fecha=_median_ci(v, dates, rng))
            rows.append(row)
        out[key] = {"etiqueta": label, "unidad": unit, "estadios": rows}
    return out


def consecutive_ratios(units: list[dict], key: str, seed: int = SEED) -> list[dict]:
    """Cociente de medianas entre estadios consecutivos con datos, con IC por bootstrap de embriones y de fechas
    (cada estadio se remuestrea por separado). Sin intervalo por fechas si alguno de los dos tiene < MIN_CLUSTERS fechas."""
    rng = np.random.default_rng(seed + 1)
    present = [s for s in STAGE_ORDER if sum(u["estadio"] == s and u["valores"][key] is not None for u in units) >= 2]
    out = []
    for a, b in zip(present, present[1:]):
        va, vb = ([u for u in units if u["estadio"] == s and u["valores"][key] is not None] for s in (a, b))
        xa, xb = np.array([u["valores"][key] for u in va]), np.array([u["valores"][key] for u in vb])
        da, db = np.array([u["fecha"] for u in va]), np.array([u["fecha"] for u in vb])
        ratio = float(np.median(xb) / np.median(xa))

        def boot(cluster: bool):
            if cluster and min(np.unique(da).size, np.unique(db).size) < MIN_CLUSTERS:
                return None
            r = np.empty(N_BOOT)
            for i in range(N_BOOT):
                if cluster:
                    sa, sb = (np.concatenate([np.flatnonzero(d == c) for c in rng.choice(np.unique(d), np.unique(d).size)]) for d in (da, db))
                else:
                    sa, sb = rng.integers(0, xa.size, xa.size), rng.integers(0, xb.size, xb.size)
                r[i] = np.median(xb[sb]) / np.median(xa[sa])
            lo, hi = np.percentile(r, [2.5, 97.5])
            return [float(lo), float(hi)]

        out.append({"de": a, "a": b, "cociente_medianas": ratio, "n": [int(xa.size), int(xb.size)],
                    "fechas": [int(np.unique(da).size), int(np.unique(db).size)],
                    "ic95_embrion": boot(False), "ic95_fecha": boot(True)})
    return out


def topology_summary(units: list[dict]) -> dict:
    """Por estructura y estadio: embriones medidos, con topología fiable y la distribución de (β0, β1, β2) fiables."""
    out = {}
    for sid, label in TOPOLOGY:
        rows = []
        for stage in STAGE_ORDER:
            us = [u for u in units if u["estadio"] == stage and u["topologia"][sid]["medida"]]
            ok = [u["topologia"][sid]["fiable"] for u in us if u["topologia"][sid]["fiable"] is not None]
            dist: dict[str, int] = defaultdict(int)
            for b in ok:
                dist[f"({b[0]}, {b[1]}, {b[2]})"] += 1
            rows.append({"estadio": stage, "medidos": len(us), "fiables": len(ok),
                         "fraccion_fiable": len(ok) / len(us) if us else None, "topologias_fiables": dict(dist)})
        out[sid] = {"etiqueta": label, "estadios": rows}
    return out


def build(profiles: list[dict]) -> dict:
    """Todo lo que publica la página del laboratorio 4, con sus reglas y sus exclusiones."""
    units, excl = embryo_units(profiles)
    stages = {s: {"embriones": sum(u["estadio"] == s for u in units),
                  "fechas": len({u["fecha"] for u in units if u["estadio"] == s})} for s in STAGE_ORDER}
    return {
        "version": 1,
        "fuente": {"conjunto": "Qiu et al. 2021, ecografía 3D de alta frecuencia de embriones de ratón",
                   "licencia": "CC BY 4.0", "perfiles": "geovida.profile (scripts/build_qiu_profiles.py)",
                   "segmentacion": "máscaras manuales de los autores"},
        "reglas": {"unidad": "embrión (exploraciones repetidas unidas por su mediana)",
                   "conglomerado": "fecha de adquisición, como posible camada (no declarada por el conjunto)",
                   "genotipo": "solo controles; mutantes frente a controles ya se decidió en TRACE-D",
                   "estadio": "el de la carpeta; si el nombre del archivo dice otro, fuera",
                   "medidas": "solo las fiables según geovida.profile (τ = 10 %)",
                   "bootstrap": f"percentiles, {N_BOOT} réplicas, semilla {SEED}; por fechas solo con ≥ {MIN_CLUSTERS} fechas"},
        "perfiles_leidos": len(profiles), "embriones": len(units), "por_estadio": stages, "exclusiones": excl,
        "medidas": summarize(units),
        "cocientes_consecutivos": {k: consecutive_ratios(units, k) for k, *_ in MEASURES if k in ("vol_cuerpo", "vol_ventriculos")},
        "topologia": topology_summary(units),
        "avisos": [
            "Transversal: cada estadio son embriones distintos. Nada de esto es el crecimiento de un individuo.",
            "La fecha de adquisición se usa como posible camada; el conjunto no lo declara. Con pocas fechas por estadio "
            "(E10 tiene 3 y E14 2), el intervalo por fechas no se calcula y el intervalo por embrión es optimista.",
            "Las diferencias entre estadios pueden venir de la anotación (qué cavidades se dibujaron) y no solo de la "
            "biología: docs/trace/RESULTADOS_PERFILES_QIU.md, §5.",
            "Solo controles y solo medidas fiables: la proporción de medidas fiables cambia con el estadio, y eso puede "
            "sesgar las medianas (la comprobación con todos los volúmenes está en CONTRASTE_VENTRICULOS_LITERATURA.md).",
            "Ratón, una sola fuente y una sola modalidad. Investigación metodológica; no es una medida clínica.",
        ],
    }

