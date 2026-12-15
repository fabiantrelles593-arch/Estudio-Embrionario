"""Portal v2 (scripts/portal_v2_build.py): lo que muestra sale del repositorio, y la página no recoge datos, no carga
nada salvo Google Fonts, no acepta imágenes y no se presenta como herramienta clínica."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("portal_v2_build", ROOT / "scripts" / "portal_v2_build.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)

VIEWS = ["inicio", "acerca", "atlas", "motores", "motor-2d", "motor-3d", "motor-4d", "motor-5d", "laboratorio", "morpho-trace",
         "topologia", "semaforo", "fronteras", "evidencia", "impacto", "estudio", "datos", "visor", "volumen", "estadios", "comparacion", "multiescala", "morfogenesis", "inventario", "biblioteca", "geovida-ai", "planificador", "algoritmos", "reproducibilidad", "metodos", "hoja-de-ruta", "legal"]


@pytest.fixture(scope="module")
def data():
    return pv.build_data()


@pytest.fixture(scope="module")
def page(data):
    return pv.build_page(data)


def _payload(page):
    m = re.search(r'<script id="geodata" type="application/json">(.*?)</script>', page, re.S)
    return json.loads(m.group(1))


def test_every_route_of_the_design_has_a_view(page):
    found = re.findall(r'<section class="view" data-view="([a-z0-9-]+)"', page)
    assert found == VIEWS


def test_page_loads_nothing_but_google_fonts(page):
    srcs = re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="([^"]+)"', page)
    assert srcs and all(s.startswith("https://fonts.googleapis.com") for s in srcs)


def test_no_storage_tracking_upload_or_network_calls(page):
    for banned in ("localStorage", "sessionStorage", "document.cookie", "indexedDB", "XMLHttpRequest",
                   "sendBeacon", "FileReader", "WebSocket", 'method="post"', "FormData"):
        assert banned not in page, banned
    # V11: los archivos se eligen solo en el laboratorio y se procesan en el navegador (Pyodide); ningún fetch los envía
    # (dos por si la operación necesita dos archivos: 2d.acuerdo)
    assert page.count('type="file"') == 4 and all(i in page for i in ("wbFileIn", "wbFileIn2", "wbVerifyFile", "wbVerifyFile2"))
    calls = re.findall(r"fetch\(\s*([^,)]+)", page)
    # fetch solo a la API local del propio origen («api/…») o al código del motor publicado en el mismo sitio (m.base)
    assert calls and all(re.match(r'["`]api/|m\.base \+|ENGINE_URL \+', c.strip()) for c in calls), calls
    # solo la API local del propio origen (geovida_api en 127.0.0.1) recibe peticiones con cuerpo
    assert not re.search(r'fetch\((?!"api/)[^)]*\{[^}]*(method|body)\s*:', page)


PROJECT_EMAIL = "exilyungeovida" + "@" + "gmail.com"   # correo del proyecto, aprobado para uso público (9 dic 2026)


def test_no_email_address_is_published_but_the_project_one(page):
    found = set(re.findall(r"[\w.+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", page))
    assert found <= {PROJECT_EMAIL}, found


def test_hero_carries_brand_motto_and_two_entry_points(page):
    assert 'class="brand-hero"' in page and "El futuro está en nuestras manos." in page
    assert "Explorar las investigaciones" in page and "Ingresar al Research Lab" in page


def test_version_does_not_dominate_the_hero(page):
    """Mandato V9 §3: la versión 1.0.0 no es el título ni el mensaje de la portada."""
    hero = page.split('<div class="hero">')[1].split('id="que-es"')[0]
    assert "1.0.0" not in hero and "v1.0" not in hero


def test_team_names_and_motor_x_are_the_author_decisions(page):
    about = page.split('data-view="acerca"')[1].split('data-view="atlas"')[0]
    for name in ("Benjamín F. Ugarte Trelles", "Fran Eduardo Guanacuni", "Darío Alata Quispe"):
        assert name in about
    assert about.count("Colaborador del proyecto GEOVIDA") == 2
    x = page.split('data-view="semaforo"')[1].split('data-view="fronteras"')[0]
    assert "Motor X" in x and "no es una certificación sanitaria" in x.lower() or "Una certificación sanitaria" in x


def test_human_development_labels_illustrations_and_age_conventions(page):
    atlas = page.split('data-view="atlas"')[1].split('data-view="motores"')[0]
    assert "Ilustraciones conceptuales" in atlas and "Edad gestacional" in atlas and "No son semanas" in atlas


def test_roadmap_keeps_clinical_use_as_future_and_states_no_affiliation(page):
    view = page.split('data-view="hoja-de-ruta"')[1].split('data-view="legal"')[0]
    assert "no es un dispositivo médico" in view and "todavía no enviado" in view
    assert "no tiene hoy convenios ni afiliaciones" in view and PROJECT_EMAIL in view


def test_payload_is_valid_json_and_matches_the_sources(page, data):
    p = _payload(page)
    assert len(p["studies"]) == len(pv.pb.load_studies()) > 40
    assert len(p["catalog"]) == len(pv.pb.load_catalog()["conjuntos"])
    assert p["passages"] == data["passages"]


def test_procedural_hero_is_labelled_as_not_a_real_embryo(page):
    assert "Modelo procedural conceptual. No es una reconstrucción de un embrión real." in page


def test_who_figures_carry_source_date_population_and_link(data):
    assert any(f["value"] == "≈ 6 %" for f in data["facts"])
    for f in data["facts"]:
        assert f["source"].startswith("OMS") and f["date"] and f["population"]
        assert f["url"].startswith("https://www.who.int/")


def test_founder_role_and_no_invented_affiliation(page):
    assert "Benjamín F. Ugarte Trelles" in page and "Fundador e impulsor de GEOVIDA" in page
    assert "no tiene afiliaciones" in page
    assert "Perelman" not in page


def test_traffic_light_is_said_to_be_about_the_measure_not_the_fetus(page):
    assert "Un color que habla de la medida, nunca del embrión." in page
    assert "No significa normal, sano ni viable." in page


def test_assistant_refuses_diagnostic_queries_and_is_not_presented_as_an_llm(page):
    guard = re.search(r"const GUARD = /(.+)/;", page).group(1)
    rx = re.compile(guard)
    norm = lambda s: s.lower().translate(str.maketrans("áéíóúü", "aeiouu"))  # noqa: E731
    for q in ("¿Es normal la ecografía de mi bebé?", "diagnostico de mi embarazo", "interpretar mi ecografía"):
        assert rx.search(norm(q)), q
    for q in ("¿Qué resultados se obtuvieron en H27?", "números de Betti"):
        assert not rx.search(norm(q)), q
    assert "Esta versión no usa un modelo de lenguaje" in page


def test_legal_texts_are_drafts(data):
    assert "BORRADORES" in data["legal"] and "[PV]" in data["legal"]


def test_atlas_covers_23_carnegie_stages_with_one_phase_each(data):
    a = data["atlas"]
    assert [s["n"] for s in a["stages"]] == list(range(1, 24))
    stages = [n for p in a["phases"] for n in p["stages"]]
    assert sorted(stages) == list(range(1, 24))


def test_every_cited_repository_path_exists(page):
    # La barra invertida queda fuera: en el JSON incrustado las comillas van escapadas (\"), y en Windows una «\»
    # final se toma como separador y la comprobación pasaba aunque en Linux (CI) fallara.
    for path in set(re.findall(re.escape(pv.GH) + r"([^\"<\\]+)", page)):
        assert (ROOT / path).exists(), path


def test_synthetic_labs_are_labelled(page):
    for label in ("Imagen sintética de demostración", "Fantoma matemático sintético", "Simulación. No es una secuencia observada",
                  "Estructuras sintéticas", "Ejemplo matemático sintético", "Valores de ejemplo, no de un caso real"):
        assert label in page, label


def test_passages_have_a_source(data):
    for p in data["passages"]:
        assert p.get("route") in VIEWS or (ROOT / p["path"]).exists()
        assert p["type"] and p["text"]


def test_rejects_a_template_without_a_single_placeholder(tmp_path, monkeypatch, data):
    t = tmp_path / "t.html"
    t.write_text("<title>x</title>", encoding="utf-8")
    monkeypatch.setattr(pv, "TEMPLATE", t)
    with pytest.raises(ValueError):
        pv.build_page(data)


def test_portal_builds_without_local_demo_runs(tmp_path, monkeypatch):
    """CI no tiene los datos: el portal debe construirse igual y decir que faltan las ejecuciones."""
    monkeypatch.setattr(pv, "DEMO", tmp_path / "no_existe")
    d = pv.build_data()
    assert d["demo"] is None
    assert "se generó sin las ejecuciones locales del motor" in pv.build_page(d)


def test_demo_runs_when_present_carry_attribution_and_record(data):
    if data["demo"] is None:
        pytest.skip("sin ejecuciones locales")
    for r in data["demo"]["runs"]:
        assert r["input"]["licencia"] == "CC BY 4.0" and r["input"]["atribucion"] and r["version"]["geovida"]
        if r["module"] != "motor4d.serie_transversal":
            assert r["input"]["sha256"]
        if r["status"] == "error":       # solo rechazos de la comprobación de cabeceras, registrados con su motivo
            assert r["errors"] and r["errors"][0].startswith("CalibrationError")
        else:
            assert r["status"] in ("ok", "abstiene")
            assert (r["id"] in data["demo"]["assets"] or r["module"] in ("motor5d.escala", "motor4d.serie_transversal")
                    or r["input"].get("uso") == "pasaporte")      # medidas de estructuras para el pasaporte, sin dibujo


def test_cert_table_percentages_appear_in_their_result_documents():
    for c in pv.CERT:
        doc = (ROOT / c["doc"]).read_text(encoding="utf-8")
        nums = re.findall(r"\d+,\d+ %", c["cov"] + " " + c["fail"])
        for num in nums:
            assert num in doc, (c["id"], num)


def test_every_study_has_a_card_built_only_from_the_matrix(data):
    for s in data["studies"]:
        assert set(s["card"]) == {"Preregistro", "Código", "Pruebas", "Estado y resultado"}, s["id"]
        assert s["doc"] is None or (ROOT / s["doc"]).exists()


def test_four_d_engine_cites_h36_as_the_only_real_time_series(data):
    ev = data["engines"]["4d"]["evidence"]
    assert "H36" in ev and "0,20" in ev and "Tribolium" in ev


def test_methods_view_is_the_repository_methods_document(data):
    assert "Fantomas" in data["methods"] and "Topología digital" in data["methods"]


def test_manuscript_is_not_presented_as_published(page):
    lib = page.split('data-view="biblioteca"')[1].split('<section class="view"')[0]
    assert "No enviado" in lib and "No está publicado ni revisado por pares" in lib


def test_escaped_pipes_do_not_cut_a_matrix_cell(data):
    h37 = next(s for s in data["studies"] if s["id"] == "H37")
    assert "11,2" in h37["estado"] and "|e|" in h37["estado"]
