"""Exportación multipágina del portal v2 para un alojamiento estático (docs/portal/PUBLICACION_PUBLICA.md, entrega D).

Genera, desde la misma plantilla y los mismos datos que scripts/portal_v2_build.py:

- una carpeta por vista con su index.html (la portada en la raíz), con título, descripción, Open Graph y, si se da
  --base-url, enlace canónico propios; la vista de cada página viene visible en el HTML;
- assets/geodata.js con los datos compartidos, para no repetir 2,5 MB en cada página;
- robots.txt y, con --base-url, sitemap.xml;
- _headers (formato de Netlify) con cabeceras de seguridad y una política de contenido (CSP) por página que solo
  admite los scripts en línea de esa página por su huella SHA-256 (ver docs/portal/SEGURIDAD_Y_DESPLIEGUE.md);
- los enlaces de navegación «#vista» convertidos en URL limpias; un enlace «#vista» generado por JavaScript lleva a
  la URL limpia de esa vista.

No publica nada: escribe una carpeta local. Sin --base-url no hay canónicos ni sitemap, porque necesitan el dominio
definitivo, que todavía no existe (decisión del autor). No hay og:image: el proyecto no tiene una imagen propia
para eso y no se usa ninguna de terceros.

Uso: python scripts/portal_multipage.py [--out portal/site_multi] [--base-url https://DOMINIO/]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)

REPO = "https://github.com/fabiantrelles593-arch/Estudio-Embrionario"

# Cabeceras de seguridad (docs/portal/SEGURIDAD_Y_DESPLIEGUE.md). Los únicos orígenes externos son las tipografías y
# Pyodide, que el laboratorio carga en un worker creado desde un blob:. 'wasm-unsafe-eval' permite compilar el
# WebAssembly de Pyodide; no autoriza eval() de JavaScript.
CSP = ("default-src 'self'; script-src 'self' {hashes} https://cdn.jsdelivr.net 'wasm-unsafe-eval'; "
       "worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data: blob:; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
       "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
GLOBAL_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
_INLINE = re.compile(r"<script(?![^>]*\b(?:src|type)\s*=)[^>]*>(.*?)</script>", re.S)


def inline_hashes(page_html: str) -> list[str]:
    """Huellas CSP ('sha256-…') de los scripts en línea ejecutables de una página (no los de datos JSON)."""
    return [f"'sha256-{base64.b64encode(hashlib.sha256(m.group(1).encode('utf-8')).digest()).decode()}'"
            for m in _INLINE.finditer(page_html)]


def headers_file(out: Path) -> str:
    """Contenido de _headers: cabeceras comunes en /* y una CSP propia en cada página (nunca dos CSP a la vez)."""
    lines = ["/*"] + [f"  {k}: {v}" for k, v in GLOBAL_HEADERS.items()] + [""]
    for page in sorted(out.rglob("index.html")):
        rel = page.parent.relative_to(out).as_posix()
        csp = CSP.format(hashes=" ".join(sorted(set(inline_hashes(page.read_text(encoding="utf-8"))))))
        for path in (["/", "/index.html"] if rel == "." else [f"/{rel}/", f"/{rel}/index.html"]):
            lines += [path, f"  Content-Security-Policy: {csp}", ""]
    return "\n".join(lines)
EXTRA_DESC = {"laboratorio": "Laboratorio científico de GEOVIDA: laboratorios interactivos con datos sintéticos "
                             "rotulados y ejecuciones reales precalculadas del motor."}
VIEW_RE = re.compile(r'<section class="view" data-view="([a-z0-9-]+)"( hidden)? aria-label="([^"]+)">')


def views(tpl: str) -> list[tuple[str, str]]:
    return [(v, label) for v, _, label in VIEW_RE.findall(tpl)]


def descriptions() -> dict[str, str]:
    d = {r: f"{t}. {desc}" for r, t, desc in pv.PAGES}
    d.update(EXTRA_DESC)
    return d


def href_for(view: str, depth: int) -> str:
    up = "../" * depth
    if view == "inicio":
        return up or "./"
    return f"{up}{view}/"


def page_for(tpl: str, view: str, label: str, desc: str, all_views: list[str], base_url: str | None) -> str:
    depth = 0 if view == "inicio" else 1
    up = "../" * depth
    s = tpl
    # datos compartidos en lugar del bloque incrustado
    s = s.replace(f'<script id="geodata" type="application/json">{pv.PLACEHOLDER}</script>',
                  f'<script id="geodata" type="application/json">null</script>\n<script src="{up}assets/geodata.js"></script>')
    # la vista de esta página, visible sin JavaScript
    s = s.replace('<section class="view" data-view="inicio" aria-label="Inicio">',
                  '<section class="view" data-view="inicio" hidden aria-label="Inicio">')
    s = s.replace(f'<section class="view" data-view="{view}" hidden aria-label=', f'<section class="view" data-view="{view}" aria-label=')
    # enlaces de navegación a URL limpias
    for v in all_views:
        s = s.replace(f'href="#{v}"', f'href="{href_for(v, depth)}"')
    if view == "visor":   # módulo propio (web/visor, TypeScript compilado); solo se carga en su página
        s = s.replace('<div id="bioviewer" data-catalogo="" data-base="">',
                      f'<div id="bioviewer" data-catalogo="{up}assets/bioimagen/catalogo.json" data-base="{up}assets/bioimagen/" '
                      f'data-fiabilidad="{up}assets/bioimagen/fiabilidad.json">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/visor.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "volumen":   # visor volumétrico 3D (volumen.ts, WebGL2)
        s = s.replace('<div id="volumen3d" data-catalogo="" data-volumenes="" data-base="" data-visor="">',
                      f'<div id="volumen3d" data-catalogo="{up}assets/bioimagen/catalogo.json" '
                      f'data-volumenes="{up}assets/volumen3d/volumen3d.json" data-base="{up}assets/volumen3d/" data-visor="{up}visor/">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/volumen.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "comparacion":   # laboratorio 4: comparación estadística entre estadios (comparacion.ts)
        s = s.replace('<div id="comparacion-lab" data-datos="">', f'<div id="comparacion-lab" data-datos="{up}assets/comparacion/comparacion.json">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/comparacion.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "multiescala":   # laboratorio 6: validación multiescala (multiescala.ts)
        s = s.replace('<div id="multiescala-lab" data-datos="">', f'<div id="multiescala-lab" data-datos="{up}assets/multiescala/multiescala.json">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/multiescala.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "planificador":   # asistente, bloque VIII: planificador de análisis (planificador.ts)
        s = s.replace('<div id="planificador-lab" data-datos="">', f'<div id="planificador-lab" data-datos="{up}assets/planificador/planificador.json">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/planificador.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "morfogenesis":   # laboratorio 5: modelos morfológicos sintéticos (morfogenesis.ts, ops sint.*)
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/morfogenesis.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "inventario":   # inventario de activos (GEOVIDA 2.0, bloque II): otro punto de entrada del módulo
        s = s.replace('<div id="inventario-lab" data-activos="" data-base="">',
                      f'<div id="inventario-lab" data-activos="{up}assets/inventario/activos.json" data-base="{up}assets/inventario/" data-visor="{up}visor/">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/inventario.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    if view == "estadios":   # comparación entre estadios: otro punto de entrada del mismo módulo TypeScript
        s = s.replace('<div id="estadios-lab" data-catalogo="" data-base="">',
                      f'<div id="estadios-lab" data-catalogo="{up}assets/estadios/catalogo.json" data-base="{up}assets/estadios/">')
        s = s.rstrip("\n") + f'\n<script type="module" src="{up}assets/visor/estadios.js"></script>\n'
        s = re.sub(r"<title>GEOVIDA</title>\n", f'<title>GEOVIDA</title>\n<link rel="stylesheet" href="{up}assets/visor/visor.css">\n', s, count=1)
    title = "GEOVIDA" if view == "inicio" else f"GEOVIDA · {label}"
    head = [f"<title>{html.escape(title)}</title>",
            f'<meta name="description" content="{html.escape(desc[:300])}">',
            '<meta property="og:type" content="website">', '<meta property="og:site_name" content="GEOVIDA">',
            f'<meta property="og:title" content="{html.escape(title)}">',
            f'<meta property="og:description" content="{html.escape(desc[:300])}">']
    if base_url:
        url = base_url + ("" if view == "inicio" else f"{view}/")
        head += [f'<link rel="canonical" href="{html.escape(url)}">', f'<meta property="og:url" content="{html.escape(url)}">']
    if view == "inicio":
        ld = {"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": "GEOVIDA (Geometría de la Vida)",
              "codeRepository": REPO, "programmingLanguage": "Python", "softwareVersion": "1.0.0",
              "license": "https://opensource.org/licenses/MIT",
              "author": {"@type": "Person", "name": "Benjamín F. Ugarte Trelles"},
              "description": "Plataforma de investigación en morfometría, topología y modelado del desarrollo "
                             "embrionario y fetal. Uso en investigación y educación; no es un dispositivo médico."}
        head.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>")
    route = (f'<script>window.GEO_PAGE = {json.dumps(view)}; window.GEO_BASE = {json.dumps(up or "./")};'
             f' addEventListener("hashchange", () => {{ const h = location.hash.slice(1);'
             f' if ({json.dumps(all_views)}.includes(h) && h !== GEO_PAGE) location.replace(GEO_BASE + (h === "inicio" ? "" : h + "/")); }});</script>')
    s = re.sub(r"<title>GEOVIDA</title>\n", "\n".join(head) + "\n" + route + "\n", s, count=1)
    s = re.sub(r'<meta name="description" content="Geometría de la Vida: portal[^"]*">\n', "", s, count=1)
    s = re.sub(r'<meta name="claude:search" content="[^"]*">\n', "", s, count=1)   # solo para el artefacto de claude.ai
    # La plantilla no lleva <!doctype> ni <html> porque el artefacto de claude.ai los añade al publicar. Sin ellos el
    # navegador entra en modo de compatibilidad (quirks) y los lectores de pantalla no conocen el idioma.
    return '<!doctype html>\n<html lang="es">\n' + s


def export_viewer(out: Path) -> dict:
    """Visor de bioimágenes: el módulo compilado, su hoja de estilo, la ficha y, si existen aquí, los derivados.

    Los derivados (``results/bioimagen/files``) no se versionan; sin ellos el visor muestra la ficha y declara cada
    imagen como no disponible en esta construcción, en lugar de fallar en silencio.
    """
    dist = ROOT / "web" / "visor" / "dist"
    if not (dist / "visor.js").exists():
        raise SystemExit("falta web/visor/dist/visor.js: ejecute «npm ci && npm run build» en web/visor")
    dest = out / "assets" / "visor"
    dest.mkdir(parents=True, exist_ok=True)
    for f in sorted(dist.glob("*.js")):
        shutil.copy2(f, dest / f.name)
    shutil.copy2(ROOT / "web" / "visor" / "visor.css", dest / "visor.css")
    bio = out / "assets" / "bioimagen"
    bio.mkdir(parents=True, exist_ok=True)
    # solo los derivados que la ficha declara (nunca restos de construcciones anteriores), con su huella comprobada
    src = ROOT / "results" / "bioimagen"
    cat = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
    n = 0
    for esp in cat["especimenes"]:
        for d in esp["derivados"]:
            f = src / d["archivo"]
            if not f.exists():
                continue
            data = f.read_bytes()
            if hashlib.sha256(data).hexdigest() != d["sha256"]:
                raise SystemExit(f"{d['archivo']}: la huella no coincide con portal/bioimagen.json; regenere con "
                                 "scripts/build_bioimagen.py")
            (bio / d["archivo"]).parent.mkdir(parents=True, exist_ok=True)
            (bio / d["archivo"]).write_bytes(data)
            n += 1
    total = sum(len(e["derivados"]) for e in cat["especimenes"])
    # La ficha publicada dice si esta construcción lleva las imágenes: sin ellas el visor lo declara y no las pide.
    cat["construccion"] = {"derivados_incluidos": n, "derivados_declarados": total}
    (bio / "catalogo.json").write_text(json.dumps(cat, ensure_ascii=False, separators=(",", ":")) + "\n",
                                       encoding="utf-8", newline="\n")
    volumes = export_volumes(out)
    stages = export_stages(out)
    inventory = export_inventory(out, cat)
    export_comparison(out)
    # Laboratorio 7: la ficha de fiabilidad técnica de cada espécimen (calculada en Python, sin imágenes).
    shutil.copy2(ROOT / "portal" / "fiabilidad.json", bio / "fiabilidad.json")
    return {"derivados": n, "declarados": total, "estadios": stages, "inventario": inventory, "volumenes": volumes}


def export_volumes(out: Path) -> dict:
    """Visor volumétrico 3D: la ficha versionada (``portal/volumen3d.json``) y, si existen aquí, los mosaicos de
    ``scripts/build_volumen3d.py`` con su huella comprobada. Sin ellos la página lo declara en vez de fallar."""
    dest = out / "assets" / "volumen3d"
    dest.mkdir(parents=True, exist_ok=True)
    man = json.loads((ROOT / "portal" / "volumen3d.json").read_text(encoding="utf-8"))
    src = ROOT / "results" / "bioimagen"
    n = total = 0
    for e in man["especimenes"]:
        for d in (e["imagen"], e["etiquetas"]):
            if not d:
                continue
            total += 1
            f = src / d["archivo"]
            if not f.exists():
                continue
            data = f.read_bytes()
            if hashlib.sha256(data).hexdigest() != d["sha256"]:
                raise SystemExit(f"{d['archivo']}: la huella no coincide con portal/volumen3d.json; regenere con "
                                 "scripts/build_volumen3d.py")
            (dest / d["archivo"]).parent.mkdir(parents=True, exist_ok=True)
            (dest / d["archivo"]).write_bytes(data)
            n += 1
    man["construccion"] = {"incluidos": n, "declarados": total}
    (dest / "volumen3d.json").write_text(json.dumps(man, ensure_ascii=False, separators=(",", ":")) + "\n",
                                         encoding="utf-8", newline="\n")
    return man["construccion"]


def export_comparison(out: Path) -> None:
    """Laboratorio 4: las cifras versionadas de ``scripts/build_comparacion.py``, tal cual (la página no calcula)."""
    dest = out / "assets" / "comparacion"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "portal" / "comparacion_qiu.json", dest / "comparacion.json")
    # Laboratorio 6: las cifras versionadas de scripts/build_multiescala.py, tal cual.
    ms = out / "assets" / "multiescala"
    ms.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "portal" / "multiescala.json", ms / "multiescala.json")
    # Asistente (bloque VIII): los planes y resúmenes de scripts/build_planificador.py, tal cual.
    pl = out / "assets" / "planificador"
    pl.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "portal" / "planificador.json", pl / "planificador.json")


# Colores fijos de las etiquetas en las miniaturas: los mismos tonos que el visor usa para 1, 2 y 3.
THUMB_LABEL_RGB = {1: (64, 170, 150), 2: (235, 140, 60), 3: (110, 140, 230)}
THUMB_MAX = 176


def _thumbnail(strip: Path, d: dict):
    """Corte central de una tira del eje 0, reducido. Imagen: gris tal cual; etiquetas: un color por valor."""
    import numpy as np
    from PIL import Image
    arr = np.asarray(Image.open(strip))
    k = d["cortes"] // 2
    cut = arr[k * d["alto_corte"]:(k + 1) * d["alto_corte"]]
    if d["tipo"] == "etiquetas":
        rgb = np.zeros(cut.shape + (3,), np.uint8)
        for v, c in THUMB_LABEL_RGB.items():
            rgb[cut == v] = c
        im = Image.fromarray(rgb, "RGB")
    else:
        im = Image.fromarray(cut.astype(np.uint8), "L")
    scale = THUMB_MAX / max(im.size)
    if scale < 1:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.NEAREST)
    return im, k


def export_inventory(out: Path, cat: dict) -> dict:
    """Inventario de activos (GEOVIDA 2.0, bloque II §2.4) para la página /inventario/.

    Publica una versión compacta de ``data/manifests/bioimage_assets.json`` (las cadenas repetidas van en tablas) y
    una miniatura por espécimen del visor: el corte central de su tira del eje 0, la imagen si existe y, si no, la
    máscara (Matula y LAMA son solo etiquetas: no se pone ninguna imagen en su lugar). Las miniaturas solo se hacen si
    las tiras están aquí (``results/bioimagen``); sin ellas la página lo dice.
    """
    import io
    dest = out / "assets" / "inventario"
    (dest / "miniaturas").mkdir(parents=True, exist_ok=True)
    inv = json.loads((ROOT / "data" / "manifests" / "bioimage_assets.json").read_text(encoding="utf-8"))
    tables: dict[str, list] = {"conjunto": [], "papel": [], "formato": [], "licencia": [], "restricciones": []}
    index: dict[str, dict] = {k: {} for k in tables}

    def ref(kind, value):
        if value not in index[kind]:
            index[kind][value] = len(tables[kind])
            tables[kind].append(value)
        return index[kind][value]

    rows = []
    for a in inv["activos"]:
        rows.append([a["id"], ref("conjunto", a["conjunto"]), a["especimen"], ref("papel", a["papel"]), a["archivo"],
                     ref("formato", a["formato"]), a["bytes"], a["dimensiones"], a["estado"],
                     ref("licencia", a["licencia"]), ref("restricciones", a["restricciones"]),
                     a["localizador"] if a["estado"] == "AVAILABLE_PUBLIC" else None,
                     (a["sha256"] or "")[:16] or None])
    src = ROOT / "results" / "bioimagen"
    thumbs = []
    for e in cat["especimenes"]:
        ders = {d["tipo"]: d for d in e["derivados"] if d["eje"] == 0}
        d = ders.get("imagen") or ders.get("etiquetas")
        if not d or not (src / d["archivo"]).exists():
            continue
        im, k = _thumbnail(src / d["archivo"], d)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        data = buf.getvalue()
        (dest / "miniaturas" / f"{e['id']}.png").write_bytes(data)
        thumbs.append({"especimen": e["id"], "conjunto": e["conjunto"], "estadio": e.get("estadio"),
                       "archivo": f"miniaturas/{e['id']}.png", "sha256": hashlib.sha256(data).hexdigest(),
                       "tipo": d["tipo"], "corte": d["indice_original"][k], "de": d["archivo"]})
    pub = {"version": 1, "generado": inv["generado"], "fuente": "data/manifests/bioimage_assets.json",
           "aviso": inv["aviso"], "estados": inv["estados"], "resumen": inv["resumen"], "excluido": inv["excluido"],
           "columnas": ["id", "conjunto", "especimen", "papel", "archivo", "formato", "bytes", "dimensiones", "estado",
                        "licencia", "restricciones", "publico", "sha256_16"],
           "tablas": tables, "activos": rows, "miniaturas": thumbs,
           "construccion": {"miniaturas_incluidas": len(thumbs), "especimenes": len(cat["especimenes"])}}
    (dest / "activos.json").write_text(json.dumps(pub, ensure_ascii=False, separators=(",", ":")) + "\n",
                                       encoding="utf-8", newline="\n")
    return {"activos": len(rows), "miniaturas": len(thumbs)}


def export_stages(out: Path) -> dict:
    """Comparación entre estadios: la ficha y, si existen aquí, las máscaras engrosadas (``results/estadios``)."""
    dest = out / "assets" / "estadios"
    dest.mkdir(parents=True, exist_ok=True)
    cat = json.loads((ROOT / "portal" / "estadios.json").read_text(encoding="utf-8"))
    src = ROOT / "results" / "estadios"
    n = 0
    for st in cat["estadios"]:
        d = st["derivado"]
        f = src / d["archivo"]
        if not f.exists():
            continue
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != d["sha256"]:
            raise SystemExit(f"{d['archivo']}: la huella no coincide con portal/estadios.json; regenere con "
                             "scripts/build_estadios.py")
        (dest / d["archivo"]).parent.mkdir(parents=True, exist_ok=True)
        (dest / d["archivo"]).write_bytes(data)
        n += 1
    cat["construccion"] = {"derivados_incluidos": n, "derivados_declarados": len(cat["estadios"])}
    (dest / "catalogo.json").write_text(json.dumps(cat, ensure_ascii=False, separators=(",", ":")) + "\n",
                                        encoding="utf-8", newline="\n")
    return {"derivados": n, "declarados": len(cat["estadios"])}


def export(out: Path, base_url: str | None = None) -> dict:
    if base_url and not base_url.endswith("/"):
        base_url += "/"
    tpl = pv.TEMPLATE.read_text(encoding="utf-8")
    data = pv.build_data()
    vs = views(tpl)
    names = [v for v, _ in vs]
    desc = descriptions()
    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (out / "assets" / "geodata.js").write_text("window.GEODATA = " + payload + ";\n", encoding="utf-8", newline="\n")
    for v, label in vs:
        target = out / "index.html" if v == "inicio" else out / v / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_for(tpl, v, label, desc.get(v, label), names, base_url), encoding="utf-8", newline="\n")
    export_viewer(out)
    pv.export_engine(out)
    pv.export_figures(out)
    robots = "User-agent: *\nAllow: /\n" + (f"Sitemap: {base_url}sitemap.xml\n" if base_url else "")
    (out / "robots.txt").write_text(robots, encoding="utf-8", newline="\n")
    if base_url:
        urls = "".join(f"  <url><loc>{html.escape(base_url + ('' if v == 'inicio' else v + '/'))}</loc><lastmod>{data['built']}</lastmod></url>\n"
                       for v in names)
        (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
                                         encoding="utf-8", newline="\n")
    (out / "_headers").write_text(headers_file(out), encoding="utf-8", newline="\n")
    # registro de activos: ningún enlace o imagen local roto, y figuras y código con la huella registrada
    spec = importlib.util.spec_from_file_location("activos_registro", ROOT / "scripts" / "activos_registro.py")
    ar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ar)
    bad = ar.check(out)
    if bad:
        raise SystemExit("activos rotos en el sitio construido:\n" + "\n".join(bad))
    return {"pages": len(names), "views": names, "bytes_data": len(payload.encode("utf-8")), "activos_ok": True}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "portal" / "site_multi"))
    ap.add_argument("--base-url", default=None, help="URL definitiva del sitio, p. ej. https://DOMINIO/ (sin ella no hay canónicos ni sitemap)")
    a = ap.parse_args(argv)
    r = export(Path(a.out), a.base_url)
    print(f"{a.out}: {r['pages']} páginas; datos compartidos {r['bytes_data']} bytes;",
          "con canónicos y sitemap" if a.base_url else "sin canónicos ni sitemap (falta --base-url)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
