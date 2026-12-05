"""Lectores NRRD (``.nrrd``, ``.nhdr``) y MetaImage (``.mha``, ``.mhd``) para volúmenes 3D (Mandato V6.0 §18).

Devuelven lo mismo que ``realdata.load_volume``: ``(volumen float32 indexado [i, j, k], vóxel en mm, metadatos)``, y
``header`` devuelve ``(forma, afín índice → mundo, unidades declaradas)`` como ``calibcheck.read_header``. Así
``realdata.load_pair`` y la comprobación de cabeceras funcionan igual con estos formatos.

Reglas:
* **Las unidades no se suponen.** MetaImage no tiene campo de unidades y NRRD solo a veces (``space units``). Si no
  están, ``meta["unit_known"]`` es falso y la comprobación de cabeceras exige una declaración citada
  (``declared_units``), igual que con NIfTI sin unidades. Unidades admitidas: mm, um/µm, m.
* **Sin conversión silenciosa de sistemas de coordenadas.** El afín se da en el espacio que declara el archivo
  (``meta["space"]``; ITK usa LPS y NIfTI RAS). Mezclar formatos en un par imagen–máscara puede dar orientaciones
  distintas, y ``calibcheck`` lo marcará: es el comportamiento prudente.
* Codificaciones: NRRD ``raw`` y ``gzip``; MetaImage sin comprimir o con zlib. Cualquier otra cosa se rechaza con
  un error claro. Archivos de datos separados: solo un nombre relativo en la misma carpeta que la cabecera.
* Contrastado con SimpleITK en ``tests/test_formats.py``: mismo volumen, vóxel, origen y dirección.
"""
from __future__ import annotations

import gzip
import zlib
from pathlib import Path

import numpy as np

NRRD_SUFFIXES = (".nrrd", ".nhdr")
META_SUFFIXES = (".mha", ".mhd")
SUFFIXES = NRRD_SUFFIXES + META_SUFFIXES

_UNIT_MM = {"mm": 1.0, "millimeter": 1.0, "millimeters": 1.0, "um": 1e-3, "µm": 1e-3, "micron": 1e-3, "microns": 1e-3,
            "m": 1e3, "meter": 1e3}
_NRRD_TYPES = {
    "uchar": "u1", "unsigned char": "u1", "uint8": "u1", "uint8_t": "u1",
    "signed char": "i1", "char": "i1", "int8": "i1", "int8_t": "i1",
    "short": "i2", "short int": "i2", "signed short": "i2", "int16": "i2", "int16_t": "i2",
    "ushort": "u2", "unsigned short": "u2", "uint16": "u2", "uint16_t": "u2",
    "int": "i4", "signed int": "i4", "int32": "i4", "int32_t": "i4",
    "uint": "u4", "unsigned int": "u4", "uint32": "u4", "uint32_t": "u4",
    "longlong": "i8", "int64": "i8", "int64_t": "i8", "ulonglong": "u8", "uint64": "u8", "uint64_t": "u8",
    "float": "f4", "double": "f8",
}
_META_TYPES = {"MET_UCHAR": "u1", "MET_CHAR": "i1", "MET_USHORT": "u2", "MET_SHORT": "i2", "MET_UINT": "u4",
               "MET_INT": "i4", "MET_ULONG_LONG": "u8", "MET_LONG_LONG": "i8", "MET_FLOAT": "f4", "MET_DOUBLE": "f8"}


class FormatError(ValueError):
    """El archivo no se puede leer con garantías."""


def _detached(header_path: Path, name: str) -> Path:
    p = Path(name)
    if p.is_absolute() or p.name != name:
        raise FormatError(f"{header_path.name}: archivo de datos fuera de la carpeta de la cabecera ({name}); no se admite")
    f = header_path.parent / p
    if not f.exists():
        raise FormatError(f"{header_path.name}: falta el archivo de datos {name}")
    return f


def _to_ijk(flat: np.ndarray, sizes) -> np.ndarray:
    """Datos con el primer eje variando más rápido → matriz [i, j, k]."""
    n = int(np.prod(sizes))
    if flat.size < n:
        raise FormatError(f"datos incompletos: {flat.size} de {n} elementos")
    return flat[:n].reshape(tuple(sizes[::-1])).transpose(tuple(range(len(sizes) - 1, -1, -1)))


def _units(raw: list[str] | None) -> tuple[float, bool, list | None]:
    if not raw:
        return 1.0, False, None
    u = {s.strip().strip('"').lower() for s in raw}
    if len(u) != 1 or next(iter(u)) not in _UNIT_MM:
        raise FormatError(f"unidades espaciales no admitidas o mezcladas: {raw}")
    return _UNIT_MM[next(iter(u))], True, raw


def _finish(arr, spacing_native, factor, unit_known, unit_raw, affine, fmt, space, dtype, path):
    arr = np.squeeze(arr)
    if arr.ndim != 3:
        raise FormatError(f"{Path(path).name}: se esperaba un volumen 3D, forma {arr.shape}")
    spacing = tuple(float(s) * factor for s in spacing_native)
    if any(not np.isfinite(s) or s <= 0 for s in spacing):
        raise FormatError(f"{Path(path).name}: vóxel no válido {spacing}")
    aff = np.array(affine, float)
    aff[:3, :] *= factor
    aff[:3, 3] = np.array(affine, float)[:3, 3] * factor
    meta = {"format": fmt, "unit": unit_raw, "unit_known": unit_known, "space": space, "dtype": dtype,
            "zooms_raw": [float(s) for s in spacing_native], "affine": aff.tolist()}
    return arr.astype(np.float32), spacing, meta


# --- NRRD --------------------------------------------------------------------------------------------------

def _nrrd_header(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    if not raw.startswith(b"NRRD000"):
        raise FormatError(f"{path.name}: no es NRRD (falta la firma NRRD000x)")
    sep = raw.find(b"\n\n")
    if sep < 0:
        sep = raw.find(b"\r\n\r\n")
        body = raw[sep + 4:] if sep >= 0 else b""
    else:
        body = raw[sep + 2:]
    head = {}
    for line in raw[:sep].decode("latin-1").splitlines()[1:]:
        if not line or line.startswith("#"):
            continue
        if ":=" in line:
            continue                                   # pares clave/valor libres
        if ":" in line:
            k, v = line.split(":", 1)
            head[k.strip().lower()] = v.strip()
    return head, body


def _vectors(s: str):
    out = []
    for tok in s.replace(") (", ")|(").split("|") if "(" in s else s.split():
        tok = tok.strip()
        if tok == "none":
            out.append(None)
        else:
            out.append([float(x) for x in tok.strip("()").split(",")])
    return out


def _nrrd_geometry(head: dict):
    sizes = [int(x) for x in head["sizes"].split()]
    if "space directions" in head:
        dirs = [d for d in _vectors(head["space directions"]) if d is not None]
        if len(dirs) != 3:
            raise FormatError("se esperaban 3 direcciones espaciales")
        m = np.array(dirs, float).T                      # columnas = ejes i, j, k (ya incluyen el vóxel)
        spacing = np.linalg.norm(m, axis=0)
        origin = _vectors(head["space origin"])[0] if "space origin" in head else [0.0, 0.0, 0.0]
    elif "spacings" in head:
        spacing = np.array([float(x) for x in head["spacings"].split()][:3])
        m = np.diag(spacing)
        origin = [0.0, 0.0, 0.0]
    else:
        raise FormatError("NRRD sin vóxel: faltan 'space directions' y 'spacings'")
    aff = np.eye(4)
    aff[:3, :3] = m
    aff[:3, 3] = origin
    units = head.get("space units")
    return sizes, spacing, aff, ([u for u in units.replace('"', " ").split()] if units else None)


def header_nrrd(path) -> tuple[tuple[int, ...], np.ndarray, bool]:
    path = Path(path)
    head, _ = _nrrd_header(path)
    sizes, spacing, aff, units = _nrrd_geometry(head)
    factor, known, _ = _units(units)
    aff[:3, :] *= factor
    return tuple(sizes), aff, known


def read_nrrd(path):
    path = Path(path)
    head, body = _nrrd_header(path)
    t = head.get("type", "").lower()
    if t not in _NRRD_TYPES:
        raise FormatError(f"{path.name}: tipo NRRD no admitido: {t!r}")
    enc = head.get("encoding", "raw").lower()
    if "data file" in head or "datafile" in head:
        body = _detached(path, head.get("data file", head.get("datafile"))).read_bytes()
    if enc in ("gzip", "gz"):
        body = gzip.decompress(body)
    elif enc != "raw":
        raise FormatError(f"{path.name}: codificación no admitida: {enc}")
    dt = np.dtype(_NRRD_TYPES[t])
    if dt.itemsize > 1:
        dt = dt.newbyteorder(">" if head.get("endian", "little").lower() == "big" else "<")
    sizes, spacing, aff, units = _nrrd_geometry(head)
    factor, known, raw_units = _units(units)
    arr = _to_ijk(np.frombuffer(body, dtype=dt), sizes)
    return _finish(arr, spacing, factor, known, raw_units, aff, "NRRD", head.get("space"), t, path)


# --- MetaImage -----------------------------------------------------------------------------------------------

def _meta_header(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    key = raw.find(b"ElementDataFile")
    if key < 0:
        raise FormatError(f"{path.name}: no es MetaImage (falta ElementDataFile)")
    nl = raw.find(b"\n", key)
    head = {}
    for line in raw[:nl].decode("latin-1").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            head[k.strip()] = v.strip()
    return head, raw[nl + 1:]


def _meta_geometry(head: dict):
    if int(head.get("NDims", "3")) != 3:
        raise FormatError(f"MetaImage con NDims = {head.get('NDims')}; se espera 3")
    sizes = [int(x) for x in head["DimSize"].split()]
    spacing = np.array([float(x) for x in head.get("ElementSpacing", head.get("ElementSize", "1 1 1")).split()])
    tm = head.get("TransformMatrix", head.get("Rotation", head.get("Orientation", "1 0 0 0 1 0 0 0 1")))
    d = np.array([float(x) for x in tm.split()]).reshape(3, 3).T    # ITK guarda los cosenos directores por filas de ejes
    origin = [float(x) for x in head.get("Offset", head.get("Origin", head.get("Position", "0 0 0"))).split()]
    aff = np.eye(4)
    aff[:3, :3] = d @ np.diag(spacing)
    aff[:3, 3] = origin
    return sizes, spacing, aff


def header_meta(path) -> tuple[tuple[int, ...], np.ndarray, bool]:
    head, _ = _meta_header(Path(path))
    sizes, _, aff = _meta_geometry(head)
    return tuple(sizes), aff, False


def read_metaimage(path):
    path = Path(path)
    head, body = _meta_header(path)
    et = head.get("ElementType")
    if et not in _META_TYPES:
        raise FormatError(f"{path.name}: ElementType no admitido: {et}")
    if int(head.get("ElementNumberOfChannels", "1")) != 1:
        raise FormatError(f"{path.name}: solo se admite un canal")
    edf = head.get("ElementDataFile", "")
    if edf != "LOCAL":
        body = _detached(path, edf).read_bytes()
    if head.get("CompressedData", "False").lower() == "true":
        body = zlib.decompress(body)
    dt = np.dtype(_META_TYPES[et])
    if dt.itemsize > 1:
        msb = head.get("BinaryDataByteOrderMSB", head.get("ElementByteOrderMSB", "False")).lower() == "true"
        dt = dt.newbyteorder(">" if msb else "<")
    sizes, spacing, aff = _meta_geometry(head)
    arr = _to_ijk(np.frombuffer(body, dtype=dt), sizes)
    return _finish(arr, spacing, 1.0, False, None, aff, "MetaImage", "LPS (convención ITK)", et, path)


# --- despacho ------------------------------------------------------------------------------------------------

def is_supported(path) -> bool:
    return str(path).lower().endswith(SUFFIXES)


def load(path):
    p = str(path).lower()
    if p.endswith(NRRD_SUFFIXES):
        return read_nrrd(path)
    if p.endswith(META_SUFFIXES):
        return read_metaimage(path)
    raise FormatError(f"formato no admitido por geovida.formats: {path}")


def header(path):
    p = str(path).lower()
    if p.endswith(NRRD_SUFFIXES):
        return header_nrrd(path)
    if p.endswith(META_SUFFIXES):
        return header_meta(path)
    raise FormatError(f"formato no admitido por geovida.formats: {path}")
