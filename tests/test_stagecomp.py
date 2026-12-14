"""Laboratorio 4 (geovida.stagecomp): unidad embrión, exclusiones con motivo, intervalos y el archivo publicado."""
import json
import os
from pathlib import Path

import pytest

from geovida import stagecomp as sc

ROOT = Path(__file__).resolve().parents[1]
PROFILES = Path(os.environ.get("GEOVIDA_QIU_PROFILES", ROOT / "results" / "profiles" / "qiu_profiles.json"))


def _m(v, ok=True):
    return {"valor": v, "fiable": ok, "motivo": None if ok else "prueba"}


def _p(name, stage, vol, genotype="control", split="nii_train", ok=True, vent=None, betti=(1, 0, 0), betti_ok=False):
    folder = {"E11.5": "E11", "E12.5": "E12"}.get(stage, stage)
    est = {"organismo": {"volumen_mm3": _m(vol, ok), "superficie_mm2": _m(None, False),
                         "betti_26_6": {"valor": list(betti), "fiable": betti_ok}}}
    if vent is not None:
        est["ventriculos_cerebrales"] = {"volumen_mm3": _m(vent), "betti_26_6": {"valor": [1, 0, 0], "fiable": True}}
    der = {"volumen_ventriculos_cerebrales_entre_organismo": _m(vent / vol if vent and ok else None, bool(vent and ok))}
    return {"especimen": f"{split}/{folder}/{name}", "estadio": stage, "genotipo": genotype, "estructuras": est,
            "derivados": der}


def test_parse_name_reads_date_stage_and_embryo_and_flags_unreadable_stage():
    assert sc.parse_name("a/E11/20180130_En1_E11p5_E1a_reg") == {
        "nombre": "20180130_En1_E11p5_E1a_reg", "fecha": "20180130", "estadio_nombre": "E11.5", "embrion": "E1"}
    assert sc.parse_name("a/E14/20170331_En1_E14p_E2a")["estadio_nombre"] == "ilegible"
    assert sc.parse_name("a/E12/20170206_EN1_E12_E2a_Head")["embrion"] == "E2"
    assert sc.parse_name("a/x/sin_fecha")["fecha"] is None


def test_repeated_scans_of_one_embryo_count_once_with_their_median():
    ps = [_p("20170101_En1_E10_E1a", "E10", 40.0), _p("20170101_En1_E10_E1b", "E10", 44.0),
          _p("20170101_En1_E10_E1a", "E10", 60.0, split="nii_test"), _p("20170101_En1_E10_E2a", "E10", 50.0)]
    units, excl = sc.embryo_units(ps)
    assert len(units) == 2
    e1 = next(u for u in units if u["embrion"] == "E1")
    assert e1["valores"]["vol_cuerpo"] == 44.0 and len(e1["exploraciones"]) == 3
    assert excl["exploraciones repetidas del mismo embrión (se unen)"] == 2


def test_exclusions_keep_their_reason():
    ps = [_p("20170101_En1_E10_E1a", "E10", 40.0, genotype="mutante"),
          _p("20170101_En1_E10_E2a", "E10", 40.0, genotype="desconocido"),
          _p("20170101_En1_E13p5_E1a", "E13", 150.0),          # el nombre dice E13.5, la carpeta E13
          {**_p("20170101_En1_E12_E1a", "E12", 90.0), "estadio": "nii_hard"},
          _p("20170101_En1_E12_E3a", "E12", 90.0)]
    units, excl = sc.embryo_units(ps)
    assert len(units) == 1
    assert excl["genotipo mutante"] == 1 and excl["genotipo desconocido"] == 1
    assert excl["estadio de la carpeta distinto del nombre del archivo"] == 1
    assert excl["carpeta nii_hard (mezcla estadios)"] == 1


def test_unreliable_measures_give_no_value_and_are_counted():
    ps = [_p("20170101_En1_E10_E1a", "E10", 40.0), _p("20170101_En1_E10_E2a", "E10", 99.0, ok=False)]
    units, _ = sc.embryo_units(ps)
    row = sc.summarize(units)["vol_cuerpo"]["estadios"][0]
    assert row["n_embriones"] == 1 and row["n_embriones_sin_medida_fiable"] == 1 and row["mediana"] == 40.0
    assert row["ic95_embrion"] is None     # un solo embrión: sin intervalo


def test_cluster_interval_only_with_enough_dates_and_never_narrower_than_bootstrap_noise():
    few = [_p(f"2017010{d}_En1_E12_E{k}a", "E12", 80.0 + 3 * k + d) for d in (1, 2) for k in range(1, 6)]
    row = sc.summarize(sc.embryo_units(few)[0])["vol_cuerpo"]["estadios"][3]
    assert row["n_fechas"] == 2 and row["ic95_fecha"] is None and row["ic95_embrion"] is not None
    many = [_p(f"201701{d:02d}_En1_E12_E{k}a", "E12", 80.0 + 10 * d + k) for d in range(1, 7) for k in range(1, 4)]
    row = sc.summarize(sc.embryo_units(many)[0])["vol_cuerpo"]["estadios"][3]
    lo, hi = row["ic95_fecha"]
    assert row["n_fechas"] == 6 and lo <= row["mediana"] <= hi
    # las fechas difieren mucho entre sí: el intervalo por fechas es más ancho que el de embriones
    assert hi - lo > row["ic95_embrion"][1] - row["ic95_embrion"][0]


def test_results_are_deterministic_and_ratios_use_consecutive_stages_with_data():
    ps = ([_p(f"201701{d:02d}_En1_E10_E{k}a", "E10", 40.0 + k + d, vent=2.0 + 0.1 * k) for d in range(1, 6) for k in (1, 2)]
          + [_p(f"201702{d:02d}_En1_E12_E{k}a", "E12", 100.0 + k + d, vent=3.0 + 0.1 * k) for d in range(1, 6) for k in (1, 2)])
    a, b = sc.build(ps), sc.build(ps)
    assert a == b
    (r,) = a["cocientes_consecutivos"]["vol_cuerpo"]
    assert (r["de"], r["a"]) == ("E10", "E12") and r["n"] == [10, 10] and r["fechas"] == [5, 5]
    assert r["ic95_embrion"][0] <= r["cociente_medianas"] <= r["ic95_embrion"][1]
    assert a["medidas"]["cociente"]["estadios"][0]["n_embriones"] == 10


def test_topology_counts_only_reliable_values():
    ps = [_p("20170101_En1_E10_E1a", "E10", 40.0, betti=(1, 2, 1), betti_ok=True),
          _p("20170101_En1_E10_E2a", "E10", 40.0, betti=(1, 9, 1), betti_ok=False)]
    row = sc.topology_summary(sc.embryo_units(ps)[0])["organismo"]["estadios"][0]
    assert row == {"estadio": "E10", "medidos": 2, "fiables": 1, "fraccion_fiable": 0.5, "topologias_fiables": {"(1, 2, 1)": 1}}


def test_published_file_is_complete_and_labelled():
    d = json.loads((ROOT / "portal" / "comparacion_qiu.json").read_text(encoding="utf-8"))
    assert d["perfiles_leidos"] == 231 and d["embriones"] > 100
    assert set(d["medidas"]) == {"vol_cuerpo", "sup_cuerpo", "vol_ventriculos", "cociente"}
    assert any("Transversal" in a for a in d["avisos"]) and any("clínica" in a for a in d["avisos"])
    assert sum(d["exclusiones"].values()) + d["embriones"] == d["perfiles_leidos"]
    assert len(d["fuente"]["perfiles_sha256"]) == 64


@pytest.mark.skipif(not PROFILES.exists(), reason="perfiles de Qiu 2021 fuera de git (results/profiles)")
def test_published_file_matches_the_profiles_it_was_built_from():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_comparacion", ROOT / "scripts" / "build_comparacion.py")
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    fresh = json.loads(json.dumps(bc.generate(PROFILES), ensure_ascii=False))
    assert fresh == json.loads((ROOT / "portal" / "comparacion_qiu.json").read_text(encoding="utf-8"))
