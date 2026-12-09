"""H36 (docs/h36/PREREGISTRO_H36_BORRADOR.md): error de estadificación real en SLICE-2.

Cada embrión de *Tribolium* de SLICE-2 (Krämer et al. 2026, Zenodo, CC BY 4.0) tiene una edad nominal al empezar
la filmación (incubación declarada en sus metadatos) y el punto temporal (TP) en que empieza cada suceso
embriogénico. La edad a la que empieza el suceso k en el embrión i es

    a_ik = T0_i + (TP_ik - 1) * dt_i,    T0_i = incubación total + mitad de la ventana de puesta.

σ_s se define como en H2: la dispersión del estadio real a igual edad nominal, en unidades del intervalo entre
estadios. Aquí:

* σ_pool = desviación típica agrupada, entre embriones, de a_ik (sucesos con al menos ``MIN_PER_EVENT`` embriones);
* d̄ = media de las diferencias a_i,k+1 - a_ik dentro de cada embrión, para sucesos consecutivos registrados;
* σ_s = σ_pool / d̄.

Los metadatos se leen con la biblioteca estándar (un .xlsx es un zip de XML): no hace falta openpyxl.
"""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

SEED = 20261210
N_BOOT = 2000
LIMIT = 0.5             # máximo σ_s simulado en H2
MIN_PER_EVENT = 3       # embriones con el suceso para que entre en σ_pool
MIN_EMBRYOS = 10        # G0-n1
MIN_PAIRS_EMBRYOS = 5   # G0-n2
MAX_UNDEFINED = 0.05    # réplicas bootstrap sin σ_s definido

EVENTS = ("I", "II", "III", "IV", "V", "VI")
DESIGN_ONLY = "DS0001"  # etapa 0: excluido de la prueba

# md5 publicados en la API de Zenodo (consultada el 8 dic 2026), un archivo de metadatos por embrión.
ZENODO_MD5 = {
    "DS0002": "e1e1cbae2b6f627f2aca43544a386e73", "DS0003": "5f24ea45b695516d947beb26e0a69f00",
    "DS0004": "506dd4d10400a643c2290402c7b0d047", "DS0005": "0b5aad241f422f65c83df798113ca9c7",
    "DS0006": "8aa300d66d9409a64a7b0266a3598c74", "DS0007": "3216404e234032ca6925002f9128adeb",
    "DS0008": "c9af69921998b09177729625f0acdaae", "DS0009": "4d815f00a2f79e089945cbcc62547568",
    "DS0010": "1ad6fba0e05cee1906e5bf43544afb13", "DS0011": "acab84902cb628aa387b1ecbbf2fb6fe",
    "DS0012": "8f0f8aab88c20c0775b0489927fe0689", "DS0013": "26f007697ee4f1317da8a4979e7f10e5",
    "DS0014": "50e2705cc68ab9af0ca1209beefd4bda", "DS0015": "b8c0da0b1fc7465dd88fa9d5fbd281a4",
    "DS0016": "f3b6a82dbdeb738a3aa0adf78370de1a",
}
# Registro Zenodo que contiene el archivo de metadatos de cada embrión (el primero de cada serie).
ZENODO_RECORD = {
    "DS0002": 16100963, "DS0003": 16103284, "DS0004": 16104212, "DS0005": 16110274, "DS0006": 16138967,
    "DS0007": 16141625, "DS0008": 16144101, "DS0009": 16147311, "DS0010": 16149032, "DS0011": 16150219,
    "DS0012": 16151206, "DS0013": 16153132, "DS0014": 16158141, "DS0015": 16159293, "DS0016": 16161706,
}

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def file_name(ds: str) -> str:
    return f"Kraemer2026A-{ds}-Metadata.xlsx"


def read_metadata(path: str | Path) -> dict[str, str]:
    """Primera hoja del .xlsx como {columna A: columna B}."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(_NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(_NS + "t")))
        sheet = sorted(n for n in names if n.startswith("xl/worksheets/sheet"))[0]
        root = ET.fromstring(z.read(sheet))
    out: dict[str, str] = {}
    for row in root.iter(_NS + "row"):
        cells = {}
        for c in row.findall(_NS + "c"):
            col = re.match(r"[A-Z]+", c.get("r", "")).group(0)
            v = c.find(_NS + "v")
            if v is not None:
                cells[col] = shared[int(v.text)] if c.get("t") == "s" else (v.text or "")
            else:
                inline = c.find(_NS + "is")
                cells[col] = "".join(t.text or "" for t in inline.iter(_NS + "t")) if inline is not None else ""
        if cells.get("A"):
            out[cells["A"].strip()] = cells.get("B", "").strip()
    return out


def _hhmm(s: str) -> float:
    h, m = s.split(":")
    return int(h) + int(m) / 60.0


def incubation_h(meta: dict) -> float | None:
    """Incubación total antes de filmar: «resulting in a total of ~HH:MM h» en «Pre-Imaging Incubation»."""
    m = re.search(r"total of\s*~?\s*(\d+:\d{2})\s*h", meta.get("Pre-Imaging Incubation", ""))
    return _hhmm(m.group(1)) if m else None


def laying_window_h(meta: dict) -> float | None:
    """Ventana de puesta: «given HH:MM h» en «Embryo Collection»."""
    m = re.search(r"given\s*~?\s*(\d+:\d{2})\s*h", meta.get("Embryo Collection", ""))
    return _hhmm(m.group(1)) if m else None


def tp_interval_h(meta: dict) -> float | None:
    s = meta.get("TP Interval", "")
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(min|h)\s*", s)
    if not m:
        return None
    return float(m.group(1)) / (60.0 if m.group(2) == "min" else 1.0)


def onset_tps(meta: dict) -> dict[str, int]:
    """TP de inicio de cada suceso. «-» o un inicio en TP0001 (censurado por la izquierda) no cuentan."""
    out = {}
    for key, val in meta.items():
        m = re.match(r"Onset \(([IVX]+)\)", key)
        if not m:
            continue
        t = re.fullmatch(r"\s*TP0*(\d+)\s*", val)
        if t and int(t.group(1)) > 1:
            out[m.group(1)] = int(t.group(1))
    return out


def embryo_row(ds: str, meta: dict) -> dict:
    inc, win, dt = incubation_h(meta), laying_window_h(meta), tp_interval_h(meta)
    row = {"ds": ds, "incubation_h": inc, "laying_window_h": win, "tp_interval_h": dt,
           "onset_tp": onset_tps(meta), "ages_h": {}}
    if None not in (inc, win, dt):
        t0 = inc + win / 2.0
        row["t0_h"] = t0
        row["ages_h"] = {k: t0 + (tp - 1) * dt for k, tp in row["onset_tp"].items()}
    return row


def _consecutive_diffs(ages: dict) -> list[float]:
    out = []
    for a, b in zip(EVENTS, EVENTS[1:]):
        if a in ages and b in ages:
            out.append(ages[b] - ages[a])
    return out


def sigma_s(rows: list[dict]) -> dict:
    """σ_pool, d̄ y σ_s de un conjunto de embriones (filas de ``embryo_row``)."""
    num, dof, per_event = 0.0, 0, {}
    for k in EVENTS:
        vals = np.array([r["ages_h"][k] for r in rows if k in r["ages_h"]], dtype=float)
        if len(vals) >= MIN_PER_EVENT:
            per_event[k] = {"n": int(len(vals)), "sd_h": float(vals.std(ddof=1))}
            num += float(((vals - vals.mean()) ** 2).sum())
            dof += len(vals) - 1
    diffs = [d for r in rows for d in _consecutive_diffs(r["ages_h"])]
    out = {"per_event": per_event, "n_diffs": len(diffs)}
    if dof == 0 or not diffs or np.mean(diffs) <= 0:
        out.update(sigma_pool_h=None, dbar_h=None, sigma_s=None)
        return out
    sp, db = float(np.sqrt(num / dof)), float(np.mean(diffs))
    out.update(sigma_pool_h=sp, dbar_h=db, sigma_s=sp / db)
    return out


def bootstrap(rows: list[dict], n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """IC 95 % por percentiles, remuestreando embriones."""
    rng = np.random.default_rng(seed)
    n, vals, undefined = len(rows), [], 0
    for _ in range(n_boot):
        s = sigma_s([rows[i] for i in rng.integers(0, n, n)])["sigma_s"]
        if s is None:
            undefined += 1
        else:
            vals.append(s)
    out = {"n_boot": n_boot, "undefined": undefined, "undefined_ok": undefined / n_boot <= MAX_UNDEFINED}
    if vals:
        lo, hi = np.percentile(vals, [2.5, 97.5])
        out.update(lo=float(lo), hi=float(hi))
    return out


def verdict(lo: float, hi: float, limit: float = LIMIT) -> str:
    if hi <= limit:
        return "dentro del rango de H2"
    if lo > limit:
        return "fuera del rango de H2"
    return "no concluyente"


def gate_counts(rows: list[dict]) -> dict:
    with_age = [r for r in rows if r["ages_h"]]
    with_pair = [r for r in rows if _consecutive_diffs(r["ages_h"])]
    return {"n_with_age_and_onset": len(with_age), "n_with_consecutive_pair": len(with_pair),
            "g0_n1_passed": len(with_age) >= MIN_EMBRYOS,
            "g0_n2_passed": len(with_pair) >= MIN_PAIRS_EMBRYOS}


def phantom(sigma_true: float, n: int = 15, seed: int = 0, interval_h: float = 6.0,
            window: tuple[int, int] = (0, 6)) -> list[dict]:
    """Embriones sintéticos con σ_s conocido: un desplazamiento de estadio por embrión, común a todos sus sucesos."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        shift = sigma_true * interval_h * rng.standard_normal()
        ages = {k: 10.0 + interval_h * j + shift for j, k in enumerate(EVENTS) if window[0] <= j < window[1]}
        rows.append({"ds": f"F{i:04d}", "ages_h": ages})
    return rows


def gate_g1(tol: float = 0.15) -> dict:
    """G1: con 15 embriones fantasma de σ_s = 0,3, la estimación cae a menos de ``tol`` y el IC lo contiene."""
    rows = phantom(0.3, n=15, seed=SEED)
    est = sigma_s(rows)["sigma_s"]
    ci = bootstrap(rows, n_boot=500, seed=SEED)
    ok = est is not None and abs(est - 0.3) < tol and ci.get("lo", 1) <= 0.3 <= ci.get("hi", 0)
    return {"estimate": est, "ci": [ci.get("lo"), ci.get("hi")], "passed": bool(ok)}
