"""Volúmenes completos para el visor volumétrico 3D (GEOVIDA 2.0, criterio 4).

Qué hace
--------
Para cada espécimen de ``portal/bioimagen.json`` escribe el volumen entero, submuestreado por un paso entero, como un
mosaico PNG de todos los cortes del eje 0 (imagen en gris y, aparte, etiquetas con el número de etiqueta como valor):

* el paso es ``paso_vista × m``, con ``m`` el menor entero que deja el lado mayor en ≤ ``MAX_LADO`` vóxeles; el
  vóxel ``(i, j, k)`` del volumen es el vóxel ``(i·paso, j·paso, k·paso)`` del original, sin interpolar;
* la imagen usa la misma ventana de intensidad que las tiras del visor (la de la ficha), así que el gris es el mismo;
* antes de escribir, comprueba que cada corte de las tiras publicadas que cae en la rejilla del volumen coincide
  vóxel a vóxel con el corte del volumen (imagen y etiquetas, en los tres ejes) y registra cuántos comparó;
* comprueba la huella SHA-256 de cada original contra la ficha antes de leerlo.

Escribe ``<out>/files/<id>/vol3d_imagen.png`` y ``vol3d_etiquetas.png`` (no versionados: son imágenes) y la ficha
``portal/volumen3d.json`` (versionada), con el paso, la forma, el espaciado, el mosaico y la huella de cada archivo.

Qué NO hace
-----------
* No mide nada ni calcula nada biológico: es un derivado de visualización. Las medidas siguen en los laboratorios.
* No interpola, no rellena, no corrige máscaras y no convierte los originales.
* No publica nada que no publique ya el visor (los mismos conjuntos, con las mismas licencias).

Uso::

    python scripts/build_volumen3d.py --data data --out results/bioimagen
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import formats, h33, minc, p3_data, realdata  # noqa: E402

MAX_LADO = 192           # lado mayor del volumen publicado, en vóxeles


def _bio():
    spec = importlib.util.spec_from_file_location("build_bioimagen", ROOT / "scripts" / "build_bioimagen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bio = _bio()


def factor(forma: list[int], paso_vista: int, max_lado: int = MAX_LADO) -> int:
    """Menor ``m`` entero tal que el lado mayor de la vista (``ceil(n / paso_vista)``) dividido por ``m`` cabe."""
    vista = max(-(-n // paso_vista) for n in forma)
    return max(1, -(-vista // max_lado))


def mosaic(vol: np.ndarray) -> tuple[np.ndarray, int, int]:
    """Los cortes del eje 0 en una cuadrícula de ``columnas × filas``, de izquierda a derecha y de arriba abajo.
    Las casillas sobrantes quedan a 0."""
    n0, n1, n2 = vol.shape
    cols = math.ceil(math.sqrt(n0))
    rows = -(-n0 // cols)
    out = np.zeros((rows * n1, cols * n2), np.uint8)
    for z in range(n0):
        r, c = divmod(z, cols)
        out[r * n1:(r + 1) * n1, c * n2:(c + 1) * n2] = vol[z]
    return out, cols, rows


def unmosaic(img: np.ndarray, n0: int, n1: int, n2: int, cols: int) -> np.ndarray:
    """Inversa de :func:`mosaic` (la usan las pruebas)."""
    vol = np.empty((n0, n1, n2), img.dtype)
    for z in range(n0):
        r, c = divmod(z, cols)
        vol[z] = img[r * n1:(r + 1) * n1, c * n2:(c + 1) * n2]
    return vol


def _check_sha(path: Path, rec: dict) -> None:
    if bio.sha256(path) != rec["sha256"]:
        raise ValueError(f"{path.name}: la huella no coincide con portal/bioimagen.json")


def _originals(data: Path, esp: dict) -> list[Path]:
    """Rutas de los originales de la ficha, con su huella comprobada."""
    names = [o["archivo"] for o in esp["original"]]
    c = esp["conjunto"]
    if c == "qiu2021":
        base = data / "external/ieee_qiu2021/nii/nii_train" / esp["estadio"]
    elif c == "musmorph_impc":
        base = data / "external/musmorph/impc_e15_5"
    elif c == "matula2021":
        base = data / "external/matula2021/raw"
    elif c == "lama_e145":
        base = data / "external/lama_e145"
    else:
        raise ValueError(f"conjunto sin lector: {c}")
    paths = []
    for name, rec in zip(names, esp["original"]):
        p = base / name
        if c == "musmorph_impc" and name.endswith(".tag"):
            p = data / "external/musmorph/landmarks_confirm" / name
        _check_sha(p, rec)
        paths.append(p)
    return paths


def view_volumes(data: Path, esp: dict) -> tuple[np.ndarray | None, np.ndarray]:
    """La imagen en gris de la vista (o None) y las etiquetas de la vista, con el paso de la ficha, igual que
    ``build_bioimagen``."""
    paths = _originals(data, esp)
    k = esp["paso_vista"]
    c = esp["conjunto"]
    if c == "qiu2021":
        arr = realdata.load_volume(paths[0])[0]
        body = realdata.load_volume(paths[1])[0]
        bv = realdata.load_volume(paths[2])[0]
        lab = np.zeros(arr.shape, np.uint8)
        lab[body > 0.5] = 1
        lab[bv > 0.5] = 2
        w = esp["ventana"]
        return bio.to_uint8(arr, w["min"], w["max"]), lab
    if c == "musmorph_impc":
        arr = minc.load_minc(paths[0])[0]
        w = esp["ventana"]
        img = bio.to_uint8(arr[::k, ::k, ::k], w["min"], w["max"])
        shape = arr.shape
        del arr
        lab_crop, box, _, _, _ = p3_data.load_labels(paths[1])
        labels = np.zeros(shape, np.int16)
        labels[box] = lab_crop
        return img, labels[::k, ::k, ::k].astype(np.uint8)
    if c == "matula2021":
        tar, info = paths
        head = esp["id"].split("-", 1)[1]
        scan = json.loads((ROOT / "results/h33/scan.json").read_text(encoding="utf-8"))["heads"][head]
        nz, (nr, nc) = scan["n_slices"], scan["slice_shape"]
        lab = np.zeros((-(-nz // k), -(-nr // k), -(-nc // k)), np.uint8)
        for z, a in h33.iter_slices(tar):
            i = z - scan["first"]
            if i % k == 0:
                lab[i // k] = (a[::k, ::k] > 0).astype(np.uint8)
        return None, lab
    if c == "lama_e145":
        arr = formats.load(paths[0])[0]
        return None, arr[::k, ::k, ::k].astype(np.uint8)
    raise ValueError(c)


def compare_strips(out: Path, esp: dict, m: int, vols: dict[str, np.ndarray]) -> dict:
    """Cada corte de las tiras publicadas cuya posición cae en la rejilla del volumen (índice de vista múltiplo de
    ``m``) debe ser igual, submuestreado por ``m``, al corte del volumen. Devuelve el recuento; falla si alguno no."""
    from PIL import Image
    k = esp["paso_vista"]
    compared = 0
    for d in esp["derivados"]:
        if d["tipo"] not in vols:
            continue
        strip = np.asarray(Image.open(out / d["archivo"]))
        vol = vols[d["tipo"]]
        for n, orig in enumerate(d["indice_original"]):
            p = orig // k
            if p % m:
                continue
            sl = strip[n * d["alto_corte"]:(n + 1) * d["alto_corte"]][::m, ::m]
            mine = np.take(vol, p // m, axis=d["eje"])
            if sl.shape != mine.shape or not np.array_equal(sl, mine):
                raise ValueError(f"{esp['id']}: el corte {orig} del eje {d['eje']} ({d['tipo']}) no coincide con la tira")
            compared += 1
    return {"cortes_comparados": compared, "coinciden": True,
            "regla": "cortes de las tiras del visor con índice en la rejilla del volumen, vóxel a vóxel"}


def build(data: Path, out: Path, ids: list[str] | None = None) -> dict:
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    rows = []
    for esp in cat["especimenes"]:
        if ids and esp["id"] not in ids:
            continue
        m = factor(esp["forma"], esp["paso_vista"])
        img, lab = view_volumes(data, esp)
        vols = {"etiquetas": lab[::m, ::m, ::m]}
        if img is not None:
            vols["imagen"] = img[::m, ::m, ::m]
        del img, lab
        check = compare_strips(out, esp, m, vols)
        shape = list(vols["etiquetas"].shape)
        files = {}
        for tipo, vol in vols.items():
            mos, cols, rows_ = mosaic(np.ascontiguousarray(vol))
            rec = bio.write(out, f"files/{esp['id']}/vol3d_{tipo}.png", bio.png_bytes(mos))
            rec["mosaico"] = {"columnas": cols, "filas": rows_}
            files[tipo] = rec
        paso = esp["paso_vista"] * m
        rows.append({
            "id": esp["id"], "paso": paso, "forma": shape,
            "espaciado_mm": [round(x * m, 6) for x in esp["espaciado_vista_mm"]] if esp["espaciado_vista_mm"] else None,
            "valores": sorted(int(v) for v in np.unique(vols["etiquetas"]) if v > 0),
            "imagen": files.get("imagen"), "etiquetas": files["etiquetas"], "comprobacion": check})
        print(f"  {esp['id']}: paso {paso}, {shape}, {check['cortes_comparados']} cortes comparados", flush=True)
    return {
        "version": 1, "generado": date.today().isoformat(),
        "generador": {"script": "scripts/build_volumen3d.py", "blob": bio.git_blob(Path(__file__))},
        "regla_paso": (f"paso = paso_vista × m, con m el menor entero que deja el lado mayor en ≤ {MAX_LADO} vóxeles; "
                       "el vóxel (i, j, k) es el (i·paso, j·paso, k·paso) del original, sin interpolar"),
        "aviso": ("Derivado de visualización: el volumen entero submuestreado por paso entero, con la ventana de "
                  "intensidad y las etiquetas de las tiras del visor. No se mide sobre él. Solo investigación; sin "
                  "uso clínico."),
        "catalogo": {"generado": cat["generado"], "blob": cat["generador"]["blob"]},
        "especimenes": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "results/bioimagen"))
    ap.add_argument("--manifest", default=str(ROOT / "portal/volumen3d.json"))
    a = ap.parse_args(argv)
    man = build(Path(a.data), Path(a.out))
    text = json.dumps(man, ensure_ascii=False, indent=1) + "\n"
    Path(a.manifest).write_text(text, encoding="utf-8", newline="\n")
    size = sum(f["bytes"] for e in man["especimenes"] for f in (e["imagen"], e["etiquetas"]) if f)
    print(f"{len(man['especimenes'])} volúmenes, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
