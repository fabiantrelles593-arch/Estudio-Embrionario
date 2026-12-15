"""Portal GEOVIDA v2: una página estática con Home, atlas, motores, laboratorios, evidencia, datos, biblioteca,
asistente documental y borradores legales (diseño en docs/portal/DISENO_PORTAL_V2.md).

    python scripts/portal_v2_build.py [--out portal/site_v2/index.html]

Todo lo que muestra sale del repositorio o de fuentes externas citadas:
* ``portal/catalogo.json``, ``docs/clinico/TRAZABILIDAD.md`` (lectores de ``portal_build``);
* ``geovida.atlas`` y la columna de fase de ``docs/ATLAS_ESTADIOS.md``;
* las tablas de referencias de ``docs/estado_del_arte``;
* los documentos del repositorio, troceados en pasajes para la búsqueda del asistente;
* ``docs/portal/LEGAL_BORRADORES.md``.

Los laboratorios trabajan con datos sintéticos en el navegador. No hay cookies, almacenamiento, analítica, carga de
archivos ni peticiones salvo Google Fonts. La plantilla está en ``portal/v2/template.html``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import shutil
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import portal_build as pb  # noqa: E402
from geovida import atlas  # noqa: E402

TEMPLATE = ROOT / "portal" / "v2" / "template.html"
GH = "https://github.com/fabiantrelles593-arch/Estudio-Embrionario/blob/geovida/v0.1-desde-cero/"
PLACEHOLDER = "/*__DATA__*/"


def _exists(path: str) -> str:
    if not (ROOT / path).exists():
        raise FileNotFoundError(f"el portal cita un archivo que no existe: {path}")
    return path


def gh(path: str, label: str | None = None) -> str:
    _exists(path)
    return f'<a href="{GH}{html.escape(path)}" target="_blank" rel="noopener"><code>{html.escape(label or path)}</code></a>'


# --- Estudios -----------------------------------------------------------------------------------------------

def linkify(cell: str) -> str:
    """Celda de la matriz con cada ruta `entre comillas invertidas` que existe enlazada a GitHub."""
    parts = re.split(r"(`[^`]+`)", cell)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`"):
            path = p[1:-1]
            out.append(gh(path) if (ROOT / path).exists() and not path.endswith("/") else f"<code>{html.escape(path)}</code>")
        else:
            out.append(pb.md_inline(p))
    return "".join(out)


def studies_payload(studies: list[dict]) -> list[dict]:
    """Una ficha por fila de docs/clinico/TRAZABILIDAD.md: pregunta, preregistro, código, pruebas y estado, con las
    rutas enlazadas. No añade nada que no esté en la matriz."""
    out = []
    for s in studies:
        kind = pb.status_kind(s["estado"])
        doc = study_doc(studies, s["id"])
        out.append({"id": s["id"], "q": pb.md_inline(s["pregunta"]), "estado": pb.md_inline(s["estado"]),
                    "prereg": pb.md_inline(s["preregistro"]), "kind": "open" if kind == "open" else "done",
                    "card": {"Preregistro": linkify(s["preregistro"]), "Código": linkify(s["codigo"]),
                             "Pruebas": linkify(s["pruebas"]), "Estado y resultado": linkify(s["estado"])},
                    "doc": doc,
                    "text": " ".join([s["id"], s["pregunta"], s["estado"], s["preregistro"]])})
    return out


def export_engine(out_dir: Path) -> dict:
    """Copia el código real de geovida que usa el laboratorio web a ``out_dir/engine/`` con un manifiesto.

    El manifiesto lleva la huella de blob de git de cada archivo: la misma que ``git hash-object`` da en el
    repositorio, así que cualquiera puede comprobar que el navegador ejecuta el código publicado sin cambios."""
    from geovida import weblab
    from geovida.provenance import git_blob_sha

    src = ROOT / "src" / "geovida"
    dest = out_dir / "engine" / "geovida"
    files = [f"{m}.py" for m in weblab.BROWSER_MODULES] + list(weblab.BROWSER_DATA)
    manifest = {"paquete": "geovida", "version": weblab_version(), "pyodide": weblab.PYODIDE_VERSION,
                "paquetes_pyodide": list(weblab.PYODIDE_PACKAGES), "operaciones": sorted(weblab.OPS),
                "rama": "geovida/v0.1-desde-cero", "archivos": {}}
    for rel in files:
        data = (src / rel).read_bytes()
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_bytes(data)
        manifest["archivos"][rel] = {"git_blob_sha": git_blob_sha(data), "bytes": len(data)}
    par = weblab.parity_run()   # referencia de CPython para la prueba de paridad del laboratorio
    (out_dir / "engine" / "paridad.json").write_text(json.dumps(par, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    manifest["paridad"] = {"casos": len(par["casos"]), "entorno": par["entorno"]}
    (out_dir / "engine" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                                                       encoding="utf-8", newline="\n")
    return manifest


FIG_DIR = ROOT / "docs" / "figures"


def _figure_title(script: Path, name: str) -> str:
    """Título que el propio script de análisis escribe en la figura (suptitle o set_title literal antes del savefig)."""
    lines = script.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, ln in enumerate(lines):
        if name in ln and ("savefig" in ln or "OUT" in ln or "png" in ln):
            for back in range(i, max(-1, i - 40), -1):
                if back < i and "savefig" in lines[back]:
                    break                                  # el título de otra figura no vale
                m = re.search(r'suptitle\(\s*"([^"{}]+)"', lines[back]) or re.search(r'set_title\(\s*"([^"{}]{12,})"', lines[back])
                if m:
                    return m.group(1).strip()
    return ""


def figures_payload() -> list[dict]:
    """Registro de figuras de resultados (docs/figures): estudio, script que la genera, documento que la cita,
    huella SHA-256 y tamaño. Todas son gráficas de análisis del proyecto (MIT), no imágenes de pacientes ni de
    especímenes, y ninguna se generó con IA."""
    import hashlib
    from PIL import Image
    docs = {p: p.read_text(encoding="utf-8", errors="replace").splitlines() for p in sorted((ROOT / "docs").glob("*.md"))}
    scripts = {p: p.read_text(encoding="utf-8", errors="replace") for p in sorted((ROOT / "scripts").glob("*.py"))}
    reg_ids = [r["id"] for r in json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))["estudios"]]
    out = []
    for f in sorted(FIG_DIR.glob("*.png")):
        name = f.stem
        if name.endswith("_300dpi"):
            continue                                   # copia de imprenta de otra figura
        script = next((p for p, t in scripts.items() if name + ".png" in t or f'"{name}' in t or name in t.split("OUT")[-1][:400]), None)
        if script is None:
            script = next((p for p, t in scripts.items() if name in t), None)
        m = re.match(r"h(\d+)_", name)
        sid = [f"H{m.group(1)}"] if m else []
        # el registro agrupa algunos estudios en una ficha («H3, H4», «H9, H10»): la figura va a esa ficha
        sid = [next((r for r in reg_ids if x in [t.strip() for t in r.split(",")]), x) for x in sid]
        refs = [{"doc": p.relative_to(ROOT).as_posix(), "linea": i + 1} for p, ls in docs.items() for i, ln in enumerate(ls) if name + ".png" in ln]
        with Image.open(f) as im:
            w, h = im.size
        data = f.read_bytes()
        out.append({"archivo": f.name, "estudios": sid, "grupo": "manuscrito" if name.startswith("manuscript_") else "estudio" if sid else "herramienta",
                    "titulo": _figure_title(script, name) if script else "", "script": script.relative_to(ROOT).as_posix() if script else None,
                    "citas": refs[:3], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "ancho": w, "alto": h,
                    "tipo": "Resultado agregado del análisis (gráfica)", "licencia": "MIT (repositorio GEOVIDA)"})
    return out


def export_figures(out_dir: Path) -> int:
    """Copia las figuras registradas a ``out_dir/figuras/`` para las galerías de las fichas de estudio."""
    dst = out_dir / "figuras"
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for fig in figures_payload():
        shutil.copyfile(FIG_DIR / fig["archivo"], dst / fig["archivo"])
        n += 1
    return n


def algorithms_payload() -> dict | None:
    """Registro de algoritmos generado por scripts/algoritmos_registro.py (inspección del código con ast)."""
    p = ROOT / "docs" / "software" / "REGISTRO_ALGORITMOS.json"
    if not p.exists():
        return None
    reg = json.loads(p.read_text(encoding="utf-8"))
    mods = [{"m": m["modulo"], "d": m["doc"], "g": m["grupo"], "w": m["en_el_navegador"], "t": len(m["pruebas"]),
             "e": [[i["nombre"], 1 if i["web"] else 0] for i in m["elementos"]]} for m in reg["modulos"]]
    return {"resumen": reg["resumen"], "modulos": mods, "pipelines": reg["pipelines"]}


def weblab_version() -> str:
    import geovida
    return geovida.__version__


def embryo_payload() -> dict | None:
    """Mallas simplificadas de NIH 3D (CC BY 4.0) generadas por scripts/build_embryo_models.py."""
    p = ROOT / "portal" / "models" / "carnegie_nih3d.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def assets_payload() -> dict | None:
    """Registro de activos (scripts/activos_registro.py): naturaleza, origen, licencia y huella de cada activo."""
    p = ROOT / "docs" / "software" / "REGISTRO_ACTIVOS.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def early_payload() -> dict | None:
    """Modelos conceptuales de los estadios 1 a 3 (scripts/build_early_models.py); no son datos."""
    p = ROOT / "portal" / "models" / "early_conceptual.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def slug(sid: str) -> str:
    return "e-" + re.sub(r"[^a-z0-9]+", "-", sid.lower()).strip("-")


def registry_payload(studies: list[dict]) -> dict:
    """Registro curado de estudios (portal/estudios.json, redactado a mano desde la matriz y los resultados).
    Se le añade la ficha de la matriz (preregistro, código, pruebas) de cada fila que cubre."""
    reg = json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in studies}
    for r in reg["estudios"]:
        r["slug"] = slug(r["id"])
        r["docUrl"] = GH + r["doc"]
        r["card"] = [{"id": t, "Preregistro": linkify(by_id[t]["preregistro"]), "Código": linkify(by_id[t]["codigo"]),
                      "Pruebas": linkify(by_id[t]["pruebas"]), "Estado en la matriz": linkify(by_id[t]["estado"])}
                     for t in r.get("traz", []) if t in by_id]
    return reg


def study_doc(studies: list[dict], sid: str) -> str | None:
    for s in studies:
        if s["id"] == sid:
            for p in re.findall(r"`([^`]+\.md)`", s["estado"] + " " + s["preregistro"]):
                if (ROOT / p).exists():
                    return p
    return None


def evidence(studies: list[dict], items: list[tuple[str, str]], extra: str = "") -> str:
    rows = []
    for sid, text in items:
        doc = study_doc(studies, sid)
        rows.append(f"<li><b class=\"mono\">{html.escape(sid)}</b>: {text}{' · ' + gh(doc) if doc else ''}</li>")
    return f"<ul>{''.join(rows)}</ul>{extra}"


# --- Motores ------------------------------------------------------------------------------------------------

def engines(studies: list[dict]) -> dict:
    ev = lambda items, extra="": evidence(studies, items, extra)  # noqa: E731
    return {
        "2d": {"route": "motor-2d", "dim": "2D", "name": "Morfometría plana", "math": "A, P, 4πA/P², momentos de Hu",
               "summary": "Área, perímetro, ejes, circularidad, solidez e invariantes de forma sobre máscaras y contornos.",
               "steps": [0, 1, 2, 3, 4, 5], "flag": "real2d: exploratorio, n = 1",
               "evidence": ev([("H5", "prueba de estrés 2D con moteado tipo ecografía, en simulación"),
                               ("H27", "circunferencia cefálica en ecografía fetal 2D (HC18): 3 de 187 verdes fallan (1,6 %)"),
                               ("H28", "el mismo instrumento congelado en otros centros: 36 de 824 verdes fallan (4,4 %)"),
                               ("REAL2D (resultado)", "piloto con una sola ecografía real; no generaliza")])},
        "3d": {"route": "motor-3d", "dim": "3D", "name": "Morfometría volumétrica",
               "math": "V, S (marching cubes), β₀ β₁ β₂, χ",
               "summary": "Volumen, superficie y topología de máscaras 3D, con comprobación previa de la calibración.",
               "steps": [0, 1, 2, 3, 4, 5, 6], "flag": "Referencia independiente = otras implementaciones, no anatomía",
               "evidence": ev([("H1", "resolución mínima para volumen y topología, en fantomas"),
                               ("REF (P1)", "contraste de las métricas 3D con estimadores de referencia independientes"),
                               ("CAL-C", "detección de máscaras publicadas desplazadas, en micro-TC de ratón, fuera de muestra")])},
        "4d": {"route": "motor-4d", "dim": "4D", "name": "Trayectorias espacio-temporales", "math": "(x, y, z, t)",
               "summary": "Crecimiento y cambio de forma en el tiempo: simulación, pseudo-tiempo y una serie con tiempo real conocido (insecto).",
               "steps": [0, 1, 2, 3, 4], "flag": "Tiempo real solo en Tribolium (H36); en ratón, serie transversal sin seguimiento longitudinal",
               "evidence": ev([("H2", "cuánto distorsiona el error de estadificación una trayectoria, en simulación"),
                               ("H36", "error de estadificación real con tiempo conocido (SLICE-2, Tribolium): σ_s = 0,20, IC 0,13–0,26, dentro del rango que simuló H2; la censura de sucesos probablemente lo subestima"),
                               ("H8", "el semáforo aplicado a la estimación de crecimiento, en simulación"),
                               ("H17", "cobertura de una envolvente con datos seriados reales: pendiente, sin fuente de datos")])},
        "5d": {"route": "motor-5d", "dim": "5D", "name": "Eje de escala de la medición", "math": "(x, y, z, t, s), s ∈ {1, 2, 4}",
               "summary": "La misma medida a varias escalas de vóxel para comprobar si ha convergido (ADR-007).",
               "steps": [0, 1, 2, 3, 4], "flag": "Solo simulación",
               "evidence": "<p>Decisión: " + gh("docs/adr/ADR-007-significado-5D.md") +
                           ". Código: <code>geovida.scaleaxis</code>. Evaluado con datos sintéticos; sin estudio con datos biológicos todavía.</p>"},
        "topo": {"route": "topologia", "dim": "χ", "name": "Topología digital", "math": "β₀, β₁, β₂, χ = V − A + C",
                 "summary": "Componentes, túneles y cavidades con un par de adyacencias explícito, y su margen frente al ruido.",
                 "steps": [0, 1, 2, 3, 4, 6], "flag": "",
                 "evidence": ev([("H9, H10", "semáforo de topología y guardia de dominio, en simulación")],
                                "<p>El margen topológico (<code>geovida.topomargin</code>) se contrastó con la persistencia calculada por GUDHI. La característica de Euler se comprueba con un recuento independiente de vértices, aristas y caras.</p>")},
        "cert": {"route": "semaforo", "dim": "X", "name": "Motor X · Fiabilidad (guardia, semáforo y certificado)", "math": "s_flip, s_fit, guardia de dominio",
                 "summary": "Verde, amarillo o rojo sobre la medida: estable, con la forma esperada y dentro del dominio, o abstención.",
                 "steps": [0, 1, 2, 3, 4, 5], "flag": "",
                 "evidence": ""},
        "mt": {"route": "morpho-trace", "dim": "σ²", "name": "MORPHO-TRACE", "math": "varianza técnica frente a biológica",
               "summary": "Qué parte de una diferencia de forma es técnica (resolución, registro, observador) y cuál es biológica.",
               "steps": [0, 1, 2, 3, 5], "flag": "Parcial: MT-D en curso",
               "evidence": ""},
    }


FLOW = [
    {"name": "Desarrollo biológico", "text": "El objeto de estudio: un embrión o un feto que cambia de forma. El proyecto no genera datos biológicos; usa conjuntos públicos con su licencia, y estructura el vocabulario con los estadios de Carnegie.",
     "code": ["src/geovida/atlas.py"]},
    {"name": "Adquisición de imágenes", "text": "Micro-TC, ecografía 3D de ratón y ecografía fetal 2D humana, adquiridas por los autores de cada conjunto. El portal no aloja ninguna imagen.",
     "code": ["portal/catalogo.json"]},
    {"name": "Procesamiento computacional", "text": "Lectura de volúmenes y máscaras, comprobación de cabeceras y calibración espacial, y comprobación de que la máscara cae sobre la anatomía antes de medir.",
     "code": ["src/geovida/realdata.py", "src/geovida/calibcheck.py", "src/geovida/contentcheck.py"]},
    {"name": "Representación geométrica", "text": "Máscaras binarias, contornos, superficies por marching cubes y configuraciones de landmarks, siempre en unidades físicas.",
     "code": ["src/geovida/measure.py", "src/geovida/twod.py"]},
    {"name": "Análisis morfológico", "text": "Volumen, área, ejes, momentos, números de Betti, característica de Euler, escala de la medición y trayectorias.",
     "code": ["src/geovida/topology.py", "src/geovida/scaleaxis.py", "src/geovida/traj4d.py"]},
    {"name": "Interpretación científica", "text": "Cada medida puede llevar un certificado con abstención. La interpretación se hace en estudios preregistrados, con criterios fijados antes de abrir los datos y resultados publicados aunque sean negativos. Nunca es una interpretación clínica.",
     "code": ["src/geovida/certificate.py", "src/geovida/domain.py", "docs/clinico/TRAZABILIDAD.md"]},
]

FACTS = [
    {"value": "≈ 6 %", "text": "de los bebés del mundo nacen con un trastorno congénito, según una estimación de la OMS.",
     "source": "OMS, página temática «Congenital disorders»", "date": "sin fecha visible; consultada el 1 dic 2026",
     "url": "https://www.who.int/health-topics/congenital-anomalies",
     "population": "nacimientos en todo el mundo. Es una estimación global, no una tasa medida en un país."},
    {"value": "240 000", "text": "recién nacidos mueren cada año en sus primeros 28 días por trastornos congénitos, y otros 170 000 niños entre el primer mes y los 5 años.",
     "source": "OMS, nota descriptiva «Congenital disorders»", "date": "27 feb 2023",
     "url": "https://www.who.int/news-room/fact-sheets/detail/birth-defects",
     "population": "muertes atribuidas a trastornos congénitos en el mundo, por año."},
    {"value": "≈ 94 %", "text": "de los trastornos congénitos graves ocurren en países de ingresos bajos y medianos.",
     "source": "OMS, nota descriptiva «Congenital disorders»", "date": "27 feb 2023",
     "url": "https://www.who.int/news-room/fact-sheets/detail/birth-defects",
     "population": "trastornos congénitos graves; reparto por nivel de ingresos del país."},
]

FACTORS = [{"name": "Resolución", "kind": "tec"}, {"name": "Segmentación", "kind": "tec"},
           {"name": "Registro", "kind": "tec"}, {"name": "Calibración", "kind": "tec"},
           {"name": "Observador", "kind": "tec"}, {"name": "Equipo", "kind": "tec"},
           {"name": "Estadio", "kind": "bio"}, {"name": "Individuo", "kind": "bio"}]


def mt_text(studies: list[dict]) -> str:
    items = [("P3", "fracción técnica de la variación de una estructura embrionaria en micro-TC de ratón: piloto completo y apoyado en parte"),
             ("QC-LM (MORPHO-TRACE)", "landmarks publicados lejos del tejido: 20 de 60 en E15.5 frente a 0 de 60 en E18.5"),
             ("MT-A v3 (MORPHO-TRACE)", "atribuir la diferencia entre estadios al atlas por registro: no evaluable, ningún registro superó a la identidad"),
             ("MT-C (MORPHO-TRACE)", "contribución de cada landmark homólogo a la diferencia entre estadios: apoyada"),
             ("MT-D (MORPHO-TRACE)", "anotación manual independiente: en curso, falta la anotación")]
    return ("<p><b>Pregunta.</b> Cuando dos grupos de especímenes difieren en forma, ¿cuánto de esa diferencia viene de la "
            "resolución, del registro, del atlas o del observador, y cuánto del desarrollo?</p>"
            "<p><b>Método.</b> Diseños preregistrados que cambian un factor técnico cada vez sobre los mismos especímenes "
            "(micro-TC de ratón, MusMorph) y descomponen la varianza.</p>"
            "<p><b>Estudios.</b></p>" + evidence(studies, items) +
            "<p><b>Lo que no dice.</b> Que una medida sea repetible no la hace anatómicamente válida. Los resultados son de "
            "ratón y no se trasladan a humanos.</p>")


def lines(studies: list[dict]) -> list[dict]:
    def docs(*ids):
        return [d for d in (study_doc(studies, i) for i in ids) if d]
    return [
        {"name": "Línea D: certificado en ecografía humana 2D", "tag": "real", "state": "Apoyada, con límites",
         "q": "¿Mantiene un certificado congelado una tasa baja de fallo entre sus verdes en otros centros, y se abstiene fuera de su propósito?",
         "method": "Instrumento congelado con huella SHA-256 (H27), preregistro antes de abrir cada conjunto, prueba única.",
         "data": "HC18 (CC BY 4.0), Multicentre Fetal Biometry y ACOUSLIC-AI (CC BY-NC-SA 4.0). Cabeza fetal 2D; abdomen y fémur como controles.",
         "result": "Fallo entre verdes 1,6 % en HC18 y 4,4 % en otros centros; abstención en 9 de cada 10 barridos de abdomen (H29); el índice de estructura solo actúa en abdomen (H30).",
         "limits": "Una sola medida (circunferencia cefálica), planos elegidos por ecografistas, sin evaluación institucional propia. No es validación clínica.",
         "docs": docs("H27", "H28", "H29", "H30")},
        {"name": "Fiabilidad en ecografía y resonancia de ratón", "tag": "neg", "state": "Mayormente no evaluable",
         "q": "¿Transfiere el certificado a embriones de ratón reales, con segmentadores clásicos y aprendidos?",
         "method": "Puertas de calidad preregistradas antes de abrir la prueba (S, C, G0).",
         "data": "Ecografía 3D de ratón (Qiu 2021, CC BY) y volúmenes con ventrículos.",
         "result": "Varias pruebas no se abrieron porque el instrumento no superó sus puertas (H11, H18, H19, H23, H24). H20 y H25 se midieron una vez.",
         "limits": "La guardia no producía verdes en el dominio real en varios diseños. H26 espera datos de otro grupo.",
         "docs": docs("H11", "H18", "H19", "H20", "H25")},
        {"name": "MORPHO-TRACE", "tag": "doc", "state": "Parcial",
         "q": "¿Qué parte de la variación de forma es técnica y cuál biológica?",
         "method": "Descomposición de varianza con factores técnicos controlados, preregistrada.",
         "data": "MusMorph (micro-TC de ratón, CC BY 4.0); el atlas 6-2EPY, sin licencia declarada, solo en local.",
         "result": "P3 apoyado en parte; landmarks publicados con más fallos en E15.5; MT-A no evaluable; MT-C apoyada.",
         "limits": "Un solo conjunto, ratón; la anotación manual independiente (MT-D) está pendiente.",
         "docs": docs("P3", "QC-LM (MORPHO-TRACE)", "MT-C (MORPHO-TRACE)", "MT-D (MORPHO-TRACE)")},
        {"name": "ONTO-MAP", "tag": "neg", "state": "Cerrada con resultado negativo",
         "q": "¿La alometría dentro de un estadio apunta en la dirección del cambio de forma entre estadios?",
         "method": "Ángulo entre vectores de forma con intervalo bootstrap, preregistrado.",
         "data": "MusMorph, E15.5 y E18.5 (n = 259 + 458).",
         "result": "Hipótesis contrarias: ángulo 84,5° (IC 79,3°–89,5°). La diferencia no se atribuye al desarrollo por el atlas distinto por estadio.",
         "limits": "Además, el método no resultó original frente a la literatura.",
         "docs": docs("ONTO-MAP (P4)")},
        {"name": "Topología digital", "tag": "synth", "state": "Datos sintéticos y referencia independiente",
         "q": "¿Cuándo es fiable un número de Betti calculado sobre una máscara con ruido?",
         "method": "Par de adyacencias explícito, margen topológico y contraste con persistencia (GUDHI).",
         "data": "Fantomas sintéticos.",
         "result": "Semáforo de topología y guardia de dominio evaluados en simulación (H9, H10).",
         "limits": "Sin estudio confirmatorio con estructuras embrionarias reales.",
         "docs": docs("H9, H10")},
        {"name": "Resolución y volumen", "tag": "synth", "state": "Datos sintéticos y referencia independiente",
         "q": "¿Cuántos vóxeles hacen falta para medir volumen y topología, y sabe el instrumento cuándo no alcanzan?",
         "method": "Fantomas con verdad analítica y comparación con estimadores independientes.",
         "data": "Fantomas; métricas contrastadas con implementaciones de referencia.",
         "result": "Ver H1, H6 y la comparación con referencias.",
         "limits": "Referencia independiente significa otras implementaciones, no anatomía.",
         "docs": docs("H1", "H6", "REF (P1)")},
        {"name": "Biometría temprana y cadena de imagen", "tag": "synth", "state": "Simulación; piloto real n = 1",
         "q": "¿Se puede certificar una biometría temprana, y detectar que la imagen pasó por pantalla, impresión y foto?",
         "method": "Simulación con semillas nuevas para confirmar; piloto real con una ecografía.",
         "data": "Simulación; una ecografía 2D real con escala impresa.",
         "result": "H13: criterios agregados apoyados; H14: cinco criterios apoyados; H16: confirmado en simulación, la imagen real queda fuera del soporte.",
         "limits": "Un caso real no generaliza. El prototipo que acepta imágenes no se publica en el portal.",
         "docs": docs("H13", "H16", "REAL2D (resultado)")},
        {"name": "Trayectorias 4D", "tag": "sim", "state": "Simulación",
         "q": "¿Cuánto distorsionan el error de estadificación y la incertidumbre una trayectoria de crecimiento?",
         "method": "Simulación y franja poblacional de referencia.",
         "data": "Sin datos longitudinales reales.",
         "result": "Evaluado en simulación (H2, H8). H17 espera datos seriados con licencia verificada.",
         "limits": "Pseudo-tiempo y simulación no son seguimiento longitudinal.",
         "docs": docs("H2", "H8", "H17")},
        {"name": "Eje de escala (5D)", "tag": "synth", "state": "Datos sintéticos",
         "q": "¿Ha convergido una medida respecto al tamaño del vóxel?",
         "method": "Engrosamiento por factores 1, 2 y 4 y deriva entre escalas.",
         "data": "Simulación.",
         "result": "Definición aceptada en ADR-007; evaluado con datos sintéticos.",
         "limits": "Solo se puede engrosar; un rasgo perdido en la imagen nativa no reaparece.",
         "docs": [_exists("docs/adr/ADR-007-significado-5D.md")]},
    ]


CERT = [
    {"id": "H27", "data": "HC18, cabeza fetal 2D", "cov": "187 / 208 (89,9 %)", "fail": "3 / 187 (1,6 %)", "doc": "docs/h27/RESULTADOS_H27.md"},
    {"id": "H28", "data": "Multicentre Fetal Biometry, otros centros", "cov": "824 / 915 (90,1 %)", "fail": "36 / 824 (4,4 %)", "doc": "docs/h28/RESULTADOS_H28.md"},
    {"id": "H29", "data": "ACOUSLIC-AI, abdomen (fuera de propósito)", "cov": "12 / 114 (10,5 %)", "fail": "no evaluable; 3 / 114 verdes falsas", "doc": "docs/h29/RESULTADOS_H29.md"},
    {"id": "H30", "data": "Fémur y abdomen con índice de estructura", "cov": "fémur 0 / 864; abdomen 128 / 792", "fail": "cabeza: 5,2 % entre 692 verdes", "doc": "docs/h30/RESULTADOS_H30.md"},
]


# --- Atlas --------------------------------------------------------------------------------------------------

PHASES = {
    "Cigoto": dict(color="#ab90ff", def_="Célula única resultante de la fecundación, con los pronúcleos materno y paterno.",
                   cells="Primeras divisiones sin crecimiento del conjunto, dentro de la zona pelúcida.",
                   why="Inicio del desarrollo y del genoma embrionario.",
                   modal="Microscopía óptica de embriones obtenidos por reproducción asistida; colecciones históricas.",
                   vars="Diámetro, número de pronúcleos (descriptivo).", tools="Atlas y vocabulario (geovida.atlas)."),
    "Segmentación y mórula": dict(color="#9b8cff", def_="Divisiones sucesivas que dan blastómeros cada vez más pequeños hasta la mórula.",
                   cells="Compactación de los blastómeros.", why="Primer momento en que las células se polarizan y empiezan a diferenciarse.",
                   modal="Microscopía de lapso de tiempo en reproducción asistida.", vars="Número de células, simetría, fragmentación (descriptivo).",
                   tools="Ninguna medida específica en el proyecto."),
    "Blastocisto": dict(color="#62aefc", def_="Esfera con una cavidad, trofectodermo y masa celular interna.",
                   cells="Primera separación de linajes: trofectodermo y masa celular interna.", why="Prepara la implantación y la formación del embrión propiamente dicho.",
                   modal="Microscopía en reproducción asistida.", vars="Diámetro, volumen de la cavidad (descriptivo).",
                   tools="Fantomas 3D y topología (cavidad cerrada: β₂ = 1)."),
    "Implantación": dict(color="#4fc6e6", def_="El blastocisto se adhiere y penetra en la pared uterina.",
                   cells="Diferenciación del trofoblasto y formación del disco embrionario.", why="Establece la relación con el organismo materno.",
                   modal="Colecciones histológicas; no accesible a la imagen rutinaria.", vars="—", tools="—"),
    "Gástrula": dict(color="#33e3c8", def_="Formación de la línea primitiva y de las capas germinales.",
                   cells="Migración celular que origina ectodermo, mesodermo y endodermo.", why="Establece el plan corporal y los ejes.",
                   modal="Colecciones histológicas y reconstrucciones 3D de especímenes.", vars="Longitud, forma del disco (descriptivo).",
                   tools="Morfometría 2D y 3D sobre reconstrucciones."),
    "Neurulación": dict(color="#43d98a", def_="Formación y cierre del tubo neural; aparición de los somitas.",
                   cells="Plegamiento del neuroectodermo y segmentación del mesodermo paraxial.", why="Origen del sistema nervioso central y de la segmentación corporal.",
                   modal="Colecciones histológicas, reconstrucciones 3D y ecografía muy temprana con resolución limitada.", vars="Número de somitas, longitud, curvatura.",
                   tools="Topología (cierre de un tubo), morfometría 3D."),
    "Organogénesis": dict(color="#ffc552", def_="Formación de los primordios de órganos y extremidades.",
                   cells="Diferenciación regional, crecimiento de esbozos y comienzo de la osificación.", why="Periodo de mayor susceptibilidad a alteraciones estructurales.",
                   modal="Ecografía transvaginal en la práctica clínica; micro-RM y episcopía en colecciones.", vars="Longitud cráneo-rabadilla, volumen, forma de los esbozos.",
                   tools="Biometría temprana (simulación, H13–H16), morfometría 3D."),
}


def atlas_payload() -> dict:
    phase_of = {}
    for line in (ROOT / "docs" / "ATLAS_ESTADIOS.md").read_text(encoding="utf-8").splitlines():
        c = pb._cells(line) if line.startswith("|") else []
        if len(c) >= 6 and c[0].isdigit():
            phase_of[int(c[0])] = c[4]
    stages = []
    for s in atlas.CARNEGIE:
        rng = lambda lo, hi: f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"  # noqa: E731
        stages.append({"n": s.number, "age": rng(s.age_days_lo, s.age_days_hi),
                       "ga": rng(s.age_days_lo + atlas.CLINICAL_OFFSET_DAYS, s.age_days_hi + atlas.CLINICAL_OFFSET_DAYS),
                       "len": rng(s.length_mm_lo, s.length_mm_hi), "features": s.features})
    phases = []
    for name, p in PHASES.items():
        nums = sorted(n for n, ph in phase_of.items() if ph == name)
        if not nums:
            raise ValueError(f"fase sin estadios en ATLAS_ESTADIOS.md: {name}")
        phases.append({"name": name, "stages": nums, "color": p["color"], "def": p["def_"], "cells": p["cells"],
                       "why": p["why"], "modal": p["modal"], "vars": p["vars"], "tools": p["tools"]})
    missing = set(range(1, 24)) - {n for p in phases for n in p["stages"]}
    if missing:
        raise ValueError(f"estadios sin fase: {sorted(missing)}")
    fetal = {"name": "Periodo fetal",
             "html": ("<p>Desde el final del estadio 23 (unos 56–60 días de edad embrionaria) hasta el nacimiento. La "
                      "escala de Carnegie no lo cubre; se describe por edad gestacional.</p>"
                      "<p>Es el periodo de los datos humanos que ha usado el proyecto: ecografía fetal 2D pública "
                      "(HC18, Multicentre Fetal Biometry, ACOUSLIC-AI), con fines de investigación metodológica.</p>"),
             "panel": ("<dl class=\"kv\"><dt>Datos del proyecto</dt><dd>Ecografía 2D de cabeza, abdomen y fémur (conjuntos públicos)</dd>"
                       "<dt>Medida estudiada</dt><dd>Circunferencia cefálica de una elipse ajustada, como problema de medida</dd>"
                       "<dt>Lo que no es</dt><dd>Biometría clínica, estimación de peso ni cribado</dd>"
                       f"<dt>Informes</dt><dd>{gh('docs/h27/RESULTADOS_H27.md')} · {gh('docs/h28/RESULTADOS_H28.md')}</dd></dl>")}
    return {"stages": stages, "phases": phases, "fetal": fetal, "source": atlas.SOURCE}


# --- Referencias --------------------------------------------------------------------------------------------

REF_FILES = [("docs/estado_del_arte/BUSQUEDAS_R1_R4_2026-11-30.md", "Fiabilidad y control de calidad"),
             ("docs/estado_del_arte/REVISION_SISTEMATICA_MORPHOTRACE.md", "MORPHO-TRACE y detección de fallos")]


def refs_payload() -> list[dict]:
    out, seen = [], set()
    for path, topic in REF_FILES:
        for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or "doi.org/" not in line:
                continue
            c = pb._cells(line)
            m = re.search(r"doi\.org/([^)\s]+)", c[0])
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            desc = c[1] if len(c) > 1 else ""
            out.append({"kind": "ext", "topic": topic, "html": pb.md_inline(c[0]) + (" — " + pb.md_inline(desc) if desc else ""),
                        "text": c[0] + " " + desc + " " + topic})
    cur = None
    for line in (ROOT / "docs/estado_del_arte/FICHAS_REFERENTES.md").read_text(encoding="utf-8").splitlines():
        h = re.match(r"^## \d+\. (.+)", line)
        if h:
            cur = h.group(1).strip()
            continue
        if cur and line.startswith("| Publicación") and "doi.org/" in line:
            m = re.search(r"doi\.org/([^)\s]+)", line)
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                cell = pb._cells(line)[1]
                out.append({"kind": "ext", "topic": "Referentes del estado del arte",
                            "html": f"<b>{html.escape(cur)}</b>. " + pb.md_inline(cell), "text": cur + " " + cell})
    docs = sorted(set(ROOT.glob("docs/**/RESULTADOS*.md")) | set(ROOT.glob("docs/**/PREREGISTRO*.md")) | set(ROOT.glob("docs/adr/ADR-*.md")))
    for p in docs:
        rel = p.relative_to(ROOT).as_posix()
        first = next((l for l in p.read_text(encoding="utf-8").splitlines() if l.startswith("# ")), "# " + p.stem)
        title = first[2:].strip()
        topic = "Decisión de arquitectura" if "/adr/" in rel else ("Resultados" if "RESULTADOS" in p.name else "Preregistro")
        out.append({"kind": "int", "topic": topic, "html": f"<b>{html.escape(title)}</b> · {gh(rel)}", "text": title + " " + rel + " " + topic})
    return out


# --- Pasajes para la búsqueda -------------------------------------------------------------------------------

def plain(md: str) -> str:
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)
    t = re.sub(r"[`*_>#|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def doc_type(rel: str) -> tuple[str, str]:
    name = rel.rsplit("/", 1)[-1]
    if name.startswith("RESULTADOS"):
        return "Resultado del proyecto", "real"
    if name.startswith("PREREGISTRO"):
        return "Preregistro", "doc"
    if "/adr/" in rel:
        return "Decisión de arquitectura", "doc"
    if "estado_del_arte" in rel:
        return "Estado del arte", "doc"
    return "Documentación", "doc"


def chunk_doc(rel: str, max_len: int = 700) -> list[dict]:
    typ, cls = doc_type(rel)
    title_doc, section, buf, out = None, "", [], []

    def flush():
        txt = plain(" ".join(buf))
        buf.clear()
        while len(txt) > 40:
            piece, txt = txt[:max_len], txt[max_len:]
            if txt:
                cut = piece.rfind(". ")
                if cut > max_len // 2:
                    txt = piece[cut + 2:] + txt
                    piece = piece[:cut + 1]
            out.append({"title": f"{title_doc} · {section}" if section else title_doc, "text": piece.strip(),
                        "type": typ, "cls": cls, "path": rel})

    for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
        if line.startswith("# ") and title_doc is None:
            title_doc = line[2:].strip()
            continue
        if line.startswith("#"):
            flush()
            section = line.lstrip("#").strip()
            continue
        if re.match(r"^\|[\s:|-]+\|$", line.strip()):
            continue
        buf.append(line)
    flush()
    return out


# Ampliación del 9 dic 2026 (docs/asistente/PLAN_MEJORA_V2.md §2.1): documentos de primer nivel, todos los de los
# estudios H y de E3. No entran data/, results/ ni las presentaciones HTML.
EXTENDED_PATTERNS = ["docs/*.md", "docs/h*/*.md", "docs/e3/*.md"]
ABSTAIN_C = 0.3   # elegido con EVALUACION_V1 por la regla de PLAN_MEJORA_V2.md §2.2, antes de medir con V2 (9 dic)


def index_docs(extended: bool = True) -> list[str]:
    pats = ["docs/h*/RESULTADOS*.md", "docs/h*/PREREGISTRO_H2[7-9].md", "docs/h*/PREREGISTRO_H30.md",
            "docs/e3/RESULTADOS*.md", "docs/p3/RESULTADOS_P3.md", "docs/morpho_trace/RESULTADOS*.md",
            "docs/onto_map/RESULTADOS*.md", "docs/adr/ADR-*.md", "docs/estado_del_arte/*.md",
            "docs/ATLAS_ESTADIOS.md", "docs/portal/*.md", "docs/COMPARACION_REFERENCIA.md"]
    if extended:
        pats = pats + EXTENDED_PATTERNS
    files = set()
    for p in pats:
        files |= {f.relative_to(ROOT).as_posix() for f in ROOT.glob(p)}
    return sorted(files)


PAGES = [
    ("inicio", "Inicio", "Qué es Geometría de la Vida, la reconstrucción 3D real de embriones de ratón, el ecosistema 2D, 3D, 4D, 5D y motor X, las investigaciones destacadas y la fiabilidad."),
    ("acerca", "Acerca y equipo", "Benjamín F. Ugarte Trelles, fundador e impulsor; colaboradores del proyecto Fran Eduardo Guanacuni y Darío Alata Quispe. Origen, hitos, autoría y uso de asistentes de IA, contacto."),
    ("atlas", "Atlas del desarrollo", "Estadios de Carnegie del 1 al 23, edades tras la fecundación y edad gestacional, longitudes, fases: cigoto, segmentación, mórula, blastocisto, implantación, gástrula, gastrulación, neurulación, organogénesis, periodo fetal. Ratón Theiler, pez cebra Kimmel."),
    ("motores", "Motores computacionales", "Los motores 2D, 3D, 4D y 5D, topología, certificado y MORPHO-TRACE con su escalera de estado."),
    ("motor-2d", "Motor 2D y demostración 2D", "Laboratorio 2D: imagen sintética, máscara, contorno, área, perímetro, circularidad, solidez, excentricidad, momentos de Hu, umbral de segmentación y ruido."),
    ("motor-3d", "Motor 3D y modelo 3D", "Fantomas 3D: esfera, esfera hueca, toro, dos esferas; volumen, superficie, números de Betti, característica de Euler; calibcheck y contentcheck. Modelo 3D, reconstrucción volumétrica."),
    ("motor-4d", "Motor 4D, tiempo y trayectorias", "Datos longitudinales, transversales, pseudo-tiempo y simulación. Curva de crecimiento de Gompertz simulada."),
    ("motor-5d", "Motor 5D, escala de la medición", "La quinta coordenada es la escala del vóxel (ADR-007). Laboratorio de escala: disco, anillo fino, dos discos; deriva entre escalas."),
    ("morpho-trace", "MORPHO-TRACE", "Variación técnica frente a biológica: resolución, segmentación, registro, calibración, observador, equipo, estadio, individuo."),
    ("topologia", "Laboratorio de topología", "Rejilla editable: componentes, agujeros, números de Betti β0 β1, característica de Euler χ, conectividad 8 y 4, persistencia, margen topológico."),
    ("semaforo", "Certificado de fiabilidad y semáforo", "Colores verde, amarillo (amarilla) y rojo: verde es una medida estable, con forma esperada y dentro del dominio; amarillo y rojo son abstención. No indican si el feto es normal. s_flip, s_fit, guardia de dominio, regla de H27."),
    ("fronteras", "Fronteras de investigación", "Nueve líneas: línea D, ratón, MORPHO-TRACE, ONTO-MAP, topología, resolución, biometría temprana, trayectorias 4D, eje de escala; resultados negativos incluidos."),
    ("evidencia", "Centro de investigaciones", "Los 60 estudios con su estado (apoyado, no apoyado, contrario, no evaluable, no concluyente, en curso, archivado), tipo de evidencia, especie y motor; filtros y una ficha por estudio."),
    ("impacto", "Ciencia e impacto", "Trastornos congénitos según la OMS (240 000 muertes neonatales al año, 94 % de los graves en países de ingresos bajos y medianos), la necesidad de medir con error conocido, las capacidades de GEOVIDA y qué es nuevo."),
    ("datos", "Recursos de datos", "Catálogo de conjuntos: Qiu 2021, MusMorph, HC18, MEMOS, Multicentre Fetal Biometry, ACOUSLIC-AI; licencia, acceso, uso, especie, embriones de ratón, ecografía fetal."),
    ("visor", "Visor de bioimágenes", "Cortes reales de ecografía 3D (Qiu 2021) y micro-TC (MusMorph / IMPC) de embriones de ratón con segmentaciones, landmarks, coordenadas en mm, regla y huella SHA-256 de cada imagen; estado de cada conjunto y los 15 embriones de H36 sin imágenes."),
    ("volumen", "Visor volumétrico 3D", "El volumen entero de los especímenes de ratón del visor (Qiu 2021, MusMorph, Matula 2021 y el atlas LAMA) en 3D con WebGL2: proyección de máxima intensidad, composición por opacidad y superficie de las segmentaciones, recorte por ejes, giro, zoom y lectura del vóxel en mm. Submuestreo por paso entero, sin interpolar, con huella SHA-256. No mide."),
    ("estadios", "Comparación entre estadios", "Siete máscaras manuales de la cápsula nasal del ratón (Matula et al. 2021, CC0), de E12.5 a E18.5, en una rejilla común de unos 33 µm y medidas por el motor de GEOVIDA en el navegador: volumen, superficie y β₀, β₁, β₂, junto a la referencia de CPython. Diseño transversal, n = 1 por estadio."),
    ("comparacion", "Comparación estadística entre estadios", "Laboratorio 4: volumen y superficie del cuerpo, volumen de los ventrículos y su cociente en 139 embriones de ratón de control de Qiu et al. 2021, por estadio de E10 a E14. Cada embrión cuenta una vez; medianas con intervalos de confianza por bootstrap, por embrión y por fecha de adquisición (posible camada); solo medidas fiables y la lista de todo lo que queda fuera. Descriptivo y transversal."),
    ("multiescala", "Validación multiescala", "Laboratorio 6: las imágenes reales de ratón del visor (Qiu 2021 y MusMorph) y sus máscaras medidas otra vez con vóxeles ×2 y ×4: cambio de volumen, superficie y topología (β₀, β₁, β₂), y lo que dice el certificado del motor a cada escala; más la deriva ×2 de los 231 perfiles de Qiu 2021. La escala es una dimensión de la medición, no del embrión."),
    ("morfogenesis", "Modelos sintéticos de morfogénesis", "Laboratorio 5: modelos morfológicos sintéticos con parámetros editables, ejecutados por el motor de Python en el navegador. Flujo por curvatura (level set) frente a r² = r0² − 2t, el cierre del agujero de un anillo y el teorema de Grayson; reacción-difusión de Gray-Scott con la topología del patrón a tres umbrales; deformación por un campo de desplazamiento con ∫ det J frente al área medida. Simulación computacional, no embriones."),
    ("inventario", "Inventario de imágenes", "Todos los archivos de imagen, máscara, landmarks y metadatos del proyecto, uno por uno: conjunto, formato, dimensiones, licencia, huella SHA-256 y estado (público, restringido, solo en local, externo, solo metadatos); miniaturas de los especímenes del visor y el motivo de cada archivo que no se publica."),
    ("biblioteca", "Publicaciones y documentación", "Referencias externas con DOI y documentos del proyecto (preregistros, resultados, decisiones)."),
    ("geovida-ai", "GeoVida AI", "Geo-Help y Geo-Research: búsqueda documental en el navegador, sin modelo de lenguaje."),
    ("planificador", "Planificador de análisis", "Ayuda a configurar un análisis: qué medir (forma, topología, segmentación, grupos, escala, fiabilidad, crecimiento, modelo sintético), con qué datos (catálogo, máscara 2D, volumen 3D, tabla CSV, fantoma) y si se conoce la escala; dice qué página y operación del motor usar o qué falta. Resúmenes técnicos extractivos de los estudios por motor y por grupo, con su fuente."),
    ("algoritmos", "Registro de algoritmos", "Los 97 módulos de geovida y sus 808 funciones y clases públicas, descubiertos al leer el código: qué hace cada uno, qué pruebas lo importan y qué se ejecuta en el navegador."),
    ("reproducibilidad", "Reproducibilidad", "Huellas de git del código que ejecuta el navegador, prueba de paridad con CPython, verificación de certificados y manual para rehacer cada estudio en otro equipo."),
    ("metodos", "Métodos", "Documento de métodos del motor: fantomas, simulación de adquisición, segmentación, medición, topología digital, diseño experimental, banco 4D, certificado y reproducibilidad."),
    ("hoja-de-ruta", "Hoja de ruta", "Estado de la versión 1.0.0, límites declarados, camino hacia una eventual aplicación clínica y colaboración científica."),
    ("legal", "Legal, privacidad y cookies", "Borradores: términos, privacidad, cookies, propiedad intelectual, uso de datos, transparencia sobre IA, aviso médico, contribuciones, seguridad, reembolsos."),
]

GLOSSARY = [
    ("Característica de Euler", "topologia", "χ = β₀ − β₁ + β₂ en 3D (β₀ − β₁ en 2D). También V − A + C de un complejo de celdas. Se estudia en el laboratorio de topología."),
    ("Números de Betti", "topologia", "β₀ cuenta componentes, β₁ túneles o agujeros, β₂ cavidades cerradas. Dependen del par de adyacencias elegido (8/4 en 2D, 26/6 en 3D)."),
    ("Estadio de Carnegie", "atlas", "Sistema de 23 estadios del periodo embrionario humano basado en rasgos morfológicos, no solo en la edad."),
    ("Edad gestacional", "atlas", "Edad contada desde la última menstruación; en el atlas es la edad tras la fecundación más 14 días."),
    ("Semáforo amarillo", "semaforo", "El color amarillo significa que la medida no es lo bastante estable para la verde o que el caso cae fuera del dominio: el sistema no la certifica. No dice nada sobre el feto."),
    ("Guardia de dominio", "semaforo", "Comprobación de que la imagen está dentro de la envolvente de calibración (tamaño de píxel, contraste, brillo). Fuera de ella no hay verde."),
    ("Preregistro", "evidencia", "Documento con hipótesis, criterios y análisis fijados y subidos antes de abrir los datos de prueba."),
    ("Escala s (5D)", "motor-5d", "Factor de engrosamiento del vóxel nativo, k ∈ {1, 2, 4}; sirve para comprobar si una medida ha convergido."),
    ("Pseudo-tiempo", "motor-4d", "Orden temporal estimado a partir de especímenes distintos; no es seguimiento longitudinal."),
    ("Solidez", "motor-2d", "Área de la forma dividida por el área de su envolvente convexa; baja con las concavidades."),
    ("Momentos de Hu", "motor-2d", "Invariantes de los momentos de una forma frente a traslación, escala y rotación (Hu 1962)."),
    ("Fantoma", "motor-3d", "Objeto sintético con verdad conocida para comprobar una medida."),
]


def passages(catalog: dict, studies: list[dict], extended: bool = True) -> list[dict]:
    out = [{"title": t, "text": d, "type": "Página del portal", "cls": "doc", "route": r} for r, t, d in PAGES]
    out += [{"title": t, "text": d, "type": "Glosario", "cls": "synth", "route": r} for t, r, d in GLOSSARY]
    for c in catalog["conjuntos"]:
        out.append({"title": c["nombre"], "type": "Catálogo", "cls": "real", "route": "datos", "path": "portal/catalogo.json",
                    "text": plain(" ".join(str(c.get(k, "")) for k in ("especie", "estadios", "modalidad", "tamano", "licencia",
                                                                          "acceso", "uso_en_el_proyecto", "referencia")))})
    for s in studies:
        out.append({"title": f"Estudio {s['id']}", "type": "Matriz de estudios", "cls": "doc", "route": "evidencia",
                    "path": "docs/clinico/TRAZABILIDAD.md", "text": plain(s["pregunta"] + " " + s["estado"])[:900]})
    for rel in index_docs(extended):
        out += chunk_doc(rel)
    if extended:
        out.append({"title": "Licencia del código de GeoVida (LICENSE)", "type": "Documentación", "cls": "doc",
                    "path": "LICENSE", "text": plain((ROOT / "LICENSE").read_text(encoding="utf-8"))[:700]})
    return out


# --- Legal --------------------------------------------------------------------------------------------------

def md_block(md: str, shift: int = 1) -> str:
    """Markdown sencillo a HTML. Los títulos bajan un nivel (# → h2), porque la página ya tiene su h1. Los bloques
    de código entre ``` se copian tal cual dentro de <pre><code>: sin esto, un comentario de shell («# …») se
    convertía en un título."""
    out, para, lst = [], [], None
    code = None

    def end_para():
        if para:
            out.append(f"<p>{pb.md_inline(' '.join(para))}</p>")
            para.clear()

    def end_list():
        nonlocal lst
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{pb.md_inline(i)}</li>" for i in items) + f"</{tag}>")
            lst = None

    quote = []
    for line in md.splitlines() + [""]:
        if code is not None:
            if line.strip().startswith("```"):
                out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
                code = None
            else:
                code.append(line)
            continue
        if line.strip().startswith("```"):
            end_para(); end_list()
            if quote:
                out.append("<blockquote><p>" + pb.md_inline(" ".join(quote)) + "</p></blockquote>")
                quote = []
            code = []
            continue
        if line.startswith(">"):
            end_para(); end_list()
            quote.append(line.lstrip("> ").rstrip())
            continue
        if quote:
            out.append("<blockquote><p>" + pb.md_inline(" ".join(quote)) + "</p></blockquote>")
            quote = []
        h = re.match(r"^(#{1,3}) (.+)", line)
        m_ul = re.match(r"^- (.+)", line)
        m_ol = re.match(r"^\d+\. (.+)", line)
        if h:
            end_para(); end_list()
            n = len(h.group(1)) + shift
            out.append(f"<h{n}>{pb.md_inline(h.group(2))}</h{n}>")
        elif m_ul or m_ol:
            end_para()
            tag = "ul" if m_ul else "ol"
            if lst and lst[0] != tag:
                end_list()
            if not lst:
                lst = (tag, [])
            lst[1].append((m_ul or m_ol).group(1))
        elif line.startswith("   ") and lst and line.strip():
            lst[1][-1] += " " + line.strip()
        elif not line.strip():
            end_para(); end_list()
        else:
            end_list()
            para.append(line.strip())
    return "\n".join(out)


# --- Página -------------------------------------------------------------------------------------------------

DEMO = ROOT / "results" / "demo"


# Prefijo de la máquina en las trazas de error («C:\\Users\\…\\<clon>\\» o «/home/…/<clon>/») hasta la carpeta del
# repositorio. Se quita solo ese prefijo: el mensaje y la traza se publican enteros (ERRATA E35).
_MACHINE_PREFIX = re.compile(r"(?:[A-Za-z]:|/(?:home|Users|tmp|mnt|opt|root))[\\/][^\"\n]*?[\\/]"
                             r"(?=(?:src|scripts|tests|data|results)[\\/])")


def _relativize(x):
    """Quita el prefijo de la máquina de cada texto, sin tocar nada más."""
    if isinstance(x, str):
        return _MACHINE_PREFIX.sub("", x)
    if isinstance(x, list):
        return [_relativize(v) for v in x]
    if isinstance(x, dict):
        return {k: _relativize(v) for k, v in x.items()}
    return x


def demo_payload() -> dict | None:
    """Ejecuciones reales del motor (scripts/build_demo_runs.py), si existen en local. Sin ellas, el portal muestra
    solo los laboratorios sintéticos y lo dice; ``verificar_despliegue --completo`` rechaza ese sitio (ERRATA E35).
    Los archivos de results/demo no se modifican: las rutas de la máquina se quitan al publicar."""
    runs, assets = DEMO / "runs.json", DEMO / "assets.json"
    if not (runs.exists() and assets.exists()):
        print("AVISO: falta results/demo: el sitio saldrá sin las ejecuciones reales del motor", flush=True)
        return None
    return {"runs": _relativize(json.loads(runs.read_text(encoding="utf-8"))),
            "assets": json.loads(assets.read_text(encoding="utf-8"))}


# Clasificación de capacidades del mandato V9 §4.2. Se asigna a mano desde la evidencia de cada motor (campo
# "evidence" y docs/clinico/TRAZABILIDAD.md); no se deduce de los escalones.
CAPABILITY = {
    "op": "Operativo", "ex": "Experimental", "dev": "En desarrollo", "inv": "En investigación",
    "plan": "Planificado", "ne": "No evaluado",
}
ENGINE_CLASS = {
    "2d": ("ex", "plano"), "3d": ("ex", "volumen"), "4d": ("ex", "tiempo"), "5d": ("ex", "escala"),
    "topo": ("op", "topología"), "cert": ("ex", "fiabilidad"), "mt": ("inv", "variación"),
}

# Investigaciones destacadas del inicio (mandato V9 §11.5). Cada cifra está en el documento de resultados enlazado.
FEATURED = [
    {"ids": "H27 · H28", "sid": "H27", "organism": "Humano (feto)", "title": "Circunferencia cefálica en ecografía 2D, con un certificado que puede abstenerse",
     "result": "Con el instrumento congelado, <b>3 de 187</b> luces verdes fallan en HC18 (1,6 %) y <b>36 de 824</b> en otros centros (4,4 %).",
     "modality": "Ecografía fetal 2D, plano de la cabeza", "data": "HC18 (CC BY 4.0) y Multicentre Fetal Biometry v2 (CC BY-NC-SA 4.0), públicos y anonimizados",
     "scope": "Solo la cabeza fetal. Validación analítica parcial; no es validación clínica", "cls": "ex", "vis": "hc18",
     "route": "motor-2d", "routeName": "Motor 2D"},
    {"ids": "Qiu 2021 · motor 3D", "sid": None, "organism": "Ratón", "title": "Volumen, superficie y topología de embriones reconstruidos por ecografía de alta frecuencia",
     "result": "El motor lee el volumen, comprueba sus cabeceras, mide la máscara publicada y construye la malla. La serie de estadios ordena <b>embriones distintos</b>; no sigue a uno solo.",
     "modality": "Ecografía 3D de alta frecuencia", "data": "Qiu et al. 2021 (CC BY 4.0); máscaras de los autores del conjunto",
     "scope": "Ejecución exploratoria del motor; sin seguimiento longitudinal", "cls": "ex", "vis": "qiu",
     "route": "motor-3d", "routeName": "Motor 3D"},
    {"ids": "H36", "sid": "H36", "organism": "Tribolium castaneum (insecto)", "title": "Error de estadificación con tiempo real conocido",
     "result": "A partir de los inicios de sucesos anotados por los autores del conjunto, el error de estadificación vale <b>σ_s = 0,20</b> (IC 0,13–0,26), dentro del rango que había simulado H2.",
     "modality": "Metadatos de microscopía de lámina de luz; no se usan imágenes", "data": "SLICE-2, Krämer, Münster y Strobl 2026 (CC BY 4.0)",
     "scope": "Una especie de insecto; nada se traslada a mamíferos ni a humanos", "cls": "ex", "big": "σ_s = 0,20", "bigNote": "15 embriones, medida única el 8 dic 2026",
     "route": "motor-4d", "routeName": "Motor 4D"},
    {"ids": "H29", "sid": "H29", "organism": "Humano (feto)", "title": "La guardia, puesta a prueba fuera de su propósito",
     "result": "Ante barridos de abdomen para los que no se calibró, el sistema <b>se abstiene en casi 9 de cada 10 imágenes</b>. No se afirma que mida la circunferencia abdominal.",
     "modality": "Barridos ecográficos a ciegas de abdomen", "data": "ACOUSLIC-AI (CC BY-NC-SA 4.0), 60 casos",
     "scope": "Prueba de estrés de la guardia; uso deliberadamente fuera de propósito", "cls": "ex", "big": "≈ 9 de 10", "bigNote": "imágenes con abstención fuera del dominio",
     "route": "semaforo", "routeName": "Motor X · Fiabilidad"},
]


def featured_payload(studies: list[dict]) -> list[dict]:
    out = []
    for f in FEATURED:
        g = dict(f)
        g["clsName"] = CAPABILITY[f["cls"]]
        doc = study_doc(studies, f["sid"]) if f["sid"] else None
        g["doc"] = f"{GH}{doc}" if doc else None
        out.append(g)
    return out


def build_data() -> dict:
    catalog = pb.load_catalog()
    studies = pb.load_studies()
    eng = engines(studies)
    for k, (c, short) in ENGINE_CLASS.items():
        eng[k].update(cls=c, clsName=CAPABILITY[c], short=short)
    data = {
        "built": dt.date.today().isoformat(),
        "engines": eng, "featured": featured_payload(studies), "capability": CAPABILITY, "flow": FLOW, "facts": FACTS, "atlas": atlas_payload(), "cert": CERT,
        "factors": FACTORS, "mtText": mt_text(studies), "lines": lines(studies),
        "studies": studies_payload(studies), "registry": registry_payload(studies), "embryos": embryo_payload(), "early": early_payload(), "catalog": catalog["conjuntos"], "refs": refs_payload(),
        "passages": passages(catalog, studies), "abstainC": ABSTAIN_C,
        "legal": md_block((ROOT / "docs" / "portal" / "LEGAL_BORRADORES.md").read_text(encoding="utf-8"), shift=0),   # sin cabecera propia: su # es el h1
        "methods": md_block((ROOT / "docs" / "METODOS.md").read_text(encoding="utf-8")),
        "demo": demo_payload(),
        "figures": figures_payload(), "algorithms": algorithms_payload(), "assets": assets_payload(),
        "reproduction": md_block((ROOT / "docs" / "REPRODUCCION.md").read_text(encoding="utf-8")),
    }
    for f in FLOW:
        for c in f["code"]:
            _exists(c)
    for c in CERT:
        _exists(c["doc"])
    return data


def build_page(data: dict) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    if tpl.count(PLACEHOLDER) != 1:
        raise ValueError("la plantilla debe tener exactamente un marcador de datos")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return tpl.replace(PLACEHOLDER, payload)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "portal" / "site_v2" / "index.html"))
    a = ap.parse_args(argv)
    data = build_data()
    page = build_page(data)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    export_engine(out.parent)
    export_figures(out.parent)
    print(out, len(page.encode("utf-8")), "bytes;", len(data["passages"]), "pasajes;", len(data["refs"]), "referencias")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
