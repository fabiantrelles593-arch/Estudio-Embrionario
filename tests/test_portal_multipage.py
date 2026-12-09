"""scripts/portal_multipage.py: una página por vista con metadatos propios, sin canónicos inventados ni dependencias
externas nuevas."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("portal_multipage", ROOT / "scripts" / "portal_multipage.py")
mp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mp)
BASE = "https://ejemplo.invalid/"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("multi")
    info = mp.export(out, BASE)
    return out, info


@pytest.fixture(scope="module")
def bare(tmp_path_factory):
    out = tmp_path_factory.mktemp("bare")
    mp.export(out, None)
    return out


def pages(out):
    return {("inicio" if p.parent == out else p.parent.name): p.read_text(encoding="utf-8") for p in out.rglob("index.html")}


def test_one_page_per_view_with_the_home_at_the_root(site):
    out, info = site
    tpl = mp.pv.TEMPLATE.read_text(encoding="utf-8")
    assert info["views"] == [v for v, _ in mp.views(tpl)]
    assert set(pages(out)) == set(info["views"]) and (out / "index.html").exists()


def test_each_page_shows_only_its_own_view_without_javascript(site):
    for view, html in pages(site[0]).items():
        visible = re.findall(r'<section class="view" data-view="([a-z0-9-]+)" aria-label=', html)
        assert visible == [view], view


def test_titles_and_descriptions_are_unique(site):
    ps = pages(site[0])
    titles = [re.search(r"<title>(.*?)</title>", h).group(1) for h in ps.values()]
    descs = [re.search(r'<meta name="description" content="([^"]+)">', h).group(1) for h in ps.values()]
    assert len(set(titles)) == len(ps) and len(set(descs)) == len(ps)
    assert all(h.count('<meta name="description"') == 1 for h in ps.values())


def test_canonical_and_sitemap_use_the_given_base_url(site):
    out, info = site
    for view, html in pages(out).items():
        want = BASE + ("" if view == "inicio" else view + "/")
        assert f'<link rel="canonical" href="{want}">' in html
    sm = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sm.count("<loc>") == len(info["views"])
    assert f"Sitemap: {BASE}sitemap.xml" in (out / "robots.txt").read_text(encoding="utf-8")


def test_without_a_domain_there_is_no_canonical_and_no_sitemap(bare):
    assert not (bare / "sitemap.xml").exists()
    assert "Sitemap:" not in (bare / "robots.txt").read_text(encoding="utf-8")
    assert all("canonical" not in h for h in pages(bare).values())


def test_navigation_links_point_to_clean_urls(site):
    out, info = site
    for view, html in pages(out).items():
        for v in info["views"]:
            assert f'href="#{v}"' not in html, (view, v)


def test_pages_load_only_google_fonts_and_their_own_files(site):
    for view, html in pages(site[0]).items():
        for src in re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="([^"]+)"', html):
            assert src.startswith(("https://fonts.googleapis.com", "https://fonts.gstatic.com", "../", "./", "assets/",
                                   BASE, "https://github.com/fabiantrelles593-arch/")) or re.match(r"^[a-z0-9-]+/$", src), (view, src)


def test_shared_data_is_valid_and_the_artifact_marker_is_removed(site):
    out, _ = site
    js = (out / "assets" / "geodata.js").read_text(encoding="utf-8")
    assert js.startswith("window.GEODATA = ") and js.rstrip().endswith(";")
    data = json.loads(js[len("window.GEODATA = "):].rstrip().rstrip(";").replace("<\\/", "</"))
    assert data["studies"] and data["passages"]
    assert all("claude:search" not in h for h in pages(out).values())


def test_structured_data_names_no_organization_and_no_clinical_claim(site):
    home = pages(site[0])["inicio"]
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', home).group(1))
    assert ld["@type"] == "SoftwareSourceCode" and "affiliation" not in json.dumps(ld) and "Organization" not in json.dumps(ld)
    assert "no es un dispositivo médico" in ld["description"]
