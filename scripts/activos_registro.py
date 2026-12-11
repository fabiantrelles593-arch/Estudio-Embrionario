"""Registro de activos del sitio público (mandato V11: «registro de activos, sin imágenes rotas»).

Cada imagen, modelo 3D, archivo de código y recurso externo que usa el sitio queda con su origen, su naturaleza
(resultado del análisis, reconstrucción de terceros, modelo conceptual, código), su licencia y su huella. Se escribe:

- ``docs/software/REGISTRO_ACTIVOS.json`` y ``.md``: el registro (determinista; una prueba lo compara con el código);
- ``check(site)``: comprobación de un sitio construido. Devuelve la lista de problemas: enlaces o imágenes locales que
  no existen, figuras o archivos del motor cuya huella no coincide, activos sin licencia o sin naturaleza.

Uso: ``python scripts/activos_registro.py`` (registro) o ``python scripts/activos_registro.py --check portal/site_multi``.
Las páginas HTML y ``assets/geodata.js`` no entran en el registro porque cambian en cada construcción; las cubre
``check``."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT_JSON = ROOT / "docs" / "software" / "REGISTRO_ACTIVOS.json"
OUT_MD = ROOT / "docs" / "software" / "REGISTRO_ACTIVOS.md"

_spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)

# Recursos que el navegador descarga de otro servidor. La licencia es la que declara el proveedor en el enlace.
EXTERNOS = [
    {"id": "ext:pyodide", "clase": "Biblioteca externa", "ruta": "https://cdn.jsdelivr.net/pyodide/v{v}/full/",
     "naturaleza": "Intérprete de Python en WebAssembly que ejecuta el motor en el navegador (solo en el laboratorio)",
     "origen": "Proyecto Pyodide", "licencia": "MPL-2.0 (según el proveedor)",
     "licencia_url": "https://github.com/pyodide/pyodide/blob/main/LICENSE"},
    {"id": "ext:fuentes", "clase": "Tipografía externa",
     "ruta": "https://fonts.googleapis.com (Bricolage Grotesque, Source Serif 4, JetBrains Mono)",
     "naturaleza": "Tipografías de la interfaz; con fuentes del sistema como respaldo",
     "origen": "Google Fonts", "licencia": "SIL Open Font License 1.1 (según el proveedor)",
     "licencia_url": "https://fonts.google.com/attribution"},
]
HOSTS_RECURSO = {"fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net"}   # src/stylesheet externos admitidos


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build() -> dict:
    from geovida import weblab
    from geovida.provenance import git_blob_sha

    act: list[dict] = []
    for f in pv.figures_payload():
        act.append({"id": "fig:" + f["archivo"], "clase": "Figura", "ruta": "figuras/" + f["archivo"],
                    "naturaleza": f["tipo"], "origen": f["script"] or "docs/figures", "licencia": f["licencia"],
                    "usado_en": f["estudios"] or f["grupo"], "sha256": f["sha256"], "bytes": f["bytes"]})
    src = ROOT / "src" / "geovida"
    for rel in [f"{m}.py" for m in weblab.BROWSER_MODULES] + list(weblab.BROWSER_DATA):
        data = (src / rel).read_bytes()
        act.append({"id": "motor:" + rel, "clase": "Código del motor", "ruta": "engine/geovida/" + rel,
                    "naturaleza": "Código fuente de geovida que el laboratorio ejecuta sin cambios",
                    "origen": "src/geovida/" + rel, "licencia": "MIT (repositorio GEOVIDA)", "usado_en": "laboratorio",
                    "sha256": _sha(data), "git_blob_sha": git_blob_sha(data), "bytes": len(data)})
    nih = pv.embryo_payload()
    for m in (nih or {}).get("models", []):
        act.append({"id": "nih3d:" + m["entry"], "clase": "Modelo 3D de terceros",
                    "ruta": "assets/geodata.js (malla simplificada)",
                    "naturaleza": f"Segmentación de un embrión real, estadio de Carnegie {m['stage']} (Carnegie Collection), simplificada por scripts/build_embryo_models.py",
                    "origen": m["url"], "licencia": nih["licencia"], "licencia_url": nih.get("licenciaUrl", ""),
                    "usado_en": "atlas", "sha256": m["sha256"], "sha256_de": "archivo original descargado de NIH 3D"})
    early = pv.early_payload()
    for m in (early or {}).get("models", []):
        act.append({"id": "conceptual:" + m["id"], "clase": "Modelo 3D conceptual",
                    "ruta": "assets/geodata.js (portal/models/early_conceptual.json)",
                    "naturaleza": f"{early['tipo']}, estadio de Carnegie {m['stage']}; no es una reconstrucción de datos",
                    "origen": "scripts/build_early_models.py", "licencia": "MIT (repositorio GEOVIDA)", "usado_en": "atlas",
                    "caras": len(m["c"])})
    for e in EXTERNOS:
        act.append({**e, "ruta": e["ruta"].replace("{v}", weblab.PYODIDE_VERSION), "usado_en": "todas las páginas"
                    if e["id"] == "ext:fuentes" else "laboratorio"})
    resumen: dict[str, int] = {}
    for a in act:
        resumen[a["clase"]] = resumen.get(a["clase"], 0) + 1
    return {"version": 1, "nota": "Generado por scripts/activos_registro.py. Las páginas HTML y assets/geodata.js se "
            "comprueban con check() en cada construcción.", "resumen": resumen, "activos": act}


_REF = re.compile(r"""\b(?:src|href)\s*=\s*["']([^"']+)["']""")


def check(site: Path, reg: dict | None = None) -> list[str]:
    """Problemas de un sitio construido; una lista vacía significa que no hay nada roto."""
    reg = reg or build()
    site = Path(site)
    bad: list[str] = []
    for page in sorted(site.rglob("*.html")):
        text = page.read_text(encoding="utf-8")
        for ref in set(_REF.findall(text)):
            if "${" in ref or ref.startswith(("#", "mailto:", "javascript:", "data:", "tel:")):
                continue
            u = urlsplit(ref)
            if u.scheme in ("http", "https"):
                continue          # enlaces a otras webs: no se descargan; los recursos externos se miran abajo
            path = unquote(u.path)
            if not path:
                continue
            target = ((site / path.lstrip("/")) if path.startswith("/") else (page.parent / path)).resolve()
            if not (target.is_file() or (target / "index.html").is_file()):
                bad.append(f"{page.relative_to(site).as_posix()}: enlace o recurso local inexistente «{ref}»")
        for host in re.findall(r"""<(?:script|img|iframe)[^>]*\bsrc=["']https?://([^/"']+)""", text) + \
                re.findall(r"""<link[^>]*rel=["']stylesheet["'][^>]*href=["']https?://([^/"']+)""", text):
            if host not in HOSTS_RECURSO:
                bad.append(f"{page.relative_to(site).as_posix()}: recurso externo no registrado de {host}")
    for a in reg["activos"]:
        if not a.get("licencia") or not a.get("naturaleza"):
            bad.append(f"{a['id']}: sin licencia o sin naturaleza")
        if a["clase"] in ("Figura", "Código del motor"):
            f = site / a["ruta"]
            if not f.is_file():
                bad.append(f"{a['id']}: falta {a['ruta']} en el sitio")
            elif _sha(f.read_bytes()) != a["sha256"]:
                bad.append(f"{a['id']}: la huella de {a['ruta']} no coincide con el registro")
    man = site / "engine" / "manifest.json"
    if man.is_file():
        from geovida.provenance import git_blob_sha
        for rel, info in json.loads(man.read_text(encoding="utf-8"))["archivos"].items():
            f = site / "engine" / "geovida" / rel
            if not f.is_file() or git_blob_sha(f.read_bytes()) != info["git_blob_sha"]:
                bad.append(f"engine/geovida/{rel}: falta o no coincide con el manifiesto")
    return bad


def markdown(reg: dict) -> str:
    out = ["# Registro de activos del sitio", "",
           "Generado por `scripts/activos_registro.py`; no editar a mano. Cada imagen, modelo 3D, archivo de código y "
           "recurso externo del sitio, con su naturaleza, origen, licencia y huella SHA-256. Las páginas y "
           "`assets/geodata.js` se comprueban en cada construcción (`--check`): ningún enlace ni imagen local puede "
           "apuntar a un archivo inexistente, y las figuras y el código deben coincidir con su huella.", "",
           "Una licencia marcada «según el proveedor» es la que declara el proveedor en el enlace; no es una revisión "
           "jurídica.", "", "## Resumen", "", "| Clase | Activos |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in reg["resumen"].items()]
    out += ["", "## Activos", "", "| Id | Naturaleza | Origen | Licencia | Huella (SHA-256, 12 cifras) |", "|---|---|---|---|---|"]
    for a in reg["activos"]:
        lic = f"[{a['licencia']}]({a['licencia_url']})" if a.get("licencia_url") else a["licencia"]
        out.append(f"| `{a['id']}` | {a['naturaleza']} | {a['origen']} | {lic} | {a.get('sha256', '—')[:12]} |")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", type=Path, help="comprueba un sitio construido en lugar de escribir el registro")
    a = ap.parse_args()
    reg = build()
    if a.check:
        bad = check(a.check, reg)
        print("\n".join(bad) if bad else f"{a.check}: sin activos rotos ({len(reg['activos'])} activos registrados)")
        return 1 if bad else 0
    OUT_JSON.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    OUT_MD.write_text(markdown(reg), encoding="utf-8", newline="\n")
    print(f"{OUT_JSON.name}: {len(reg['activos'])} activos; {reg['resumen']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
