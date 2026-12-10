"""H35 (línea A): ¿se replica H34a en un atlas embrionario de otro laboratorio?

Preregistro: ``docs/h35/PREREGISTRO_H35_BORRADOR.md`` (aprobado el 8 dic 2026). Datos: atlas de etiquetas E14.5 de
LAMA (Zenodo 10.5281/zenodo.4559800, CC BY 4.0). Para cada etiqueta L, la máscara es ``atlas == L``.

Reutiliza sin cambiarlos ``h34.window_rows`` (Betti, error, S y margen por ventana), ``h34.delta_r``,
``h34.sens_spec``, ``h34.gate_phantom``, ``h34.gate_signal``, ``h33.coarsen`` (dentro de ``window_rows``),
``h33.auc`` y ``formats.read_nrrd``. Lo nuevo:

* separación por etiquetas, recortando cada etiqueta a las ventanas de la rejilla global que la tocan (el resultado es
  idéntico a pasar la máscara del volumen entero, y lo comprueba una prueba);
* bootstrap por etiqueta (2000 réplicas, semilla 20261209);
* G0-v (vóxel de 14 µm isótropo y tipo entero) y G0-n con al menos 10 etiquetas por clase.
"""
from __future__ import annotations

import gzip
import math
import tempfile
from pathlib import Path

import numpy as np

from . import formats, h33, h34

K0_PRIMARY, K0_SECONDARY = h34.K0_PRIMARY, h34.K0_SECONDARY
WINDOW = h34.WINDOW
N_BOOT = 2000
SEED = 20261209
MIN_PER_CLASS = 30            # G0-n
MIN_LABELS_PER_CLASS = 10     # G0-n
MIN_SIGNAL = h34.MIN_SIGNAL   # G0-s (10)
MEMORY_LIMIT_BYTES = h34.MEMORY_LIMIT_BYTES
VOXEL_UM, VOXEL_TOL_UM = 14.0, 0.5
ATLAS = "E14_5_atlas_v24_40.nrrd"
LABEL_TABLE = "E14_5_atlas_v24_40_4_label_info.csv"
ZENODO_MD5 = {ATLAS: "0522877bd4fadf8648f934f3b81cfe72", LABEL_TABLE: "0393db5257332c0f300745f8e68b8328"}
ZENODO_BYTES = {ATLAS: 1792973, LABEL_TABLE: 11900}
_INTEGER_TYPES = {k for k, v in formats._NRRD_TYPES.items() if v[0] in "iu"}


# --- lectura y G0-v ------------------------------------------------------------------------------------------------

def load_atlas(path) -> tuple[np.ndarray, tuple[float, float, float], dict]:
    """Lee el atlas con ``formats.read_nrrd`` y lo devuelve como etiquetas enteras (``uint16`` si caben, si no
    ``int32``). La comprobación de enteros se hace por lonchas para no duplicar el volumen en memoria."""
    vol, spacing, meta = formats.read_nrrd(path)
    small = float(vol.min()) >= 0 and float(vol.max()) < 65536
    lab = np.empty(vol.shape, dtype=np.uint16 if small else np.int32)
    exact = True
    for i in range(vol.shape[0]):
        r = np.rint(vol[i])
        exact &= bool(np.array_equal(r, vol[i]))
        lab[i] = r
    del vol
    meta = dict(meta, integer_values=exact)
    if not exact:
        raise formats.FormatError(f"{Path(path).name}: valores no enteros en un atlas de etiquetas")
    return lab, spacing, meta


def voxel_um(spacing, meta) -> tuple[list[float], str]:
    """Vóxel en µm. Con unidades declaradas, las de la cabecera. Sin ellas, el valor crudo se lee en mm (convención
    de ITK), salvo que esté cerca de 14, que se lee en µm. Se informa qué regla se usó."""
    if meta["unit_known"]:
        return [s * 1000.0 for s in spacing], "unidades declaradas"
    raw = meta["zooms_raw"]
    if all(abs(s - VOXEL_UM) <= VOXEL_TOL_UM for s in raw):
        return [float(s) for s in raw], "sin unidades; valor crudo leído en µm"
    return [s * 1000.0 for s in raw], "sin unidades; valor crudo leído en mm"


def gate_voxel(spacing, meta) -> dict:
    um, rule = voxel_um(spacing, meta)
    iso = max(um) - min(um) <= VOXEL_TOL_UM
    ok14 = all(abs(u - VOXEL_UM) <= VOXEL_TOL_UM for u in um)
    integer = meta["dtype"] in _INTEGER_TYPES
    return {"voxel_um": um, "rule": rule, "dtype": meta["dtype"], "isotropic": iso, "is_14um": ok14,
            "integer_type": integer, "passed": bool(iso and ok14 and integer),
            "evaluable": bool(iso and integer)}


# --- separación por etiquetas --------------------------------------------------------------------------------------

def label_boxes(lab: np.ndarray, window: int = WINDOW) -> dict[int, tuple[tuple[int, int], ...]]:
    """Para cada etiqueta ≠ 0, el rango de ventanas [lo, hi) de la rejilla global que la tocan en cada eje. Solo
    cuentan las ventanas enteras (``shape // window``), como en ``h34.window_rows``."""
    n = [s // window for s in lab.shape]
    core = lab[:n[0] * window, :n[1] * window, :n[2] * window]
    out = {}
    lo = {}
    hi = {}
    for ax in range(3):
        moved = np.moveaxis(core, ax, 0)
        for w in range(n[ax]):
            for v in np.unique(moved[w * window:(w + 1) * window]):
                v = int(v)
                if v == 0:
                    continue
                lo.setdefault(v, [None] * 3)
                hi.setdefault(v, [None] * 3)
                if lo[v][ax] is None:
                    lo[v][ax] = w
                hi[v][ax] = w + 1
    for v in sorted(lo):
        out[v] = tuple((lo[v][a], hi[v][a]) for a in range(3))
    return out


def label_rows(lab: np.ndarray, label: int, box, k0s=(K0_PRIMARY, K0_SECONDARY), window: int = WINDOW) -> list[dict]:
    """Filas de ``h34.window_rows`` para la máscara ``lab == label``, con los índices de ventana en la rejilla global."""
    sl = tuple(slice(a * window, b * window) for a, b in box)
    rows = h34.window_rows(lab[sl] == label, str(label), k0s=k0s, window=window)
    for r in rows:
        r["window"] = [int(r["window"][a] + box[a][0]) for a in range(3)]
    return rows


# --- estadística ---------------------------------------------------------------------------------------------------

def statistics(rows: list[dict], k0: int) -> dict:
    """Como ``h34.statistics``, con bootstrap por etiqueta (campo ``head``) y la semilla de H35."""
    rs = [r for r in rows if r["k0"] == k0]
    labels = sorted({r["head"] for r in rs})
    by = {h: [r for r in rs if r["head"] == h] for h in labels}

    def stats(sel):
        e = [r["error"] for r in sel]
        s = [r["S"] for r in sel]
        a_s = h33.auc([float(x) for x in s], e)
        a_m = h33.auc([-r["m"] for r in sel], e)
        sens, spec = h34.sens_spec(e, s)
        return h34.delta_r(e, s), a_s, a_m, a_s - a_m, sens, spec

    point = stats(rs)
    rng = np.random.default_rng(SEED)
    b = np.array([stats([r for p in rng.choice(len(labels), size=len(labels), replace=True) for r in by[labels[p]]])
                  for _ in range(N_BOOT)], float)

    def ci(col):
        v = b[:, col][np.isfinite(b[:, col])]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [math.nan, math.nan]

    names = ("delta_R", "auc_S", "auc_minus_m", "auc_S_minus_m", "sensitivity", "specificity")
    out = {n: {"value": point[i], "ci95": ci(i), "finite_replicates": int(np.isfinite(b[:, i]).sum())}
           for i, n in enumerate(names)}
    out.update(n_windows=len(rs), n_error=int(sum(r["error"] for r in rs)), n_S=int(sum(r["S"] for r in rs)),
               n_labels=len(labels))
    lo, hi = out["auc_S_minus_m"]["ci95"]
    out["verdicts"] = {"H35a": out["delta_R"]["ci95"][0] > 0, "H35b": lo > 0,
                       "H34b_negative_replicated": hi < 0}
    return out


def gate_counts(rows: list[dict], k0: int) -> dict:
    """G0-n: ventanas con y sin error topológico y en cuántas etiquetas (sin mirar S ni m)."""
    rs = [r for r in rows if r["k0"] == k0]
    e = [r for r in rs if r["error"]]
    ne = [r for r in rs if not r["error"]]
    le, ln = len({r["head"] for r in e}), len({r["head"] for r in ne})
    return {"k0": k0, "error": len(e), "no_error": len(ne), "labels_error": le, "labels_no_error": ln,
            "passed": len(e) >= MIN_PER_CLASS and len(ne) >= MIN_PER_CLASS
            and le >= MIN_LABELS_PER_CLASS and ln >= MIN_LABELS_PER_CLASS}


gate_signal = h34.gate_signal


# --- G1 ------------------------------------------------------------------------------------------------------------

def write_label_nrrd(path, lab: np.ndarray, spacing_mm=(0.014, 0.014, 0.014), units: bool = True) -> None:
    """NRRD gzip de etiquetas ``uint16`` (solo para la prueba de lectura de G1)."""
    head = ["NRRD0004", "type: unsigned short", "dimension: 3", "space: left-posterior-superior",
            "sizes: " + " ".join(str(s) for s in lab.shape),
            "space directions: " + " ".join(f"({','.join(str(spacing_mm[a] if b == a else 0) for b in range(3))})"
                                            for a in range(3)),
            "endian: little", "encoding: gzip", "space origin: (0,0,0)"]
    if units:
        head.insert(5, 'space units: "mm" "mm" "mm"')
    body = gzip.compress(np.ascontiguousarray(lab.astype("<u2").transpose(2, 1, 0)).tobytes())
    Path(path).write_bytes(("\n".join(head) + "\n\n").encode("ascii") + body)


def reader_phantom(seed: int = 0) -> np.ndarray:
    """Volumen de etiquetas de 128 × 192 × 128: 3 etiquetas con formas al azar que cruzan ventanas."""
    rng = np.random.default_rng(seed)
    lab = np.zeros((128, 192, 128), dtype=np.int32)
    x, y, z = np.indices(lab.shape)
    for v in (3, 7, 200):
        c = rng.uniform(20, [108, 172, 108])
        r = rng.uniform(10, 30)
        lab[(x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2 <= r * r] = v
    return lab


def gate_reader(seed: int = 0) -> dict:
    """G1, parte nueva: un NRRD escrito aquí se lee sin perder vóxeles, y las filas por etiqueta recortada coinciden
    con las de la máscara del volumen entero."""
    lab = reader_phantom(seed)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "atlas.nrrd"
        write_label_nrrd(p, lab)
        got, spacing, meta = load_atlas(p)
    same = bool(np.array_equal(got, lab))
    counts = {int(v): int((lab == v).sum()) for v in np.unique(lab) if v}
    counts_got = {int(v): int((got == v).sum()) for v in np.unique(got) if v}
    boxes = label_boxes(got)
    rows_ok = True
    for v, box in boxes.items():
        crop = sorted((tuple(r["window"]), r["k0"], r["error"], r["S"], r["m"]) for r in label_rows(got, v, box))
        full = sorted((tuple(r["window"]), r["k0"], r["error"], r["S"], r["m"])
                      for r in h34.window_rows(got == v, str(v)))
        rows_ok &= crop == full
    vox = gate_voxel(spacing, meta)
    return {"identical_volume": same, "voxels_per_label_kept": counts == counts_got, "crop_equals_full": bool(rows_ok),
            "voxel_gate_on_phantom": vox["passed"],
            "passed": bool(same and counts == counts_got and rows_ok and vox["passed"])}


def gate_g1() -> dict:
    ph = h34.gate_phantom()
    rd = gate_reader()
    return {"phantom_h34": ph, "reader": rd, "passed": bool(ph["passed"] and rd["passed"])}
