"""Inventario central de activos (GEOVIDA 2.0, bloque II): data/manifests/bioimage_assets.json.

El inventario se genera en local (necesita los datos descargados); estas pruebas comprueban el archivo versionado
contra los catálogos que publica el sitio, para que ningún activo publicado desaparezca sin que se note."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INV = json.loads((ROOT / "data" / "manifests" / "bioimage_assets.json").read_text(encoding="utf-8"))
CAT = json.loads((ROOT / "portal" / "bioimagen.json").read_text(encoding="utf-8"))
STAGES = json.loads((ROOT / "portal" / "estadios.json").read_text(encoding="utf-8"))
ASSETS = INV["activos"]
BY_ID = {a["id"]: a for a in ASSETS}
STATES = {"AVAILABLE_PUBLIC", "AVAILABLE_RESTRICTED", "AVAILABLE_LOCAL_ONLY", "EXTERNAL_ONLY", "METADATA_ONLY",
          "NOT_DOWNLOADED", "MISSING", "FORMAT_UNSUPPORTED", "PENDING_VERIFICATION"}
FIELDS = {"id", "conjunto", "especimen", "archivo", "localizador", "formato", "bytes", "dimensiones", "canales",
          "cortes", "espaciado", "unidades", "orientacion", "modalidad", "procedencia", "doi", "licencia", "sha256",
          "estado", "restricciones", "estudios"}


def test_every_record_has_the_fields_and_one_of_the_nine_states():
    assert set(INV["estados"]) == STATES
    assert len(BY_ID) == len(ASSETS), "identificadores repetidos"
    for a in ASSETS:
        assert FIELDS <= set(a), a["id"]
        assert a["estado"] in STATES and a["restricciones"], a["id"]


def test_the_summary_is_computed_from_the_records():
    s = INV["resumen"]
    assert s["registrados"] == len(ASSETS)
    assert s["por_estado"] == {k: sum(a["estado"] == k for a in ASSETS) for k in STATES}
    assert s["visibles_en_el_sitio"] == s["por_estado"]["AVAILABLE_PUBLIC"]


def test_nothing_is_missing_or_pending():
    """Si un activo falta o su huella no cuadra, el inventario lo dice y esta prueba lo bloquea hasta resolverlo."""
    bad = [(a["id"], a["estado"]) for a in ASSETS if a["estado"] in ("MISSING", "PENDING_VERIFICATION")]
    assert not bad


def test_every_published_derivative_is_in_the_inventory_with_its_fingerprint():
    """Ningún derivado publicado puede salir del inventario: cada uno con su huella y como AVAILABLE_PUBLIC."""
    for e in CAT["especimenes"]:
        for d in e["derivados"]:
            a = BY_ID[f"sitio/{d['archivo']}"]
            assert a["estado"] == "AVAILABLE_PUBLIC" and a["sha256"] == d["sha256"], d["archivo"]
    for s in STAGES["estadios"]:
        a = BY_ID[f"sitio/estadios/{Path(s['derivado']['archivo']).name}"]
        assert a["estado"] == "AVAILABLE_PUBLIC" and a["sha256"] == s["derivado"]["sha256"]
    public = {a["id"] for a in ASSETS if a["estado"] == "AVAILABLE_PUBLIC"}
    declared = ({f"sitio/{d['archivo']}" for e in CAT["especimenes"] for d in e["derivados"]}
                | {f"sitio/estadios/{Path(s['derivado']['archivo']).name}" for s in STAGES["estadios"]})
    assert declared <= public
    assert {p for p in public if not p.startswith("sitio/motor-2d/")} == declared   # nada público sin catálogo


def test_originals_are_never_public_only_their_derivatives():
    for a in ASSETS:
        if a["localizador"].startswith("data/"):
            assert a["estado"] != "AVAILABLE_PUBLIC", a["id"]
    linked = [a for a in ASSETS if a["derivados_publicos"]]
    assert linked and all(a["localizador"].startswith("data/") for a in linked)


def test_restricted_sets_stay_restricted():
    """Atlas 6-2EPY, pesos MEMOS, MCFB y ACOUSLIC (NC-SA, decisión del autor) y los volúmenes cegados de MT-D."""
    for a in ASSETS:
        if a["conjunto"] in ("musmorph_atlas", "memos_pesos", "mcfb", "acouslic", "mtd_anotacion") \
                and a["localizador"].startswith("data/"):
            assert a["estado"] == "AVAILABLE_RESTRICTED", a["id"]
            assert not a["derivados_publicos"], a["id"]


def test_the_only_public_human_images_are_the_six_hc18_cases():
    human = [a for a in ASSETS if a["estado"] == "AVAILABLE_PUBLIC" and "Humano" in (a["especie"] or "")]
    assert {a["conjunto"] for a in human} == {"hc18"} and len(human) == 6
    assert all(a["id"].startswith("sitio/motor-2d/motor2d.hc18-") for a in human)


def test_h36_embryos_are_metadata_only_and_never_get_an_image():
    h36 = [a for a in ASSETS if a["conjunto"] == "slice2" and a["especimen"] and a["especimen"].startswith("slice2-")]
    assert len(h36) == len(CAT["registros_h36"]) == 15
    assert all(a["estado"] == "METADATA_ONLY" and a["archivo"] is None and not a["derivados_publicos"] for a in h36)


def test_the_qiu_set_has_its_231_volumes_with_both_masks():
    qiu = [a for a in ASSETS if a["conjunto"] == "qiu2021" and a["archivo"] and a["archivo"].endswith(".nii")]
    roles = {}
    for a in qiu:
        roles.setdefault(a["papel"], 0)
        roles[a["papel"]] += 1
    # 11 volúmenes traen «_prebv» en vez de «_BV_labels»; como en H11, no se emparejan como máscara
    assert roles == {"imagen": 231, "máscara manual (BODY)": 231, "máscara manual (BV)": 220,
                     "archivo «_prebv» de contenido no documentado": 11}


def test_masks_rejected_by_the_header_check_carry_the_note_and_stay_listed():
    notes = [a for a in ASSETS if "ERRATA E34" in a["restricciones"]]
    assert sorted(a["localizador"].split("/")[-2] for a in notes) == ["E10", "E11.5", "E12.5"]   # carpeta del estadio
    assert all(a["estado"] == "AVAILABLE_LOCAL_ONLY" for a in notes)


def test_no_machine_path_and_no_private_folder():
    text = (ROOT / "data" / "manifests" / "bioimage_assets.json").read_text(encoding="utf-8")
    assert not re.search(r"\b[A-Za-z]:[\\/]|/home/|/Users/|Desarrollo embrionario", text)
    assert not any(a["localizador"].startswith("data/private") for a in ASSETS)
    assert all(re.match(r"(data/|site:|https://|Zenodo|FaceBase|fuente externa)", a["localizador"]) for a in ASSETS)


@pytest.mark.parametrize("state", sorted(STATES))
def test_each_state_is_explained(state):
    assert len(INV["estados"][state]) > 20
