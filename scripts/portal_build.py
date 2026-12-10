"""Prototipo del portal (fase 5 de docs/AUDITORIA_V3_2026-11-29.md §7): una página estática, solo con metadatos.

    python scripts/portal_build.py [--out portal/site/index.html]

Lee, sin escribir nada a mano en la página:
* ``portal/catalogo.json``: conjuntos de datos, licencia por registro, acceso y estudios que los usan;
* ``docs/clinico/TRAZABILIDAD.md``: cada estudio con su pregunta, preregistro, código, pruebas y estado;
* ``src/geovida/*.py``: primera línea del docstring de cada módulo;
* ``docs/ERRATA.md``: las correcciones publicadas.

No aloja datos, no tiene servidor ni cuentas y no envía nada a ningún sitio. Cada vista lleva el aviso de uso.
"""
from __future__ import annotations

import argparse
import ast
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISCLAIMER = ("Solo investigación metodológica. Ningún resultado es diagnóstico, cribado ni ayuda clínica, y el "
              "software no es un dispositivo médico.")
LICENSE_STATES = ("declarada", "no declarada")


# --- Fuentes -------------------------------------------------------------------------------------------------

def load_catalog(path=ROOT / "portal" / "catalogo.json") -> dict:
    cat = json.loads(Path(path).read_text(encoding="utf-8"))
    for c in cat["conjuntos"]:
        missing = [k for k in ("id", "nombre", "fuente", "licencia", "licencia_estado", "acceso",
                               "uso_en_el_proyecto", "estudios") if not c.get(k)]
        if missing:
            raise ValueError(f"{c.get('id')}: faltan {missing}")
        if c["licencia_estado"] not in LICENSE_STATES:
            raise ValueError(f"{c['id']}: licencia_estado debe ser uno de {LICENSE_STATES}")
    return cat


def _cells(line: str) -> list[str]:
    """Celdas de una fila de tabla Markdown; una barra precedida de barra invertida es literal dentro de la celda, no un separador."""
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def load_studies(path=ROOT / "docs" / "clinico" / "TRAZABILIDAD.md") -> list[dict]:
    """Filas de la matriz: ID, pregunta, preregistro, código, pruebas y estado (texto Markdown)."""
    rows, header = [], None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None if not line.strip() else header
            continue
        cells = _cells(line)
        if cells and cells[0] == "ID":
            header = cells
            continue
        if header is None or set("".join(cells)) <= set("-: "):
            continue
        if len(cells) >= 6:
            rows.append({"id": cells[0], "pregunta": cells[1], "preregistro": cells[2], "codigo": cells[3],
                         "pruebas": cells[4], "estado": cells[5]})
    return rows


def load_modules(src=ROOT / "src" / "geovida") -> list[dict]:
    out = []
    for p in sorted(Path(src).glob("*.py")):
        if p.name.startswith("_"):
            continue
        doc = ast.get_docstring(ast.parse(p.read_text(encoding="utf-8"))) or ""
        out.append({"modulo": f"geovida.{p.stem}", "resumen": doc.strip().splitlines()[0] if doc.strip() else ""})
    return out


def load_errata(path=ROOT / "docs" / "ERRATA.md") -> list[dict]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (E\d+) \| ([^|]+) \| ([^|]+) \|", line)
        if m:
            out.append({"id": m.group(1), "fecha": m.group(2).strip(), "que": m.group(3).strip()})
    return out


# --- Markdown mínimo (solo lo que usan las tablas) -----------------------------------------------------------

def md_inline(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"~~([^~]+)~~", r"<s>\1</s>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener" target="_blank">\1</a>', t)
    return t


def status_kind(estado: str) -> str:
    """Clase gruesa para filtrar, no un veredicto: «open» si la fila empieza diciendo que sigue en curso, pendiente,
    sin datos o bloqueada; «done» si está cerrada o hecha, o si la celda solo enlaza su documento de resultados."""
    s = estado.strip().lstrip("*").strip().lower()
    if s.startswith(("en curso", "pendiente", "sin datos", "bloqueado")):
        return "open"
    if "cerrado" in s or s.startswith(("hecho", "aprobado", "`docs/resultados", "`docs/")):
        return "done"
    return "neutral"


# --- Página --------------------------------------------------------------------------------------------------

CSS = """
:root{
  /* Layout: cabecera con navegación por vistas (#inicio, #datos, #estudios, #software, #acerca), una columna de 72rem */
  --bg:#f4f6f5; --surface:#ffffff; --ink:#15211f; --muted:#56635f; --line:#d5ddda;
  --accent:#1f5f8b; --accent-ink:#ffffff; --ok:#21734a; --warn:#8a5a00; --bad:#a33a2b;
  --ok-bg:#e3f1e9; --warn-bg:#f7ecd6; --bad-bg:#f6e1dc; --code-bg:#e9eeec;
  --f-display:"Space Grotesk",system-ui,sans-serif; --f-body:"Inter",system-ui,sans-serif;
  --f-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Consolas,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#0f1716; --surface:#16211f; --ink:#e3ebe8; --muted:#9aa9a4; --line:#2a3835;
  --accent:#7fb6dd; --accent-ink:#0b1416; --ok:#7fcf9f; --warn:#e2b45c; --bad:#ec8f7f;
  --ok-bg:#16301f; --warn-bg:#33270f; --bad-bg:#3a1c17; --code-bg:#1d2a28; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#0f1716; --surface:#16211f; --ink:#e3ebe8; --muted:#9aa9a4; --line:#2a3835;
  --accent:#7fb6dd; --accent-ink:#0b1416; --ok:#7fcf9f; --warn:#e2b45c; --bad:#ec8f7f;
  --ok-bg:#16301f; --warn-bg:#33270f; --bad-bg:#3a1c17; --code-bg:#1d2a28; color-scheme:dark}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--f-body)}
.wrap{max-width:72rem;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));
  padding-right:max(16px,env(safe-area-inset-right,0px))}
header.top{background:var(--surface);border-bottom:1px solid var(--line);position:sticky;
  top:env(safe-area-inset-top,0px);z-index:5}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--surface)}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:.75rem 1.5rem;padding-block:.8rem}
.brand{font:600 1.05rem/1.2 var(--f-display);letter-spacing:.01em}
.brand small{display:block;font:400 .78rem/1.3 var(--f-body);color:var(--muted)}
nav{display:flex;flex-wrap:wrap;gap:.25rem}
nav a{color:var(--muted);text-decoration:none;padding:.35rem .7rem;border-radius:6px;font-weight:500}
nav a:hover{color:var(--ink);background:var(--code-bg)}
nav a[aria-current="page"]{background:var(--accent);color:var(--accent-ink)}
nav a:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.notice{font-size:.85rem;color:var(--warn);background:var(--warn-bg);padding:.5rem .8rem;border-radius:6px;margin-block:1rem 0}
main{padding-block:1.5rem 3rem}
h1,h2,h3{font-family:var(--f-display);text-wrap:balance;line-height:1.2}
h1{font-size:1.9rem;margin:.2rem 0 .6rem}
h2{font-size:1.35rem;margin:2rem 0 .6rem}
p{max-width:65ch}
.lead{font-size:1.05rem;color:var(--muted)}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));gap:1rem;margin-block:1.2rem}
.fact{border-left:3px solid var(--accent);padding:.2rem 0 .2rem .8rem}
.fact b{display:block;font:600 1.6rem/1.1 var(--f-display);font-variant-numeric:tabular-nums}
.fact span{color:var(--muted);font-size:.85rem}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(20rem,1fr));gap:1rem}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:1rem 1.1rem;min-width:0;
  display:flex;flex-direction:column;gap:.5rem}
.card h3{margin:0;font-size:1.05rem}
dl.meta{display:grid;grid-template-columns:7.5rem 1fr;gap:.25rem .75rem;margin:0;font-size:.88rem}
dl.meta dt{color:var(--muted)} dl.meta dd{margin:0;min-width:0;overflow-wrap:anywhere}
.pill{display:inline-block;font:600 .72rem/1 var(--f-body);letter-spacing:.04em;text-transform:uppercase;
  padding:.3rem .5rem;border-radius:999px;white-space:nowrap}
.pill.ok,.pill.done{color:var(--ok);background:var(--ok-bg)}
.pill.bad{color:var(--bad);background:var(--bad-bg)}
.pill.open{color:var(--warn);background:var(--warn-bg)}
.pill.neutral{color:var(--muted);background:var(--code-bg)}
code{font:.82em var(--f-mono);background:var(--code-bg);padding:.05rem .3rem;border-radius:4px;overflow-wrap:anywhere}
.tools{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin-block:.5rem 1rem}
.tools input,.tools select{font:inherit;padding:.4rem .6rem;border:1px solid var(--line);border-radius:6px;
  background:var(--surface);color:var(--ink);min-width:0}
.tools label{font-size:.85rem;color:var(--muted)}
.tablebox{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:.88rem}
th,td{text-align:left;vertical-align:top;padding:.55rem .7rem;border-bottom:1px solid var(--line)}
th{font-weight:600;color:var(--muted);font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;background:var(--bg)}
td.id{font:600 .85rem var(--f-mono);white-space:nowrap}
td.q{min-width:16rem} td.st{min-width:18rem}
tr:last-child td{border-bottom:0}
.muted{color:var(--muted)} .small{font-size:.85rem}
ul.plain{padding-left:1.1rem} ul.plain li{margin:.25rem 0}
footer{border-top:1px solid var(--line);padding-block:1rem 2rem;color:var(--muted);font-size:.82rem}
@media (prefers-reduced-motion: reduce){*{scroll-behavior:auto!important}}
"""

JS = """
(function(){
  var views=["inicio","datos","estudios","software","acerca"];
  function show(){
    var h=(location.hash||"#inicio").slice(1); if(views.indexOf(h)<0) h="inicio";
    views.forEach(function(v){
      document.getElementById("v-"+v).hidden=(v!==h);
      var a=document.querySelector('nav a[href="#'+v+'"]');
      if(a){ if(v===h) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current"); }
    });
  }
  window.addEventListener("hashchange",show); show();
  var q=document.getElementById("q-estudios"), k=document.getElementById("k-estudios");
  function filt(){
    var t=(q.value||"").toLowerCase(), kind=k.value, n=0;
    document.querySelectorAll("#t-estudios tbody tr").forEach(function(tr){
      var ok=(!t||tr.textContent.toLowerCase().indexOf(t)>=0)&&(!kind||tr.dataset.kind===kind);
      tr.hidden=!ok; if(ok) n++;
    });
    document.getElementById("n-estudios").textContent=n+" estudios";
  }
  if(q){ q.addEventListener("input",filt); k.addEventListener("change",filt); filt(); }
})();
"""


def _dataset_card(c: dict) -> str:
    lic_kind = "ok" if c["licencia_estado"] == "declarada" else "bad"
    link = (f'<a href="{html.escape(c["url"])}" rel="noopener" target="_blank">{html.escape(c["fuente"])}</a>'
            if c.get("url") else html.escape(c["fuente"]))
    rows = [("Fuente", link), ("Referencia", md_inline(c.get("referencia", ""))),
            ("Especie", md_inline(c.get("especie", ""))), ("Estadios", md_inline(c.get("estadios", ""))),
            ("Modalidad", md_inline(c.get("modalidad", ""))), ("Contenido", md_inline(c.get("tamano", ""))),
            ("Acceso", md_inline(c["acceso"])), ("Uso aquí", md_inline(c["uso_en_el_proyecto"])),
            ("Estudios", ", ".join(f"<code>{html.escape(s)}</code>" for s in c["estudios"])),
            ("Verificado", md_inline(c.get("verificacion", "")))]
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows if v)
    return (f'<article class="card" id="ds-{html.escape(c["id"])}"><h3>{html.escape(c["nombre"])}</h3>'
            f'<div><span class="pill {lic_kind}">Licencia: {html.escape(c["licencia"])}</span></div>'
            f'<dl class="meta">{dl}</dl></article>')


def build_page(catalog: dict, studies: list[dict], modules: list[dict], errata: list[dict]) -> str:
    n_decl = sum(c["licencia_estado"] == "declarada" for c in catalog["conjuntos"])
    kinds = {"done": "Cerrado o con resultados", "open": "En curso, pendiente o bloqueado", "neutral": "Otro"}
    study_rows = "".join(
        f'<tr data-kind="{status_kind(s["estado"])}"><td class="id">{html.escape(s["id"])}</td>'
        f'<td class="q">{md_inline(s["pregunta"])}</td><td class="small">{md_inline(s["preregistro"])}</td>'
        f'<td class="st">{md_inline(s["estado"])}</td></tr>' for s in studies)
    module_rows = "".join(f"<tr><td class=\"id\">{html.escape(m['modulo'])}</td><td>{md_inline(m['resumen'])}</td></tr>"
                          for m in modules)
    errata_rows = "".join(f"<li><code>{e['id']}</code> <span class=\"muted\">({html.escape(e['fecha'])})</span> "
                          f"{md_inline(e['que'])}</li>" for e in reversed(errata))
    notice = f'<p class="notice" role="note">{html.escape(DISCLAIMER)}</p>'
    options = "".join(f'<option value="{k}">{v}</option>' for k, v in kinds.items())
    return f"""<title>Geometría de la Vida</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>{CSS}</style>
<header class="top"><div class="wrap bar">
  <div class="brand">Geometría de la Vida<small>Portal de investigación · prototipo estático · {html.escape(catalog["version"])}</small></div>
  <nav aria-label="Secciones">
    <a href="#inicio">Inicio</a><a href="#datos">Datos</a><a href="#estudios">Estudios</a>
    <a href="#software">Software</a><a href="#acerca">Acerca de</a>
  </nav>
</div></header>
<main class="wrap">
<section id="v-inicio">
  {notice}
  <h1>Forma, topología y desarrollo, medidos con su incertidumbre</h1>
  <p class="lead">Plataforma abierta de investigación metodológica sobre morfología embrionaria y fetal. Cada estudio
  fija sus criterios en un preregistro antes de medir, y cada resultado enlaza su código, sus pruebas y sus datos.</p>
  <div class="facts">
    <div class="fact"><b>{len(studies)}</b><span>estudios y comprobaciones en la matriz de trazabilidad</span></div>
    <div class="fact"><b>{len(catalog["conjuntos"])}</b><span>recursos externos catalogados, {n_decl} con licencia declarada</span></div>
    <div class="fact"><b>{len(modules)}</b><span>módulos del paquete <code>geovida</code></span></div>
    <div class="fact"><b>{len(errata)}</b><span>correcciones publicadas en la fe de erratas</span></div>
  </div>
  <h2>Qué hay en este portal</h2>
  <ul class="plain">
    <li><a href="#datos">Datos</a>: de dónde viene cada conjunto, con qué licencia y en qué estudios se usó. Aquí no se aloja ningún dato.</li>
    <li><a href="#estudios">Estudios</a>: la pregunta de cada estudio, su preregistro y su estado, leídos de la matriz del repositorio.</li>
    <li><a href="#software">Software</a>: los módulos del motor científico.</li>
    <li><a href="#acerca">Acerca de</a>: alcance, límites y correcciones.</li>
  </ul>
</section>
<section id="v-datos" hidden>
  {notice}
  <h1>Datos</h1>
  <p class="lead">{md_inline(catalog["nota"])}</p>
  <div class="cards">{"".join(_dataset_card(c) for c in catalog["conjuntos"])}</div>
</section>
<section id="v-estudios" hidden>
  {notice}
  <h1>Estudios</h1>
  <p class="lead">Tomado de <code>docs/clinico/TRAZABILIDAD.md</code>. El estado resume cada fila; el veredicto está en el
  documento de resultados que cita.</p>
  <div class="tools">
    <label for="q-estudios">Buscar</label><input id="q-estudios" type="search" placeholder="H20, ratón, guardia…">
    <label for="k-estudios">Estado</label><select id="k-estudios"><option value="">Todos</option>{options}</select>
    <span id="n-estudios" class="muted small" aria-live="polite"></span>
  </div>
  <div class="tablebox"><table id="t-estudios"><thead><tr><th>ID</th><th>Pregunta</th><th>Preregistro</th><th>Estado</th></tr></thead>
  <tbody>{study_rows}</tbody></table></div>
</section>
<section id="v-software" hidden>
  {notice}
  <h1>Software</h1>
  <p class="lead">Paquete Python <code>geovida</code>. Resumen tomado del docstring de cada módulo.</p>
  <div class="tablebox"><table><thead><tr><th>Módulo</th><th>Qué hace</th></tr></thead><tbody>{module_rows}</tbody></table></div>
</section>
<section id="v-acerca" hidden>
  {notice}
  <h1>Acerca de</h1>
  <p>Prototipo de la fase 5 del plan (auditoría v3, §7). Es un sitio estático generado por
  <code>scripts/portal_build.py</code>: sin servidor, sin cuentas, sin datos alojados y sin seguimiento.</p>
  <h2>Límites</h2>
  <ul class="plain">
    <li>Ningún resultado es clínico. Los datos humanos usados (HC18) son públicos y anonimizados por sus autores. Este proyecto no tuvo evaluación institucional propia.</li>
    <li>Las licencias se anotan por registro de la fuente. Donde no hay licencia declarada, los datos se usan solo en local y no se redistribuyen.</li>
    <li>El estado de cada estudio resume su fila de la matriz. El veredicto vale lo que dice su documento de resultados, con sus límites.</li>
  </ul>
  <h2>Correcciones publicadas</h2>
  <ul class="plain small">{errata_rows}</ul>
</section>
</main>
<footer><div class="wrap">Generado desde el repositorio el {html.escape(catalog["version"])}. Los enlaces externos llevan a la fuente original de cada conjunto.</div></footer>
<script>{JS}</script>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "portal" / "site" / "index.html"))
    a = ap.parse_args(argv)
    page = build_page(load_catalog(), load_studies(), load_modules(), load_errata())
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(out, len(page.encode("utf-8")), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
