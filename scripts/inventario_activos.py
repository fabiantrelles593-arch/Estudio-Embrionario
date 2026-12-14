"""Inventario central de activos de bioimagen (prompt GEOVIDA 2.0, bloque II §2.1–2.2).

Recorre la carpeta de datos local y escribe ``data/manifests/bioimage_assets.json``: un registro por archivo con su
conjunto, espécimen, formato, tamaño, dimensiones, espaciado, unidades, orientación, procedencia, licencia, SHA-256,
estado de disponibilidad y restricciones. Añade los derivados que publica el sitio, los archivos que las listas de
descarga del proyecto declaran pero no están en disco, los archivos externos que un estudio decidió no descargar y
los embriones de H36, que solo tienen metadatos.

Reglas:

* Solo lee cabeceras: nunca las intensidades. Lo que no se pudo leer queda como tal en ``lectura``.
* Ninguna ruta de la máquina: los localizadores son relativos (``data/…`` en local, ``site:…`` en el sitio público,
  una URL o un DOI fuera).
* ``data/private`` (correspondencia y envíos) no es un activo científico: se cuenta en ``excluido``, sin nombres.
* El estado describe la disponibilidad, no la fiabilidad: ningún certificado ni cabecera rechazada oculta un activo
  (las cabeceras rechazadas se anotan en ``restricciones``).

Uso::

    python scripts/inventario_activos.py --data ../Estudio-Embrionario-geovida-v0.1-desde-cero/data
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

OUT = ROOT / "data" / "manifests" / "bioimage_assets.json"
CATALOGUE = ROOT / "portal" / "bioimagen.json"
STAGES = ROOT / "portal" / "estadios.json"

ESTADOS = {
    "AVAILABLE_PUBLIC": "Visible en el sitio público (derivado o imagen autorizada), con su huella",
    "AVAILABLE_RESTRICTED": "En el almacenamiento local, pero la licencia o una decisión del autor impide publicarlo",
    "AVAILABLE_LOCAL_ONLY": "En el almacenamiento local; la licencia permite redistribuirlo, pero el original completo no "
                            "se publica (sitio estático, decisión del 11 dic 2026); puede tener derivados públicos",
    "EXTERNAL_ONLY": "Existe en la fuente externa; el proyecto decidió no descargarlo",
    "METADATA_ONLY": "Solo hay metadatos: no existe una imagen asociada en el proyecto",
    "NOT_DOWNLOADED": "Una lista de descarga del proyecto lo declara, pero no está en el almacenamiento local",
    "MISSING": "Un catálogo publicado lo declara y el archivo no está donde debería",
    "FORMAT_UNSUPPORTED": "Está en disco, pero GEOVIDA no tiene lector para su formato",
    "PENDING_VERIFICATION": "Está en disco, pero su huella no coincide con la registrada en la lista de descarga",
}

# Datos de cada conjunto que no están en el catálogo del visor (modalidad de los conjuntos sin fichas en el visor).
MODALITY = {
    "hc18": "Ecografía fetal 2D (plano de la cabeza)",
    "mcfb": "Ecografía fetal 2D (planos biométricos)",
    "acouslic": "Barridos ecográficos 2D del abdomen fetal (sonda de bajo coste)",
    "musmorph_atlas": "Atlas promedio de micro-TC con contraste",
    "memos_pesos": "Pesos de red neuronal y datos de ejemplo de SlicerMEMOS",
    "slice2": "Microscopía de lámina de luz (Tribolium); en el proyecto solo hojas de metadatos",
    "h32_alzubaidi": "Ecografía fetal 2D (cabeza)",
    "mtd_anotacion": "Volúmenes para anotación ciega de landmarks (derivados del proyecto)",
}
EXTRA_DATASETS = {
    "h32_alzubaidi": {"nombre": "Large-Scale Annotation Dataset for Fetal Head Biometry (Alzubaidi et al.)",
                      "licencia": "CC BY 4.0", "url": None, "estudios": ["H32"],
                      "especie": "Humano (feto)"},
    "mtd_anotacion": {"nombre": "MT-D: volúmenes cegados para anotación manual de landmarks",
                      "licencia": "Derivados de MusMorph IMPC (CC BY 4.0); el fantoma es sintético",
                      "url": None, "estudios": ["MT-D"], "especie": "Ratón (Mus musculus)"},
}
HUMAN = {"hc18", "mcfb", "acouslic", "h32_alzubaidi"}
SKIP_SUFFIXES = (".ok",)          # marcas de descarga completada (ACOUSLIC), no activos


def _sha(path: Path, cache: dict) -> str:
    st = path.stat()
    key = f"{path.as_posix()}|{st.st_size}|{int(st.st_mtime)}"
    if key not in cache:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 22), b""):
                h.update(block)
        cache[key] = h.hexdigest()
    return cache[key]


def _fmt(name: str) -> str:
    n = name.lower()
    for suf, label in ((".nii.gz", "NIfTI comprimido"), (".nii", "NIfTI"), (".mnc", "MINC"), (".nrrd", "NRRD"),
                       (".mha.deflate", "MetaImage en flujo deflate crudo (descarga de ACOUSLIC)"), (".mha", "MetaImage"),
                       (".tag", "Landmarks MNI .tag"), (".png", "PNG"), (".tar.gz", "Archivo tar.gz"),
                       (".zip", "Archivo ZIP"), (".csv", "CSV"), (".xlsx", "Hoja Excel"), (".txt", "Texto"),
                       (".json", "JSON"), (".pth", "Pesos de PyTorch"), (".ctbl", "Tabla de colores de Slicer"),
                       (".md", "Markdown"), (".pdf", "PDF")):
        if n.endswith(suf):
            return label
    return "Desconocido"


# Formatos con imagen: el resto (tablas, textos, archivos comprimidos, pesos) no tiene dimensiones que leer.
IMAGE_FORMATS = {"NIfTI", "NIfTI comprimido", "MINC", "NRRD", "MetaImage",
                 "MetaImage en flujo deflate crudo (descarga de ACOUSLIC)", "PNG"}


def _orientation(affine) -> str | None:
    try:
        import nibabel as nib
        return "".join(nib.aff2axcodes(affine))
    except Exception:
        return None


def read_header(path: Path, fmt: str) -> dict:
    """Dimensiones, canales, cortes, espaciado, unidades y orientación desde la cabecera, o el motivo de no poder."""
    import numpy as np
    try:
        if fmt in ("NIfTI", "NIfTI comprimido"):
            import nibabel as nib
            im = nib.load(str(path))
            shape = tuple(int(s) for s in im.shape)
            unit = im.header.get_xyzt_units()[0]
            return {"dimensiones": list(shape[:3]), "canales": int(shape[3]) if len(shape) > 3 else 1,
                    "cortes": shape[2] if len(shape) > 2 else 1,
                    "espaciado": [round(float(z), 6) for z in im.header.get_zooms()[:3]],
                    "unidades": unit if unit not in (None, "unknown") else "no declaradas en la cabecera",
                    "orientacion": _orientation(im.affine), "lectura": "cabecera NIfTI (nibabel)"}
        if fmt == "MINC":
            from geovida.minc import minc_header
            shape, affine, _ = minc_header(path)
            return {"dimensiones": list(shape), "canales": 1, "cortes": shape[0],
                    "espaciado": [round(float(v), 6) for v in np.linalg.norm(affine[:3, :3], axis=0)],
                    "unidades": "mm", "orientacion": _orientation(affine), "lectura": "cabecera MINC (geovida.minc)"}
        if fmt in ("NRRD", "MetaImage"):
            from geovida import formats
            shape, affine, declared = formats.header(path)
            return {"dimensiones": list(shape), "canales": 1, "cortes": shape[-1] if shape else None,
                    "espaciado": [round(float(v), 6) for v in np.linalg.norm(np.asarray(affine)[:3, :3], axis=0)],
                    "unidades": "mm" if declared else "no declaradas en la cabecera",
                    "orientacion": _orientation(np.asarray(affine)), "lectura": "cabecera (geovida.formats)"}
        if fmt.startswith("MetaImage en flujo deflate"):
            from geovida.h29 import header_only
            h = header_only(path)
            dims = [int(v) for v in h.get("DimSize", "").split()] or None
            sp = [float(v) for v in h.get("ElementSpacing", "").split()] or None
            return {"dimensiones": dims, "canales": int(h.get("ElementNumberOfChannels", 1)),
                    "cortes": dims[-1] if dims and len(dims) > 2 else 1, "espaciado": sp,
                    "unidades": "no declaradas en la cabecera", "orientacion": None,
                    "lectura": "cabecera MetaImage descomprimida (geovida.h29.header_only)"}
        if fmt == "PNG":
            from PIL import Image
            with Image.open(path) as im:
                return {"dimensiones": [im.height, im.width], "canales": len(im.getbands()), "cortes": 1,
                        "espaciado": None, "unidades": "sin escala en el archivo", "orientacion": None,
                        "lectura": "cabecera PNG (Pillow)"}
    except Exception as exc:     # el fallo se registra con su causa; el activo sigue en el inventario
        return {"lectura": f"cabecera no leída: {type(exc).__name__}: {str(exc)[:160]}"}
    return {"lectura": "sin dimensiones: no es una imagen"}


def classify(rel: str) -> tuple[str, str | None, str] | None:
    """(conjunto, espécimen, papel) de un archivo bajo data/, o None si no es un activo científico."""
    p = rel.split("/")
    name = p[-1]
    if p[0] == "external" and p[1] == "ieee_qiu2021":
        if name.endswith(".nii"):
            stem = (name.removesuffix(".nii").removesuffix("_BODY_labels").removesuffix("_BV_labels")
                    .removesuffix("_prebv"))
            rol = "máscara manual (BODY)" if "_BODY_labels" in name else (
                "máscara manual (BV)" if "_BV_labels" in name else
                # 11 volúmenes traen «_prebv» donde los demás traen «_BV_labels»; el nombre no dice qué contiene y
                # H11 no lo empareja (docs/PREREGISTRO_H11.md): no se presenta como máscara
                "archivo «_prebv» de contenido no documentado" if name.endswith("_prebv.nii") else "imagen")
            return "qiu2021", stem, rol
        return "qiu2021", None, "archivo original o documentación del conjunto"
    if p[0] == "external" and p[1] == "musmorph":
        sub = p[2]
        if sub in ("atlas", "atlas_github"):
            return "musmorph_atlas", None, "atlas o sus landmarks"
        stem = name.split("_Head_Landmarks")[0].removesuffix(".mnc").removesuffix("_Segs")
        rol = ("landmarks" if name.endswith(".tag") else "segmentación" if "_Segs" in name
               else "metadatos" if sub == "metadata" else "imagen")
        return "musmorph_impc", stem if sub != "metadata" else None, rol
    if p[0] == "external" and p[1] == "matula2021":
        stem = name.split("_")[0] if name.startswith("E") else None
        return "matula2021", stem, "máscaras" if "Masks" in name else "documentación"
    if p[0] == "external" and p[1] == "lama_e145":
        return "lama_e145", "E14_5_atlas_v24_40", "atlas de etiquetas" if name.endswith(".nrrd") else "tabla de etiquetas"
    if p[0] == "external" and p[1] == "memos":
        return "memos_pesos", None, {"model": "pesos de la red", "sample": "volumen de ejemplo",
                                     "support": "tabla de colores"}.get(p[2], "archivo")
    if p[0] == "external" and p[1] == "slice2":
        ds = name.split("-")[1] if name.count("-") >= 2 else None
        return "slice2", ds, "hoja de metadatos"
    if p[0] == "hc18":
        if name.endswith(".png"):
            return "hc18", name.removesuffix(".png").removesuffix("_Annotation"), (
                "anotación de los autores" if "_Annotation" in name else "imagen")
        return "hc18", None, "archivo original o tabla"
    if p[0] == "mcfb":
        return "mcfb", None, "archivo original"
    if p[0] == "acouslic":
        if name.endswith(".mha.deflate"):
            return "acouslic", name.split(".")[0], "máscara" if "/masks/" in rel else "barrido"
        return "acouslic", None, "tabla"
    if p[0] == "h32_alzubaidi":
        return "h32_alzubaidi", None, "lista de nombres o resumen del cribado G0"
    if p[0] == "manual" and p[1] == "mtd":
        if name.endswith(".nii.gz"):
            return "mtd_anotacion", name.removesuffix(".nii.gz"), (
                "fantoma sintético" if name.startswith("P") else "volumen cegado")
        return "mtd_anotacion", None, "plantilla, guía o anotación"
    return None


def _datasets() -> dict:
    cat = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    ds = {d["id"]: d for d in cat["conjuntos"]}
    ds.update(EXTRA_DATASETS)
    return ds


def status_for(conj: str, rol: str) -> tuple[str, str]:
    """Estado y restricción de un archivo original que está en disco. Un original nunca es AVAILABLE_PUBLIC: lo
    público son sus derivados, que tienen registro propio y se enlazan en «derivados_publicos»."""
    if conj == "musmorph_atlas":
        return "AVAILABLE_RESTRICTED", ("Licencia no declarada en la ficha de FaceBase 6-2EPY: no se redistribuye. "
                                        "La lista de descarga del 19 nov anotó «CC BY 4.0»; prevalece la ficha")
    if conj == "memos_pesos":
        return "AVAILABLE_RESTRICTED", "Licencia de los pesos no declarada: no se redistribuyen"
    if conj in ("mcfb", "acouslic"):
        return "AVAILABLE_RESTRICTED", ("CC BY-NC-SA 4.0; el autor decidió no publicar imágenes fetales de este "
                                        "conjunto hasta una revisión adulta (11 dic 2026)")
    if conj == "mtd_anotacion":
        return "AVAILABLE_RESTRICTED", ("Volúmenes cegados de una anotación manual en curso (MT-D): publicarlos "
                                        "rompería el cegado")
    if conj == "h32_alzubaidi":
        return "AVAILABLE_LOCAL_ONLY", "Solo listas de nombres del cribado G0; las imágenes no se descargaron"
    note = "Original completo solo en local (sitio estático sin servidor; decisión del 11 dic 2026)"
    if conj in HUMAN:
        note += "; imagen fetal humana anonimizada por la fuente, no un embrión"
    return "AVAILABLE_LOCAL_ONLY", note


def build(data: Path, cache_path: Path) -> dict:
    data = Path(data)
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    ds = _datasets()
    cat = json.loads(CATALOGUE.read_text(encoding="utf-8"))

    # Derivados públicos y cabeceras por archivo original (catálogo del visor).
    pub_by_original: dict[tuple[str, str], list[str]] = {}
    rejected: dict[str, str] = {}
    for e in cat["especimenes"]:
        files = [f"site:assets/bioimagen/{d['archivo']}" for d in e["derivados"]]
        for o in e["original"]:
            pub_by_original.setdefault((o["archivo"], o["sha256"]), []).extend(files)
        for et in e.get("etiquetas", []):
            cab = et.get("cabecera")
            if cab and not cab["coincide"]:
                suffix = "_BODY_labels.nii" if et["valor"] == 1 else "_BV_labels.nii"
                rejected[e["id"].removeprefix("qiu2021-") + suffix] = cab["motivo"]

    # Casos HC18 publicados en Motor 2D (results/demo, ejecuciones reales del motor).
    hc18_public: set[str] = set()
    hc18_runs: list[dict] = []
    demo_runs = ROOT / "results" / "demo" / "runs.json"
    demo_assets_f = ROOT / "results" / "demo" / "assets.json"
    demo_assets = set(json.loads(demo_assets_f.read_text(encoding="utf-8"))) if demo_assets_f.exists() else set()
    if demo_runs.exists():
        for r in json.loads(demo_runs.read_text(encoding="utf-8")):
            if r["id"].startswith("motor2d.hc18"):
                hc18_runs.append(r)
                for k in ("archivo", "anotacion"):     # la imagen y la anotación de la que salen los contornos
                    if r.get("input", {}).get(k):
                        hc18_public.add(Path(str(r["input"][k]).replace("\\", "/")).name)

    # Huellas declaradas por las listas de descarga del proyecto.
    declared: dict[str, dict] = {}
    for m in sorted((ROOT / "data" / "manifests").glob("*.csv")):
        with open(m, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                declared[row["file"]] = {**row, "lista": f"data/manifests/{m.name}"}

    assets, excluded, seen_names = [], [], set()
    for f in sorted(p for p in data.rglob("*") if p.is_file()):
        rel = f.relative_to(data).as_posix()
        if rel.startswith("private/"):
            continue
        if rel.endswith(SKIP_SUFFIXES):
            continue
        cls = classify(rel)
        if cls is None:
            continue
        conj, esp, rol = cls
        fmt = _fmt(f.name)
        sha = _sha(f, cache)
        seen_names.add(f.name)
        published = [*pub_by_original.get((f.name, sha), [])]
        if conj == "hc18" and f.name in hc18_public:
            published.append("site:motor-2d/ (imagen reducida y contornos; registro «sitio/motor-2d/…»)")
        estado, restr = status_for(conj, rol)
        if published:
            restr += "; vista pública en «derivados_publicos»"
        if f.name in rejected:
            restr += (f"; cabecera distinta de la imagen ({rejected[f.name]}): se muestra con aviso y no se mide "
                      "(ERRATA E34)")
        dec = declared.get(f.name)
        if dec and dec.get("sha256") and dec["sha256"] != sha:
            # Puede ser otra copia con el mismo nombre (p. ej. la de GitHub junto a la de FaceBase): se decide al
            # final, cuando se conocen todas las huellas en disco con ese nombre.
            restr += f"; huella distinta de {dec['lista']} ({dec['sha256'][:12]}…)"
        d = ds.get(conj, {})
        rec = {
            "id": f"{conj}/{rel}", "conjunto": conj, "especimen": esp, "papel": rol, "archivo": f.name,
            "localizador": f"data/{rel}", "formato": fmt, "bytes": f.stat().st_size,
            "dimensiones": None, "canales": None, "cortes": None, "espaciado": None, "unidades": None,
            "orientacion": None, "modalidad": MODALITY.get(conj) or next(
                (e["modalidad"] for e in cat["especimenes"] if e["conjunto"] == conj), None),
            "especie": d.get("especie"), "procedencia": d.get("nombre"), "doi": d.get("url"),
            "licencia": d.get("licencia"), "sha256": sha, "estado": estado, "restricciones": restr,
            "estudios": d.get("estudios", []), "derivados_publicos": published,
        }
        if fmt in IMAGE_FORMATS:
            rec.update(read_header(f, fmt))
        else:
            rec["lectura"] = "sin dimensiones: no es una imagen"
        if fmt == "Desconocido":
            rec["estado"], rec["restricciones"] = "FORMAT_UNSUPPORTED", "GEOVIDA no tiene lector para este formato"
        assets.append(rec)

    # Una huella distinta de la lista solo queda pendiente si ninguna copia en disco con ese nombre coincide.
    on_disk: dict[str, set] = {}
    for a in assets:
        on_disk.setdefault(a["archivo"], set()).add(a["sha256"])
    for a in assets:
        dec = declared.get(a["archivo"])
        if not (dec and dec.get("sha256") and dec["sha256"] != a["sha256"]):
            continue
        if dec["sha256"] in on_disk[a["archivo"]]:
            a["restricciones"] += ("; es otra versión del archivo con el mismo nombre: la copia que declara la lista "
                                   "está en disco y coincide")
        else:
            a["estado"] = "PENDING_VERIFICATION"
            a["restricciones"] += ": ninguna copia en disco coincide; hay que volver a comprobarlo"

    # Declarados en las listas de descarga y ausentes del disco.
    for name, dec in sorted(declared.items()):
        if name in seen_names:
            continue
        conj = {"musmorph_atlas.csv": "musmorph_atlas", "lama_e145.csv": "lama_e145", "slice2.csv": "slice2"}.get(
            Path(dec["lista"]).name, "musmorph_impc")
        d = ds.get(conj, {})
        assets.append({
            "id": f"{conj}/no_descargado/{name}", "conjunto": conj, "especimen": None, "papel": "declarado",
            "archivo": name, "localizador": f"{dec.get('source', '')} {dec.get('record', '')}".strip(),
            "formato": _fmt(name), "bytes": int(dec["bytes"]) if dec.get("bytes") else None, "dimensiones": None,
            "canales": None, "cortes": None, "espaciado": None, "unidades": None, "orientacion": None,
            "modalidad": MODALITY.get(conj), "especie": d.get("especie"), "procedencia": d.get("nombre"),
            "doi": d.get("url"), "licencia": dec.get("license"), "sha256": dec.get("sha256"),
            "estado": "NOT_DOWNLOADED", "restricciones": f"Declarado en {dec['lista']}; no está en el almacenamiento local",
            "estudios": d.get("estudios", []), "derivados_publicos": [], "lectura": "no está en disco"})

    # Derivados que publica el sitio (visor y comparación entre estadios).
    present = ROOT / "results" / "bioimagen"
    for e in cat["especimenes"]:
        d = ds.get(e["conjunto"], {})
        for der in e["derivados"]:
            f = present / der["archivo"]
            assets.append({
                "id": f"sitio/{der['archivo']}", "conjunto": e["conjunto"], "especimen": e["id"],
                "papel": f"derivado: {der['tipo']}, eje {der['eje']}", "archivo": Path(der["archivo"]).name,
                "localizador": f"site:assets/bioimagen/{der['archivo']}", "formato": "PNG",
                "bytes": f.stat().st_size if f.exists() else None, "dimensiones": None, "canales": None,
                "cortes": der.get("cortes"), "espaciado": e.get("espaciado_vista_mm"),
                "unidades": "mm" if e.get("espaciado_vista_mm") else "sin escala declarada",
                "orientacion": None, "modalidad": e.get("modalidad"), "especie": d.get("especie"),
                "procedencia": d.get("nombre"), "doi": d.get("url"), "licencia": d.get("licencia"),
                "sha256": der["sha256"], "estado": "AVAILABLE_PUBLIC" if f.exists() else "MISSING",
                "restricciones": "Derivado de visualización; los cortes no se interpolan" if f.exists()
                else "El catálogo lo declara y no está en results/bioimagen", "estudios": d.get("estudios", []),
                "derivados_publicos": [], "lectura": "catálogo del visor"})
    st = json.loads(STAGES.read_text(encoding="utf-8"))
    for s in st["estadios"]:
        der = s["derivado"]
        f = ROOT / "results" / "estadios" / der["archivo"]
        d = ds.get("matula2021", {})
        assets.append({
            "id": f"sitio/estadios/{Path(der['archivo']).name}", "conjunto": "matula2021",
            "especimen": f"matula2021-{s['estadio']}", "papel": "derivado: volumen engrosado de la comparación entre estadios",
            "archivo": Path(der["archivo"]).name, "localizador": f"site:assets/estadios/{der['archivo']}",
            "formato": "NRRD", "bytes": f.stat().st_size if f.exists() else None, "dimensiones": None,
            "canales": None, "cortes": None, "espaciado": None, "unidades": None, "orientacion": None,
            "modalidad": "Derivado de la máscara de micro-TC", "especie": d.get("especie"),
            "procedencia": d.get("nombre"), "doi": d.get("url"), "licencia": d.get("licencia"),
            "sha256": der.get("sha256"), "estado": "AVAILABLE_PUBLIC" if f.exists() else "MISSING",
            "restricciones": "Derivado de visualización" if f.exists() else "Declarado y ausente de results/estadios",
            "estudios": d.get("estudios", []), "derivados_publicos": [], "lectura": "catálogo de estadios"})

    # Vistas de los casos HC18 en Motor 2D: imagen reducida y contornos, dentro de assets/geodata.js.
    d = ds.get("hc18", {})
    for r in hc18_runs:
        assets.append({
            "id": f"sitio/motor-2d/{r['id']}", "conjunto": "hc18", "especimen": r["input"]["archivo"].removesuffix(".png"),
            "papel": "derivado: imagen reducida con el contorno del motor y el de los autores", "archivo": None,
            "localizador": f"site:assets/geodata.js#demo.assets.{r['id']}", "formato": "PNG en data URI",
            "bytes": None, "dimensiones": None, "canales": None, "cortes": 1, "espaciado": None,
            "unidades": "mm por píxel de la tabla de HC18", "orientacion": None, "modalidad": MODALITY["hc18"],
            "especie": d.get("especie"), "procedencia": d.get("nombre"), "doi": d.get("url"),
            "licencia": d.get("licencia"), "sha256": r["input"].get("sha256"),
            "estado": "AVAILABLE_PUBLIC" if r["id"] in demo_assets else "MISSING",
            "restricciones": ("Ejecución real del motor (results/demo); imagen fetal humana anonimizada por la fuente. "
                              "La huella es la del original") if r["id"] in demo_assets
            else "La ejecución existe y su imagen no está en results/demo/assets.json",
            "estudios": d.get("estudios", []), "derivados_publicos": [], "lectura": "ejecución del motor"})

    # Imágenes que existen fuera y no se descargaron: SLICE-2 (H36) y el cribado H32.
    for r in cat.get("registros_h36", []):
        d = ds.get("slice2", {})
        assets.append({
            "id": f"slice2/{r['id']}", "conjunto": "slice2", "especimen": r["id"], "papel": "embrión (registro H36)",
            "archivo": None, "localizador": f"https://doi.org/{r['doi']}", "formato": None, "bytes": None,
            "dimensiones": None, "canales": None, "cortes": None, "espaciado": None, "unidades": None,
            "orientacion": None, "modalidad": MODALITY["slice2"], "especie": r["especie"],
            "procedencia": d.get("nombre"), "doi": f"https://doi.org/{r['doi']}", "licencia": d.get("licencia"),
            "sha256": None, "estado": "METADATA_ONLY",
            "restricciones": "H36 usó solo los tiempos de inicio de sucesos de la hoja de metadatos; las imágenes "
                             "están en Zenodo y no se descargaron ni se analizaron. No se genera ninguna miniatura",
            "estudios": ["H36"], "derivados_publicos": [], "lectura": "registro del catálogo"})
    summary = data / "h32_alzubaidi" / "g0" / "g0_summary.json"
    if summary.exists():
        d = ds["h32_alzubaidi"]
        for arch, info in sorted(json.loads(summary.read_text(encoding="utf-8")).items()):
            assets.append({
                "id": f"h32_alzubaidi/externo/{arch}", "conjunto": "h32_alzubaidi", "especimen": None,
                "papel": "archivo externo (imágenes)", "archivo": arch, "localizador": "fuente externa del conjunto",
                "formato": "Archivo ZIP", "bytes": info.get("bytes"), "dimensiones": None, "canales": None,
                "cortes": info.get("images"), "espaciado": None, "unidades": None, "orientacion": None,
                "modalidad": MODALITY["h32_alzubaidi"], "especie": d["especie"], "procedencia": d["nombre"],
                "doi": None, "licencia": d["licencia"], "sha256": None, "estado": "EXTERNAL_ONLY",
                "restricciones": "H32 se cerró en G0 sin descargar las imágenes: el conjunto repite HC18 y "
                                 "FETAL_PLANES_DB (1562 de 1565 cortes transtalámicos ya usados)",
                "estudios": ["H32"], "derivados_publicos": [], "lectura": "resumen del cribado G0"})

    priv = data / "private"
    if priv.exists():
        excluded.append({"carpeta": "data/private", "archivos": sum(1 for p in priv.rglob("*") if p.is_file()),
                         "motivo": "Correspondencia y borradores de envío: no son activos científicos y no se listan"})
    other = [p for p in data.rglob("*") if p.is_file() and not p.relative_to(data).as_posix().startswith("private/")
             and classify(p.relative_to(data).as_posix()) is None]
    if other:
        excluded.append({"carpeta": "otras", "archivos": len(other),
                         "motivo": "Archivos de diseño y resultados intermedios sin imagen biológica",
                         "rutas": sorted({p.relative_to(data).parts[0] for p in other})})

    cache_path.write_text(json.dumps(cache, indent=0, sort_keys=True), encoding="utf-8")
    by_state: dict[str, int] = {k: 0 for k in ESTADOS}
    by_set: dict[str, dict[str, int]] = {}
    for a in assets:
        by_state[a["estado"]] += 1
        by_set.setdefault(a["conjunto"], {}).setdefault(a["estado"], 0)
        by_set[a["conjunto"]][a["estado"]] += 1
    ids = [a["id"] for a in assets]
    if len(ids) != len(set(ids)):
        raise SystemExit("identificadores repetidos en el inventario")
    return {
        "version": 1, "generado": date.today().isoformat(), "generador": "scripts/inventario_activos.py",
        "aviso": "Inventario de disponibilidad, no de fiabilidad: ningún certificado ni cabecera rechazada oculta un "
                 "activo. Solo investigación; sin uso clínico.",
        "estados": ESTADOS,
        "resumen": {"registrados": len(assets), "por_estado": by_state, "por_conjunto": by_set,
                    "en_disco": sum(1 for a in assets if a["localizador"].startswith("data/")),
                    "visibles_en_el_sitio": by_state["AVAILABLE_PUBLIC"]},
        "excluido": excluded,
        "activos": assets,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, required=True, help="carpeta data/ con los conjuntos descargados")
    ap.add_argument("--cache", type=Path, help="caché de huellas (por omisión, dentro de --data, fuera de git)")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    inv = build(a.data, a.cache or a.data / ".inventario_sha256_cache.json")
    body = ",\n".join(json.dumps(x, ensure_ascii=False) for x in inv.pop("activos"))
    head = json.dumps(inv, ensure_ascii=False, indent=1)
    a.out.write_text(head[:-2] + ',\n "activos": [\n' + body + "\n ]\n}\n", encoding="utf-8", newline="\n")
    print(json.dumps(inv["resumen"]["por_estado"], ensure_ascii=False))
    print(f"{inv['resumen']['registrados']} activos · {inv['resumen']['visibles_en_el_sitio']} visibles en el sitio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
