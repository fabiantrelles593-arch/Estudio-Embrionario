"""Laboratorio web: operaciones del motor real expuestas al navegador (Pyodide) con un registro trazable.

Mandato V11 §5: el portal ejecuta el código de ``geovida``, no una copia en JavaScript. Este módulo **no calcula
nada propio**: valida la entrada, llama a funciones existentes del paquete y empaqueta su salida para dibujarla. Cada
operación devuelve el registro de ``demo_runs.run`` (identificador, huella SHA-256 de la entrada, huella de git de
cada módulo usado, parámetros, resultado, estado, errores, tiempo) y una vista con lo necesario para dibujar.

Se ejecuta igual en CPython y en Pyodide; ``tests/test_weblab.py`` comprueba la salida y la paridad de la huella.

Entradas admitidas (comprobadas, no supuestas):

* fantomas sintéticos con verdad analítica (``phantoms``, ``twod``) renderizados con ``imaging``/``twod``;
* máscaras 2D en PNG o JPEG (``Pillow``), con la escala en mm/píxel declarada por quien la sube;
* volúmenes 3D ``.npy`` (con el vóxel declarado), ``.nrrd`` y ``.mha`` (``formats``; si la cabecera no declara
  unidades, hay que declararlas);
* tablas CSV de series temporales (``series``).

Límites: no se aceptan imágenes clínicas identificables (el archivo no sale del navegador, pero el portal pide no
cargar datos de pacientes); la red de H27 (PyTorch) no está en Pyodide; nada de esto es diagnóstico.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np

from . import demo_runs

# Módulos que el navegador necesita (cierre de importaciones de este archivo; tests/test_weblab.py lo comprueba).
BROWSER_MODULES = ("__init__", "agreement", "analysis", "anatomy", "budget", "certificate", "certsweep", "demo_runs",
                   "domain", "experiment", "formats", "imaging", "maskqc", "measure", "morphogen", "phantoms", "profile", "provenance",
                   "report", "scaleaxis", "segment", "series", "topology", "topomargin", "traj4d", "twod", "weblab")
BROWSER_DATA = ("frozen/h9_frozen.json",)
PYODIDE_VERSION = "314.0.8"     # la versión probada en docs/portal/PRUEBA_PYODIDE.md
PYODIDE_PACKAGES = ("numpy", "scipy", "scikit-image", "pandas", "pillow")

MAX_VOXELS = 160 ** 3          # límite de memoria y tiempo en un navegador
MAX_PIXELS = 2048 * 2048
MAX_PROFILE_VOXELS = 16 * 2 ** 20   # 3d.perfil: máscaras de 1 bit por estructura (el mayor volumen de Qiu, 13,2 M)
SYNTHETIC = "Fantoma sintético con verdad analítica, generado en esta ejecución (no es un dato biológico)"
NOT_CLINICAL = "Investigación y educación. No es un dispositivo médico ni una medida diagnóstica."


class InputError(ValueError):
    """La entrada no cumple lo que la operación necesita; el mensaje dice qué falta."""


# --- utilidades de entrada y vista ---------------------------------------------------------------------------

def _sha(data) -> str:
    if isinstance(data, np.ndarray):
        data = np.ascontiguousarray(data).tobytes()
    return hashlib.sha256(data).hexdigest()


def _pos(params: dict, key: str, label: str) -> float:
    try:
        v = float(params.get(key))
    except (TypeError, ValueError):
        raise InputError(f"falta {label}") from None
    if not (math.isfinite(v) and v > 0):
        raise InputError(f"{label} debe ser un número positivo")
    return v


def _u8(img: np.ndarray, lo=None, hi=None) -> dict:
    """Imagen 2D a uint8 (para dibujar), en base64, con su forma."""
    import base64
    a = np.asarray(img, dtype=np.float64)
    lo = float(np.nanmin(a)) if lo is None else lo
    hi = float(np.nanmax(a)) if hi is None else hi
    q = np.clip((a - lo) / (hi - lo) * 255 if hi > lo else a * 0, 0, 255).astype(np.uint8)
    return {"h": int(q.shape[0]), "w": int(q.shape[1]), "b64": base64.b64encode(q.tobytes()).decode()}


def _mesh(mask: np.ndarray, spacing, max_faces: int = 7000) -> dict:
    v, f, step = demo_runs.surface_mesh(mask, spacing, max_faces=max_faces)
    return {"verts": [round(float(x), 5) for x in np.asarray(v).ravel()], "faces": [int(x) for x in np.asarray(f).ravel()],
            "caras": int(len(f)), "paso": int(step), "uso": "solo para verla; las medidas usan la máscara"}


def _mid_slices(vol: np.ndarray, mask: np.ndarray) -> dict:
    c = [int(round(x)) for x in np.argwhere(mask).mean(axis=0)] if mask.any() else [s // 2 for s in mask.shape]
    lo, hi = float(np.min(vol)), float(np.max(vol))
    out = {}
    for name, ax in (("axial", 2), ("coronal", 1), ("sagital", 0)):
        out[name] = {"imagen": _u8(np.take(vol, c[ax], axis=ax), lo, hi), "mascara": _u8(np.take(mask, c[ax], axis=ax), 0, 1)}
    out["centro_ijk"] = c
    return out


def _truth3d(truth) -> dict:
    return {"volumen": truth.volume, "superficie": truth.surface_area, "betti": list(truth.betti), "chi": truth.chi,
            "t_solido": truth.t_solid, "t_vacio": None if math.isinf(truth.t_void) else truth.t_void}


def _phantom_volume(p: dict):
    from .imaging import IMAGING_PROFILES, SHIFTED_PROFILES, ImagingSpec, render
    from .phantoms import EXTRA_NAMES, H21_NAMES, NEW_NAMES, PHANTOM_NAMES, make_phantom

    name = p.get("forma", "ball")
    if name not in PHANTOM_NAMES + EXTRA_NAMES + NEW_NAMES + H21_NAMES:
        raise InputError(f"forma desconocida: {name!r}")
    t = _pos(p, "t", "el grosor t")
    t_over_h = _pos(p, "t_sobre_h", "la resolución t/h")
    if t_over_h > 16:
        raise InputError("t/h > 16 genera un volumen demasiado grande para el navegador")
    profile = p.get("perfil", "realistic")
    profiles = {**IMAGING_PROFILES, **SHIFTED_PROFILES}
    if profile not in profiles:
        raise InputError(f"perfil desconocido: {profile!r}; opciones: {sorted(profiles)}")
    seed = int(p.get("semilla", 1))
    ph = make_phantom(name, t)
    spec = ImagingSpec(h_xy=t / t_over_h, **profiles[profile])
    r = render(ph, spec, np.random.default_rng(seed))
    if r.image.size > MAX_VOXELS:
        raise InputError(f"el volumen tendría {r.image.size} vóxeles; el máximo en el navegador es {MAX_VOXELS}")
    desc = {"origen": SYNTHETIC, "forma": name, "t": t, "t_sobre_h": t_over_h, "perfil": profile, "semilla": seed,
            "renderizado": "geovida.imaging.render (rotación y desplazamiento aleatorios, PSF y ruido del perfil)"}
    return ph, r, desc


def _load_volume(data: bytes, filename: str, p: dict):
    """Volumen subido: ``.npy`` con vóxel declarado, o ``.nrrd`` / ``.mha`` leídos por ``formats``."""
    from . import formats

    ext = Path(filename or "").suffix.lower()
    if len(data) > 64 * 2 ** 20:
        raise InputError("archivo de más de 64 MiB")
    if ext == ".npy":
        try:
            vol = np.load(io.BytesIO(data), allow_pickle=False)
        except Exception as e:  # noqa: BLE001
            raise InputError(f"no es un .npy válido: {e}") from None
        spacing = [_pos(p, k, f"el vóxel {k[-1]} en mm") for k in ("vox_x", "vox_y", "vox_z")]
        units = "declaradas por quien sube el archivo (mm)"
    elif ext in (".nrrd", ".mha"):
        import os
        import tempfile
        d = tempfile.mkdtemp()
        path = os.path.join(d, "entrada" + ext)
        with open(path, "wb") as f:
            f.write(data)
        try:
            vol, spacing, meta = formats.load(path)
        except Exception as e:  # noqa: BLE001
            raise InputError(f"no se pudo leer el archivo: {e}") from None
        if not meta.get("unit_known"):
            if not p.get("unidades_mm_declaradas"):
                raise InputError("la cabecera no declara unidades: confirme que el vóxel está en mm según la fuente")
            units = "la cabecera no las declara; quien sube el archivo declara mm"
        else:
            units = "declaradas en la cabecera"
        spacing = list(spacing)
    else:
        raise InputError("formato no admitido aquí: use .npy, .nrrd o .mha (NIfTI y MINC solo en la versión local)")
    vol = np.asarray(vol)
    if vol.ndim != 3:
        raise InputError(f"se espera un volumen 3D; tiene {vol.ndim} dimensiones")
    if vol.size > MAX_VOXELS:
        raise InputError(f"{vol.size} vóxeles; el máximo en el navegador es {MAX_VOXELS}")
    if not np.isfinite(vol.astype(np.float64)).all():
        raise InputError("el volumen tiene valores no finitos")
    return vol, [float(s) for s in spacing], {"archivo": "subido por el usuario (no se guarda el nombre)",
                                              "sha256": _sha(data), "formato": ext, "forma": list(vol.shape),
                                              "unidades": units}


def _png_mask(data: bytes, p: dict):
    from PIL import Image

    if len(data) > 16 * 2 ** 20:
        raise InputError("imagen de más de 16 MiB")
    try:
        img = np.asarray(Image.open(io.BytesIO(data)).convert("L"))
    except Exception as e:  # noqa: BLE001
        raise InputError(f"no es una imagen PNG o JPEG legible: {e}") from None
    if img.size > MAX_PIXELS:
        raise InputError("imagen de más de 2048 × 2048 píxeles")
    thr = float(p.get("umbral", 127))
    mask = img > thr
    if p.get("invertir"):
        mask = ~mask
    if not mask.any():
        raise InputError("la máscara está vacía con ese umbral")
    return img, mask, thr


# --- operaciones ---------------------------------------------------------------------------------------------

def op_2d_phantom(p: dict, data=None, filename=None):
    """Fantoma 2D con verdad exacta → imagen tipo ecografía → segmentador preregistrado → medidas y errores."""
    from .twod import PHANTOMS_2D, PROFILES_2D, SEGMENTERS_2D, make_phantom2d, measure_mask_2d, relative_errors_2d, \
        render2d, segment2d, spec2d_for

    name, profile, seg = p.get("forma", "ellipse"), p.get("perfil", "us_compound"), p.get("segmentador", "smoothed_otsu")
    if name not in PHANTOMS_2D or profile not in PROFILES_2D or seg not in SEGMENTERS_2D:
        raise InputError("forma, perfil o segmentador fuera de las opciones de geovida.twod")
    t, t_over_h, seed = _pos(p, "t", "el grosor t"), _pos(p, "t_sobre_h", "la resolución t/h"), int(p.get("semilla", 1))
    if t_over_h > 60:
        raise InputError("t/h > 60 genera una imagen demasiado grande")
    ph = make_phantom2d(name, t)
    r = render2d(ph, spec2d_for(t_over_h, profile, t), np.random.default_rng(seed))
    inputs = {"origen": SYNTHETIC, "forma": name, "t": t, "t_sobre_h": t_over_h, "perfil": profile, "semilla": seed,
              "sha256": _sha(r.image)}
    params = {"segmentador": seg, "medidas": "twod.measure_mask_2d", "errores": "twod.relative_errors_2d"}
    view = {}

    def go():
        mask = segment2d(seg, r.image, r.spacing)
        meas = measure_mask_2d(mask, r.spacing)
        err = relative_errors_2d(meas, ph.truth)
        tr = ph.truth
        view.update(imagen=_u8(r.image), mascara=_u8(mask, 0, 1), referencia=_u8(r.coverage >= 0.5, 0, 1))
        return {"pixel": r.spacing, "forma_px": list(r.image.shape), "medidas": meas, "errores_relativos": err,
                "verdad": {k: getattr(tr, k) for k in tr.__dataclass_fields__}}, {}

    rec, _ = demo_runs.run("weblab.2d.fantoma", inputs, params, ("twod", "weblab", "demo_runs"), go)
    return rec, view


def op_2d_mask(p: dict, data: bytes, filename=None):
    """Máscara 2D subida → morfometría (``demo_runs.morphometry_2d``) con la escala declarada."""
    if not data:
        raise InputError("falta la imagen de la máscara")
    pixel_mm = _pos(p, "pixel_mm", "la escala en mm por píxel (el motor no la inventa)")
    img, mask, thr = _png_mask(data, p)
    inputs = {"archivo": "subido por el usuario (no se guarda el nombre)", "sha256": _sha(data), "pixel_mm": pixel_mm,
              "sha256_pixeles": _sha(img), "forma_px": list(img.shape)}
    params = {"umbral": thr, "invertir": bool(p.get("invertir")), "medidas": "demo_runs.morphometry_2d (componente mayor)"}
    view = {"imagen": _u8(img, 0, 255), "mascara": _u8(mask, 0, 1)}
    rec, _ = demo_runs.run("weblab.2d.mascara", inputs, params, ("demo_runs", "twod", "weblab"),
                           lambda: (demo_runs.morphometry_2d(mask, pixel_mm), {}))
    return rec, view


ORIGINS = {"manual": "segmentación manual publicada con el conjunto",
           "propagada": "etiqueta propagada desde un atlas por registro (no es una anotación experta de este espécimen)"}


def op_2d_slice(p: dict, data: bytes, filename=None):
    """Una etiqueta de un corte real del visor de bioimágenes → ``twod.measure_mask_2d`` y ``morphometry_2d``.

    La entrada es la tira PNG de etiquetas publicada (``scripts/build_bioimagen.py``), que se comprueba contra su
    SHA-256. La escala viene de la ficha; si el píxel no es cuadrado se rechaza, porque las medidas 2D del motor
    suponen píxeles isótropos. Es una medida de un corte, no un volumen ni una medida anatómica validada.
    """
    if not data:
        raise InputError("falta la tira de etiquetas")
    expected = str(p.get("sha256_tira", ""))
    if _sha(data) != expected:
        raise InputError("la tira no coincide con la huella SHA-256 de la ficha")
    py, px = _pos(p, "pixel_mm_filas", "el espaciado de las filas"), _pos(p, "pixel_mm_columnas", "el de las columnas")
    if not math.isclose(py, px, rel_tol=1e-6):
        raise InputError("píxel no cuadrado: las medidas 2D del motor suponen el mismo espaciado en los dos ejes")
    origin = p.get("origen_etiqueta")
    if origin not in ORIGINS:
        raise InputError("falta el origen de la etiqueta (manual o propagada)")
    from PIL import Image

    try:
        strip = np.asarray(Image.open(io.BytesIO(data)))
    except Exception as e:  # noqa: BLE001
        raise InputError(f"no es un PNG legible: {e}") from None
    if strip.ndim != 2 or strip.dtype != np.uint8:
        raise InputError("la tira de etiquetas debe ser un PNG de un canal de 8 bits")
    h, w, row0, label = int(p.get("alto", 0)), int(p.get("ancho", 0)), int(p.get("fila0", -1)), int(p.get("etiqueta", 0))
    if w != strip.shape[1] or h <= 0 or row0 < 0 or row0 + h > strip.shape[0] or row0 % h:
        raise InputError("el corte pedido no está dentro de la tira")
    if not 1 <= label <= 255:
        raise InputError("la etiqueta debe ser un entero entre 1 y 255")
    cut = strip[row0:row0 + h]
    mask = cut == label
    if not mask.any():
        raise InputError(f"la etiqueta {label} no aparece en este corte")
    from .twod import measure_mask_2d

    inputs = {"origen": ORIGINS[origin], "especimen": str(p.get("especimen", "")), "eje": int(p.get("eje", -1)),
              "indice_original": int(p.get("indice_original", -1)), "etiqueta": label, "sha256": expected,
              "sha256_pixeles": _sha(strip), "sha256_corte": _sha(cut), "forma_px": [h, w], "pixel_mm": px}
    params = {"medidas": "twod.measure_mask_2d (máscara completa) y demo_runs.morphometry_2d (componente mayor)",
              "alcance": "Medida de un corte 2D de la máscara; no es un volumen ni una medida anatómica validada"}

    def go():
        full = measure_mask_2d(mask, px)
        full["chi_8"] = full["b0"] - full["b1"]      # característica de Euler en 2D
        full["chi_4"] = full["b0_4"] - full["b1_4"]
        return {"n_pixeles": int(mask.sum()), "mascara_completa": full,
                "componente_mayor": demo_runs.morphometry_2d(mask, px),
                "topologia_depende_de_la_conectividad": (full["b0"], full["b1"]) != (full["b0_4"], full["b1_4"])}, {}

    rec, _ = demo_runs.run("weblab.2d.corte", inputs, params, ("twod", "demo_runs", "weblab"), go)
    return rec, {}


COMPARE_SEGMENTERS = ("otsu", "smoothed_otsu")   # los preregistrados de H1 que no conocen el contraste (global sí)


def _strip(data: bytes, what: str) -> np.ndarray:
    from PIL import Image

    try:
        a = np.asarray(Image.open(io.BytesIO(data)))
    except Exception as e:  # noqa: BLE001
        raise InputError(f"la tira de {what} no es un PNG legible: {e}") from None
    if a.ndim != 2 or a.dtype != np.uint8:
        raise InputError(f"la tira de {what} debe ser un PNG de un canal de 8 bits")
    return a


def op_2d_compare(p: dict, data: bytes, filename=None):
    """Laboratorio 3 del visor: umbral automático del motor frente a la segmentación manual publicada, en un corte.

    ``data`` son las dos tiras publicadas una tras otra (imagen y etiquetas; ``bytes_imagen`` dice dónde se corta), y
    cada una se comprueba contra su SHA-256. Solo se compara con una referencia **manual** publicada con el conjunto:
    una etiqueta propagada desde un atlas no es una referencia adecuada. El segmentador es uno de los preregistrados
    (``segment.segment``) aplicado al derivado de 8 bits con ventana, no a las intensidades originales; las métricas
    son las de ``agreement.compare_masks`` con la máscara manual como referencia.
    """
    if not data:
        raise InputError("faltan las tiras de imagen y de etiquetas")
    n = int(p.get("bytes_imagen", -1))
    if not 0 < n < len(data):
        raise InputError("bytes_imagen no separa las dos tiras")
    raw_img, raw_lab = data[:n], data[n:]
    if _sha(raw_img) != str(p.get("sha256_imagen", "")):
        raise InputError("la tira de imagen no coincide con la huella SHA-256 de la ficha")
    if _sha(raw_lab) != str(p.get("sha256_tira", "")):
        raise InputError("la tira de etiquetas no coincide con la huella SHA-256 de la ficha")
    if p.get("origen_etiqueta") != "manual":
        raise InputError("solo se compara con una segmentación manual publicada con el conjunto; esta etiqueta es "
                         f"«{p.get('origen_etiqueta')}» y no es una referencia adecuada")
    seg = p.get("segmentador", "otsu")
    if seg not in COMPARE_SEGMENTERS:
        raise InputError(f"segmentador fuera de {COMPARE_SEGMENTERS}")
    py, px = _pos(p, "pixel_mm_filas", "el espaciado de las filas"), _pos(p, "pixel_mm_columnas", "el de las columnas")
    if not math.isclose(py, px, rel_tol=1e-6):
        raise InputError("píxel no cuadrado: las distancias de superficie se calculan aquí con píxel isótropo")
    img, lab = _strip(raw_img, "imagen"), _strip(raw_lab, "etiquetas")
    if img.shape != lab.shape:
        raise InputError(f"las tiras tienen formas distintas: {img.shape} y {lab.shape}")
    h, w, row0 = int(p.get("alto", 0)), int(p.get("ancho", 0)), int(p.get("fila0", -1))
    if w != img.shape[1] or h <= 0 or row0 < 0 or row0 + h > img.shape[0] or row0 % h:
        raise InputError("el corte pedido no está dentro de la tira")
    ref_values = sorted({int(v) for v in p.get("referencia", [])})
    if not ref_values or not all(1 <= v <= 255 for v in ref_values):
        raise InputError("la referencia debe ser una lista de etiquetas entre 1 y 255")
    cut, cut_lab = img[row0:row0 + h], lab[row0:row0 + h]
    ref = np.isin(cut_lab, ref_values)
    if not ref.any():
        raise InputError("la referencia está vacía en este corte")
    from .agreement import compare_masks
    from .segment import segment

    inputs = {"origen": ORIGINS["manual"], "especimen": str(p.get("especimen", "")), "eje": int(p.get("eje", -1)),
              "indice_original": int(p.get("indice_original", -1)), "referencia": ref_values,
              "sha256_imagen": _sha(raw_img), "sha256": _sha(raw_lab), "sha256_pixeles": _sha(np.stack([img, lab])),
              "sha256_corte": _sha(np.stack([cut, cut_lab])), "forma_px": [h, w], "pixel_mm": px}
    params = {"segmentador": f"segment.segment({seg!r}) sobre el derivado de 8 bits / 255",
              "metricas": "agreement.compare_masks (b = referencia manual)",
              "alcance": ("Acuerdo de un umbral automático con la segmentación manual en un corte 2D. El umbral no es "
                          "un modelo entrenado ni una anotación; no es una medida anatómica validada")}
    view = {}

    def go():
        auto = segment(seg, cut.astype(np.float64) / 255.0, (px, px))
        m = compare_masks(auto, ref, spacing=(px, px))
        tp = int(np.logical_and(auto, ref).sum())
        view["automatica"] = _u8(auto, 0, 1)
        return {"metricas": m, "pixeles": {"coinciden": tp, "solo_automatica": int(auto.sum()) - tp,
                                           "solo_referencia": int(ref.sum()) - tp},
                "unidades": {"size_a": "mm²", "size_b": "mm²", "hd95_pooled": "mm", "hd95_max": "mm", "assd": "mm",
                             "msd_mean_of_means": "mm", "dice": "1", "iou": "1", "size_diff_rel": "1"}}, {}

    rec, _ = demo_runs.run("weblab.2d.comparar", inputs, params, ("agreement", "segment", "measure", "weblab"), go)
    return rec, view


# Origen de cada máscara subida a 2d.acuerdo. Lo declara quien sube los archivos; el motor no puede comprobarlo.
MASK_ORIGINS = {"manual": "segmentación manual (declarada por quien sube el archivo)",
                "automatica": "segmentación automática o salida de un modelo (no es una anotación experta)",
                "desconocido": "origen no declarado"}


def op_2d_agreement(p: dict, data: bytes, filename=None):
    """Acuerdo entre dos máscaras 2D subidas → ``agreement.compare_masks`` (Dice, IoU, HD95, ASSD).

    ``data`` son los dos archivos seguidos, la máscara A (medida) y la B (referencia); ``bytes_a`` dice dónde se
    cortan, igual que en ``2d.comparar``. Cada imagen se binariza con el mismo umbral que ``2d.mascara``. La escala
    en mm por píxel la declara quien sube los archivos (píxel cuadrado): sin ella no se calcula nada, porque las
    distancias de superficie la necesitan. El origen de cada máscara también es declarado: si la referencia no es una
    anotación manual, el resultado es acuerdo entre dos segmentaciones, no exactitud de ninguna de ellas.
    """
    if not data:
        raise InputError("faltan las dos máscaras")
    n = int(p.get("bytes_a", -1))
    if not 0 < n < len(data):
        raise InputError("bytes_a no separa las dos máscaras (hacen falta los dos archivos)")
    pixel_mm = _pos(p, "pixel_mm", "la escala en mm por píxel (el motor no la inventa)")
    orig_a, orig_b = p.get("origen_a", "desconocido"), p.get("origen_b", "desconocido")
    if orig_a not in MASK_ORIGINS or orig_b not in MASK_ORIGINS:
        raise InputError(f"el origen de cada máscara debe ser uno de {tuple(MASK_ORIGINS)}")
    raw_a, raw_b = data[:n], data[n:]
    img_a, a, thr = _png_mask(raw_a, p)
    img_b, b, _ = _png_mask(raw_b, p)
    if a.shape != b.shape:
        raise InputError(f"las máscaras tienen tamaños distintos: {a.shape} y {b.shape} píxeles; el motor no las "
                         "remuestrea ni las alinea")
    from .agreement import compare_masks

    inputs = {"archivos": "subidos por el usuario (no se guardan los nombres)", "sha256_a": _sha(raw_a),
              "sha256_b": _sha(raw_b), "sha256": _sha(data), "sha256_pixeles": _sha(np.stack([img_a, img_b])),
              "forma_px": list(a.shape), "pixel_mm": pixel_mm,
              "origen_a": MASK_ORIGINS[orig_a], "origen_b": MASK_ORIGINS[orig_b]}
    scope = ("Acuerdo entre dos máscaras 2D: A es la medida y B la referencia. "
             + ("La referencia se declara manual, pero el motor no lo comprueba; el acuerdo no es exactitud."
                if orig_b == "manual" else
                "La referencia no se declara manual: el resultado es acuerdo entre dos segmentaciones, no la "
                "exactitud de ninguna."))
    params = {"umbral": thr, "invertir": bool(p.get("invertir")),
              "metricas": "agreement.compare_masks (a = máscara A, b = máscara B de referencia)", "alcance": scope}
    view = {"imagen": _u8(img_b, 0, 255), "referencia": _u8(b, 0, 1), "medida": _u8(a, 0, 1)}

    def go():
        m = compare_masks(a, b, spacing=(pixel_mm, pixel_mm))
        tp = int(np.logical_and(a, b).sum())
        return {"metricas": m, "pixeles": {"coinciden": tp, "solo_a": int(a.sum()) - tp, "solo_b": int(b.sum()) - tp},
                "unidades": {"size_a": "mm²", "size_b": "mm²", "hd95_pooled": "mm", "hd95_max": "mm", "assd": "mm",
                             "msd_mean_of_means": "mm", "dice": "1", "iou": "1", "size_diff_rel": "1"}}, {}

    rec, _ = demo_runs.run("weblab.2d.acuerdo", inputs, params, ("agreement", "weblab", "demo_runs"), go)
    return rec, view


PROFILE_ORIGINS = {"manual": "manual", "propagada": "propagada_por_registro"}


def op_3d_profile(p: dict, data: bytes, filename=None):
    """Laboratorios 1 y 2 del visor: perfil morfo-topológico 3D de un espécimen real (GEOVIDA-TRACE, propuesta D).

    La entrada es el volumen completo publicado como tira PNG de bits (``scripts/build_bioimagen.py``), comprobado
    contra su SHA-256. Cada estructura es un bit. Por estructura se hace lo mismo que ``scripts/build_qiu_profiles.py``:
    ``maskqc.topology_qc`` (Betti con las dos adyacencias) y ``scaleaxis.mask_scale_profile`` (s = 1, 2, 4); después
    ``profile.build_profile`` decide qué medida es fiable con la regla fijada (τ = 10 %).
    """
    from PIL import Image

    if not data:
        raise InputError("falta el volumen de etiquetas")
    if _sha(data) != str(p.get("sha256_tira", "")):
        raise InputError("el volumen no coincide con la huella SHA-256 de la ficha")
    origin = PROFILE_ORIGINS.get(str(p.get("origen_etiqueta")))
    if origin is None:
        raise InputError("falta el origen de las etiquetas (manual o propagada)")
    shape = [int(x) for x in p.get("forma", [])]
    if len(shape) != 3 or min(shape) < 2:
        raise InputError("la forma del volumen debe tener tres ejes de al menos 2 vóxeles")
    if math.prod(shape) > MAX_PROFILE_VOXELS:
        raise InputError(f"{math.prod(shape)} vóxeles; el máximo en el navegador es {MAX_PROFILE_VOXELS}")
    vox = p.get("voxel_mm")
    if not isinstance(vox, list) or len(vox) != 3:
        raise InputError("falta el vóxel en mm de los tres ejes (el motor no lo inventa)")
    spacing = [_pos({"v": v}, "v", "el vóxel") for v in vox]
    structs = p.get("estructuras") or []
    if not structs:
        raise InputError("no se pidió ninguna estructura")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as e:  # noqa: BLE001
        raise InputError(f"no es un PNG legible: {e}") from None
    a = np.asarray(img)
    if a.ndim != 2 or a.dtype != np.uint8 or a.shape != (shape[0] * shape[1], shape[2]):
        raise InputError(f"la tira no tiene la forma declarada ({shape[0] * shape[1]} × {shape[2]}, 8 bits)")
    vol = a.reshape(shape)
    from . import anatomy, maskqc, profile, scaleaxis

    masks = {}
    for s in structs:
        sid, bit = str(s.get("id")), int(s.get("bit", 0))
        if sid not in anatomy.BY_ID:
            raise InputError(f"estructura fuera del catálogo anatómico: {sid}")
        if bit not in (1, 2, 4, 8, 16, 32, 64, 128):
            raise InputError("cada estructura es un bit: 1, 2, 4… 128")
        masks[sid] = (vol & bit) > 0
    inputs = {"origen": ORIGINS["manual" if origin == "manual" else "propagada"], "especimen": str(p.get("especimen", "")),
              "sha256": _sha(data), "sha256_pixeles": _sha(a), "forma": shape, "voxel_mm": spacing,
              "estructuras": {sid: int(m.sum()) for sid, m in masks.items()}}
    params = {"tau": profile.DEFAULT_TAU, "escalas": [1, 2, 4],
              "procedimiento": ("maskqc.topology_qc + scaleaxis.mask_scale_profile por estructura → "
                                "profile.build_profile (como scripts/build_qiu_profiles.py)"),
              "alcance": ("Perfil descriptivo de un espécimen; cada estadio es un embrión distinto. No es una medida "
                          "anatómica validada ni un diagnóstico")}

    def go():
        per = {}
        for sid, m in masks.items():
            if not m.any():
                raise ValueError(f"la estructura {sid} está vacía en este volumen")
            per[sid] = {"maskqc": maskqc.topology_qc(m), "escala": scaleaxis.mask_scale_profile(m, spacing)}
        prof = profile.build_profile(str(p.get("especimen", "")), str(p.get("especie", "")), str(p.get("estadio", "")),
                                     per, modality=str(p.get("modalidad_perfil", "desconocida")), label_origin=origin)
        return {"perfil": prof, "escala": {sid: v["escala"]["niveles"] for sid, v in per.items()},
                "adyacencia": {sid: {k: v["maskqc"][k] for k in ("betti_26_6", "betti_6_26", "estable_en_adyacencia",
                                                                 "componentes_26", "voxeles")}
                               for sid, v in per.items()},
                "unidades": {"volumen_mm3": "mm³", "superficie_mm2": "mm²", "deriva": "|ln(M_s / M_1)|"}}, {}

    rec, _ = demo_runs.run("weblab.3d.perfil", inputs, params,
                           ("anatomy", "maskqc", "profile", "scaleaxis", "topology", "measure", "weblab"), go)
    return rec, {}


def op_3d_phantom(p: dict, data=None, filename=None):
    """Fantoma 3D → imagen → segmentador → ``measure.measure_mask`` y errores frente a la verdad."""
    from .measure import measure_mask, relative_errors
    from .segment import SEGMENTERS, segment

    seg = p.get("segmentador", "otsu")
    if seg not in SEGMENTERS:
        raise InputError(f"segmentador desconocido: {seg!r}")
    ph, r, desc = _phantom_volume(p)
    inputs = {**desc, "sha256": _sha(r.image), "forma_vox": list(r.image.shape), "voxel": list(r.spacing)}
    params = {"segmentador": seg, "medidas": "measure.measure_mask (volumen, marching cubes, SDF, Betti 26/6 y 6/26)"}
    view = {}

    def go():
        mask = segment(seg, r.image, r.spacing)
        meas = measure_mask(mask, r.spacing)
        res = {"medidas": meas, "verdad": _truth3d(ph.truth), "errores_relativos": relative_errors(meas, ph.truth)}
        if mask.any():
            view.update(malla=_mesh(mask, r.spacing), cortes=_mid_slices(r.image, mask))
        return res, {}

    rec, _ = demo_runs.run("weblab.3d.fantoma", inputs, params, ("phantoms", "imaging", "segment", "measure", "topology",
                                                                 "weblab", "demo_runs"), go)
    return rec, view


def op_3d_mask(p: dict, data: bytes, filename: str):
    """Máscara 3D subida (``> 0`` o una etiqueta) → ``measure.measure_mask``."""
    from .measure import measure_mask

    if not data:
        raise InputError("falta el archivo del volumen")
    vol, spacing, desc = _load_volume(data, filename, p)
    label = p.get("etiqueta")
    label = None if label in (None, "") else int(label)
    mask = (vol == label) if label is not None else (vol > 0)
    if not mask.any():
        raise InputError("la máscara está vacía")
    params = {"etiqueta": label if label is not None else "> 0", "voxel_mm": spacing,
              "medidas": "measure.measure_mask (volumen, marching cubes, SDF, Betti 26/6 y 6/26)"}
    view = {}

    def go():
        meas = measure_mask(mask, spacing)
        view.update(malla=_mesh(mask, spacing), cortes=_mid_slices(mask.astype(np.float32), mask))
        return {"medidas": meas, "n_voxeles": int(mask.sum())}, {}

    rec, _ = demo_runs.run("weblab.3d.mascara", desc, params, ("formats", "measure", "topology", "weblab", "demo_runs"), go)
    return rec, view


VOLUME_FORMATS = (".npy", ".nrrd", ".mha")


def op_3d_agreement(p: dict, data: bytes, filename=None):
    """Acuerdo entre dos máscaras 3D subidas → ``agreement.compare_masks`` (Dice, IoU, HD95, ASSD en mm).

    ``data`` son los dos archivos seguidos, A (medida) y B (referencia); ``bytes_a`` dice dónde se cortan y
    ``formato_a`` / ``formato_b`` la extensión de cada uno. Cada volumen se lee con ``_load_volume`` (igual que
    ``3d.mascara``): sin vóxel en mm declarado o en la cabecera, el motor se niega. Las dos rejillas tienen que ser la
    misma (forma y vóxel): el motor no las remuestrea ni las registra. El origen de cada máscara lo declara quien sube
    los archivos; si la referencia no es manual, el resultado es acuerdo entre dos segmentaciones, no exactitud.
    """
    if not data:
        raise InputError("faltan los dos volúmenes")
    n = int(p.get("bytes_a", -1))
    if not 0 < n < len(data):
        raise InputError("bytes_a no separa los dos volúmenes (hacen falta los dos archivos)")
    fmt_a, fmt_b = str(p.get("formato_a", "")).lower(), str(p.get("formato_b", "")).lower()
    if fmt_a not in VOLUME_FORMATS or fmt_b not in VOLUME_FORMATS:
        raise InputError(f"el formato de cada volumen debe ser uno de {VOLUME_FORMATS}")
    orig_a, orig_b = p.get("origen_a", "desconocido"), p.get("origen_b", "desconocido")
    if orig_a not in MASK_ORIGINS or orig_b not in MASK_ORIGINS:
        raise InputError(f"el origen de cada máscara debe ser uno de {tuple(MASK_ORIGINS)}")
    raw_a, raw_b = data[:n], data[n:]
    vol_a, sp_a, desc_a = _load_volume(raw_a, "a" + fmt_a, p)
    vol_b, sp_b, desc_b = _load_volume(raw_b, "b" + fmt_b, p)
    if vol_a.shape != vol_b.shape:
        raise InputError(f"los volúmenes tienen formas distintas: {vol_a.shape} y {vol_b.shape} vóxeles; el motor no "
                         "los remuestrea ni los registra")
    if not all(math.isclose(x, y, rel_tol=1e-6) for x, y in zip(sp_a, sp_b)):
        raise InputError(f"los volúmenes tienen vóxeles distintos: {sp_a} y {sp_b} mm; el motor no los remuestrea")
    label = p.get("etiqueta")
    label = None if label in (None, "") else int(label)
    a = (vol_a == label) if label is not None else (vol_a > 0)
    b = (vol_b == label) if label is not None else (vol_b > 0)
    if not a.any() or not b.any():
        raise InputError("la máscara " + ("A" if not a.any() else "B") + " está vacía")
    from .agreement import compare_masks

    inputs = {"archivos": "subidos por el usuario (no se guardan los nombres)", "sha256_a": desc_a["sha256"],
              "sha256_b": desc_b["sha256"], "sha256": _sha(data), "formatos": [fmt_a, fmt_b],
              "forma_vox": list(a.shape), "voxel_mm": sp_a, "unidades": [desc_a["unidades"], desc_b["unidades"]],
              "origen_a": MASK_ORIGINS[orig_a], "origen_b": MASK_ORIGINS[orig_b]}
    scope = ("Acuerdo entre dos máscaras 3D sobre la misma rejilla: A es la medida y B la referencia. "
             + ("La referencia se declara manual, pero el motor no lo comprueba; el acuerdo no es exactitud."
                if orig_b == "manual" else
                "La referencia no se declara manual: el resultado es acuerdo entre dos segmentaciones, no la "
                "exactitud de ninguna."))
    params = {"etiqueta": label if label is not None else "> 0", "metricas":
              "agreement.compare_masks (a = máscara A, b = máscara B de referencia)", "alcance": scope}
    both = a | b
    c = [int(round(x)) for x in np.argwhere(both).mean(axis=0)]
    view = {"cortes_acuerdo": {name: {"referencia": _u8(np.take(b, c[ax], axis=ax), 0, 1),
                                      "medida": _u8(np.take(a, c[ax], axis=ax), 0, 1)}
                               for name, ax in (("axial", 2), ("coronal", 1), ("sagital", 0))}}
    view["cortes_acuerdo"]["centro_ijk"] = c

    def go():
        m = compare_masks(a, b, spacing=tuple(sp_a))
        tp = int(np.logical_and(a, b).sum())
        return {"metricas": m, "voxeles": {"coinciden": tp, "solo_a": int(a.sum()) - tp, "solo_b": int(b.sum()) - tp},
                "unidades": {"size_a": "mm³", "size_b": "mm³", "hd95_pooled": "mm", "hd95_max": "mm", "assd": "mm",
                             "msd_mean_of_means": "mm", "dice": "1", "iou": "1", "size_diff_rel": "1"}}, {}

    rec, _ = demo_runs.run("weblab.3d.acuerdo", inputs, params, ("agreement", "formats", "weblab", "demo_runs"), go)
    return rec, view


def _certify(image, spacing, p, inputs, module):
    from . import certificate

    seg, prof = p.get("segmentador", "otsu"), p.get("perfil_declarado", "realistic")
    params = {"segmentador": seg, "perfil_declarado": prof, "calibracion": "geovida/frozen/h9_frozen.json (H9/H10)",
              "procedimiento": "certificate.certify"}
    view = {}

    def go():
        c = certificate.certify(image, spacing, seg, prof)
        light = {c["volume"]["light"], c["topology"]["light"]}
        from .segment import segment
        mask = segment(seg, np.asarray(image, dtype=np.float32), spacing)
        if mask.any():
            view.update(cortes=_mid_slices(image, mask), malla=_mesh(mask, spacing))
        c["alcance"] = NOT_CLINICAL + " La luz habla de la medida, no del objeto medido. Calibrado con imágenes sintéticas."
        status = "ok" if light == {"verde"} else "abstiene"
        return {**c, "_status": status}, {}

    rec, _ = demo_runs.run(module, inputs, params, ("certificate", "budget", "domain", "certsweep", "analysis",
                                                    "segment", "measure", "topology", "topomargin", "weblab",
                                                    "demo_runs"), go)
    rec["certificado_id"] = certificate_id(rec["result"])
    return rec, view


def op_cert_phantom(p: dict, data=None, filename=None):
    """Certificado de fiabilidad (volumen, topología, dominio) sobre un fantoma renderizado."""
    ph, r, desc = _phantom_volume(p)
    inputs = {**desc, "sha256": _sha(r.image), "forma_vox": list(r.image.shape), "voxel": list(r.spacing),
              "verdad_conocida_no_usada": _truth3d(ph.truth)}
    return _certify(r.image, r.spacing, p, inputs, "weblab.cert.fantoma")


def op_cert_volume(p: dict, data: bytes, filename: str):
    """Certificado sobre un volumen de intensidades subido (el certificado no conoce la verdad)."""
    if not data:
        raise InputError("falta el archivo del volumen")
    vol, spacing, desc = _load_volume(data, filename, p)
    return _certify(vol.astype(np.float32), spacing, p, desc, "weblab.cert.volumen")


def op_5d_scale(p: dict, data=None, filename=None):
    """Eje de escala (ADR-007): la máscara medida a k = 1, 2, 4 con ``demo_runs.run_scale``."""
    from .segment import segment

    if data:
        vol, spacing, desc = _load_volume(data, filename, p)
        mask = vol > 0
    else:
        ph, r, desc = _phantom_volume(p)
        desc = {**desc, "sha256": _sha(r.image), "verdad": _truth3d(ph.truth)}
        mask, spacing = segment(p.get("segmentador", "otsu"), r.image, r.spacing), list(r.spacing)
    if not mask.any():
        raise InputError("la máscara está vacía")
    rec, _ = demo_runs.run_scale(mask, spacing, desc)
    rec["module"] = "weblab.5d.escala (demo_runs.run_scale)"
    return rec, {"malla": _mesh(mask, spacing)}


# --- Laboratorio 5: modelos morfológicos sintéticos (morphogen) ---------------------------------------------

def _num(p: dict, key: str, default: float, label: str) -> float:
    try:
        v = float(p.get(key, default))
    except (TypeError, ValueError):
        raise InputError(f"{label} debe ser un número") from None
    if not math.isfinite(v):
        raise InputError(f"{label} debe ser un número finito")
    return v


def _synthetic(fn):
    """Traduce los errores de dominio del modelo a entrada rechazada (con su motivo)."""
    from .morphogen import ModelError
    try:
        return fn()
    except ModelError as e:
        raise InputError(str(e)) from None


def op_synth_flow(p: dict, data=None, filename=None):
    """Flujo por curvatura (level set) con su verdad analítica: ``morphogen.curvature_flow`` y ``flow_check``."""
    from . import morphogen as mg

    shape, n = p.get("forma", "anillo"), int(_num(p, "n", 96, "la rejilla"))
    r0, ri, neck = _num(p, "r0", 30, "r0"), _num(p, "ri", 12, "ri"), _num(p, "cuello", 5, "el cuello")
    dt, t_end = _num(p, "dt", 0.2, "dt"), _num(p, "t_final", 0, "t_final")
    phi0, truth = _synthetic(lambda: mg.flow_initial(shape, n, r0=r0, ri=ri, neck=neck))
    if t_end <= 0:                       # por omisión, hasta poco después de la extinción prevista (o r0²/2)
        t_end = 1.05 * truth.get("t_extincion", r0 ** 2 / 2)
    inputs = {"origen": mg.LABEL, "forma": shape, "n": n, "verdad": truth, "unidades": mg.UNITS, "sha256": _sha(phi0)}
    params = {"dt": dt, "t_final": t_end, "ecuacion": "φ_t = κ|∇φ| (diferencias centradas, bordes replicados)",
              "topologia": "twod.betti_2d, adyacencia (8, 4)"}
    run = _synthetic(lambda: mg.curvature_flow(phi0, t_end, dt=dt))
    view = {"fotogramas": [{"t": f["t"], "img": _u8(f["mascara"], 0, 1)} for f in run.pop("fotogramas")]}

    def go():
        return {"etiqueta": mg.LABEL, "comprobacion": mg.flow_check(truth, run), **run}, {}

    rec, _ = demo_runs.run("weblab.sint.flujo (morphogen.curvature_flow)", inputs, params, ("morphogen", "twod", "weblab"), go)
    return rec, view


def op_synth_rd(p: dict, data=None, filename=None):
    """Reacción-difusión de Gray-Scott: ``morphogen.gray_scott`` con la topología del patrón a tres umbrales."""
    from . import morphogen as mg

    n, seed = int(_num(p, "n", 96, "la rejilla")), int(_num(p, "semilla", 1, "la semilla"))
    F, k, steps = _num(p, "F", 0.037, "F"), _num(p, "k", 0.06, "k"), int(_num(p, "pasos", 3000, "los pasos"))
    u0, v0 = _synthetic(lambda: mg.gray_scott_initial(n, seed))
    inputs = {"origen": mg.LABEL, "n": n, "semilla": seed, "unidades": mg.UNITS, "sha256": _sha(np.stack([u0, v0]))}
    params = {"F": F, "k": k, "pasos": steps, "dt": 1.0, "Du": mg.GS_DU, "Dv": mg.GS_DV, "bordes": "sin flujo",
              "umbrales": [0.2, 0.25, 0.3]}
    run = _synthetic(lambda: mg.gray_scott(u0, v0, F, k, steps))
    view = {"fotogramas": [{"t": f["t"], "img": _u8(f["v"], 0, 0.5)} for f in run.pop("fotogramas")]}
    u, v = run.pop("u"), run.pop("v")

    def go():
        return {"etiqueta": mg.LABEL, **run, "sha256_v_final": _sha(v),
                "v_final": {"min": float(v.min()), "max": float(v.max()), "media": float(v.mean())},
                "u_final_media": float(u.mean())}, {}

    rec, _ = demo_runs.run("weblab.sint.rd (morphogen.gray_scott)", inputs, params, ("morphogen", "twod", "weblab"), go)
    return rec, view


def op_synth_deform(p: dict, data=None, filename=None):
    """Deformación por un campo de desplazamiento: ``morphogen.deformation`` (∫ det J frente al área medida)."""
    from . import morphogen as mg

    shape, n = p.get("forma", "circulo"), int(_num(p, "n", 96, "la rejilla"))
    kw = {"radius": _num(p, "radio", 22, "el radio"), "sx": _num(p, "sx", 1.2, "sx"), "sy": _num(p, "sy", 0.9, "sy"),
          "shear": _num(p, "cizalla", 0, "la cizalla"), "angle_deg": _num(p, "angulo", 0, "el ángulo"),
          "amp": _num(p, "amplitud", 2, "la amplitud"), "wavelength": _num(p, "lambda", 24, "la longitud de onda")}
    inputs = {"origen": mg.LABEL, "forma": shape, "n": n, "unidades": mg.UNITS}
    params = {**kw, "campo": "T(x) = A(x − c) + c + a·(sin 2πy/λ, sin 2πx/λ)", "subpixeles": 4}
    out = _synthetic(lambda: mg.deformation(shape, n, **kw))
    view = {"antes": _u8(out.pop("mascara_antes"), 0, 1), "despues": _u8(out.pop("mascara_despues"), 0, 1),
            "contornos": [[[round(a, 2) for a in xs[::8]], [round(b, 2) for b in ys[::8]]] for xs, ys in out.pop("contornos")]}

    def go():
        return {"etiqueta": mg.LABEL, **out,
                "diferencia_imagen_campo_relativa": abs(out["area_imagen"] - out["area_campo"]) / abs(out["area_campo"])}, {}

    rec, _ = demo_runs.run("weblab.sint.deformacion (morphogen.deformation)", inputs, params, ("morphogen", "twod", "weblab"), go)
    return rec, view


SERIES_COLUMNS = ("especimen", "tiempo", "valor")
ESTIMATORS_4D = ("stage_mean", "spline", "spline_corrected")  # traj4d.estimator_matrix


def op_4d_series(p: dict, data=None, filename=None):
    """Serie temporal en CSV → ``series.validate`` y ``series.growth_rates`` (se niega si el tipo no cuadra)."""
    from .series import KINDS, TIME_BASES, Observation, SeriesError, TemporalSeries, growth_rates

    text = data.decode("utf-8-sig") if isinstance(data, (bytes, bytearray)) else (p.get("csv") or "")
    if not text.strip():
        raise InputError("falta la tabla CSV (columnas especimen, tiempo, valor)")
    kind, basis = p.get("tipo", "transversal"), p.get("base_temporal", "dias_post_coito")
    organism, modality = p.get("organismo", ""), p.get("modalidad", "")
    if kind not in KINDS or basis not in TIME_BASES:
        raise InputError("tipo de serie o base temporal fuera de las opciones de geovida.series")
    if not organism or not modality:
        raise InputError("declare el organismo y la modalidad")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or any(c not in rows[0] for c in SERIES_COLUMNS):
        raise InputError("la tabla debe tener las columnas especimen, tiempo, valor")
    if len(rows) > 5000:
        raise InputError("más de 5000 filas")
    source = "simulación declarada por quien sube la tabla" if kind == "simulacion" else p.get("fuente", "tabla subida")
    try:
        obs = [Observation(r["especimen"].strip(), float(r["tiempo"]), basis, organism, modality,
                           {"volume": float(r["valor"])}, source=source) for r in rows]
    except (ValueError, SeriesError) as e:
        raise InputError(str(e)) from None
    inputs = {"tabla_sha256": _sha(text.encode()), "filas": len(rows), "organismo": organism, "modalidad": modality,
              "fuente": source}
    params = {"tipo_declarado": kind, "base_temporal": basis, "medida": "valor (positivo)",
              "procedimiento": "series.validate + series.growth_rates (pendiente de ln valor frente al tiempo)"}
    series = TemporalSeries(kind, obs, p.get("descripcion", ""))

    def go():
        try:
            g = growth_rates(series)
        except SeriesError as e:
            return {"_status": "rechazada", "motivo": str(e)}, {}
        return {**g, "puntos": [{"especimen": o.specimen_id, "t": o.t, "valor": o.measures["volume"]} for o in obs]}, {}

    rec, _ = demo_runs.run("weblab.4d.serie", inputs, params, ("series", "weblab", "demo_runs"), go)
    return rec, {}


def op_4d_staging(p: dict, data=None, filename=None):
    """Banco 4D de H2 (pseudo-tiempo): cuánto sesga el error de estadificación la trayectoria media."""
    from .traj4d import FEATURES, K_STAGES, evaluate_cell

    feat, est = p.get("rasgo", "growth"), p.get("estimador", "stage_mean")
    if feat not in FEATURES:
        raise InputError(f"rasgo desconocido: {feat!r}")
    if est not in ESTIMATORS_4D:
        raise InputError(f"estimador desconocido: {est!r}; opciones: {ESTIMATORS_4D}")
    n = int(p.get("n", 10))
    sigma = float(p.get("sigma_s", 0.5))
    reps = min(int(p.get("repeticiones", 200)), 400)
    if not (2 <= n <= 60 and 0 <= sigma <= 2):
        raise InputError("n entre 2 y 60 y σ_s entre 0 y 2")
    inputs = {"origen": "Simulación de geovida.traj4d (pseudo-tiempo sintético; no son datos observados)",
              "rasgo": feat, "etapas": K_STAGES, "n_por_etapa": n, "sigma_s": sigma}
    params = {"estimador": est, "repeticiones": reps, "bootstrap": 100, "cv_medida": 0.08, "semilla": int(p.get("semilla", 0))}

    def go():
        r = evaluate_cell(feat, n, sigma, 0.0, est, n_reps=reps, n_boot=100, seed=params["semilla"])
        stages = np.arange(K_STAGES, dtype=float)
        return {"sesgo_relativo_por_etapa": r["rel_bias"].tolist(), "cobertura_por_etapa": r["coverage"].tolist(),
                "irmse": r["irmse"], "max_abs_sesgo": r["max_abs_bias"], "cobertura_media": r["mean_coverage"],
                "verdad_por_etapa": FEATURES[feat](stages).tolist()}, {}

    rec, _ = demo_runs.run("weblab.4d.estadificacion", inputs, params, ("traj4d", "weblab", "demo_runs"), go)
    return rec, {}


OPS = {
    "2d.fantoma": op_2d_phantom, "2d.mascara": op_2d_mask, "2d.corte": op_2d_slice, "2d.comparar": op_2d_compare,
    "2d.acuerdo": op_2d_agreement,
    "3d.fantoma": op_3d_phantom, "3d.mascara": op_3d_mask, "3d.perfil": op_3d_profile, "3d.acuerdo": op_3d_agreement,
    "cert.fantoma": op_cert_phantom, "cert.volumen": op_cert_volume,
    "4d.serie": op_4d_series, "4d.estadificacion": op_4d_staging,
    "5d.escala": op_5d_scale,
    "sint.flujo": op_synth_flow, "sint.rd": op_synth_rd, "sint.deformacion": op_synth_deform,
}

# Operaciones que usa el visor de bioimágenes (web/visor) y no el laboratorio: entran en la paridad igual que las demás.
VIEWER_OPS = frozenset({"2d.corte", "2d.comparar", "3d.perfil"})
# Operaciones del laboratorio 5 (web/visor/src/morfogenesis.ts, página /morfogenesis/): tampoco están en el laboratorio.
SYNTH_OPS = frozenset({"sint.flujo", "sint.rd", "sint.deformacion"})
MODULE_OPS = VIEWER_OPS | SYNTH_OPS


def execute(op: str, params: dict | str | None = None, data: bytes | None = None, filename: str | None = None) -> dict:
    """Punto de entrada del navegador. Nunca lanza: un error de entrada o de cálculo vuelve en el registro."""
    params = json.loads(params) if isinstance(params, str) else dict(params or {})
    if op not in OPS:
        return {"record": {"status": "error", "errors": [f"operación desconocida: {op!r}"]}, "view": {}}
    try:
        rec, view = OPS[op](params, data, filename)
    except InputError as e:
        return {"record": {"module": f"weblab.{op}", "status": "entrada_rechazada", "errors": [str(e)]}, "view": {}}
    rec.setdefault("alcance", NOT_CLINICAL)
    rec["solicitud"] = {"op": op, "params": params, "archivo_sha256": _sha(data) if data else None,
                        "archivo_extension": Path(filename).suffix.lower() if data and filename else None}
    rec["entorno"] = environment()
    return {"record": _jsonsafe(rec), "view": view}


def _jsonsafe(x):
    """JSON estricto: numpy a Python y los no finitos a ``None`` (sin redondear nada)."""
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {str(k): _jsonsafe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonsafe(v) for v in x]
    return x


def _canon(x):
    """Forma canónica para la huella: un real entero se escribe como entero (JSON en JavaScript no distingue 1.0 de 1)."""
    if isinstance(x, float) and math.isfinite(x) and x.is_integer():
        return int(x)
    if isinstance(x, dict):
        return {str(k): _canon(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_canon(v) for v in x]
    return x


def certificate_id(result: dict) -> str:
    """Identificador del certificado: SHA-256 del resultado en forma canónica (claves ordenadas)."""
    return "GV-CERT-" + hashlib.sha256(json.dumps(_canon(_jsonsafe(result)), sort_keys=True, ensure_ascii=False)
                                       .encode()).hexdigest()[:20]


def verify(record: dict | str, data: bytes | None = None) -> dict:
    """Comprueba un registro: (1) que el identificador del certificado corresponde a su resultado y (2) que repetir
    la misma solicitud con el motor da el mismo resultado. Las entradas subidas solo se repiten si se vuelve a dar el
    mismo archivo (se comprueba su huella)."""
    rec = json.loads(record) if isinstance(record, str) else record
    out = {"id": rec.get("id"), "modulo": rec.get("module")}
    if rec.get("certificado_id"):
        out["certificado_id_coincide"] = certificate_id(rec.get("result") or {}) == rec["certificado_id"]
    req = rec.get("solicitud") or {}
    if req.get("archivo_sha256") and (data is None or _sha(data) != req["archivo_sha256"]):
        out["repeticion"] = "no repetida: hace falta el mismo archivo de entrada (su huella SHA-256 no coincide o falta)"
        return out
    if not req.get("op"):
        out["repeticion"] = "no repetida: el registro no trae la solicitud original"
        return out
    ext = req.get("archivo_extension")
    again = execute(req["op"], req.get("params"), data, ("entrada" + ext) if data and ext else None)["record"]
    out["huella_entrada_coincide"] = again.get("input", {}).get("sha256") == (rec.get("input") or {}).get("sha256")
    diffs = _diff(rec.get("result"), again.get("result"))
    out["resultado_identico"] = not diffs
    out["diferencias"] = diffs[:20]
    out["version_codigo_coincide"] = again.get("version") == rec.get("version")
    return out


def _diff(a, b, path="", rel=1e-9) -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) for d in _diff(a.get(k), b.get(k), f"{path}/{k}", rel)]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in _diff(x, y, f"{path}[{i}]", rel)]
    if isinstance(a, float) and isinstance(b, (int, float)) or isinstance(b, float) and isinstance(a, (int, float)):
        return [] if math.isclose(a, b, rel_tol=rel, abs_tol=1e-12) else [f"{path}: {a} frente a {b}"]
    return [] if a == b else [f"{path}: {a!r} frente a {b!r}"]


def environment() -> dict:
    import platform
    import sys

    import scipy
    import skimage
    return {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
            "scikit-image": skimage.__version__, "plataforma": sys.platform, "implementacion": platform.python_implementation()}


# --- paridad navegador ↔ CPython ------------------------------------------------------------------------------

def _case_bytes(kind: str) -> tuple[bytes, str]:
    """Entradas sintéticas en forma de archivo, generadas igual en los dos entornos."""
    if kind == "png_elipse":
        from PIL import Image
        y, x = np.mgrid[:240, :240]
        m = (((x - 120) / 80.0) ** 2 + ((y - 120) / 52.0) ** 2 <= 1.0).astype(np.uint8) * 255
        buf = io.BytesIO()
        Image.fromarray(m).save(buf, "PNG")
        return buf.getvalue(), "elipse.png"
    if kind == "npy_esfera_hueca":
        z, y, x = np.mgrid[:48, :48, :48] - 23.5
        d = x ** 2 + y ** 2 + z ** 2
        buf = io.BytesIO()
        np.save(buf, ((d <= 18.0 ** 2) & (d > 10.0 ** 2)).astype(np.uint8))
        return buf.getvalue(), "esfera_hueca.npy"
    if kind == "npy_bola_intensidad":
        from scipy import ndimage as ndi
        z, y, x = np.mgrid[:40, :40, :40] - 19.5
        img = ndi.gaussian_filter((x ** 2 + y ** 2 + z ** 2 <= 11.0 ** 2).astype(np.float64), 1.0)
        img = img + 0.08 * np.random.default_rng(7).standard_normal(img.shape)
        buf = io.BytesIO()
        np.save(buf, img.astype(np.float32))
        return buf.getvalue(), "bola_intensidad.npy"
    if kind == "png_tira_etiquetas":
        # Tira sintética de dos cortes 60 × 50: un anillo elíptico (etiqueta 1, β1 = 1) y dos elipses (etiqueta 2,
        # β0 = 2). Las elipses están inclinadas 30°: en una figura con simetría circular la orientación no está
        # definida y cada plataforma la redondea distinto, lo que rompería la paridad sin que el motor falle.
        from PIL import Image
        y, x = np.mgrid[:60, :50]

        def ellipse(cx, cy, a_, b_, deg=30.0):
            t = math.radians(deg)
            u = (x - cx) * math.cos(t) + (y - cy) * math.sin(t)
            v = -(x - cx) * math.sin(t) + (y - cy) * math.cos(t)
            return (u / a_) ** 2 + (v / b_) ** 2 <= 1.0

        a = np.where(ellipse(25.0, 30.0, 21.0, 14.0) & ~ellipse(25.0, 30.0, 10.0, 6.0), 1, 0).astype(np.uint8)
        b = np.zeros_like(a)
        b[ellipse(14.0, 18.0, 8.0, 4.0)] = 2
        b[ellipse(35.0, 42.0, 10.0, 5.0)] = 2
        buf = io.BytesIO()
        Image.fromarray(np.concatenate([a, b])).save(buf, "PNG")
        return buf.getvalue(), "tira_etiquetas.png"
    if kind == "png_imagen_y_etiquetas":
        # La tira de etiquetas de arriba y una imagen sintética de 8 bits con su ruido: cuerpo claro sobre fondo
        # oscuro. Es material de prueba de la paridad, no una ecografía.
        from PIL import Image
        lab_bytes, _ = _case_bytes("png_tira_etiquetas")
        lab = np.asarray(Image.open(io.BytesIO(lab_bytes)))
        rng = np.random.default_rng(11)
        img = np.clip(60 + 120 * (lab > 0) + rng.normal(0, 25, lab.shape), 0, 255).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(img).save(buf, "PNG")
        return buf.getvalue() + lab_bytes, f"imagen_y_etiquetas.{len(buf.getvalue())}"
    if kind == "png_par_mascaras":
        # Dos elipses desplazadas e inclinadas distinto: A (medida) y B (referencia), seguidas. Material de prueba de
        # la paridad, no máscaras de un espécimen.
        from PIL import Image
        y, x = np.mgrid[:120, :140]

        def ell(cx, cy, a_, b_, deg):
            t = math.radians(deg)
            u = (x - cx) * math.cos(t) + (y - cy) * math.sin(t)
            v = -(x - cx) * math.sin(t) + (y - cy) * math.cos(t)
            return ((u / a_) ** 2 + (v / b_) ** 2 <= 1.0).astype(np.uint8) * 255

        out = []
        for m in (ell(74.0, 62.0, 50.0, 33.0, 25.0), ell(70.0, 60.0, 48.0, 34.0, 20.0)):
            buf = io.BytesIO()
            Image.fromarray(m).save(buf, "PNG")
            out.append(buf.getvalue())
        return out[0] + out[1], f"par_mascaras.{len(out[0])}"
    if kind == "png_volumen_bits":
        # Volumen de prueba 12 × 14 × 16: un cuerpo hueco con un asa (bit 1) y una cavidad interior (bit 2), en bits
        # como los publica scripts/build_bioimagen.py. Material de la paridad, no un espécimen.
        from PIL import Image
        z, y, x = np.mgrid[:12, :14, :16]
        body = ((x - 7.5) / 6.5) ** 2 + ((y - 6.5) / 5.5) ** 2 + ((z - 5.5) / 4.5) ** 2 <= 1
        hole = ((x - 7.5) ** 2 + (y - 6.5) ** 2 <= 2.0 ** 2)
        cav = ((x - 10) / 1.6) ** 2 + ((y - 6.5) / 1.6) ** 2 + ((z - 5.5) / 1.6) ** 2 <= 1
        bits = ((body & ~hole).astype(np.uint8)) | ((cav & body).astype(np.uint8) << 1)
        buf = io.BytesIO()
        Image.fromarray(bits.reshape(12 * 14, 16)).save(buf, "PNG")
        return buf.getvalue(), "volumen_bits.png"
    if kind == "npy_par_volumenes":
        # Dos elipsoides desplazados y de semiejes distintos: A (medida) y B (referencia), seguidos. Material de prueba
        # de la paridad, no máscaras de un espécimen.
        z, y, x = np.mgrid[:30, :34, :38]
        out = []
        for (cx, cy, cz, ax, ay, az) in ((19.0, 17.5, 15.0, 13.0, 10.0, 8.0), (18.0, 16.5, 14.5, 12.0, 10.5, 8.5)):
            buf = io.BytesIO()
            np.save(buf, (((x - cx) / ax) ** 2 + ((y - cy) / ay) ** 2 + ((z - cz) / az) ** 2 <= 1.0).astype(np.uint8))
            out.append(buf.getvalue())
        return out[0] + out[1], f"par_volumenes.{len(out[0])}"
    raise ValueError(kind)


PARITY_CASES = (
    ("2d.fantoma", {"forma": "ellipse", "t": 1, "t_sobre_h": 20, "perfil": "us_compound", "segmentador": "smoothed_otsu", "semilla": 1}, None),
    ("2d.mascara", {"pixel_mm": 0.1}, "png_elipse"),
    ("3d.fantoma", {"forma": "torus", "t": 1, "t_sobre_h": 6, "perfil": "realistic", "segmentador": "otsu", "semilla": 1}, None),
    ("3d.fantoma", {"forma": "shell", "t": 1, "t_sobre_h": 5, "perfil": "ideal", "segmentador": "global", "semilla": 2}, None),
    ("3d.mascara", {"vox_x": 0.05, "vox_y": 0.05, "vox_z": 0.05}, "npy_esfera_hueca"),
    ("cert.fantoma", {"forma": "ball", "t": 1, "t_sobre_h": 8, "perfil": "realistic", "segmentador": "otsu",
                      "perfil_declarado": "realistic", "semilla": 1}, None),
    ("cert.fantoma", {"forma": "torus", "t": 1, "t_sobre_h": 6, "perfil": "noisy", "segmentador": "smoothed_otsu",
                      "perfil_declarado": "realistic", "semilla": 4}, None),
    ("cert.volumen", {"vox_x": 0.1, "vox_y": 0.1, "vox_z": 0.1, "segmentador": "otsu", "perfil_declarado": "realistic"},
     "npy_bola_intensidad"),
    ("5d.escala", {"forma": "ball", "t": 1, "t_sobre_h": 8, "perfil": "ideal", "segmentador": "otsu", "semilla": 1}, None),
    ("4d.serie", {"csv": "especimen,tiempo,valor\nE1,10.5,0.82\nE2,11.5,1.9\nE3,12.5,4.4\nE4,13.5,8.7\n", "tipo": "transversal",
                  "base_temporal": "dias_post_coito", "organismo": "Mus musculus", "modalidad": "tabla de prueba"}, None),
    ("4d.estadificacion", {"rasgo": "switch", "estimador": "spline_corrected", "n": 8, "sigma_s": 0.6, "repeticiones": 60, "semilla": 3}, None),
    # Visor de bioimágenes (fase 5): al final, para no mover los índices de los casos anteriores.
    ("2d.corte", {"pixel_mm_filas": 0.054, "pixel_mm_columnas": 0.054, "origen_etiqueta": "manual", "alto": 60,
                  "ancho": 50, "fila0": 0, "etiqueta": 1, "sha256_tira": "auto"}, "png_tira_etiquetas"),
    ("2d.corte", {"pixel_mm_filas": 0.05, "pixel_mm_columnas": 0.05, "origen_etiqueta": "propagada", "alto": 60,
                  "ancho": 50, "fila0": 60, "etiqueta": 2, "sha256_tira": "auto"}, "png_tira_etiquetas"),
    # Laboratorio 3 del visor: umbral automático frente a la referencia manual.
    ("2d.comparar", {"pixel_mm_filas": 0.05, "pixel_mm_columnas": 0.05, "origen_etiqueta": "manual", "alto": 60,
                     "ancho": 50, "fila0": 0, "referencia": [1], "segmentador": "smoothed_otsu", "sha256_tira": "auto"},
     "png_imagen_y_etiquetas"),
    # Laboratorios 1 y 2 del visor: perfil 3D por estructura con el eje de escala.
    ("3d.perfil", {"forma": [12, 14, 16], "voxel_mm": [0.05, 0.05, 0.05], "origen_etiqueta": "manual",
                   "estructuras": [{"id": "organismo", "bit": 1}, {"id": "ventriculos_cerebrales", "bit": 2}],
                   "sha256_tira": "auto"}, "png_volumen_bits"),
    # Laboratorio 5: modelos morfológicos sintéticos (rejillas pequeñas para que la paridad sea rápida).
    ("sint.flujo", {"forma": "anillo", "n": 48, "r0": 14, "ri": 6, "dt": 0.2, "t_final": 40}, None),
    ("sint.rd", {"n": 40, "semilla": 3, "F": 0.037, "k": 0.06, "pasos": 400}, None),
    ("sint.deformacion", {"forma": "anillo", "n": 64, "radio": 16, "sx": 1.1, "sy": 0.9, "cizalla": 0.2,
                          "angulo": 15, "amplitud": 3, "lambda": 20}, None),
    # Laboratorio 2D: acuerdo entre dos máscaras subidas.
    ("2d.acuerdo", {"pixel_mm": 0.1, "origen_a": "automatica", "origen_b": "manual"}, "png_par_mascaras"),
    # Laboratorio 3D: acuerdo entre dos volúmenes subidos.
    ("3d.acuerdo", {"vox_x": 0.05, "vox_y": 0.05, "vox_z": 0.08, "formato_a": ".npy", "formato_b": ".npy",
                    "origen_a": "automatica", "origen_b": "manual"}, "npy_par_volumenes"),
)


def parity_run() -> dict:
    """Ejecuta los casos de paridad y devuelve, por caso, la huella de la entrada, el estado y el resultado."""
    out = {"entorno": environment(), "casos": []}
    for i, (op, params, kind) in enumerate(PARITY_CASES):
        data, fn = _case_bytes(kind) if kind else (None, None)
        if kind == "png_imagen_y_etiquetas":            # dos tiras seguidas: el nombre dice dónde se cortan
            k = int(fn.rsplit(".", 1)[1])
            params = {**params, "bytes_imagen": k, "sha256_imagen": _sha(data[:k]), "sha256_tira": _sha(data[k:])}
            fn = None
        elif kind in ("png_par_mascaras", "npy_par_volumenes"):  # dos archivos seguidos: el nombre dice dónde se cortan
            params = {**params, "bytes_a": int(fn.rsplit(".", 1)[1])}
            fn = None
        elif params.get("sha256_tira") == "auto":          # la huella de la tira se calcula, no se escribe a mano
            params = {**params, "sha256_tira": _sha(data)}
        rec = execute(op, params, data, fn)["record"]
        inp = rec.get("input") or {}
        # Un PNG codificado con otra versión de Pillow cambia de bytes sin cambiar de píxeles: se compara el contenido.
        out["casos"].append({"caso": i, "op": op, "estado": rec.get("status"), "sha256": inp.get("sha256_pixeles") or inp.get("sha256"),
                             "resultado": rec.get("result")})
    return out


def parity_check(reference: dict | str, rel: float = 1e-6) -> dict:
    """Repite los casos aquí y los compara con ``reference`` (la salida de ``parity_run`` en CPython)."""
    ref = json.loads(reference) if isinstance(reference, str) else reference
    here = parity_run()
    rows, n_diff = [], 0
    for a, b in zip(here["casos"], ref["casos"]):
        d = _diff(a["resultado"], b["resultado"], rel=rel)
        if a["estado"] != b["estado"]:
            d.append(f"estado: {a['estado']} frente a {b['estado']}")
        if a["sha256"] != b["sha256"]:
            d.append("huella de la entrada distinta")
        n_diff += bool(d)
        rows.append({"caso": a["caso"], "op": a["op"], "iguales": not d, "diferencias": d[:5], "numeros": _count_numbers(a["resultado"])})
    return {"entorno_aqui": here["entorno"], "entorno_referencia": ref["entorno"], "casos": rows,
            "casos_iguales": len(rows) - n_diff, "casos_total": len(rows), "tolerancia_relativa": rel}


def _count_numbers(x) -> int:
    if isinstance(x, bool):
        return 0
    if isinstance(x, (int, float)):
        return 1
    if isinstance(x, dict):
        return sum(_count_numbers(v) for v in x.values())
    if isinstance(x, list):
        return sum(_count_numbers(v) for v in x)
    return 0
