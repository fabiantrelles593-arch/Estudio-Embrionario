"""Evaluación de OME-Zarr 0.6 sobre originales reales del visor (GEOVIDA 2.0, bloque II).

Qué hace
--------
Para cada espécimen elegido (por defecto, uno de ecografía de Qiu, el mayor de Qiu y uno de micro-TC de MusMorph):

1. comprueba la huella SHA-256 de los originales contra ``portal/bioimagen.json``;
2. lee el arreglo **tal como está en el archivo** (NIfTI: los valores sin escalar de ``dataobj``; MINC: los valores
   que da ``geovida.minc``, porque MINC guarda enteros con normalización por corte) y lo guarda, con sus
   etiquetas, como un almacén OME-Zarr 0.6 aparte (``geovida.omezarr``), con pirámide por submuestreo de paso 2;
3. lo vuelve a leer y comprueba que cada nivel es idéntico vóxel a vóxel a lo esperado; pasa la comprobación
   estructural de ``omezarr.validate``;
4. mide tamaño en disco, tiempo de escritura y de lectura, y lo que cuesta leer un corte central o el nivel que
   serviría de vista general (lado mayor ≤ 192, como el visor volumétrico), frente al original.

Escribe los almacenes en ``--out`` (fuera de git: son imágenes) y el informe en
``results/summary/omezarr_evaluacion.json`` (versionado). No toca los originales. No convierte el resto del
catálogo: la evaluación decide si merece la pena.

Uso::

    python scripts/evaluar_omezarr.py --data data --out results/omezarr
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import minc, omezarr, p3_data  # noqa: E402

DEFAULT_IDS = ["qiu2021-20170313_EN1_E10_E1a_reg_filt", "qiu2021-20170317_En1_E14_E1a",
               "musmorph-IMPC_E155_0040"]
VISTA_LADO = 192
REPORT = ROOT / "results/summary/omezarr_evaluacion.json"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vol3d = _load("build_volumen3d")
bio = vol3d.bio

_PALETTE = [(0, 0, 0, 0), (230, 159, 0, 160), (86, 180, 233, 200), (0, 158, 115, 160), (240, 228, 66, 160),
            (0, 114, 178, 160), (213, 94, 0, 160), (204, 121, 167, 160)]


def _nifti_raw(path: Path) -> tuple[np.ndarray, dict]:
    import nibabel as nib
    im = nib.load(str(path))
    raw = np.squeeze(np.asanyarray(im.dataobj.get_unscaled()))
    slope, inter = im.dataobj.slope, im.dataobj.inter
    return raw, {"formato": "NIfTI-1", "tipo_en_archivo": str(im.get_data_dtype()),
                 "scl_slope": float(slope), "scl_inter": float(inter),
                 "afin_cabecera": np.round(im.affine, 6).tolist(),
                 "zooms_cabecera": [float(z) for z in im.header.get_zooms()[:3]],
                 "unidad_cabecera": im.header.get_xyzt_units()[0]}


def _colors(esp: dict, values) -> list[dict]:
    return [{"label-value": int(v), "rgba": list(_PALETTE[int(v) % len(_PALETTE)])} for v in values if v > 0]


def _properties(esp: dict, lab: np.ndarray) -> list[dict]:
    """Una propiedad por cada valor del volumen completo. El catálogo solo tiene ficha de los valores que aparecen
    en la vista submuestreada del visor; los demás se nombran por su número y lo dicen."""
    names = {e["valor"]: e for e in esp["etiquetas"]}
    origen = {e["origen"] for e in esp["etiquetas"]}
    values, counts = np.unique(lab, return_counts=True)
    out = []
    for v, n in zip(values.tolist(), counts.tolist()):
        if v == 0:
            continue
        e = names.get(v)
        if e:
            out.append({"label-value": v, "nombre": e["nombre"], "origen": e["origen"], "nota": e["nota"]})
        else:
            out.append({"label-value": v, "nombre": f"Etiqueta {v}",
                        "origen": origen.pop() if len(origen) == 1 else "sin ficha",
                        "nota": (f"Sin ficha en portal/bioimagen.json: tiene {n} vóxeles en el volumen completo y "
                                 f"no aparece en la vista submuestreada del visor (paso {esp['paso_vista']}).")})
    return out


def arrays(data: Path, esp: dict) -> tuple[np.ndarray, dict[str, dict], dict]:
    """Imagen, etiquetas y procedencia, con los valores del archivo."""
    paths = vol3d._originals(data, esp)
    c = esp["conjunto"]
    labels = {}
    if c == "qiu2021":
        img, meta = _nifti_raw(paths[0])
        meta["etiquetas"] = {}
        for tag, p, v in (("BODY", paths[1], 1), ("BV", paths[2], 2)):
            raw, lmeta = _nifti_raw(p)
            lab = omezarr.compact(raw)
            if lab.dtype.kind not in "iu":
                raise ValueError(f"{p.name}: la máscara no es entera")
            if raw.shape != img.shape:
                raise ValueError(f"{p.name}: forma distinta de la imagen")
            ent = next(e for e in esp["etiquetas"] if e["valor"] == v)
            vals = sorted(int(x) for x in np.unique(lab))
            labels[tag] = {"array": lab, "colors": [{"label-value": x, "rgba": list(_PALETTE[v])} for x in vals if x],
                           "properties": [{"label-value": x, "nombre": ent["nombre"], "origen": ent["origen"],
                                           "nota": ent["nota"]} for x in vals if x],
                           "esperado": raw}
            meta["etiquetas"][tag] = {**lmeta, "cabecera_frente_a_imagen": ent.get("cabecera"),
                                      "alineacion": "por índice de vóxel (misma forma), como en el visor"}
        return img, labels, meta
    if c == "musmorph_impc":
        img, _, mmeta = minc.load_minc(paths[0])
        img = omezarr.compact(img)
        lab_crop, box, _, _, info = p3_data.load_labels(paths[1])
        lab = np.zeros(img.shape, np.int16)
        lab[box] = lab_crop
        lab = omezarr.compact(lab.astype(np.float32))
        vals = sorted(int(x) for x in np.unique(lab))
        labels["segmentacion"] = {"array": lab, "colors": _colors(esp, vals), "properties": _properties(esp, lab),
                                  "esperado": lab}
        meta = {"formato": "MINC2", "tipo_en_archivo": "enteros con normalización por corte (MINC)",
                "valores": "los que da geovida.minc.load_minc (float32), guardados en el tipo entero exacto "
                           "si existe", "orientacion": {k: mmeta[k] for k in ("world_axes",) if k in mmeta},
                "etiquetas": {"segmentacion": {"recuperacion": info,
                                               "alineacion": "caja de p3_data.load_labels en el volumen completo"}}}
        return img, labels, meta
    raise ValueError(f"{esp['id']}: conjunto sin imagen en gris ({c}); ver la nota de la evaluación")


def reference_check(store: Path, expected: dict[str, np.ndarray]) -> dict:
    """Lectura independiente con zarr-python y validación con ome-zarr-models (modelos 0.6), si están instalados.
    ``expected``: ruta relativa de cada arreglo → lo que debe contener."""
    try:
        import ome_zarr_models
        import zarr
        from ome_zarr_models import v06
    except ImportError as e:
        return {"disponible": False, "motivo": f"no instalado: {e.name}"}
    g = zarr.open_group(str(store), mode="r")
    iguales = all(np.array_equal(g[p][...], a) for p, a in expected.items())
    errores = {}
    for nombre, cls, grp in [("imagen", v06.Image, g), ("labels", v06.Labels, g["labels"])] + [
            (f"labels/{n}", v06.ImageLabel, g["labels"][n]) for n in g["labels"].attrs["ome"]["labels"]]:
        try:
            cls.from_zarr(grp)
        except Exception as e:                          # se registra el texto del validador, sin resumirlo
            errores[nombre] = f"{type(e).__name__}: {e}"
    out = {"disponible": True, "zarr": zarr.__version__, "ome_zarr_models": ome_zarr_models.__version__,
           "arreglos_comparados": len(expected), "zarr_lee_lo_mismo": bool(iguales),
           "modelos_0_6_validos": not errores, "errores": errores}
    try:                                                # lector de ome-zarr-py (el que usa napari)
        import ome_zarr
        from ome_zarr.io import parse_url
        from ome_zarr.reader import Reader
        node = list(Reader(parse_url(str(store)))())[0]
        formas = [list(d.shape) for d in node.data]
        ejes = [a["name"] for a in node.metadata.get("axes", [])]
        out["ome_zarr_py"] = {
            "version": ome_zarr.__version__,
            "formas_de_los_niveles": formas,
            "formas_coinciden": formas == [list(a.shape) for p, a in expected.items() if "/" not in p],
            "ejes_que_entiende": ejes,
            "entiende_coordinateSystems": ejes == ["i0", "i1", "i2"]}
    except ImportError:
        out["ome_zarr_py"] = {"disponible": False}
    return out


def _time(fn):
    t = time.perf_counter()
    out = fn()
    return out, round(time.perf_counter() - t, 3)


def evaluate(data: Path, out: Path, ids: list[str]) -> dict:
    cat = json.loads((ROOT / "portal/bioimagen.json").read_text(encoding="utf-8"))
    v3d = {e["id"]: e for e in json.loads((ROOT / "portal/volumen3d.json").read_text(encoding="utf-8"))["especimenes"]}
    rows = []
    for esp in cat["especimenes"]:
        if esp["id"] not in ids:
            continue
        print(f"{esp['id']} ...", flush=True)
        (img, labels, meta), t_load = _time(lambda: arrays(data, esp))
        img = omezarr.compact(img)
        store = out / f"{esp['id']}.ome.zarr"
        orig_bytes = sum(o["bytes"] for o in esp["original"] if not o["archivo"].endswith((".tag", ".csv", ".txt")))
        meta_ome = {"origen": {"conjunto": esp["conjunto"], "archivos": [
            {"archivo": o["archivo"], "sha256": o["sha256"]} for o in esp["original"]]},
            "licencia": esp["licencia"], "atribucion": esp["atribucion"], "doi": esp["doi"],
            "ejes": esp["ejes"], "espaciado_origen": esp["espaciado_origen"],
            "aviso": "Derivado de evaluación de formato; no es una observación nueva. Solo investigación."}
        summ, t_write = _time(lambda: omezarr.write_image(
            store, img, esp["espaciado_mm"], name=esp["id"], metadata=meta_ome,
            labels={k: {kk: vv for kk, vv in v.items() if kk != "esperado"} for k, v in labels.items()}))
        problems = omezarr.validate(store)
        # ida y vuelta: cada nivel, imagen y etiquetas
        exact = True
        for n in range(len(summ["niveles"])):
            s = 2 ** n
            exact &= np.array_equal(omezarr.read_level(store, n), img[::s, ::s, ::s])
            for k, v in labels.items():
                exact &= np.array_equal(omezarr.read_level(store, n, k), v["array"][::s, ::s, ::s])
        for k, v in labels.items():               # la máscara del archivo, sin compactar
            exact &= np.array_equal(omezarr.read_level(store, 0, k).astype(v["esperado"].dtype), v["esperado"])
        expected = {str(n): img[::2 ** n, ::2 ** n, ::2 ** n] for n in range(len(summ["niveles"]))}
        for k, v in labels.items():
            expected.update({f"labels/{k}/{n}": v["array"][::2 ** n, ::2 ** n, ::2 ** n]
                             for n in range(len(summ["niveles"]))})
        ref = reference_check(store, expected)
        full, t_read = _time(lambda: omezarr.read_level(store, 0))
        del full
        mid = img.shape[0] // 2
        st: dict = {}
        _, t_slice = _time(lambda: omezarr.read_level(store, 0, region=(slice(mid, mid + 1), slice(None), slice(None)),
                                                     stats=st))
        lv = next(n for n, x in enumerate(summ["niveles"]) if max(x["forma"]) <= VISTA_LADO)
        vista = summ["niveles"][lv]["bytes"] + sum(r[lv]["bytes"] for r in summ["etiquetas"].values())
        mos = v3d.get(esp["id"])
        rows.append({
            "id": esp["id"], "conjunto": esp["conjunto"], "forma": list(img.shape),
            "tipo_guardado": str(img.dtype), "procedencia": meta,
            "original_bytes": orig_bytes, "omezarr_bytes": omezarr.store_bytes(store),
            "niveles": summ["niveles"], "etiquetas": summ["etiquetas"],
            "ida_y_vuelta_exacta": bool(exact), "problemas_estructurales": problems, "referencia": ref,
            "tiempos_s": {"lectura_original": t_load, "escritura": t_write, "lectura_nivel0": t_read,
                          "corte_central_nivel0": t_slice},
            "corte_central": {"eje": 0, "indice": mid, **st},
            "vista_general": {"nivel": lv, "forma": summ["niveles"][lv]["forma"], "bytes": vista,
                              "mosaicos_visor_bytes": (mos["etiquetas"]["bytes"] + (mos["imagen"]["bytes"]
                                                       if mos["imagen"] else 0)) if mos else None,
                              "mosaicos_visor_forma": mos["forma"] if mos else None}})
        print(f"  exacta={exact} problemas={len(problems)} referencia={ref.get('modelos_0_6_validos')} "
              f"{rows[-1]['original_bytes'] / 1e6:.1f} MB -> "
              f"{rows[-1]['omezarr_bytes'] / 1e6:.1f} MB, escritura {t_write} s", flush=True)
    return {
        "version": 1, "generado": date.today().isoformat(),
        "generador": {"script": "scripts/evaluar_omezarr.py", "blob": bio.git_blob(Path(__file__)),
                      "modulo": "src/geovida/omezarr.py", "modulo_blob": bio.git_blob(ROOT / "src/geovida/omezarr.py")},
        "especificacion": {"ome_zarr": omezarr.OME_VERSION, "zarr": 3,
                           "url": "https://ngff.openmicroscopy.org/specifications/0.6/"},
        "parametros": {"fragmento": omezarr.CHUNK, "gzip": omezarr.GZIP_LEVEL, "min_lado": omezarr.MIN_LADO,
                       "piramide": "submuestreo de paso 2 sin interpolar"},
        "entorno": {"python": platform.python_version(), "numpy": np.__version__, "sistema": platform.system()},
        "comprobacion": ("Dos comprobaciones. omezarr.validate: reglas estructurales propias de OME-Zarr 0.6 y Zarr "
                         "v3 (no es el validador oficial). «referencia»: lectura con zarr-python y validación con los "
                         "modelos 0.6 de ome-zarr-models, cuando están instalados (no son dependencias del proyecto)"),
        "aviso": "Evaluación de formato. Los originales no se tocan. Solo investigación; sin uso clínico.",
        "especimenes": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "results/omezarr"))
    ap.add_argument("--report", default=str(REPORT))
    ap.add_argument("--ids", nargs="*", default=DEFAULT_IDS)
    a = ap.parse_args(argv)
    rep = evaluate(Path(a.data), Path(a.out), a.ids)
    Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"informe: {a.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
