"""OME-Zarr 0.6 (Zarr v3) sin dependencias: escritura, lectura y comprobación estructural (GEOVIDA 2.0, bloque II).

Para qué existe
---------------
El bloque II pide *evaluar* OME-Zarr como formato de acceso multiescala, con la especificación estable vigente (0.6),
sin destruir ni reemplazar los originales. Este módulo es la herramienta de esa evaluación: convierte un volumen ya
leído por los lectores del proyecto (NIfTI, MINC, NRRD) en un almacén OME-Zarr aparte, lo vuelve a leer y comprueba
que lo leído es idéntico, vóxel a vóxel, a lo escrito.

No depende de ``zarr`` ni de ``ome-zarr-py`` (no son requisitos del proyecto): escribe los JSON y los fragmentos según la especificación
(Zarr v3 core, códec ``bytes`` + ``gzip``; OME-Zarr 0.6: ``coordinateSystems``, ``datasets`` con ``input``/``output``,
grupo ``labels`` e ``image-label``). :func:`validate` comprueba las reglas estructurales de la especificación que el
módulo usa; **no es el validador oficial**. La validación de referencia (zarr-python y los modelos 0.6 de
``ome-zarr-models``) la hace ``scripts/evaluar_omezarr.py`` cuando esas bibliotecas están instaladas.

Qué NO hace
-----------
* No modifica ni sustituye ningún original y no se invoca desde ningún flujo de análisis.
* La pirámide se hace por submuestreo de paso 2 (el vóxel ``(i, j, k)`` del nivel ``n`` es el
  ``(i·2ⁿ, j·2ⁿ, k·2ⁿ)`` del nivel 0), sin promediar ni interpolar, igual que el visor volumétrico. Los niveles
  gruesos son vistas, no medidas.
* Los ejes se llaman ``i0``, ``i1`` e ``i2`` (los del arreglo tal como lo da el lector), no ``z``, ``y``, ``x``: el
  módulo no reorienta y no afirma una orientación anatómica. La orientación del original, cuando el lector la da,
  queda como dato en ``metadata``.
"""
from __future__ import annotations

import gzip
import itertools
import json
from pathlib import Path

import numpy as np

OME_VERSION = "0.6"
CHUNK = 64              # lado del fragmento cúbico
MIN_LADO = 64           # se añaden niveles mientras el lado mayor supere este valor
GZIP_LEVEL = 5

_DTYPES = {np.dtype(t): t for t in ("bool", "int8", "int16", "int32", "int64", "uint8", "uint16", "uint32",
                                    "uint64", "float32", "float64")}
_INT_DTYPES = ("int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64")
_SPACE_UNITS = {"millimeter", "micrometer", "nanometer", "meter", "centimeter"}


# ---------------------------------------------------------------------------------------------- utilidades


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def compact(arr: np.ndarray) -> np.ndarray:
    """El tipo entero más pequeño que representa ``arr`` sin pérdida; si no hay ninguno, ``arr`` tal cual.

    Los lectores devuelven float32 aunque el archivo guarde enteros; esto evita comparar tamaños injustamente. La
    conversión solo se hace si el resultado, devuelto a float, es exactamente igual al de entrada.
    """
    if arr.dtype.kind in "iub":
        return arr
    if not np.all(np.isfinite(arr)):
        return arr
    lo, hi = float(arr.min()), float(arr.max())
    for t in ("uint8", "int8", "uint16", "int16", "uint32", "int32"):
        info = np.iinfo(t)
        if lo >= info.min and hi <= info.max:
            cand = arr.astype(t)
            if np.array_equal(cand.astype(arr.dtype), arr):
                return cand
            return arr          # en rango pero con decimales: no es entero
    return arr


def pyramid(arr: np.ndarray, min_lado: int = MIN_LADO) -> list[np.ndarray]:
    """Nivel 0 y los submuestreos de paso 2 hasta que el lado mayor sea ≤ ``min_lado`` (sin interpolar)."""
    levels = [arr]
    while max(levels[-1].shape) > min_lado:
        levels.append(np.ascontiguousarray(levels[-1][::2, ::2, ::2]))
    return levels


# ---------------------------------------------------------------------------------------------- arreglos Zarr v3


def write_array(path: Path, arr: np.ndarray, chunk: int = CHUNK, level: int = GZIP_LEVEL,
                dimension_names: list[str] | None = None) -> dict:
    """Escribe un arreglo Zarr v3 (``zarr.json`` + fragmentos ``c/i/j/k`` comprimidos con gzip).

    Los fragmentos que solo contienen el valor de relleno (0) no se escriben: la especificación los lee como relleno.
    Devuelve el recuento de fragmentos y bytes escritos.
    """
    if arr.dtype not in _DTYPES:
        raise ValueError(f"tipo sin correspondencia en Zarr v3: {arr.dtype}")
    path = Path(path)
    shape = list(arr.shape)
    chunks = [min(chunk, n) for n in shape]
    meta = {
        "zarr_format": 3, "node_type": "array", "shape": shape, "data_type": _DTYPES[arr.dtype],
        "chunk_grid": {"name": "regular", "configuration": {"chunk_shape": chunks}},
        "chunk_key_encoding": {"name": "default", "configuration": {"separator": "/"}},
        "fill_value": False if arr.dtype == bool else 0,
        "codecs": [{"name": "bytes", "configuration": {"endian": "little"}},
                   {"name": "gzip", "configuration": {"level": level}}],
        "dimension_names": dimension_names or [f"i{d}" for d in range(arr.ndim)],
    }
    _write_json(path / "zarr.json", meta)
    written = total = nbytes = 0
    grid = [range(-(-n // c)) for n, c in zip(shape, chunks)]
    le = arr.dtype.newbyteorder("<")
    for idx in itertools.product(*grid):
        total += 1
        sl = tuple(slice(i * c, (i + 1) * c) for i, c in zip(idx, chunks))
        block = arr[sl]
        if not block.any():
            continue
        full = np.zeros(chunks, arr.dtype)        # los fragmentos del borde se rellenan hasta el tamaño completo
        full[tuple(slice(0, s) for s in block.shape)] = block
        data = gzip.compress(np.ascontiguousarray(full, dtype=le).tobytes(order="C"), compresslevel=level, mtime=0)
        dest = path.joinpath("c", *map(str, idx))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        written += 1
        nbytes += len(data)
    return {"fragmentos": total, "fragmentos_escritos": written, "bytes": nbytes}


def read_array(path: Path, region: tuple[slice, ...] | None = None, stats: dict | None = None) -> np.ndarray:
    """Lee un arreglo escrito por :func:`write_array` (o cualquier Zarr v3 con rejilla regular, clave por defecto,
    ``bytes`` y, opcionalmente, ``gzip``). ``region``: cortes con paso 1; solo se leen los fragmentos que tocan.
    ``stats`` (opcional) recibe cuántos fragmentos y bytes comprimidos se leyeron."""
    path = Path(path)
    meta = _read_json(path / "zarr.json")
    if meta.get("zarr_format") != 3 or meta.get("node_type") != "array":
        raise ValueError(f"{path}: no es un arreglo Zarr v3")
    if meta["chunk_grid"]["name"] != "regular" or meta["chunk_key_encoding"]["name"] != "default":
        raise ValueError(f"{path}: rejilla o codificación de claves no admitidas")
    sep = meta["chunk_key_encoding"].get("configuration", {}).get("separator", "/")
    names = [c["name"] for c in meta["codecs"]]
    if names[0] != "bytes" or any(n not in ("bytes", "gzip") for n in names):
        raise ValueError(f"{path}: códecs no admitidos: {names}")
    endian = meta["codecs"][0].get("configuration", {}).get("endian", "little")
    dtype = np.dtype(meta["data_type"]).newbyteorder("<" if endian == "little" else ">")
    shape, chunks = meta["shape"], meta["chunk_grid"]["configuration"]["chunk_shape"]
    region = region or tuple(slice(0, n) for n in shape)
    region = tuple(slice(*s.indices(n)[:2]) for s, n in zip(region, shape))
    out = np.full([s.stop - s.start for s in region], meta["fill_value"], dtype=dtype.newbyteorder("="))
    ranges = [range(s.start // c, -(-s.stop // c)) for s, c in zip(region, chunks)]
    nread = nbytes = 0
    for idx in itertools.product(*ranges):
        key = path / ("c" + sep + sep.join(map(str, idx))) if sep != "/" else path.joinpath("c", *map(str, idx))
        if not key.exists():
            continue
        raw = key.read_bytes()
        nread += 1
        nbytes += len(raw)
        if "gzip" in names:
            raw = gzip.decompress(raw)
        block = np.frombuffer(raw, dtype=dtype).reshape(chunks)
        src, dst = [], []
        for i, c, s in zip(idx, chunks, region):
            lo, hi = max(i * c, s.start), min((i + 1) * c, s.stop)
            src.append(slice(lo - i * c, hi - i * c))
            dst.append(slice(lo - s.start, hi - s.start))
        out[tuple(dst)] = block[tuple(src)]
    if stats is not None:
        stats.update(fragmentos_leidos=nread, bytes_leidos=nbytes)
    return out


# ---------------------------------------------------------------------------------------------- OME-Zarr 0.6


def _multiscales(name: str, n_levels: int, voxel_mm: list[float] | None, cs_name: str, metadata: dict) -> dict:
    axes = []
    for d in range(3):
        ax = {"name": f"i{d}", "type": "space"}
        if voxel_mm is not None:
            ax["unit"] = "millimeter"
        axes.append(ax)
    base = voxel_mm if voxel_mm is not None else [1.0, 1.0, 1.0]
    datasets = [{"path": str(n), "coordinateTransformations": [
        {"type": "scale", "scale": [float(v) * 2 ** n for v in base],
         "input": {"path": str(n)}, "output": {"name": cs_name}}]} for n in range(n_levels)]
    return {"name": name, "coordinateSystems": [{"name": cs_name, "axes": axes}], "datasets": datasets,
            "type": "submuestreo de paso 2 sin interpolar", "metadata": metadata}


def write_image(root: Path, image: np.ndarray, voxel_mm: list[float] | None, *, name: str,
                labels: dict[str, dict] | None = None, metadata: dict | None = None,
                min_lado: int = MIN_LADO, chunk: int = CHUNK) -> dict:
    """Escribe una imagen 3D OME-Zarr 0.6 con su pirámide y, opcionalmente, imágenes de etiquetas.

    ``labels``: ``{nombre: {"array": entero 3D de la misma forma, "colors": [...], "properties": [...]}}``.
    ``voxel_mm`` None: sin unidad (escala 1 en vóxeles); el sistema de coordenadas se llama ``indices``.
    Devuelve el resumen de lo escrito (niveles, formas, fragmentos y bytes)."""
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"{root}: ya existe y no está vacío; no se sobrescribe")
    if image.ndim != 3:
        raise ValueError("solo volúmenes 3D")
    cs_name = "fisico" if voxel_mm is not None else "indices"
    levels = pyramid(image, min_lado)
    summary = {"niveles": [], "etiquetas": {}}
    for n, lv in enumerate(levels):
        rec = write_array(root / str(n), lv, chunk)
        summary["niveles"].append({"forma": list(lv.shape), **rec})
    ome = {"version": OME_VERSION,
           "multiscales": [_multiscales(name, len(levels), voxel_mm, cs_name, metadata or {})]}
    _write_json(root / "zarr.json", {"zarr_format": 3, "node_type": "group", "attributes": {"ome": ome}})
    if labels:
        _write_json(root / "labels" / "zarr.json", {"zarr_format": 3, "node_type": "group", "attributes": {
            "ome": {"version": OME_VERSION, "labels": list(labels)}}})
        for lname, spec in labels.items():
            arr = spec["array"]
            if arr.shape != image.shape:
                raise ValueError(f"etiquetas {lname}: forma {arr.shape} ≠ imagen {image.shape}")
            if arr.dtype.name not in _INT_DTYPES:
                raise ValueError(f"etiquetas {lname}: tipo {arr.dtype} no entero")
            lroot = root / "labels" / lname
            llev = pyramid(arr, min_lado)
            assert len(llev) == len(levels)
            recs = []
            for n, lv in enumerate(llev):
                recs.append({"forma": list(lv.shape), **write_array(lroot / str(n), lv, chunk)})
            img_label = {"colors": spec.get("colors", []), "source": {"image": "../../"}}
            if spec.get("properties"):
                img_label["properties"] = spec["properties"]
            lome = {"version": OME_VERSION,
                    "multiscales": [_multiscales(lname, len(llev), voxel_mm, cs_name, {})],
                    "image-label": img_label}
            _write_json(lroot / "zarr.json", {"zarr_format": 3, "node_type": "group", "attributes": {"ome": lome}})
            summary["etiquetas"][lname] = recs
    return summary


def read_level(root: Path, level: int = 0, label: str | None = None, region=None, stats: dict | None = None):
    """Lee un nivel de la imagen (o de una imagen de etiquetas) de un almacén escrito por :func:`write_image`."""
    base = Path(root) if label is None else Path(root) / "labels" / label
    ms = _read_json(base / "zarr.json")["attributes"]["ome"]["multiscales"][0]
    return read_array(base / ms["datasets"][level]["path"], region, stats)


def store_bytes(root: Path) -> int:
    return sum(p.stat().st_size for p in Path(root).rglob("*") if p.is_file())


# ---------------------------------------------------------------------------------------------- comprobación


def _check_multiscales(base: Path, ome: dict, where: str, problems: list[str]) -> list[list[int]]:
    if ome.get("version") != OME_VERSION:
        problems.append(f"{where}: ome.version debe ser «{OME_VERSION}»")
    ms = ome.get("multiscales")
    if not isinstance(ms, list) or not ms:
        problems.append(f"{where}: falta multiscales")
        return []
    m = ms[0]
    css = m.get("coordinateSystems")
    if not isinstance(css, list) or not css:
        problems.append(f"{where}: coordinateSystems es obligatorio")
        return []
    names = [c.get("name") for c in css]
    if any(not n for n in names) or len(set(names)) != len(names):
        problems.append(f"{where}: los nombres de coordinateSystems deben existir y ser únicos")
    axes = css[0].get("axes", [])
    if not 2 <= len(axes) <= 5:
        problems.append(f"{where}: entre 2 y 5 ejes")
    if sum(a.get("type") == "space" for a in axes) not in (2, 3):
        problems.append(f"{where}: dos o tres ejes de tipo space")
    for a in axes:
        if a.get("type") == "space" and "unit" in a and a["unit"] not in _SPACE_UNITS:
            problems.append(f"{where}: unidad espacial no reconocida: {a['unit']}")
    shapes = []
    for d in m.get("datasets", []):
        if "path" not in d or "coordinateTransformations" not in d:
            problems.append(f"{where}: cada dataset necesita path y coordinateTransformations")
            continue
        ct = d["coordinateTransformations"]
        if len(ct) != 1 or ct[0].get("type") not in ("scale", "identity", "sequence"):
            problems.append(f"{where}/{d['path']}: una transformación scale, identity o sequence")
        else:
            t = ct[0]
            if t.get("input") != {"path": d["path"]} or t.get("output", {}).get("name") not in names:
                problems.append(f"{where}/{d['path']}: input/output de la transformación incorrectos")
            if t["type"] == "scale" and len(t.get("scale", [])) != len(axes):
                problems.append(f"{where}/{d['path']}: la escala debe tener un valor por eje")
        arr = base / d["path"] / "zarr.json"
        if not arr.exists():
            problems.append(f"{where}/{d['path']}: falta el arreglo")
            continue
        am = _read_json(arr)
        if am.get("zarr_format") != 3 or am.get("node_type") != "array":
            problems.append(f"{where}/{d['path']}: no es un arreglo Zarr v3")
        if len(am.get("shape", [])) != len(axes):
            problems.append(f"{where}/{d['path']}: dimensiones ≠ número de ejes")
        shapes.append(am.get("shape", []))
    for a, b in zip(shapes, shapes[1:]):
        if np.prod(b) > np.prod(a):
            problems.append(f"{where}: los datasets deben ir de mayor a menor resolución")
    return shapes


def validate(root: Path) -> list[str]:
    """Reglas estructurales de OME-Zarr 0.6 y Zarr v3 que usa este módulo. Lista vacía = sin problemas.

    Comprobación propia, no el validador oficial de la especificación."""
    root = Path(root)
    problems: list[str] = []
    g = _read_json(root / "zarr.json")
    if g.get("zarr_format") != 3 or g.get("node_type") != "group":
        return ["raíz: debe ser un grupo Zarr v3"]
    ome = g.get("attributes", {}).get("ome", {})
    shapes = _check_multiscales(root, ome, "imagen", problems)
    lab = root / "labels" / "zarr.json"
    if lab.exists():
        lo = _read_json(lab).get("attributes", {}).get("ome", {})
        if lo.get("version") != OME_VERSION:
            problems.append("labels: ome.version")
        for name in lo.get("labels", []):
            lg = _read_json(root / "labels" / name / "zarr.json")["attributes"]["ome"]
            lshapes = _check_multiscales(root / "labels" / name, lg, f"labels/{name}", problems)
            if len(lshapes) != len(shapes):
                problems.append(f"labels/{name}: debe tener tantos niveles como la imagen")
            for n, ds in enumerate(lg.get("multiscales", [{}])[0].get("datasets", [])):
                dt = _read_json(root / "labels" / name / ds["path"] / "zarr.json")["data_type"]
                if dt not in _INT_DTYPES:
                    problems.append(f"labels/{name}/{ds['path']}: tipo {dt} no entero")
            il = lg.get("image-label")
            if not isinstance(il, dict):
                problems.append(f"labels/{name}: falta image-label")
                continue
            for c in il.get("colors", []):
                if not isinstance(c.get("label-value"), int):
                    problems.append(f"labels/{name}: color sin label-value entero")
                rgba = c.get("rgba")
                if rgba is not None and (len(rgba) != 4 or any(not 0 <= int(v) <= 255 for v in rgba)):
                    problems.append(f"labels/{name}: rgba fuera de 0–255")
            for p in il.get("properties", []):
                if not isinstance(p.get("label-value"), int):
                    problems.append(f"labels/{name}: propiedad sin label-value entero")
            cv = {c.get("label-value") for c in il.get("colors", [])}
            pv = {p.get("label-value") for p in il.get("properties", [])}
            if cv and pv and cv != pv:
                problems.append(f"labels/{name}: colors y properties no tienen los mismos label-value "
                                f"(solo en colors: {sorted(cv - pv)}; solo en properties: {sorted(pv - cv)})")
    return problems
