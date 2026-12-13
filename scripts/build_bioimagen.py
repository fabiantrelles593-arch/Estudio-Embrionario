"""Catálogo de bioimágenes: derivados de visualización reproducibles de los conjuntos publicables (fase 3).

Qué hace
--------
Lee volúmenes reales del disco local con los lectores del motor (``geovida.realdata``, ``geovida.minc``,
``geovida.p3_data``, ``geovida.landmarks``) y escribe, para una selección fija de especímenes:

* por cada eje del arreglo, una tira PNG de cortes en escala de grises (ventana por percentiles, registrada) y una
  tira PNG de etiquetas (valor del píxel = número de etiqueta);
* los landmarks, cuando existen, en coordenadas de vóxel de la imagen mostrada;
* una ficha por espécimen con procedencia, licencia, espaciado físico y su origen, tipo de segmentación y la huella
  SHA-256 de cada original y de cada derivado.

Además lista **todos** los conjuntos del catálogo (``portal/catalogo.json``) con un estado explícito de visor y los 15
registros de embrión de H36, que no tienen imágenes.

Qué NO hace
-----------
* No modifica ni convierte los originales; no escribe rutas físicas en la ficha (solo el nombre del archivo).
* No publica nada de los conjuntos restringidos (atlas FaceBase 6-2EPY, pesos de MEMOS, ``data/private``) ni
  imágenes fetales humanas con licencia NC-SA (decisión del autor del 11 dic 2026).
* No interpola cortes ni inventa etiquetas: el submuestreo es por paso entero y las etiquetas de MusMorph se recuperan
  con la regla ya preregistrada de ``p3_data.recover_labels`` (D1), cuyo recuento se registra.
* No mide nada: las medidas sobre estas imágenes corresponden a los laboratorios (fase 4).

Uso::

    python scripts/build_bioimagen.py --data data --out results/bioimagen

Escribe ``<out>/files/...`` (no versionado: son imágenes) y ``<out>/catalogo.json``; copia la ficha, sin imágenes,
a ``portal/bioimagen.json``, que sí se versiona y se comprueba en la CI.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import calibcheck, formats, h11, h33, h35, h36, landmarks, minc, p3_data, realdata  # noqa: E402

N_SLICES = 16                    # cortes por eje, repartidos en la caja de la segmentación
WINDOW_PCT = (0.5, 99.5)         # ventana de intensidad (percentiles de todo el volumen)
QIU_STAGES = ("E10", "E11", "E11.5", "E12", "E12.5", "E13", "E14")
MUSMORPH_N = 6
MUSMORPH_STEP = 2                # 27 µm → 54 µm en la vista; en Qiu se muestra a resolución completa

QIU_LICENSE = {"licencia": "CC BY", "atribucion": "Qiu et al. 2021, IEEE TUFFC 68(7):2460–2471",
               "doi": "10.21227/drmd-xq36"}
MUSMORPH_LICENSE = {"licencia": "CC BY 4.0", "atribucion": "Devine et al. 2022, Sci Data 9:230 (MusMorph / IMPC)",
                    "doi": "10.25550/3-JZA6"}

# Estado de cada conjunto en el visor. Solo «publicado» lleva derivados.
VIEWER_STATE = {
    "qiu2021": ("publicado", "Derivados de 7 volúmenes, uno por estadio, con las segmentaciones manuales del conjunto"),
    "musmorph_impc": ("publicado", "Derivados de 6 especímenes E15.5 con la segmentación y los landmarks del conjunto. "
                                   "Las imágenes E18.5 no están descargadas"),
    "musmorph_atlas": ("restringido", "Licencia no declarada en la ficha de FaceBase: no se redistribuye"),
    "memos_pesos": ("restringido", "Licencia de los pesos no declarada: no se redistribuyen"),
    "hc18": ("publicado_previo", "Seis casos con su contorno, ya publicados en Motor 2D; no forman parte de este visor"),
    "mcfb": ("restringido", "CC BY-NC-SA 4.0: el autor decidió no publicar imágenes fetales de este conjunto "
                            "(11 dic 2026) hasta una revisión adulta"),
    "acouslic": ("restringido", "CC BY-NC-SA 4.0: el autor decidió no publicar imágenes fetales de este conjunto "
                                "(11 dic 2026) hasta una revisión adulta"),
    "matula2021": ("publicado", "Solo etiquetas: las 7 máscaras manuales, una por estadio (E12.5–E18.5), con su escala. "
                                "Las imágenes de micro-TC no se descargaron"),
    "lama_e145": ("publicado", "Solo etiquetas: el atlas promedio de población E14.5, sin escala física (la cabecera no "
                               "declara el vóxel). No es un espécimen"),
    "slice2": ("solo_metadatos", "Solo se descargaron las hojas de metadatos; no hay imágenes y H36 no analizó imágenes"),
}

AXIS_NOTE = ("Ejes del arreglo tal como está guardado; no se nombran planos anatómicos porque la postura del embrión "
             "en el escáner varía entre especímenes.")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git_blob(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def window(arr: np.ndarray, pct=WINDOW_PCT) -> tuple[float, float]:
    lo, hi = np.percentile(arr, pct)
    if hi <= lo:
        hi = lo + 1.0
    return float(lo), float(hi)


def to_uint8(sl: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return np.clip(np.rint((sl - lo) / (hi - lo) * 255.0), 0, 255).astype(np.uint8)


def slice_positions(labels: np.ndarray, axis: int, n: int = N_SLICES) -> list[int]:
    """``n`` índices repartidos por igual dentro de la caja de las etiquetas en ``axis`` (sin repetir)."""
    other = tuple(a for a in range(3) if a != axis)
    idx = np.flatnonzero(labels.any(axis=other))
    if idx.size == 0:
        idx = np.arange(labels.shape[axis])
    pos = np.unique(np.rint(np.linspace(idx[0], idx[-1], n)).astype(int))
    return [int(p) for p in pos]


def png_bytes(a: np.ndarray) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(a, mode="L").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def strip(vol: np.ndarray, axis: int, positions: list[int]) -> np.ndarray:
    """Tira vertical: los cortes de ``positions`` uno debajo de otro."""
    return np.concatenate([np.take(vol, p, axis=axis) for p in positions], axis=0)


def write(out: Path, rel: str, data: bytes) -> dict:
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"archivo": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def derivatives(out: Path, sid: str, image8: np.ndarray, labels: np.ndarray, step: int) -> list[dict]:
    """Seis tiras por espécimen: imagen y etiquetas en cada eje. Índices de corte en vóxeles del original."""
    rows = []
    for axis in range(3):
        pos = slice_positions(labels, axis)
        h, w = np.take(image8, 0, axis=axis).shape
        for kind, vol in (("imagen", image8), ("etiquetas", labels.astype(np.uint8))):
            rec = write(out, f"files/{sid}/eje{axis}_{kind}.png", png_bytes(strip(vol, axis, pos)))
            rec.update(eje=axis, tipo=kind, cortes=len(pos), alto_corte=int(h), ancho_corte=int(w),
                       indice_original=[p * step for p in pos])
            rows.append(rec)
    return rows


def volume_bits(out: Path, sid: str, masks: list[np.ndarray]) -> dict:
    """El volumen completo, sin submuestrear, como una tira de todos los cortes del eje 0. Cada máscara manual es un
    bit (bit 0 → 1, bit 1 → 2...), así que cada una se recupera exacta aunque se solapen. Lo lee ``weblab 3d.perfil``."""
    bits = np.zeros(masks[0].shape, np.uint8)
    for i, m in enumerate(masks):
        bits |= (np.asarray(m, bool).astype(np.uint8) << i)
    n0, n1, n2 = bits.shape
    rec = write(out, f"files/{sid}/eje0_volumen_bits.png", png_bytes(bits.reshape(n0 * n1, n2)))
    rec.update(eje=0, tipo="volumen_bits", cortes=int(n0), alto_corte=int(n1), ancho_corte=int(n2),
               indice_original=list(range(n0)))
    return rec


def header_check(img_p: Path, mask_p: Path) -> dict:
    """La misma comprobación de cabeceras que ``scripts/audit_qiu_masks.py`` (``calibcheck`` con las unidades de H11).
    Una máscara rechazada se sigue mostrando, con el aviso, pero no se mide (ERRATA E34)."""
    errors = [i for i in calibcheck.check_pair_files(img_p, mask_p, h11.QIU2021_UNITS) if i.severity == "error"]
    return {"coincide": not errors, "motivo": "; ".join(i.message for i in errors) or None,
            "comprobacion": "calibcheck.check_pair_files (como scripts/audit_qiu_masks.py)"}


def qiu_specimens(data: Path, out: Path) -> list[dict]:
    base = data / "external/ieee_qiu2021/nii/nii_train"
    mutants = set((data / "external/ieee_qiu2021/clasificacion_meta/mutant_image_names.txt")
                  .read_text(encoding="utf-8").split())
    recs = []
    for stage in QIU_STAGES:
        folder = base / stage
        names = sorted(p.name for p in folder.glob("*.nii") if "labels" not in p.name)
        ok = [n for n in names if (folder / n.replace(".nii", "_BODY_labels.nii")).exists()
              and (folder / n.replace(".nii", "_BV_labels.nii")).exists()]
        wild = [n for n in ok if n.removesuffix(".nii") not in mutants and "_Mut" not in n]
        name = (wild or ok)[0]
        genotype = "mutante En1 (lista del conjunto)" if name not in wild else "no listado como mutante"
        img_p = folder / name
        body_p = folder / name.replace(".nii", "_BODY_labels.nii")
        bv_p = folder / name.replace(".nii", "_BV_labels.nii")
        arr, spacing, meta = realdata.load_volume(img_p)
        body = realdata.load_volume(body_p)[0]
        bv = realdata.load_volume(bv_p)[0]
        if body.shape != arr.shape or bv.shape != arr.shape:
            raise ValueError(f"{name}: etiquetas con otra forma que la imagen")
        labels = np.zeros(arr.shape, np.uint8)
        labels[body > 0.5] = 1
        labels[bv > 0.5] = 2
        lo, hi = window(arr)
        sid = "qiu2021-" + name.removesuffix(".nii")
        hdr = {"BODY": header_check(img_p, body_p), "BV": header_check(img_p, bv_p)}
        structs = [{"id": "organismo", "bit": 1, "nombre": "Cuerpo (BODY)", "clave": "BODY"},
                   {"id": "ventriculos_cerebrales", "bit": 2, "nombre": "Ventrículos cerebrales (BV)", "clave": "BV"}]
        recs.append({
            "id": sid, "conjunto": "qiu2021", "especie": "Mus musculus", "estadio": stage, "genotipo": genotype,
            "estadio_nota": "Días tras el apareamiento, según la carpeta del conjunto",
            "modalidad": "Ecografía 3D de alta frecuencia",
            "original": [{"archivo": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)}
                         for p in (img_p, body_p, bv_p)],
            "forma": list(arr.shape), "espaciado_mm": [0.05, 0.05, 0.05],
            "espaciado_origen": ("Cabecera sin unidad (zooms " + ", ".join(f"{z:g}" for z in meta["zooms_raw"])
                                 + "); unidad mm tomada del artículo: " + h11.QIU2021_UNITS),
            "ejes": AXIS_NOTE, "paso_vista": 1, "espaciado_vista_mm": [0.05, 0.05, 0.05],
            "ventana": {"percentiles": list(WINDOW_PCT), "min": lo, "max": hi},
            "etiquetas": [
                {"valor": 1, "nombre": "Cuerpo (BODY)", "origen": "manual",
                 "nota": "Segmentación manual publicada con el conjunto (Qiu et al. 2021)", "cabecera": hdr["BODY"]},
                {"valor": 2, "nombre": "Ventrículos cerebrales (BV)", "origen": "manual",
                 "nota": "Segmentación manual publicada con el conjunto; se dibuja encima del cuerpo",
                 "cabecera": hdr["BV"]}],
            "landmarks": None, **QIU_LICENSE,
            # Laboratorio 3 del visor: el umbral automático busca tejido claro, así que solo se compara con el cuerpo.
            # En la tira los ventrículos tapan al cuerpo: la referencia es la unión de las dos etiquetas.
            **({"comparacion_umbral": {
                "referencia": [1, 2], "nombre": "Cuerpo (BODY ∪ BV)",
                "nota": ("Unión de las dos máscaras manuales, porque en la tira los ventrículos se dibujan encima del "
                         f"cuerpo; {int(((bv > 0.5) & ~(body > 0.5)).sum())} vóxeles de BV quedan fuera de BODY en el "
                         "original. Los ventrículos solos no se comparan: son líquido oscuro y un umbral de tejido "
                         "claro no los busca.")}} if hdr["BODY"]["coincide"] and hdr["BV"]["coincide"] else
               {"comparacion_umbral_motivo": "La cabecera de la máscara no coincide con la de la imagen: "
                + "; ".join(h["motivo"] for h in hdr.values() if h["motivo"])}),
            # Perfil 3D (laboratorios 1 y 2): la misma tubería que scripts/build_qiu_profiles.py, por espécimen.
            "perfil_3d": {
                "estructuras": [{k: s[k] for k in ("id", "bit", "nombre")} for s in structs if hdr[s["clave"]]["coincide"]],
                "excluidas": [{"id": s["id"], "nombre": s["nombre"], "motivo": "cabecera de la máscara distinta de la "
                               "imagen: " + hdr[s["clave"]]["motivo"]} for s in structs if not hdr[s["clave"]]["coincide"]],
                "nota": ("Volumen completo con las dos máscaras manuales originales, cada una en un bit, sin "
                         "submuestrear ni recortar.")},
            "derivados": derivatives(out, sid, to_uint8(arr, lo, hi), labels, 1)
            + [volume_bits(out, sid, [body > 0.5, bv > 0.5])]})
        print(f"  {sid}: {arr.shape}", flush=True)
    return recs


ALIGN_MAX_MM, ALIGN_RADIUS_MM, ALIGN_MIN = 0.23, 0.5, 0.95   # criterio G0-a′ de MT-A v1.1 (PREREGISTRO_ATLAS_v1_1)


def landmark_alignment(arr: np.ndarray, affine: np.ndarray, pts: np.ndarray) -> dict:
    """Criterio G0-a′ ya preregistrado: fracción de landmarks a ≤ 0,23 mm del tejido sobre el umbral de Otsu.

    Los landmarks de MusMorph están en la superficie; por eso no se pide que caigan «dentro» del tejido (el
    criterio G0-a, que se abandonó por esa razón). Solo se superponen en el visor si se cumple el criterio.
    """
    from skimage.filters import threshold_otsu
    from geovida import atlas_effect
    thr = float(threshold_otsu(arr[::4, ::4, ::4]))
    d = atlas_effect.distance_to_tissue(lambda sl: arr[sl], arr.shape, affine, pts, thr, ALIGN_RADIUS_MM)
    frac = float(np.mean(d <= ALIGN_MAX_MM))
    return {"criterio": f"≥ {ALIGN_MIN:.0%} de los landmarks a ≤ {ALIGN_MAX_MM} mm del tejido (G0-a′ de MT-A v1.1)",
            "umbral_otsu": round(thr, 6), "umbral_nota": "Otsu calculado con paso 4 en cada eje",
            "fraccion": round(frac, 4), "mediana_mm": round(float(np.median(d)), 4), "cumple": frac >= ALIGN_MIN}


def musmorph_specimens(data: Path, out: Path) -> list[dict]:
    img_dir, lm_dir = data / "external/musmorph/impc_e15_5", data / "external/musmorph/landmarks_confirm"
    names = sorted(p.stem for p in img_dir.glob("*.mnc") if not p.stem.endswith("_Segs")
                   and (img_dir / f"{p.stem}_Segs.mnc").exists()
                   and (lm_dir / f"{p.stem}_Head_Landmarks.tag").exists())[:MUSMORPH_N]
    recs = []
    s = MUSMORPH_STEP
    for name in names:
        img_p, seg_p, tag_p = img_dir / f"{name}.mnc", img_dir / f"{name}_Segs.mnc", lm_dir / f"{name}_Head_Landmarks.tag"
        arr, spacing, meta = minc.load_minc(img_p)
        lab_crop, box, _, _, info = p3_data.load_labels(seg_p)
        labels = np.zeros(arr.shape, np.int16)
        labels[box] = lab_crop
        if labels.max() > 255:
            raise ValueError(f"{name}: etiqueta > 255")
        pts = landmarks.read_tag(tag_p)
        affine = np.asarray(meta["affine"], float)
        ijk = (np.linalg.inv(affine) @ np.c_[pts, np.ones(len(pts))].T).T[:, :3]
        align = landmark_alignment(arr, affine, pts)
        lo, hi = window(arr[::2, ::2, ::2])
        view = to_uint8(arr[::s, ::s, ::s], lo, hi)
        lab_v = labels[::s, ::s, ::s]
        shape = list(arr.shape)
        del arr
        sid = "musmorph-" + name.replace(".", "")
        values = sorted(int(v) for v in np.unique(lab_v) if v > 0)
        recs.append({
            "id": sid, "conjunto": "musmorph_impc", "especie": "Mus musculus", "estadio": "E15.5",
            "estadio_nota": "Estadio declarado en el nombre del archivo y en los metadatos de MusMorph",
            "modalidad": "Micro-TC con contraste",
            "original": [{"archivo": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)}
                         for p in (img_p, seg_p, tag_p)],
            "forma": shape,
            "espaciado_mm": [round(x, 6) for x in spacing],
            "espaciado_origen": "Cabecera MINC2, unidades declaradas: " + ", ".join(meta["units_declared"]),
            "ejes_mundo": meta["world_axes"], "ejes": AXIS_NOTE,
            "paso_vista": s, "espaciado_vista_mm": [round(x * s, 6) for x in spacing],
            "ventana": {"percentiles": list(WINDOW_PCT), "min": lo, "max": hi,
                        "nota": "Percentiles calculados con paso 2"},
            "etiquetas": [{"valor": v, "nombre": f"Estructura {v} del atlas IMPC E15.5", "origen": "propagada",
                           "nota": "Propagada desde el atlas por registro (MusMorph); no es una anotación experta "
                                   "de este espécimen"} for v in values],
            "recuperacion_etiquetas": {"regla": info["rule"], "voxeles_exactos": info["n_labelled_exact"],
                                       "voxeles_mezclados": info["n_mixed"],
                                       "fraccion_mezclados": round(info["frac_mixed"], 6),
                                       "referencia": "docs/PREREGISTRO_P3.md, desviación D1"},
            "landmarks": {"n": int(len(pts)), "origen": "propagados",
                          "nota": "Puntos del atlas transferidos al espécimen por registro no lineal (MusMorph, "
                                  "archivo .tag). No fueron colocados por un especialista en este espécimen",
                          "alineacion": align, "superponer": align["cumple"],
                          "vista_ijk": np.round(ijk / s, 2).tolist() if align["cumple"] else None},
            **MUSMORPH_LICENSE,
            "derivados": derivatives(out, sid, view, lab_v, s)})
        print(f"  {sid}: {labels.shape}, {len(values)} etiquetas, landmarks a ≤ 0,23 mm {align['fraccion']:.0%}", flush=True)
    return recs


def label_derivatives(out: Path, sid: str, labels: np.ndarray, step: int) -> list[dict]:
    """Tres tiras de etiquetas, una por eje, para los conjuntos sin imagen."""
    rows = []
    for axis in range(3):
        pos = slice_positions(labels, axis)
        h, w = np.take(labels, 0, axis=axis).shape
        rec = write(out, f"files/{sid}/eje{axis}_etiquetas.png", png_bytes(strip(labels, axis, pos)))
        rec.update(eje=axis, tipo="etiquetas", cortes=len(pos), alto_corte=int(h), ancho_corte=int(w),
                   indice_original=[p * step for p in pos])
        rows.append(rec)
    return rows


MATULA_TARGET_MM = 0.033   # el mismo vóxel aproximado de la comparación entre estadios (fase 6)
MATULA_LICENSE = {"licencia": "CC0 1.0", "atribucion": "Matula et al. 2021, GigaScience Database (micro-TC del desarrollo "
                                                       "craneal del ratón)", "doi": "10.5524/100862"}
MATULA_STAGE = {"E125": "E12.5", "E135": "E13.5", "E145": "E14.5", "E155": "E15.5", "E165": "E16.5", "E175": "E17.5",
                "E185": "E18.5"}


def matula_specimens(data: Path, out: Path) -> list[dict]:
    """Una máscara manual por estadio, sin imagen (solo se descargaron las máscaras). Submuestreo por paso entero k.

    Comprueba que cada archivo es el que analizó H33 (SHA-256) y que el recuento de vóxeles de máscara a resolución
    completa coincide con el de H33 antes de submuestrear."""
    raw = data / "external/matula2021/raw"
    scan = json.loads((ROOT / "results/h33/scan.json").read_text(encoding="utf-8"))
    recs = []
    for head, stage in MATULA_STAGE.items():
        tar, info = raw / f"{head}_Masks.tar.gz", raw / f"{head}_info.txt"
        digest = sha256(tar)
        s = scan["heads"][head]
        if digest != scan["files"][tar.name]["sha256"]:
            raise ValueError(f"{tar.name}: no es el archivo que analizó H33")
        if not s["contiguous"]:
            raise ValueError(f"{head}: cortes no contiguos")
        vx = h33.read_voxel_mm(info)
        k = max(1, round(MATULA_TARGET_MM / vx))
        nz, (nr, nc) = s["n_slices"], s["slice_shape"]
        lab = np.zeros((-(-nz // k), -(-nr // k), -(-nc // k)), np.uint8)
        native = 0
        for z, a in h33.iter_slices(tar):
            native += int(np.count_nonzero(a))
            i = z - s["first"]
            if i % k == 0:
                lab[i // k] = (a[::k, ::k] > 0).astype(np.uint8)
        if native != s["values"]["1"]:
            raise ValueError(f"{head}: {native} vóxeles de máscara frente a {s['values']['1']} en H33")
        sid = f"matula2021-{head}"
        tissue = ("Condensaciones mesenquimatosas y cartílago de la cápsula nasal" if head in ("E125", "E135")
                  else "Cartílago de la cápsula nasal")
        recs.append({
            "id": sid, "conjunto": "matula2021", "especie": "Mus musculus", "estadio": stage,
            "estadio_nota": "Días embrionarios según el conjunto; un embrión distinto por estadio",
            "modalidad": "Micro-TC con ácido fosfotúngstico (solo la máscara; la imagen no se descargó)",
            "imagen": "no_descargada", "muestra": "especimen",
            "original": [{"archivo": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)} for p in (tar, info)],
            "forma": [nz, nr, nc], "espaciado_mm": [vx, vx, vx],
            "espaciado_origen": f"Archivo {info.name} del conjunto (vóxel isótropo en mm)",
            "ejes": AXIS_NOTE + f" El índice 0 del eje 0 es el corte {s['first']} del archivo.",
            "paso_vista": k, "espaciado_vista_mm": [round(vx * k, 6)] * 3, "ventana": None,
            "etiquetas": [{"valor": 1, "nombre": tissue, "origen": "manual",
                           "nota": "Máscara manual publicada con el conjunto (Matula et al. 2021). Es una sola "
                                   "etiqueta: en E12.5 y E13.5 junta condensaciones mesenquimatosas y cartílago"}],
            "landmarks": None, **MATULA_LICENSE,
            "derivados": label_derivatives(out, sid, lab, k)})
        print(f"  {sid}: paso {k}, vista {lab.shape}", flush=True)
    return recs


LAMA_LICENSE = {"licencia": "CC BY 4.0", "atribucion": "Horner et al. 2021, Development (atlas E14.5 de LAMA, v1.0.0)",
                "doi": "10.5281/zenodo.4559800"}
LAMA_STEP = 2


def lama_specimen(data: Path, out: Path) -> list[dict]:
    """El atlas de etiquetas E14.5 de LAMA: un promedio de población, no un espécimen. Sin escala física (H35, D-1)."""
    import csv
    base = data / "external/lama_e145"
    atlas_p, table_p = base / h35.ATLAS, base / h35.LABEL_TABLE
    arr, spacing, meta = formats.load(atlas_p)
    if meta["unit_known"] or not np.array_equal(arr, np.rint(arr)) or arr.min() < 0 or arr.max() > 255:
        raise ValueError("el atlas no es el que analizó H35 (unidad declarada o etiquetas fuera de 0–255)")
    lab = arr[::LAMA_STEP, ::LAMA_STEP, ::LAMA_STEP].astype(np.uint8)
    shape = list(arr.shape)
    del arr
    with open(table_p, encoding="utf-8", newline="") as fh:
        names = {int(r["label"]): r for r in csv.DictReader(fh)}
    present = sorted(int(v) for v in np.unique(lab) if v > 0)
    sid = "lama-E14_5_atlas_v24_40"
    return [{
        "id": sid, "conjunto": "lama_e145", "especie": "Mus musculus", "estadio": "E14.5",
        "estadio_nota": "Atlas promedio de una población de embriones E14.5; no es un embrión concreto",
        "modalidad": "Atlas de etiquetas 3D (NRRD); no se descargó la imagen promedio",
        "imagen": "no_descargada", "muestra": "atlas_poblacion",
        "original": [{"archivo": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)} for p in (atlas_p, table_p)],
        "forma": shape, "espaciado_mm": None,
        "espaciado_origen": ("La cabecera NRRD no declara el vóxel (direcciones identidad, sin unidades). La descripción "
                             "del registro de Zenodo habla de 14 µm, pero no está en el archivo; por la regla D-1 "
                             "(H35) el visor no da distancias en mm ni mide este atlas"),
        "ejes": AXIS_NOTE, "paso_vista": LAMA_STEP, "espaciado_vista_mm": None, "ventana": None,
        "etiquetas": [{"valor": v, "nombre": names[v]["label_name"].replace("_", " ") if v in names else f"Etiqueta {v}",
                       "origen": "atlas",
                       "nota": "Etiqueta del atlas de población LAMA (nombres de la tabla del conjunto); no es una "
                               "anotación de un espécimen"} for v in present],
        "landmarks": None, **LAMA_LICENSE,
        "derivados": label_derivatives(out, sid, lab, LAMA_STEP)}]


def h36_records(data: Path) -> list[dict]:
    rows = []
    manifest = {r.split(",")[0]: r.split(",") for r in
                (ROOT / "data/manifests/slice2.csv").read_text(encoding="utf-8").splitlines()[1:]}
    for k in range(2, 17):
        ds = f"DS{k:04d}"
        fname = h36.file_name(ds)
        m = manifest[fname]
        p = data / "external/slice2" / fname
        row = h36.embryo_row(ds, h36.read_metadata(p)) if p.exists() else None
        rows.append({"id": f"slice2-{ds}", "conjunto": "slice2", "especie": "Tribolium castaneum",
                     "unidad": "embrión", "doi": m[5], "metadatos": {"archivo": fname, "sha256": m[2]},
                     "sucesos_con_inicio": sorted(row["onset_tp"]) if row else None,
                     "imagen": "no_descargada",
                     "nota": "H36 usó solo los tiempos de inicio de sucesos de esta hoja. Las imágenes del embrión "
                             "están en Zenodo y no se descargaron ni se analizaron"})
    return rows


def datasets_section() -> list[dict]:
    cat = json.loads((ROOT / "portal/catalogo.json").read_text(encoding="utf-8"))["conjuntos"]
    out = []
    for c in cat:
        state, note = VIEWER_STATE[c["id"]]
        out.append({"id": c["id"], "nombre": c["nombre"], "especie": c["especie"], "licencia": c["licencia"],
                    "url": c["url"], "estudios": c["estudios"], "estado_visor": state, "nota": note})
    return out


def build(data: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    print("Qiu 2021…", flush=True)
    specimens = qiu_specimens(data, out)
    print("MusMorph IMPC…", flush=True)
    specimens += musmorph_specimens(data, out)
    print("Matula 2021 (solo etiquetas)…", flush=True)
    specimens += matula_specimens(data, out)
    print("LAMA E14.5 (atlas de población, solo etiquetas)…", flush=True)
    specimens += lama_specimen(data, out)
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             timeout=10).stdout.strip() or None
    except OSError:
        rev = None
    return {
        "version": 1, "generado": date.today().isoformat(),
        "generador": {"script": "scripts/build_bioimagen.py",
                      "blob": git_blob(Path(__file__)), "commit": rev},
        "aviso": ("Derivados de visualización de imágenes animales publicadas. Solo investigación; sin uso clínico. "
                  "Los cortes no se interpolan y las etiquetas no se editan. Matula y LAMA son solo etiquetas: no se muestra "
                  "ninguna imagen en su lugar."),
        "estados": {"publicado": "Derivados disponibles en este visor",
                    "publicado_previo": "Imágenes ya publicadas en otra página del sitio",
                    "restringido": "Existe, pero la licencia o una decisión del autor impide publicarlo",
                    "pendiente": "Descargado; derivados aún no generados",
                    "solo_metadatos": "Solo hay metadatos; no hay imágenes",
                    "no_descargada": "La imagen existe en la fuente externa y no se descargó"},
        "conjuntos": datasets_section(), "especimenes": specimens, "registros_h36": h36_records(data)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "results/bioimagen"))
    ap.add_argument("--manifest", default=str(ROOT / "portal/bioimagen.json"))
    a = ap.parse_args(argv)
    cat = build(Path(a.data), Path(a.out))
    text = json.dumps(cat, ensure_ascii=False, indent=1) + "\n"
    (Path(a.out) / "catalogo.json").write_text(text, encoding="utf-8")
    Path(a.manifest).write_text(text, encoding="utf-8")
    n = sum(len(s["derivados"]) for s in cat["especimenes"])
    size = sum(d["bytes"] for s in cat["especimenes"] for d in s["derivados"])
    print(f"{len(cat['especimenes'])} especímenes, {n} derivados, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
