"""Comprobación previa al despliegue del sitio estático (fase 8 del prompt maestro de reingeniería).

    python scripts/verificar_despliegue.py portal/site_multi [--completo] [--json informe.json]

Repite, sobre la carpeta ya construida por ``scripts/portal_multipage.py``, las comprobaciones que antes se hacían a
mano antes de cada despliegue. No despliega nada ni cambia ningún archivo.

1. Están los archivos que el sitio necesita (portada, ``_headers``, robots, sitemap, motor y visor).
2. Cada página HTML tiene su CSP en ``_headers`` y la regla global lleva las cabeceras de seguridad.
3. El visor publicado es el compilado en ``web/visor/dist`` (y su hoja de estilo, la de ``web/visor``).
4. Cada imagen derivada del visor y de la comparación entre estadios existe y tiene la huella SHA-256 de su ficha.
   Con ``--completo`` se exige además que estén todas las declaradas (la CI construye sin ellas: no se versionan).
5. Los casos de paridad del motor en el navegador están en «ok» o «abstiene».
6. Ningún archivo de texto publica una ruta local de este equipo ni un correo personal.

Sale con 0 si todo pasa y con 1 si algo falla; cada fallo dice el archivo y el motivo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = ("index.html", "_headers", "robots.txt", "sitemap.xml", "engine/manifest.json", "engine/paridad.json",
            "assets/visor/visor.js", "assets/visor/motor.worker.js", "assets/visor/visor.css",
            "assets/bioimagen/catalogo.json", "assets/estadios/catalogo.json",
            "assets/inventario/activos.json", "assets/visor/inventario.js",
            "assets/comparacion/comparacion.json", "assets/visor/comparacion.js",
            "assets/bioimagen/fiabilidad.json", "assets/visor/fiabilidad.js",
            "assets/multiescala/multiescala.json", "assets/visor/multiescala.js",
            "assets/volumen3d/volumen3d.json", "assets/visor/volumen.js",
            "assets/planificador/planificador.json", "assets/visor/planificador.js")
GLOBAL_HEADERS = {"x-content-type-options": "nosniff", "x-frame-options": "DENY",
                  "referrer-policy": "strict-origin-when-cross-origin"}
CSP_MUST = ("default-src 'self'", "object-src 'none'", "frame-ancestors 'none'", "base-uri 'self'")
TEXT_SUFFIXES = {".html", ".js", ".json", ".css", ".txt", ".xml", ".md", ""}
LOCAL_PATH = re.compile(r"[A-Za-z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/)|/Users/[A-Za-z]|/home/[a-z]+/|Desarrollo embrionario(?:\\\\|\\|/)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|googlemail|hotmail|outlook|live|yahoo|icloud)\.[a-z]{2,}", re.I)
ALLOWED_EMAIL = {"exilyungeovida" + "@" + "gmail.com"}   # correo del proyecto (decisión del autor, 9 dic 2026)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_headers(text: str) -> dict[str, dict[str, str]]:
    rules: dict[str, dict[str, str]] = {}
    cur = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if not line[0].isspace():
            cur = rules.setdefault(line.strip(), {})
        elif cur is not None and ":" in line:
            k, v = line.strip().split(":", 1)
            cur[k.strip().lower()] = v.strip()
    return rules


def _page_route(site: Path, page: Path) -> str:
    rel = page.relative_to(site).as_posix()
    return "/" if rel == "index.html" else "/" + rel[: -len("index.html")] if rel.endswith("/index.html") else "/" + rel


def _check_derivatives(site: Path, cat_path: Path, items, label: str, complete: bool, fails: list[str]) -> dict:
    present = declared = 0
    base = cat_path.parent
    for d in items:
        declared += 1
        f = base / d["archivo"]
        if not f.exists():
            if complete:
                fails.append(f"{label}: falta {f.relative_to(site).as_posix()}")
            continue
        present += 1
        if _sha(f) != d["sha256"]:
            fails.append(f"{label}: {f.relative_to(site).as_posix()} no tiene la huella de su ficha")
    return {"presentes": present, "declarados": declared}


def check(site: Path, complete: bool = False) -> dict:
    site = Path(site)
    fails: list[str] = []
    rep: dict = {"sitio": site.name, "completo": complete}

    for r in REQUIRED:
        if not (site / r).exists():
            fails.append(f"falta {r}")

    # 2. cabeceras y CSP por página
    pages = sorted(site.rglob("*.html"))
    rep["paginas"] = len(pages)
    rules = parse_headers((site / "_headers").read_text(encoding="utf-8")) if (site / "_headers").exists() else {}
    glob = rules.get("/*", {})
    for k, v in GLOBAL_HEADERS.items():
        if glob.get(k) != v:
            fails.append(f"_headers: la regla /* no lleva {k}: {v}")
    for page in pages:
        route = _page_route(site, page)
        csp = rules.get(route, {}).get("content-security-policy", "")
        if not csp:
            fails.append(f"{page.relative_to(site).as_posix()}: sin CSP en _headers (ruta {route})")
        elif missing := [m for m in CSP_MUST if m not in csp]:
            fails.append(f"{page.relative_to(site).as_posix()}: a la CSP le falta {missing}")

    # 3. el visor publicado es el compilado
    dist = ROOT / "web" / "visor" / "dist"
    pairs = [(f, site / "assets" / "visor" / f.name) for f in sorted(dist.glob("*.js"))]
    pairs.append((ROOT / "web" / "visor" / "visor.css", site / "assets" / "visor" / "visor.css"))
    if not (dist / "visor.js").exists():
        fails.append("web/visor/dist no está compilado: ejecute «npm ci && npm run build» en web/visor")
    for src, dst in pairs:
        if dst.exists() and src.exists() and _sha(src) != _sha(dst):
            fails.append(f"assets/visor/{dst.name} no es el compilado en web/visor")

    # 4. derivados con su huella
    bc = site / "assets" / "bioimagen" / "catalogo.json"
    if bc.exists():
        cat = json.loads(bc.read_text(encoding="utf-8"))
        items = [d for e in cat["especimenes"] for d in e["derivados"]]
        rep["bioimagen"] = {"especimenes": len(cat["especimenes"]),
                            **_check_derivatives(site, bc, items, "bioimagen", complete, fails)}
    vc = site / "assets" / "volumen3d" / "volumen3d.json"
    if vc.exists():
        man = json.loads(vc.read_text(encoding="utf-8"))
        items = [d for e in man["especimenes"] for d in (e["imagen"], e["etiquetas"]) if d]
        rep["volumen3d"] = {"especimenes": len(man["especimenes"]),
                            **_check_derivatives(site, vc, items, "volumen3d", complete, fails)}
    ec = site / "assets" / "estadios" / "catalogo.json"
    if ec.exists():
        cat = json.loads(ec.read_text(encoding="utf-8"))
        rep["estadios"] = _check_derivatives(site, ec, [s["derivado"] for s in cat["estadios"]], "estadios",
                                             complete, fails)

    # 4a. inventario de activos: miniaturas con su huella y, en modo completo, una por espécimen del visor
    ic = site / "assets" / "inventario" / "activos.json"
    if ic.exists():
        inv = json.loads(ic.read_text(encoding="utf-8"))
        rep["inventario"] = {"activos": len(inv["activos"]),
                             **_check_derivatives(site, ic, inv["miniaturas"], "inventario", complete, fails)}
        built = inv["construccion"]
        if complete and built["miniaturas_incluidas"] < built["especimenes"]:
            fails.append(f"inventario: {built['miniaturas_incluidas']} miniaturas para {built['especimenes']} "
                         "especímenes (faltan tiras en results/bioimagen)")
        bad = {k: v for k, v in inv["resumen"]["por_estado"].items() if k in ("MISSING", "PENDING_VERIFICATION") and v}
        if bad:
            fails.append(f"inventario: activos ausentes o con huella por verificar {bad}")

    # 4b. ejecuciones reales del motor (results/demo, fuera de git; ERRATA E35). Sin ellas el sitio cae en silencio a
    # los laboratorios sintéticos y desaparecen los casos HC18 y los cortes de Qiu de Motor 2D y Motor 3D.
    gd = site / "assets" / "geodata.js"
    if gd.exists():
        text = gd.read_text(encoding="utf-8")
        payload = json.loads(text[text.index("=") + 1:].rstrip().rstrip(";"))
        demo = payload.get("demo") or {}
        runs, assets = demo.get("runs") or [], demo.get("assets") or {}
        # 2D: imagen y contornos; 3D: cortes o malla
        sin_imagen = [k for k, a in assets.items()
                      if not (str(a.get("img", "")).startswith("data:image/png") or "planes" in a or a.get("verts"))]
        rep["ejecuciones_reales"] = {"ejecuciones": len(runs), "con_imagen": len(assets) - len(sin_imagen)}
        if complete and not runs:
            fails.append("assets/geodata.js sin ejecuciones reales del motor: copie results/demo antes de construir "
                         "(Motor 2D y Motor 3D perderían los casos HC18 y los cortes de Qiu)")
        if sin_imagen:
            fails.append(f"assets/geodata.js: ejecuciones sin imagen {sin_imagen}")

    # 5. paridad del motor en el navegador
    # 5b. el worker compara los bytes servidos, tal cual, con la huella del manifiesto: un CRLF la rompe
    pm = site / "engine" / "manifest.json"
    if pm.exists():
        raw_bad = []
        for rel, info in json.loads(pm.read_text(encoding="utf-8"))["archivos"].items():
            f = site / "engine" / "geovida" / rel
            data = f.read_bytes() if f.exists() else b""
            if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != info["git_blob_sha"]:
                raw_bad.append(rel)
        if raw_bad:
            fails.append(f"engine/: el navegador rechazaría {raw_bad} (bytes distintos de la huella; ¿finales CRLF?)")

    pp = site / "engine" / "paridad.json"
    if pp.exists():
        casos = json.loads(pp.read_text(encoding="utf-8"))["casos"]
        bad = [(c["op"], c["estado"]) for c in casos if c["estado"] not in ("ok", "abstiene")]
        rep["paridad"] = {"casos": len(casos), "fuera_de_ok_o_abstiene": bad}
        if bad:
            fails.append(f"engine/paridad.json: casos sin paridad {bad}")

    # 6. rutas locales y correos personales
    scanned = 0
    for f in site.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in TEXT_SUFFIXES:
            continue
        scanned += 1
        text = f.read_text(encoding="utf-8", errors="ignore")
        if LOCAL_PATH.search(text):
            fails.append(f"{f.relative_to(site).as_posix()}: contiene una ruta local")
        for m in EMAIL.finditer(text):
            if m.group(0).lower() not in ALLOWED_EMAIL:
                fails.append(f"{f.relative_to(site).as_posix()}: contiene un correo no permitido")
                break
    rep["archivos_de_texto_revisados"] = scanned
    rep["bytes"] = sum(f.stat().st_size for f in site.rglob("*") if f.is_file())
    rep["fallos"] = fails
    rep["ok"] = not fails
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sitio", type=Path)
    ap.add_argument("--completo", action="store_true", help="exige todas las imágenes derivadas declaradas")
    ap.add_argument("--json", type=Path, help="guarda el informe en este archivo")
    a = ap.parse_args(argv)
    rep = check(a.sitio, a.completo)
    if a.json:
        a.json.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{rep['paginas']} páginas · {rep['bytes'] / 1e6:.1f} MB · bioimagen {rep.get('bioimagen')} · "
          f"estadios {rep.get('estadios')} · paridad {rep.get('paridad', {}).get('casos')} casos · "
          f"ejecuciones reales {rep.get('ejecuciones_reales')} · inventario {rep.get('inventario')}")
    for f in rep["fallos"]:
        print("FALLO:", f)
    print("listo para desplegar" if rep["ok"] else f"{len(rep['fallos'])} fallos: no desplegar")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
