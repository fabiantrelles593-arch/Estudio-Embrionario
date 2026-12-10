"""Ejecuciones reales del motor sobre muestras de demostración autorizadas, con un registro trazable por ejecución.

Primer incremento de la integración web (docs/AUDITORIA_V5_2026-12-01.md §6): el portal no imita el software, muestra
lo que devuelven funciones reales de ``geovida`` sobre muestras con licencia que permite mostrarlas:

* ``run_2d_hc18``: una ecografía fetal 2D de cabeza (HC18, CC BY 4.0) pasa por la red congelada de H27, el
  certificado (s_flip, s_fit, guardia) y la morfometría 2D; se compara con la anotación de los autores.
* ``run_3d_volume``: un volumen de ecografía 3D de embrión de ratón (Qiu et al. 2021, CC BY 4.0) con su máscara
  publicada, leído tras la comprobación de cabeceras, con volumen, superficie, Betti, cortes y malla.
* ``run_scale``: el eje de escala (5D, ADR-007) sobre esa máscara: volumen, superficie y Betti a k = 1, 2, 4.

Cada función devuelve ``(registro, artefactos)``. El registro es JSON: identificador, módulo, entrada (archivo, huella
SHA-256, licencia), versión del paquete y huellas del código usado, parámetros, resultado, estado, errores, tiempo y
procedencia. Los artefactos son matrices para dibujar (no se guardan en el registro).

Nada de esto es diagnóstico: la luz del certificado habla de la medida, no del feto.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import time
import traceback
from pathlib import Path

import numpy as np

from . import __version__
from .provenance import git_blob_sha

ROOT = Path(__file__).resolve().parents[2]

HC18 = {"dataset": "HC18", "licencia": "CC BY 4.0", "doi": "10.5281/zenodo.1327317",
        "atribucion": "van den Heuvel et al., PLoS One 2018, doi:10.1371/journal.pone.0200412",
        "modalidad": "Ecografía fetal 2D, plano de la circunferencia cefálica", "organismo": "Homo sapiens (feto)"}
QIU2021 = {"dataset": "Qiu et al. 2021 (ecografía 3D de alta frecuencia de embriones de ratón)", "licencia": "CC BY 4.0",
           "atribucion": "Qiu et al., IEEE TUFFC 2021, «A Deep Learning Approach for Segmentation, Classification and "
                         "Visualization of 3D High Frequency Ultrasound Images of Mouse Embryos»",
           "modalidad": "Ecografía 3D de alta frecuencia", "organismo": "Mus musculus (embrión)"}


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def code_versions(modules: tuple[str, ...]) -> dict:
    """Huella de blob de git de cada módulo usado: identifica el código exacto que produjo el resultado."""
    out = {"geovida": __version__}
    for m in modules:
        p = ROOT / "src" / "geovida" / f"{m}.py"
        out[m] = git_blob_sha(p.read_bytes()) if p.exists() else None
    return out


def _clean(x):
    if isinstance(x, (np.floating, np.integer)):
        x = x.item()
    if isinstance(x, float):
        return None if not math.isfinite(x) else round(x, 6)
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def run(module: str, inputs: dict, params: dict, code: tuple[str, ...], fn):
    """Ejecuta ``fn()`` y devuelve ``(registro, artefactos)``. Un fallo queda registrado, no se oculta."""
    t0, started = time.perf_counter(), dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    errors, result, arts, status = [], {}, {}, "ok"
    try:
        result, arts = fn()
        status = result.pop("_status", "ok")
    except Exception as e:  # noqa: BLE001 - el registro debe recoger cualquier fallo
        status, errors = "error", [f"{type(e).__name__}: {e}", traceback.format_exc(limit=3)]
    ident = hashlib.sha256(repr((module, sorted(inputs.items()), sorted(params.items()))).encode()).hexdigest()[:16]
    rec = {"id": f"{module}-{ident}", "module": module, "input": inputs, "version": code_versions(code),
           "params": params, "result": _clean(result), "status": status, "errors": errors,
           "started": started, "elapsed_s": round(time.perf_counter() - t0, 3),
           "provenance": "geovida.demo_runs; datos externos sin modificar, leídos desde su copia local"}
    return rec, arts


# --- 2D ------------------------------------------------------------------------------------------------------

def morphometry_2d(mask: np.ndarray, pixel_mm: float) -> dict:
    """Descriptores 2D de una máscara (componente mayor), en mm. Incluye los de ``twod.measure_mask_2d``."""
    from skimage import measure as skm
    from .twod import measure_mask_2d

    mask = np.asarray(mask, dtype=bool)
    if not mask.any():
        return {"area_mm2": 0.0}
    lab = skm.label(mask, connectivity=2)
    props = max(skm.regionprops(lab), key=lambda p: p.area)
    m = lab == props.label
    area = float(props.area) * pixel_mm**2
    base = measure_mask_2d(m, pixel_mm)
    # Perímetro de Crofton (twod): error ≤ 1,6 % en discos de radio 20–150 px. El perímetro de skimage con vecindad
    # de 8 sobreestima un 25–27 % y hundía la circularidad (comprobado el 1 dic 2026; prueba en test_demo_runs).
    perim = base["perim_crofton"]
    hu = skm.moments_hu(skm.moments_normalized(skm.moments_central(m.astype(float)), 3))
    cy, cx = props.centroid
    return {"area_mm2": area, "perimetro_mm": perim, "perimetro_estimador": "Crofton (geovida.twod)",
            "circularidad": 4 * math.pi * area / perim**2 if perim else float("nan"),
            "solidez": float(props.solidity), "excentricidad": float(props.eccentricity),
            "eje_mayor_mm": float(props.axis_major_length) * pixel_mm,
            "eje_menor_mm": float(props.axis_minor_length) * pixel_mm,
            "relacion_aspecto": float(props.axis_major_length / props.axis_minor_length) if props.axis_minor_length else float("nan"),
            "orientacion_grados": math.degrees(float(props.orientation)),
            "centroide_px": [float(cx), float(cy)], "hc_elipse_mm": base["hc_ellipse"],
            "b0": base["b0"], "b1": base["b1"], "hu": [float(h) for h in hu[:4]]}


def roi_box(mask: np.ndarray, margin: float = 0.15) -> list[int]:
    ys, xs = np.nonzero(mask)
    h, w = mask.shape
    my, mx = int((ys.max() - ys.min()) * margin) + 4, int((xs.max() - xs.min()) * margin) + 4
    return [max(0, int(xs.min()) - mx), max(0, int(ys.min()) - my), min(w, int(xs.max()) + mx + 1), min(h, int(ys.max()) + my + 1)]


LIGHT_REASON = {
    "verde": "Estable entre volteos, forma elíptica y dentro del dominio de calibración.",
    "amarilla": "No alcanza la verde: señales intermedias o caso fuera de la envolvente de la guardia. El sistema no la certifica.",
    "roja": "Se abstiene: la medida cambia más de un 10 % entre volteos, la máscara no se parece a una elipse o una señal no se pudo calcular.",
}


H27_INSTRUMENT = {"estudio": "H27", "verdes_que_fallan": "3 de 187 (1,6 %, IC 95 % 0–3,7 %)",
                  "criterio_fallo": "|error relativo de la HC| > τ = 5 % frente a la anotación",
                  "informe": "docs/h27/RESULTADOS_H27.md"}


def certificate_report(res: dict, frozen: dict, pixel_mm: float) -> dict:
    """Los ocho campos del certificado (orden V4.1 §7) a partir del resultado de ``run_2d_hc18``.

    La incertidumbre es la del instrumento (tasa de fallo entre verdes medida en H27) más la dispersión de la medida
    entre volteos de este caso; no es un intervalo clínico. La luz habla de la medida, no del feto."""
    u = frozen.get("umbrales", {})
    flips = [h for h in res.get("hc_volteos_mm") or [] if h is not None and math.isfinite(h)]
    light = res.get("luz")
    signals = {
        "s_flip": {"valor": res.get("s_flip"), "verde_si_menor_o_igual": u.get("verde_flip"), "roja_si_mayor": u.get("roja_flip")},
        "s_fit": {"valor": res.get("s_fit"), "verde_si_menor_o_igual": u.get("verde_fit"), "roja_si_mayor": u.get("roja_fit")},
    }
    unstable = [k for k, s in signals.items()
                if s["valor"] is None or not math.isfinite(s["valor"]) or s["valor"] > (s["verde_si_menor_o_igual"] or 0)]
    return {
        "medida": "Circunferencia cefálica de la elipse ajustada a la máscara (HC), en mm",
        "resultado": res.get("hc_mm"),
        "incertidumbre": {"instrumento": H27_INSTRUMENT,
                          "dispersion_volteos_mm": (max(flips) - min(flips)) if len(flips) >= 2 else None},
        "dominio_de_calibracion": frozen.get("envelope"),
        "condiciones_de_entrada": {"pixel_mm": pixel_mm, **{k: v for k, v in (res.get("guardia") or {}).items() if k != "pixel_mm"}},
        "senales_de_inestabilidad": {"senales": signals, "por_encima_del_umbral_verde": unstable,
                                     "fuera_de_dominio": res.get("en_dominio") is False},
        "semaforo": light,
        "motivo_de_abstencion": None if light == "verde" else res.get("motivo"),
        "alcance": "Fiabilidad técnica de la medida. No indica si el feto es normal ni sustituye una evaluación clínica.",
    }


def run_2d_hc18(image_path, annotation_path, pixel_mm: float, hc_ref_mm: float, net, frozen: dict):
    """Una imagen de HC18 por el instrumento congelado de H27, con la anotación de los autores como referencia."""
    from PIL import Image
    from . import h27

    image_path, annotation_path = Path(image_path), Path(annotation_path)
    inputs = {"archivo": image_path.name, "sha256": sha256_file(image_path), "anotacion": annotation_path.name,
              "pixel_mm": pixel_mm, "hc_referencia_mm": hc_ref_mm, **HC18}
    params = {"red": "results/h27/h27_net.pt", "red_sha256": frozen.get("net_sha256"), "tau": h27.TAU,
              "envolvente": frozen["envelope"], "umbrales": frozen.get("umbrales")}

    def go():
        gray = np.asarray(Image.open(image_path).convert("L"))
        ref = h27.filled_from_outline(np.asarray(Image.open(annotation_path).convert("L")))
        r = h27.measure_case(net, gray, pixel_mm)
        mask = r["mask"]
        res = {"hc_mm": r["hc_mm"], "hc_volteos_mm": r["hc_flips"], "s_flip": r["s_flip"], "s_fit": r["s_fit"]}
        if mask is None:
            res.update(luz="roja", motivo="La red no produjo máscara.", _status="abstiene")
            return res, {"gray": gray, "ref": ref, "mask": None}
        gi = h27.guard_indices(gray, mask, pixel_mm)
        inside = h27.inside(gi, frozen["envelope"])
        light = h27.light(r["s_flip"], r["s_fit"], inside)
        inter = np.logical_and(ref, mask).sum()
        res.update(guardia=gi, en_dominio=bool(inside), luz=light, motivo=LIGHT_REASON[light],
                   error_relativo_hc=(r["hc_mm"] - hc_ref_mm) / hc_ref_mm,
                   dice_con_anotacion=float(2 * inter / (ref.sum() + mask.sum())),
                   roi_px=roi_box(ref | mask), forma_px=list(gray.shape),
                   morfometria_motor=morphometry_2d(mask, pixel_mm), morfometria_anotacion=morphometry_2d(ref, pixel_mm))
        res["certificado"] = certificate_report(res, frozen, pixel_mm)
        if light != "verde":
            res["_status"] = "abstiene"
        return res, {"gray": gray, "ref": ref, "mask": mask}

    return run("motor2d.hc18", inputs, params, ("h27", "twod", "demo_runs"), go)


# --- 3D ------------------------------------------------------------------------------------------------------

def central_slices(vol: np.ndarray, mask: np.ndarray) -> dict:
    """Cortes axial, coronal y sagital por el centroide de la máscara (índices de la matriz, ejes i, j, k)."""
    c = [int(round(v)) for v in np.argwhere(mask).mean(axis=0)]
    return {"centro_ijk": c,
            "axial": (vol[:, :, c[2]], mask[:, :, c[2]]),
            "coronal": (vol[:, c[1], :], mask[:, c[1], :]),
            "sagital": (vol[c[0], :, :], mask[c[0], :, :])}


SLICE_AXES = (("axial", 2), ("coronal", 1), ("sagital", 0))


def slice_stack(vol: np.ndarray, mask: np.ndarray, n: int = 15) -> dict:
    """Cortes para recorrer el volumen: por eje, ``n`` posiciones repartidas entre el primer y el último índice con
    máscara, más la del centroide (la misma de ``central_slices``). Índices de la matriz; sin interpolar."""
    idx = np.argwhere(mask)
    lo, hi = idx.min(axis=0), idx.max(axis=0)
    c = [int(round(v)) for v in idx.mean(axis=0)]
    out = {"centro_ijk": c, "forma": list(vol.shape)}
    for name, ax in SLICE_AXES:
        ks = sorted({int(round(x)) for x in np.linspace(lo[ax], hi[ax], n)} | {c[ax]})
        out[name] = [(k, np.take(vol, k, axis=ax), np.take(mask, k, axis=ax)) for k in ks]
    return out


def surface_mesh(mask: np.ndarray, spacing, max_faces: int = 6000, smooth_vox: float = 0.0):
    """Malla de la superficie por marching cubes, con paso creciente hasta no superar ``max_faces`` caras.

    ``smooth_vox`` > 0 suaviza una copia de la máscara (gaussiana, en vóxeles) antes de extraer la malla: solo para
    dibujarla. Las medidas se calculan siempre sobre la máscara sin suavizar."""
    from scipy import ndimage as ndi
    from skimage.measure import marching_cubes
    m = np.pad(np.asarray(mask, dtype=np.float32), 2)
    if smooth_vox > 0:
        m = ndi.gaussian_filter(m, smooth_vox)
    step = 1
    while True:
        v, f, _, _ = marching_cubes(m, 0.5, spacing=tuple(float(s) for s in spacing), step_size=step)
        if len(f) <= max_faces or step >= 12:
            return v - 2 * np.asarray(spacing, dtype=float), f, step
        step += 1


def run_3d_volume(image_path, mask_path, label: int | None = None, declared_units: str | None = None,
                  extra_input: dict | None = None, max_faces: int = 14000):
    """Un volumen y su máscara publicada. Sin unidades en la cabecera, ``load_pair`` se niega salvo que se declaren
    (para Qiu 2021, ``h11.QIU2021_UNITS``, tomado del artículo); la declaración queda en los parámetros."""
    from . import measure, realdata

    image_path, mask_path = Path(image_path), Path(mask_path)
    inputs = {"archivo": image_path.name, "sha256": sha256_file(image_path), "mascara": mask_path.name,
              "sha256_mascara": sha256_file(mask_path), **QIU2021, **(extra_input or {})}
    params = {"etiqueta": label if label is not None else "> 0", "lectura": "realdata.load_pair (calibcheck)",
              "unidades_declaradas": declared_units,
              "superficie": "measure.measure_mask (marching cubes, caras, SDF)", "adyacencia": "26/6 y 6/26"}

    def go():
        img, lab, spacing, issues = realdata.load_pair(image_path, mask_path, declared_units=declared_units)
        mask = (lab == label) if label is not None else (lab > 0)
        meas = measure.measure_mask(mask, spacing)
        idx = np.argwhere(mask)
        ext = (idx.max(axis=0) - idx.min(axis=0) + 1) * np.asarray(spacing)
        v, f, step = surface_mesh(mask, spacing, max_faces=max_faces, smooth_vox=1.5)
        res = {"forma_vox": list(img.shape), "voxel_mm": list(spacing), "avisos_cabecera": [str(i) for i in issues],
               "volumen_mm3": meas["volume"], "superficie_mc_mm2": meas["area_mc"], "superficie_sdf_mm2": meas["area_sdf"],
               "extension_mm": [float(e) for e in ext], "n_voxeles": int(mask.sum()),
               "betti_26_6": [meas["b0_26"], meas["b1_26"], meas["b2_26"]], "chi_26": meas["chi_26"],
               "betti_6_26": [meas["b0_6"], meas["b1_6"], meas["b2_6"]], "chi_6": meas["chi_6"],
               "malla": {"vertices": int(len(v)), "caras": int(len(f)), "paso_marching_cubes": step,
                         "suavizado_vox": 1.5, "uso": "solo visualización; las medidas usan la máscara sin suavizar"}}
        return res, {"image": img, "mask": mask, "spacing": spacing, "verts": v, "faces": f}

    return run("motor3d.qiu2021", inputs, params, ("realdata", "calibcheck", "measure", "topology", "demo_runs"), go)


# --- 4D: serie transversal real (un espécimen distinto por estadio) ------------------------------------------

def stage_days(stage: str) -> float:
    """«E11.5» → 11.5 (días post coito, notación del conjunto de ratón). Rechaza cualquier otra etiqueta."""
    if not (stage.startswith("E") and stage[1:].replace(".", "", 1).isdigit()):
        raise ValueError(f"estadio de ratón no reconocido: {stage!r}")
    return float(stage[1:])


def run_stage_series(stage_records: list[dict]):
    """Serie 4D con especímenes distintos por estadio (``geovida.series``, tipo transversal): volumen por estadio y
    tendencia de la cohorte. **No es seguimiento**: cada estadio es otro embrión."""
    from .series import Observation, TemporalSeries, growth_rates

    ok = [r for r in stage_records if r["status"] == "ok"]
    inputs = {"origen": [r["id"] for r in ok], "conjunto": QIU2021["dataset"], "licencia": QIU2021["licencia"],
              "atribucion": QIU2021["atribucion"]}
    params = {"tipo_de_serie": "transversal", "base_temporal": "dias_post_coito", "medida": "volume",
              "seleccion": "primer archivo (orden alfabético) con máscara de cuerpo en cada carpeta de estadio de nii_train"}

    def go():
        obs = [Observation(r["input"]["archivo"], stage_days(r["input"]["etapa_codigo"]), "dias_post_coito", "Mus musculus",
                           "Ecografía 3D de alta frecuencia", {"volume": r["result"]["volumen_mm3"],
                                                               "area": r["result"]["superficie_mc_mm2"]},
                           stage=r["input"]["etapa_codigo"], source=QIU2021["dataset"]) for r in ok]
        g = growth_rates(TemporalSeries("transversal", obs, "Un embrión distinto por estadio"))
        rows = [{"estadio": o.stage, "dias": o.t, "especimen": o.specimen_id, "volumen_mm3": o.measures["volume"],
                 "superficie_mm2": o.measures["area"]} for o in sorted(obs, key=lambda o: o.t)]
        return {"serie": g, "puntos": rows}, {}

    return run("motor4d.serie_transversal", inputs, params, ("series", "demo_runs"), go)


# --- 5D: eje de escala ---------------------------------------------------------------------------------------

def run_scale(mask: np.ndarray, spacing, input_ref: dict, factors=(1, 2, 4)):
    """Eje de escala de ADR-007 sobre una máscara: se engrosa con ``scaleaxis.block_mean`` y umbral 0,5."""
    from . import measure
    from .scaleaxis import block_mean

    params = {"factores": list(factors), "engrosamiento": "scaleaxis.block_mean + umbral 0,5", "adyacencia": 26}

    def go():
        rows, cur, k = [], np.asarray(mask, dtype=np.float32), 1
        sp = np.asarray(spacing, dtype=float)
        for target in factors:
            while k < target:
                cur, k = block_mean(cur), k * 2
            m = cur >= 0.5
            meas = measure.measure_mask(m, sp * k)
            rows.append({"k": k, "voxel_mm": list(sp * k), "volumen_mm3": meas["volume"], "superficie_mc_mm2": meas["area_mc"],
                         "betti_26_6": [meas["b0_26"], meas["b1_26"], meas["b2_26"]]})
        v1, a1 = rows[0]["volumen_mm3"], rows[0]["superficie_mc_mm2"]
        for r in rows:
            r["deriva_volumen"] = abs(math.log(r["volumen_mm3"] / v1)) if r["volumen_mm3"] and v1 else float("nan")
            r["deriva_superficie"] = abs(math.log(r["superficie_mc_mm2"] / a1)) if r["superficie_mc_mm2"] and a1 else float("nan")
            r["betti_igual_nativo"] = r["betti_26_6"] == rows[0]["betti_26_6"]
        return {"niveles": rows}, {}

    return run("motor5d.escala", input_ref, params, ("scaleaxis", "measure", "topology", "demo_runs"), go)
