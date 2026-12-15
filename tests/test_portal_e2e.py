"""Recorrido de extremo a extremo del sitio público en un navegador de verdad (Playwright).

El motor de navegador se elige con ``GEOVIDA_E2E_BROWSER``: ``chromium`` (por defecto), ``firefox`` o ``webkit``
(el motor de Safari). La integración continua ejecuta los tres.

El sitio se construye con scripts/portal_multipage.py y se sirve con scripts/serve_headers.py, que aplica `_headers`
como Netlify: todas las páginas se prueban con su política de contenido (CSP) activa.

- Cada página carga sin errores de JavaScript ni violaciones de la CSP, en escritorio y en un teléfono (375 px),
  y sin desplazamiento horizontal.
- La primera semana en 3D dibuja el modelo y cambia de paso.
- La página Reproducibilidad muestra el registro de activos y sus figuras cargan.
- Con ``GEOVIDA_E2E_PYODIDE=1`` (trabajo «navegador» de la integración continua), el laboratorio descarga Pyodide,
  carga el motor y pasa la prueba de paridad con CPython. Necesita red (unos 47 MiB de cdn.jsdelivr.net).

Se omite si no hay Playwright o el navegador elegido, salvo con ``GEOVIDA_REQUIRE_BROWSER=1``: entonces falla.
No sustituye una revisión visual ni una prueba con usuarios."""
import re
import importlib.util
import os
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REQUIRE = os.environ.get("GEOVIDA_REQUIRE_BROWSER") == "1"
PYODIDE = os.environ.get("GEOVIDA_E2E_PYODIDE") == "1"
ENGINE = os.environ.get("GEOVIDA_E2E_BROWSER", "chromium")
assert ENGINE in ("chromium", "firefox", "webkit"), ENGINE
if REQUIRE:
    import playwright.sync_api as sync_api
else:
    sync_api = pytest.importorskip("playwright.sync_api")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Sitio construido y servido en 127.0.0.1 con sus cabeceras; devuelve (url base, nombres de las vistas)."""
    import functools
    import http.server

    out = tmp_path_factory.mktemp("e2e")
    info = _load("portal_multipage").export(out, None)
    sh = _load("serve_headers")
    sh.Handler.rules = sh.parse_headers((out / "_headers").read_text(encoding="utf-8"))
    sh.Handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(sh.Handler, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/", info["views"]
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = getattr(p, ENGINE).launch()
        except Exception as e:                              # pragma: no cover
            if REQUIRE:
                pytest.fail(f"no hay {ENGINE} y GEOVIDA_REQUIRE_BROWSER=1: {e}")
            pytest.skip(f"no hay {ENGINE}: {e}")
        yield b
        b.close()


def _path(view):
    return "" if view == "inicio" else f"{view}/"


def _open(browser, url, width=1280, height=900, fonts=False):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    def on_console(m):
        if m.type != "error" or "ERR_FAILED" in m.text:        # tipografías bloqueadas a propósito
            return
        if "/api/" in (m.location or {}).get("url", ""):         # sonda de la API local: 404 en un sitio estático
            return
        if "data:text/javascript," in m.text:                    # sonda interna de Pyodide (SEGURIDAD_Y_DESPLIEGUE.md)
            return
        errors.append(m.text)
    page.on("console", on_console)
    if not fonts:
        page.route("**/fonts.*/**", lambda r: r.abort())
    resp = page.goto(url)
    page.wait_for_timeout(400)
    return ctx, page, errors, resp


@pytest.mark.parametrize("width,height", [(1280, 900), (768, 1024), (375, 812)], ids=["escritorio", "tableta", "telefono"])
def test_every_page_loads_under_its_csp_without_errors_or_horizontal_scroll(site, browser, width, height):
    base, views = site
    problems = []
    for v in views:
        ctx, page, errors, resp = _open(browser, base + _path(v), width, height)
        csp = resp.headers.get("content-security-policy", "")
        if resp.status != 200 or "script-src" not in csp:
            problems.append(f"{v}: estado {resp.status}, CSP {'sí' if csp else 'no'}")
        over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if over > 1:
            problems.append(f"{v}: desplazamiento horizontal de {over} px")
        problems += [f"{v}: {e}" for e in errors]
        ctx.close()
    assert not problems, "\n".join(problems)


def test_injected_inline_script_is_blocked_by_the_csp(site, browser):
    base, _ = site
    ctx, page, _, _ = _open(browser, base)
    page.evaluate("() => { const s = document.createElement('script'); s.textContent = 'window.__inj = 1'; document.body.appendChild(s); }")
    page.wait_for_timeout(200)
    assert page.evaluate("window.__inj") is None
    ctx.close()


def test_first_week_models_draw_and_change_step(site, browser):
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "atlas/")
    page.locator("#earlySec").scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    painted = "() => { const c = document.querySelector('#earlyCan'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; }"
    assert page.evaluate(painted) > 1000
    assert "Cigoto" in page.locator("#earlyInfo h3").inner_text()
    page.locator("#earlyBtns button").nth(5).click()
    assert "Blastocisto" in page.locator("#earlyInfo h3").inner_text()
    assert page.locator("#earlyBtns button").nth(5).get_attribute("aria-pressed") == "true"
    assert "modelo conceptual procedimental" in page.locator("#earlySec").inner_text().lower()   # la etiqueta va en mayúsculas por CSS
    assert not errors, errors
    ctx.close()


def test_asset_registry_lists_every_asset_and_figures_load(site, browser):
    base, _ = site
    reg = _load("activos_registro").build()
    ctx, page, errors, _ = _open(browser, base + "reproducibilidad/")
    assert page.locator("#rpAct tr").count() == len(reg["activos"])
    page.locator("#rpActF button[data-c='Modelo 3D de terceros']").click()
    assert page.locator("#rpAct tr").count() == reg["resumen"]["Modelo 3D de terceros"]
    page.evaluate("() => document.querySelectorAll('#rpFigs img').forEach(i => i.loading = 'eager')")
    page.wait_for_function("() => [...document.querySelectorAll('#rpFigs img')].every(i => i.complete)", timeout=20000)
    figs = page.evaluate("() => [...document.querySelectorAll('#rpFigs img')].map(i => [i.getAttribute('src'), i.naturalWidth])")
    assert figs and all(w > 0 for _, w in figs), figs
    assert not errors, errors
    ctx.close()


# Comprobaciones de estructura en la página ya dibujada (con el contenido que pone JavaScript). No mide el contraste:
# eso lo hace tests/test_portal_accesibilidad.py sobre los colores de la plantilla.
A11Y = """() => {
  const vis = e => { const r = e.getBoundingClientRect(); return (r.width > 0 || r.height > 0) && !e.closest('[hidden]'); };
  const name = e => (e.getAttribute('aria-label') || '').trim() || (e.textContent || '').trim()
    || (e.getAttribute('title') || '').trim() || [...e.querySelectorAll('img[alt]')].map(i => i.alt).join('').trim();
  const P = [];
  if (document.compatMode !== 'CSS1Compat') P.push('modo de compatibilidad (falta <!doctype>)');
  if (document.documentElement.lang !== 'es') P.push('sin lang="es"');
  if (!document.title.trim() || /·\\s*$/.test(document.title)) P.push('título vacío: ' + document.title);
  if (!document.querySelector('a.skip[href="#main"]') || !document.getElementById('main')) P.push('sin enlace de salto');
  const h1 = [...document.querySelectorAll('h1')].filter(vis);
  if (h1.length !== 1) P.push('h1 visibles: ' + h1.length);
  let prev = 0;
  [...document.querySelectorAll('main h1, main h2, main h3, main h4')].filter(h => vis(h) || h.classList.contains('sr')).forEach(h => {
    const l = +h.tagName[1]; if (prev && l > prev + 1) P.push('salto de ' + h.tagName + ': ' + h.textContent.trim().slice(0, 40)); prev = l; });
  document.querySelectorAll('img:not([alt])').forEach(i => P.push('imagen sin alt: ' + i.getAttribute('src')));
  [...document.querySelectorAll('button, a[href]')].filter(vis).filter(e => !name(e)).forEach(e => P.push('control sin nombre: ' + e.outerHTML.slice(0, 80)));
  [...document.querySelectorAll('input, select, textarea')].filter(e => e.type !== 'hidden' && vis(e))
    .filter(e => !(e.labels && e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby'))
    .forEach(e => P.push('campo sin etiqueta: #' + e.id));
  const ids = {}; document.querySelectorAll('[id]').forEach(e => ids[e.id] = (ids[e.id] || 0) + 1);
  Object.entries(ids).filter(([, n]) => n > 1).forEach(([k]) => P.push('id repetido: ' + k));
  [...document.querySelectorAll('canvas')].filter(vis)
    .filter(c => !c.getAttribute('aria-label') && c.getAttribute('aria-hidden') !== 'true' && !(c.closest('figure') && c.closest('figure').querySelector('figcaption')))
    .forEach(c => P.push('lienzo sin descripción en ' + c.parentElement.className));
  return P;
}"""


def test_every_page_has_a_sound_accessible_structure(site, browser):
    base, views = site
    problems = []
    for v in views:
        ctx, page, _, _ = _open(browser, base + _path(v))
        problems += [f"{v}: {p}" for p in page.evaluate(A11Y)]
        ctx.close()
    assert not problems, "\n".join(problems)


def test_the_study_page_without_a_study_lists_every_study(site, browser):
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "estudio/")
    assert page.locator("#fBody h1").inner_text() == "Fichas de estudio"
    n = page.locator(".study-index li").count()
    assert n == len(__import__("json").loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8"))["estudios"])
    page.locator(".study-index a").first.click()
    page.wait_for_selector(".study-index", state="detached", timeout=10000)   # la ficha se dibuja en «hashchange», que llega después del clic
    assert page.locator("#fBody h1").count() == 1
    assert page.locator("#fBody h1").inner_text().startswith("H1 ")
    assert not errors, errors
    ctx.close()


@pytest.mark.skipif(not PYODIDE, reason="necesita red para descargar Pyodide; se activa con GEOVIDA_E2E_PYODIDE=1")
def test_lab_loads_the_real_engine_and_passes_parity_under_the_csp(site, browser):
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "laboratorio/?lab=cert", fonts=True)
    page.locator("#wbBoot").click()
    page.wait_for_function("() => /Motor listo|Error|error/.test(document.querySelector('#wbBootMsg').textContent)",
                           timeout=300000)
    boot = page.locator("#wbBootMsg").inner_text()
    from geovida import weblab
    n_files = len(weblab.BROWSER_MODULES) + len(weblab.BROWSER_DATA)      # los archivos que el manifiesto declara
    assert "Motor listo" in boot and f"{n_files} de {n_files}" in boot, boot
    page.locator("#wbParity").click()
    page.wait_for_function("() => /casos iguales|distint|Error/.test(document.querySelector('#wb').innerText)", timeout=300000)
    text = page.locator("#wb").inner_text()
    from geovida import weblab
    n = len(weblab.PARITY_CASES)        # el número sale del motor, no se escribe a mano
    assert f"{n} de {n} casos iguales" in text, text[-1500:]
    # Bloque IX: el informe de 13 apartados lo escribe geovida.report dentro de Pyodide y se descarga.
    with page.expect_download(timeout=60000) as dl:
        page.evaluate("WB.worker.postMessage({type: 'report', id: 'I0', name: 'x.informe.md', generated: '2026-12-14T00:00:00Z',"
                      " record: JSON.stringify({module: 'weblab.4d.serie', status: 'abstiene', result: {}})})")
    md = Path(dl.value.path()).read_text(encoding="utf-8")
    assert md.count("\n## ") == 13 and "Abstención" in md and "Fecha del informe | 2026-12-14T00:00:00Z" in md
    assert not errors, errors
    ctx.close()


def test_bioimage_viewer_shows_the_catalogue_and_a_declared_state(site, browser):
    """El visor lista los especímenes, los 10 conjuntos y los 15 embriones de H36 sin imágenes. Con las imágenes
    en la construcción, dibuja el corte tras comprobar su huella; sin ellas (CI), lo declara en vez de fallar."""
    base, _ = site
    page = browser.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "visor/")
    page.wait_for_selector(".bv-esp", timeout=15000)
    assert page.locator(".bv-esp").count() == 21     # 7 Qiu, 6 MusMorph, 7 Matula y el atlas LAMA
    # Un grupo por conjunto, con su recuento; cada botón queda dentro del grupo de su conjunto.
    grupos = page.eval_on_selector_all(".bv-grupo", "gs => gs.map(g => [g.dataset.conjunto, "
                                       "g.querySelectorAll('.bv-esp').length, g.open])")
    assert grupos == [["qiu2021", 7, True], ["musmorph_impc", 6, True], ["matula2021", 7, True], ["lama_e145", 1, True]]
    assert page.locator(".bv-conj li").count() == 10
    assert page.locator(".bv-h36 li").count() == 15
    assert page.locator(".bv-ficha dt").count() >= 10
    page.wait_for_function("document.querySelector('.bv-estado[role=status]:not(:empty)') === null || "
                           "!document.querySelector('.bv-main > .bv-estado').textContent.includes('Cargando')",
                           timeout=15000)
    status = page.locator(".bv-main > .bv-estado").inner_text()
    built = page.evaluate("fetch('../assets/bioimagen/catalogo.json').then(r => r.json())")
    if built["construccion"]["derivados_incluidos"] == 0:
        assert "derivado_no_generado" in status
    else:
        assert "huella" not in status and "no disponible" not in status
    page.locator(".bv-esp").nth(7).click()
    assert "Propagada desde el atlas" in page.locator(".bv-ficha").inner_text()
    page.locator(".bv-esp").nth(20).click()
    ficha = page.locator(".bv-ficha").inner_text()
    assert "Atlas promedio de población" in ficha and "No declarado" in ficha and "No descargada" in ficha
    assert errors == [], errors
    page.close()



# ── Visor con una tira de prueba (fase 7) ──
# La CI construye el sitio sin las tiras derivadas (no se versionan: results/bioimagen está en .gitignore), así que el
# visor solo llega allí a «derivado_no_generado». Para probar la navegación por cortes, la superposición y los errores
# de huella y de archivo ausente, estas pruebas sirven al navegador, por enrutado de Playwright y solo dentro de la
# prueba, una ficha del catálogo real con dos tiras sintéticas de 4 cortes de 8 × 8 px. Nada de esto se publica.

def _png_strip(values, ancho=8, alto=8):
    import io
    from PIL import Image
    im = Image.new("L", (ancho, alto * len(values)))
    for k, v in enumerate(values):
        im.paste(v, (0, k * alto, ancho, (k + 1) * alto))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _viewer_with_test_strip(browser, base, fault=None, width=1280, height=900, sid=None, sin_fiabilidad=False):
    import hashlib
    import json as _json
    import urllib.request

    cat = _json.loads(urllib.request.urlopen(base + "assets/bioimagen/catalogo.json").read().decode("utf-8"))
    esp = next(e for e in cat["especimenes"] if e["id"] == sid) if sid else cat["especimenes"][0]
    lab = esp["etiquetas"][0]["valor"]
    strips = {"imagen": _png_strip([40, 90, 140, 190]), "etiquetas": _png_strip([0, lab, lab, 0])}
    cat["construccion"]["derivados_incluidos"] = 2
    for d in esp["derivados"]:
        if d["eje"] == 0 and d["tipo"] in strips:
            d.update(cortes=4, alto_corte=8, ancho_corte=8, indice_original=[10, 20, 30, 40],
                     bytes=len(strips[d["tipo"]]), sha256=hashlib.sha256(strips[d["tipo"]]).hexdigest())
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/fonts.*/**", lambda r: r.abort())
    page.route("**/assets/bioimagen/catalogo.json",
               lambda r: r.fulfill(status=200, content_type="application/json", body=_json.dumps(cat)))
    if sin_fiabilidad:                                   # laboratorio 7: la ficha de fiabilidad no llega
        page.route("**/assets/bioimagen/fiabilidad.json", lambda r: r.fulfill(status=404, body=""))
    for tipo, body in strips.items():
        def serve(route, _request=None, body=body, tipo=tipo):   # Playwright pasa (route, request)
            if fault == "huella" and tipo == "imagen":
                route.fulfill(status=200, content_type="image/png", body=body[:-1] + bytes([body[-1] ^ 1]))
            elif fault == "ausente" and tipo == "imagen":
                route.fulfill(status=404, body="")
            else:
                route.fulfill(status=200, content_type="image/png", body=body)
        page.route(f"**/files/{esp['id']}/eje0_{tipo}.png", serve)
    page.goto(base + "visor/" + (f"#{sid}" if sid else ""))
    page.wait_for_selector(".bv-ficha dt", timeout=15000)
    return ctx, page, esp, errors


def test_viewer_navigates_slices_with_original_indices_and_controls_the_overlay(site, browser):
    base, _ = site
    ctx, page, esp, errors = _viewer_with_test_strip(browser, base)
    out = page.locator("output[for=bv-corte]")
    page.wait_for_function("document.querySelector('output[for=bv-corte]').textContent.includes('de 4')", timeout=15000)
    assert out.inner_text() == "4 de 4 (índice 40 del original)"      # el corte inicial (8) se ajusta al último
    page.locator(".bv-lienzo").focus()
    page.keyboard.press("ArrowDown")
    assert out.inner_text() == "3 de 4 (índice 30 del original)"
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")                                     # no baja de 0
    assert out.inner_text() == "1 de 4 (índice 10 del original)"
    lienzo = page.locator(".bv-lienzo")
    assert "corte 1 de 4" in lienzo.get_attribute("aria-label") and "etiquetas al 45 %" in lienzo.get_attribute("aria-label")
    page.eval_on_selector("#bv-opac", "e => { e.value = '0'; e.dispatchEvent(new Event('input')); }")
    assert "etiquetas al 0 %" in lienzo.get_attribute("aria-label")
    estado = page.locator(".bv-main > .bv-estado").inner_text()
    assert "no disponible" not in estado and "huella" not in estado, estado
    assert errors == [], errors
    ctx.close()


@pytest.mark.parametrize("fault,code", [("huella", "huella_no_coincide"), ("ausente", "derivado_no_disponible")])
def test_viewer_names_the_failure_and_keeps_the_card_when_a_strip_is_bad(site, browser, fault, code):
    base, _ = site
    ctx, page, esp, errors = _viewer_with_test_strip(browser, base, fault=fault)
    page.wait_for_function(f"document.querySelector('.bv-main > .bv-estado').textContent.includes('{code}')",
                           timeout=15000)
    estado = page.locator(".bv-main > .bv-estado")
    assert "bv-error" in estado.get_attribute("class")
    assert "La ficha sigue visible" in estado.inner_text() and f"eje0_imagen.png" in estado.inner_text()
    assert page.locator(".bv-ficha dt").count() >= 10 and esp["licencia"].split(" ")[0] in page.locator(".bv-ficha").inner_text()
    assert errors == [], errors
    ctx.close()

def test_viewer_offers_the_threshold_comparison_only_with_a_manual_reference(site, browser):
    """Laboratorio 3: en Qiu (imagen + segmentación manual) el botón queda listo y nombra la referencia. Con
    ``GEOVIDA_E2E_PYODIDE=1`` además compara de verdad con el motor y dibuja las métricas."""
    base, _ = site
    import json as _json
    import urllib.request
    cat = _json.loads(urllib.request.urlopen(base + "assets/bioimagen/catalogo.json").read().decode("utf-8"))
    sid = next(e["id"] for e in cat["especimenes"] if e.get("comparacion_umbral"))
    ctx, page, esp, errors = _viewer_with_test_strip(browser, base, sid=sid)
    assert esp["comparacion_umbral"]["referencia"] == [1, 2]
    # selectores, no wait_for_function: la CSP del visor prohíbe evaluar cadenas (sin 'unsafe-eval')
    page.wait_for_selector("#bv-comp-estado:has-text('Referencia')", timeout=15000)
    assert "Cuerpo (BODY ∪ BV)" in page.locator("#bv-comp-estado").inner_text()
    boton = page.locator("#bv-comp-t + p + .bv-barra .bv-medir-b")
    assert boton.is_enabled() and page.locator("#bv-seg option").count() == 2
    # laboratorios 1 y 2: el perfil 3D se ofrece y declara el volumen completo que va a medir
    perfil = page.locator("#bv-perfil-estado").inner_text()
    assert "sin submuestrear ni recortar" in perfil and " × ".join(map(str, esp["forma"])) in perfil, perfil
    assert page.locator("#bv-perfil-t + p + .bv-barra .bv-medir-b").is_enabled()
    if PYODIDE:
        page.locator(".bv-lienzo").focus()
        page.keyboard.press("ArrowDown")                       # corte 3 de 4: tiene la etiqueta del cuerpo
        boton.click()
        page.wait_for_selector("#bv-comp-t ~ .bv-res table", timeout=240000)
        tabla = page.locator("#bv-comp-t ~ .bv-res table").inner_text()
        assert "Dice" in tabla and "HD95" in tabla and "ASSD" in tabla
    assert errors == [], errors
    ctx.close()


def test_reliability_card_shows_each_module_and_an_abstention_beside_the_image(site, browser):
    """Laboratorio 7: la ficha de fiabilidad del espécimen aparece junto a la imagen, nombra los cinco módulos y,
    si el certificado se abstiene, lo dice como resultado; la imagen se dibuja igual."""
    base, _ = site
    import json as _json
    import urllib.request
    fiab = _json.loads(urllib.request.urlopen(base + "assets/bioimagen/fiabilidad.json").read().decode("utf-8"))
    ficha = next(f for f in fiab["especimenes"] if f["certificado"])
    ctx, page, esp, errors = _viewer_with_test_strip(browser, base, sid=ficha["id"])
    page.wait_for_selector(".fb-veredicto", timeout=15000)
    texto = page.locator(".fb").inner_text()
    assert ("Abstención" if ficha["veredicto"]["estado"] == "abstencion" else "Evaluado") in texto
    for h in ("certificate + domain", "agreement", "topomargin", "chainguard"):
        assert h in texto, h
    assert page.locator(".fb table").first.locator("tbody tr").count() == 3
    assert page.locator(".fb .fb-luz").count() >= 12                    # cuatro luces por segmentador, con su nombre
    page.wait_for_selector("output[for=bv-corte]:has-text('de 4')", timeout=15000)   # la imagen sigue ahí
    estado = page.locator(".bv-main > .bv-estado").inner_text()
    assert "no disponible" not in estado and "huella" not in estado, estado
    assert errors == [], errors
    ctx.close()


def test_viewer_keeps_the_image_when_the_reliability_card_cannot_load(site, browser):
    base, _ = site
    ctx, page, esp, errors = _viewer_with_test_strip(browser, base, sin_fiabilidad=True)
    page.wait_for_selector(".fb .bv-error[role=alert]", timeout=15000)
    aviso = page.locator(".fb .bv-error").inner_text()
    assert "HTTP 404" in aviso and "no dependen de ella" in aviso
    page.wait_for_selector("output[for=bv-corte]:has-text('de 4')", timeout=15000)
    assert errors == [], errors
    ctx.close()


def test_stage_comparison_lists_seven_stages_with_caveats_and_a_declared_state(site, browser):
    """La comparación entre estadios muestra los siete embriones, sus avisos y la fuente. Sin las máscaras engrosadas
    en la construcción (CI), desactiva la medida y lo declara; con ellas, el botón queda listo."""
    base, _ = site
    page = browser.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "estadios/")
    page.wait_for_selector(".es-tabla tbody tr", timeout=15000)
    assert page.locator(".es-tabla tbody tr").count() == 7
    assert page.locator(".es-avisos li").count() == 5
    assert "embrión distinto" in page.locator(".es-avisos").inner_text()
    assert "10.5524/100862" in page.locator(".es").inner_text()
    built = page.evaluate("fetch('../assets/estadios/catalogo.json').then(r => r.json())")
    button = page.locator("#estadios-lab .bv-medir-b")
    if built["construccion"]["derivados_incluidos"] == 0:
        assert button.is_disabled()
        assert "derivado_no_generado" in page.locator("#es-motor-estado").inner_text()
    else:
        assert button.is_enabled()
    assert errors == [], errors
    page.close()


def test_inventory_page_shows_the_totals_the_filters_and_declares_missing_thumbnails(site, browser):
    """Inventario de activos (GEOVIDA 2.0, bloque II §2.4): los totales salen del inventario, los filtros reducen la
    lista y, sin las tiras del visor en la construcción (CI), la galería lo declara en lugar de quedar vacía."""
    base, _ = site
    page = browser.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "inventario/")
    page.wait_for_selector(".in-tabla tbody tr", timeout=15000)
    inv = page.evaluate("fetch('../assets/inventario/activos.json').then(r => r.json())")
    totals = page.locator(".in-total .in-n").all_inner_texts()
    # cada motor agrupa las cifras a su manera (punto, espacio, espacio estrecho): se comparan solo los dígitos
    assert re.sub(r"\D", "", totals[0]) == str(inv["resumen"]["registrados"])
    assert page.locator(".in-total").count() == 11
    assert page.locator(".in-tabla tbody tr").count() == min(100, len(inv["activos"]))
    page.select_option("#in-estado", "METADATA_ONLY")
    page.wait_for_selector("#in-cuenta:has-text('de')")
    assert page.locator(".in-tabla tbody tr").count() == inv["resumen"]["por_estado"]["METADATA_ONLY"]
    if inv["construccion"]["miniaturas_incluidas"] == 0:
        assert "derivado_no_generado" in page.locator(".in").inner_text()
    else:
        page.wait_for_selector(".in-mini img[src^='blob:']", timeout=15000)
    assert errors == [], errors
    page.close()


def test_stage_comparison_lab_shows_embryo_level_medians_with_intervals_and_exclusions(site, browser):
    """Laboratorio 4 (GEOVIDA 2.0): las cifras de geovida.stagecomp por estadio, con el embrión como unidad, sus
    intervalos y la lista de exclusiones; cambiar de medida redibuja el gráfico y la tabla."""
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "comparacion/")
    page.wait_for_selector("#comparacion-lab canvas", timeout=15000)
    text = page.locator("#comparacion-lab").inner_text()
    assert "139 embriones de control" in text and "Transversal" in text
    assert "IC 95 % por embrión" in text and "Perfiles o exploraciones que no entran" in text
    assert page.locator("#comparacion-lab [role=tab]").count() == 4
    page.click("[data-medida='cociente']")
    assert page.locator("[data-medida='cociente']").get_attribute("aria-selected") == "true"
    assert "Cociente ventrículos/cuerpo: cifras por estadio" in page.locator("#comparacion-lab").inner_text()
    assert errors == [], errors
    ctx.close()


def test_multiscale_lab_shows_three_scales_with_the_certificate_and_switches_specimen(site, browser):
    """Laboratorio 6 (GEOVIDA 2.0): un espécimen real a ×1, ×2 y ×4 (máscaras y certificado), la deriva ×2 de los
    perfiles de Qiu y el aviso de que la escala no es una dimensión biológica; elegir otro espécimen redibuja."""
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "multiescala/")
    page.wait_for_selector("#multiescala-lab canvas", timeout=15000)
    text = page.locator("#multiescala-lab").inner_text()
    assert "dimensión de la medición, no del espécimen" in text
    assert "×1" in text and "×2" in text and "×4" in text
    assert "Todo Qiu 2021: deriva ×2 de 231 perfiles" in text
    assert page.locator("#ms-esp option").count() == 13
    assert page.locator("#multiescala-lab .fb-luz").count() >= 18          # 3 escalas × 3 segmentadores × 2 luces
    otro = page.locator("#ms-esp option").nth(8).get_attribute("value")
    page.select_option("#ms-esp", otro)
    assert otro in page.url and "Embrión entero" in page.locator("#multiescala-lab").inner_text()
    assert errors == [], errors
    ctx.close()


def test_planner_shows_a_plan_a_refusal_and_a_technical_summary(site, browser):
    """Asistente (bloque VIII): el planificador muestra la operación del motor para una combinación disponible y el
    componente que falta para una que no lo está; el resumen técnico separa los grupos de evidencia."""
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "planificador/")
    page.wait_for_selector("#planificador-lab .pl-plan", timeout=15000)
    text = page.locator("#planificador-lab").inner_text()
    assert "3d.perfil" in text and "No es un dispositivo médico" in text
    page.select_option("#pl-dat", "propios_3d")
    page.select_option("#pl-esc", "desconocida")
    plan = page.locator("#planificador-lab .pl-plan").inner_text()
    assert "no disponible en el portal" in plan and "Falta la escala física" in plan
    page.select_option("#pl-esc", "conocida")
    assert "3d.mascara" in page.locator("#planificador-lab .pl-plan").inner_text()
    assert page.locator("#planificador-lab .pl-res details").count() >= 2
    assert errors == [], errors
    ctx.close()


def test_morphogenesis_lab_runs_a_synthetic_model_with_its_label_and_its_analytic_check(site, browser):
    """Laboratorio 5 (GEOVIDA 2.0): el editor ejecuta la deformación con el motor real y muestra la etiqueta de modelo
    sintético, la tabla de áreas y el registro. La deformación es el modelo más rápido. Sin
    ``GEOVIDA_E2E_PYODIDE=1`` solo comprueba la página y la etiqueta."""
    base, _ = site
    # _open filtra la sonda interna de Pyodide (data:text/javascript,) que la CSP bloquea a propósito
    ctx, page, errors, _ = _open(browser, base + "morfogenesis/")
    page.wait_for_selector("#mg-ejecutar")
    assert "MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL" in page.locator(".mg-banda").first.inner_text()
    assert page.locator(".mg-pestanas button").count() == 3
    if not PYODIDE:   # como el resto: el motor solo se descarga en el trabajo con GEOVIDA_E2E_PYODIDE=1
        assert errors == [], errors
        ctx.close()
        return
    page.click("[data-op='sint.deformacion']")
    page.fill("#mg-sint-deformacion-amplitud", "1")
    page.click("#mg-ejecutar")
    page.wait_for_selector(".mg-salida table", timeout=240000)
    text = page.locator(".mg-salida").inner_text()
    assert "∫ det J" in text and "no" in page.locator(".mg-salida table").inner_text()
    assert page.locator(".mg-lienzo").count() == 2
    assert "weblab.sint.deformacion" in text
    assert errors == [], errors
    ctx.close()


# ── Visor volumétrico 3D (criterio 4) ──
# Como con las tiras, la CI no tiene los mosaicos (no se versionan). La página real debe declararlo; para probar el
# dibujo, la lectura del vóxel y el error de huella se sirve, solo dentro de la prueba, una ficha con un volumen
# sintético de 6 × 8 × 10 vóxeles. Nada de esto se publica.

def _volume_page(browser, base, fault=None):
    import hashlib
    import io
    import json as _json
    import urllib.request
    import numpy as np
    from PIL import Image

    cat = _json.loads(urllib.request.urlopen(base + "assets/bioimagen/catalogo.json").read().decode("utf-8"))
    man = _json.loads(urllib.request.urlopen(base + "assets/volumen3d/volumen3d.json").read().decode("utf-8"))
    esp = next(e for e in cat["especimenes"] if e["conjunto"] == "qiu2021")
    forma = (6, 8, 10)
    gris = np.tile(np.arange(10, dtype=np.uint8) * 25, (6, 8, 1))
    etq = np.ones(forma, np.uint8)
    pngs = {}
    for tipo, vol in (("imagen", gris), ("etiquetas", etq)):
        mos = np.zeros((2 * 8, 3 * 10), np.uint8)                      # 3 columnas × 2 filas
        for z in range(6):
            r, c = divmod(z, 3)
            mos[r * 8:(r + 1) * 8, c * 10:(c + 1) * 10] = vol[z]
        buf = io.BytesIO()
        Image.fromarray(mos, mode="L").save(buf, format="PNG")
        pngs[tipo] = buf.getvalue()
    ficha = lambda tipo: {"archivo": f"files/{esp['id']}/vol3d_{tipo}.png", "bytes": len(pngs[tipo]),
                          "sha256": hashlib.sha256(pngs[tipo]).hexdigest(), "mosaico": {"columnas": 3, "filas": 2}}
    man["especimenes"] = [{"id": esp["id"], "paso": 2, "forma": list(forma), "espaciado_mm": [0.1, 0.1, 0.1], "valores": [1],
                           "imagen": ficha("imagen"), "etiquetas": ficha("etiquetas"),
                           "comprobacion": {"cortes_comparados": 1, "coinciden": True, "regla": "prueba"}}]
    man["construccion"] = {"incluidos": 2, "declarados": 2}
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "ERR_FAILED" not in m.text else None)
    page.route("**/fonts.*/**", lambda r: r.abort())
    page.route("**/assets/volumen3d/volumen3d.json",
               lambda r: r.fulfill(status=200, content_type="application/json", body=_json.dumps(man)))
    for tipo, body in pngs.items():
        def serve(route, _request=None, body=body, tipo=tipo):
            bad = fault == "huella" and tipo == "imagen"
            route.fulfill(status=200, content_type="image/png", body=body[:-1] + bytes([body[-1] ^ 1]) if bad else body)
        page.route(f"**/assets/volumen3d/files/{esp['id']}/vol3d_{tipo}.png", serve)
    page.goto(base + "volumen/")
    page.wait_for_function("() => { const e = document.querySelector('#volumen3d .bv-estado'); "
                           "return e && e.textContent && !e.textContent.includes('Cargando'); }", timeout=15000)
    return ctx, page, esp, errors


def test_volume_page_declares_what_this_build_carries(site, browser):
    base, _ = site
    ctx, page, errors, _ = _open(browser, base + "volumen/")
    page.wait_for_function("() => { const e = document.querySelector('#volumen3d .bv-estado'); "
                           "return e && e.textContent && !e.textContent.includes('Cargando'); }", timeout=15000)
    estado = page.locator("#volumen3d .bv-estado").inner_text()
    built = page.evaluate("fetch('../assets/volumen3d/volumen3d.json').then(r => r.json())")
    assert page.locator("#vo-esp option").count() == 21
    if "no ofrece WebGL2" in estado:
        pass                                             # se dice; la ficha sigue (comprobado abajo)
    elif built["construccion"]["incluidos"] == 0:
        assert "derivado_no_generado" in estado
    else:
        assert "Volumen dibujado" in estado
    assert page.locator("#volumen3d .bv-ficha dt").count() >= 8
    assert errors == [], errors
    ctx.close()


def test_volume_viewer_draws_reads_the_voxel_under_the_pointer_and_switches_modes(site, browser):
    base, _ = site
    ctx, page, esp, errors = _volume_page(browser, base)
    estado = page.locator("#volumen3d .bv-estado").inner_text()
    if "no ofrece WebGL2" in estado:                     # p. ej. un navegador sin aceleración: se declara
        assert "La ficha y los cortes del visor 2D siguen disponibles" in estado
        ctx.close()
        pytest.skip("este navegador no ofrece WebGL2")
    assert "Volumen dibujado: 6 × 8 × 10" in estado, estado
    # la proyección de máxima intensidad pinta algo (no solo el fondo negro)
    claro = page.evaluate("""() => { const c = document.querySelector('.vo-lienzo'); const t = document.createElement('canvas');
      t.width = c.width; t.height = c.height; const g = t.getContext('2d'); g.drawImage(c, 0, 0);
      const d = g.getImageData(0, 0, t.width, t.height).data; let m = 0; for (let i = 0; i < d.length; i += 4) m = Math.max(m, d[i]); return m; }""")
    assert claro > 100
    page.get_by_role("button", name="Superficie de etiquetas").click()
    caja = page.locator(".vo-lienzo").bounding_box()
    junto_al_centro = {"x": caja["width"] / 2 + 5, "y": caja["height"] / 2 + 5}   # dentro del vóxel (·, 4, 5), lejos del borde
    page.locator(".vo-lienzo").click(position=junto_al_centro)     # vista inicial: entra por el primer corte del eje 0
    lectura = page.locator("#volumen3d .bv-lectura").inner_text()
    assert "Primer vóxel con etiqueta visible: (0, 4, 5) del volumen = (0, 8, 10) del original" in lectura, lectura
    assert "0.000, 0.400, 0.500 mm" in lectura and "Cuerpo (BODY)" in lectura
    page.get_by_role("button", name="Máxima intensidad").click()
    page.locator(".vo-lienzo").click(position=junto_al_centro)
    assert "Vóxel de máxima intensidad: (0, 4, 5)" in page.locator("#volumen3d .bv-lectura").inner_text()
    assert esp["id"] in page.url
    assert errors == [], errors
    ctx.close()


def test_volume_viewer_names_a_fingerprint_failure_and_keeps_the_card(site, browser):
    base, _ = site
    ctx, page, _, errors = _volume_page(browser, base, fault="huella")
    estado = page.locator("#volumen3d .bv-estado").inner_text()
    if "no ofrece WebGL2" not in estado:
        assert "huella_no_coincide" in estado and "La ficha sigue visible" in estado
    assert page.locator("#volumen3d .bv-ficha dt").count() >= 8
    ctx.close()
