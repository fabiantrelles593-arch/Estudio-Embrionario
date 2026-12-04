"""TRACE-D (docs/trace/PREREGISTRO_TRACE_D_BORRADOR.md): estadística estratificada y candado, con datos SINTÉTICOS.

Qué haría fallar cada prueba: si la AUC mezclara estratos, un estadio con más mutantes y valores mayores fabricaría
una diferencia que no existe dentro de ningún estadio; si la permutación cruzara estratos, el p estaría mal
calibrado; si la regla dijera «difiere» con el intervalo cruzando 0,5, o «igual» en vez de «sin diferencia
detectable», el informe afirmaría lo que no se midió; si el script abriera resultados sin protocolo aprobado, sin
SHA-256 o por segunda vez, el preregistro no existiría. Sin imágenes ni genotipos reales.
"""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from geovida import trace_d

_spec = importlib.util.spec_from_file_location(
    "run_trace_d", Path(__file__).resolve().parents[1] / "scripts" / "run_trace_d.py")
run_trace_d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_trace_d)


def _df(rows):
    return pd.DataFrame(rows, columns=["estrato", "genotipo", "v"])


def test_auc_perfect_and_ties():
    df = _df([("A", "mutante", 2), ("A", "mutante", 3), ("A", "control", 1), ("A", "control", 0)])
    assert trace_d.stratified_auc(df, "v") == 1.0
    df = _df([("A", "mutante", 1), ("A", "control", 1)])
    assert trace_d.stratified_auc(df, "v") == 0.5


def test_auc_does_not_mix_strata():
    """Simpson: el estrato B tiene valores altos y casi todos los mutantes; dentro de cada estrato no hay diferencia."""
    rows = [("A", "control", 1), ("A", "mutante", 1), ("A", "control", 1)]
    rows += [("B", "control", 10), ("B", "mutante", 10), ("B", "mutante", 10)]
    df = _df(rows)
    assert trace_d.stratified_auc(df, "v") == 0.5
    pooled = df.assign(estrato="todo")
    assert trace_d.stratified_auc(pooled, "v") > 0.5          # sin estratificar, aparece una diferencia falsa


def test_informative_drops_one_sided_strata():
    df = _df([("A", "control", 1), ("A", "control", 2), ("B", "mutante", 1), ("B", "control", 2)])
    assert set(trace_d.informative(df)["estrato"]) == {"B"}
    assert math.isnan(trace_d.stratified_auc(_df([("A", "control", 1)]), "v"))


def _synthetic(shift, n_mut=20, n_ctl=60, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n_mut + n_ctl):
        st = ("E12", "E13")[k % 2]
        g = "mutante" if k < n_mut else "control"
        rows.append((st, g, rng.normal(shift if g == "mutante" else 0.0, 1.0) + (5 if st == "E13" else 0)))
    return _df(rows)


def test_permutation_null_and_effect():
    null = trace_d.permutation_test(_synthetic(0.0, seed=3), "v", n_perm=500, seed=0)
    assert null["p"] > 0.05
    eff = trace_d.permutation_test(_synthetic(1.5), "v", n_perm=500, seed=0)
    assert eff["auc"] > 0.8 and eff["p"] < 0.01
    assert eff["p"] >= 1 / 501                                  # nunca 0: (1 + extremos) / (n + 1)


def test_bootstrap_ci_contains_estimate():
    df = _synthetic(1.0)
    lo, hi = trace_d.bootstrap_ci(df, "v", n_boot=300, seed=0)
    auc = trace_d.stratified_auc(df, "v")
    assert lo <= auc <= hi and lo > 0.5


def test_verdict_rules():
    assert trace_d.verdict(0.01, (0.6, 0.8), 20) == "difiere"
    assert trace_d.verdict(0.01, (0.45, 0.8), 20) == "no concluyente"
    assert trace_d.verdict(0.30, (0.4, 0.7), 20) == "sin diferencia detectable"
    assert trace_d.verdict(0.01, (0.6, 0.8), 10) == "no evaluable"      # menos de 15 mutantes
    assert "igual" not in {trace_d.verdict(0.9, (0.3, 0.7), 30)}


def test_mde_auc_shrinks_with_n():
    assert 0.65 < trace_d.mde_auc(22, 107) < 0.72
    assert trace_d.mde_auc(100, 400) < trace_d.mde_auc(22, 107)
    assert math.isnan(trace_d.mde_auc(0, 10))


def test_protocol_frozen():
    P = trace_d.PROTOCOL
    assert P["version"] == 2 and P["tau"] == 0.10
    assert P["estadios"] == ("E12", "E12.5", "E13") and P["medida_primaria"] == "fraccion_mayor_26"
    assert P["alfa"] == 0.05 and P["min_mutantes"] == 15 and P["semilla"] == 20261203
    assert P["n_perm"] == 10000 and P["n_boot"] == 5000


def test_parse_specimen_modes_and_letters():
    p = trace_d.parse_specimen
    assert p("20170619_En1_E12_E1a") == {"sesion": "20170619", "modo": "utero", "numero": 1, "letra": "a"}
    assert p("20170619_En1_E12_Ex_E1a_reg")["modo"] == "exteriorizado"
    assert p("20171122_En1_E12_Ext_E10a_reg")["numero"] == 10                  # prefijo «Ext_»
    assert p("20171211_En1_E13_E2aMut_ext")["modo"] == "exteriorizado"         # sufijo «_ext»
    assert p("20171211_En1_E13_E5a_Mut_Ext")["modo"] == "exteriorizado"
    assert p("20170207_En1_E13_E3_Mut")["letra"] == ""
    assert p("20171122_En1_E12p5_E1b")["letra"] == "b"
    assert p("otro_nombre") is None
    # el mismo número en útero y exteriorizado NO es el mismo embrión
    assert trace_d.embryo_key("20170619_En1_E12_E1a") != trace_d.embryo_key("20170619_En1_E12_Ex_E1a_reg")


def test_select_embryo_volumes():
    df = pd.DataFrame({"especimen": [
        "nii_train/E13/20170207_En1_E13_E3_Mut_BV_labels.nii",
        "nii_train/E13/20170207_En1_E13_E3c_Mut_BV_labels.nii",
        "nii_train/E13/20170207_En1_E13_E3d_Mut_BV_labels.nii",
        "nii_train/E12/20171009_En1_E12_E4a_BV_labels.nii",
        "nii_train/E12.5/20171009_En1_E12_E4a_BV_labels.nii",
        "nii_train/E12/20170619_En1_E12_E1a_BV_labels.nii",
        "nii_train/E12/20170619_En1_E12_Ex_E1a_reg_BV_labels.nii",
        "nii_train/E12/raro_BV_labels.nii"],
        "estadio": ["E13", "E13", "E13", "E12", "E12.5", "E12", "E12", "E12"]})
    out, rep = trace_d.select_embryo_volumes(df)
    kept = set(out["especimen"].str.rsplit("/", n=1).str[-1])
    assert "20170207_En1_E13_E3_Mut_BV_labels.nii" in kept                    # sin letra va primero
    assert not kept & {"20170207_En1_E13_E3c_Mut_BV_labels.nii", "20170207_En1_E13_E3d_Mut_BV_labels.nii"}
    assert "20171009_En1_E12_E4a_BV_labels.nii" not in kept                   # estadio ambiguo: fuera en los dos
    assert {"20170619_En1_E12_E1a_BV_labels.nii", "20170619_En1_E12_Ex_E1a_reg_BV_labels.nii"} <= kept
    assert len(out) == 4 and rep["repeticiones_colapsadas"] == 2 and rep["sin_patron"] == 1
    assert rep["ambiguos_excluidos"] == ["20171009_En1_E12_E4a_BV_labels.nii"]


def test_largest_fraction_and_drift():
    m = np.zeros((32, 32, 32), bool)
    m[4:20, 4:20, 4:20] = True                                                # 16³, alineado con bloques 2×2×2
    assert trace_d.largest_fraction(m) == 1.0 and trace_d.fraction_drift(m) == 0.0
    two = m.copy()
    two[24:28, 24:28, 24:28] = True                                           # pieza pequeña que sobrevive a ×2
    f = trace_d.largest_fraction(two)
    assert math.isclose(f, 4096 / (4096 + 64))
    thin = np.zeros((32, 32, 32), bool)
    thin[2:10, 2:10, 2:10] = True
    thin[20:28, 20:28, 20:28] = True
    thin[9, 9:21, 9] = True                                                   # puente de 1 vóxel: une las dos
    thin[9:21, 20, 9] = True
    thin[20, 20, 9:21] = True
    assert trace_d.largest_fraction(thin) == 1.0
    assert trace_d.fraction_drift(thin) > 0.5                                 # al engrosar se rompe: inestable
    assert trace_d.fraction_drift(np.zeros((8, 8, 8), bool)) == float("inf")
    assert math.isnan(trace_d.largest_fraction(np.zeros((4, 4, 4), bool)))


def test_g0_gate():
    assert trace_d.g0_gate([0.0, 0.01, 0.04])["passed"]
    assert not trace_d.g0_gate([0.0, 0.2, 0.3])["passed"]
    g = trace_d.g0_gate([0.0, float("inf"), float("inf")])
    assert not g["passed"] and g["perdidos"] == 2                             # perdidos cuentan como inestables
    assert not trace_d.g0_gate([])["passed"]


def test_session_of():
    assert trace_d.session_of("nii_train/E12/20170320_En1_E12_E1a") == "20170320"
    assert trace_d.session_of("raro_E12") == ""


def _fixture(tmp_path):
    meta = tmp_path / "meta"
    meta.mkdir()
    (meta / "mutant_image_names.txt").write_text("20170101_x_E12_m1\n", encoding="utf-8")
    (meta / "classification_stems.txt").write_text("20170101_x_E12_m1\n20170101_x_E12_c1\n", encoding="utf-8")
    rows = []
    for stem, st in (("20170101_x_E12_m1", "E12"), ("20170101_x_E12_c1", "E12"), ("20170101_x_E12_u1", "E12"),
                     ("20170101_x_E11_c1", "E11")):
        rows.append({"mascara": f"nii_train/{st}/{stem}_BV_labels.nii", "estructura": "ventriculos", "estado": "ok",
                     "estadio": st, "fraccion_mayor_26": 0.7, "fraccion_mayor_6": 0.6, "componentes_26": 4,
                     "piezas_diminutas_26": 1, "voxeles": 1000})
    rows.append({**rows[0], "estructura": "cuerpo"})
    p = tmp_path / "rows.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p, meta


def test_cases_filters_stage_structure_and_unknown(tmp_path):
    p, meta = _fixture(tmp_path)
    df = run_trace_d.cases(p, meta)
    assert sorted(df["genotipo"]) == ["control", "mutante"]          # sin desconocido, sin E11, sin cuerpo
    assert set(df["piezas_grandes_26"]) == {3} and set(df["estrato_sesion"]) == {"E12|20170101"}


def test_script_lock(tmp_path, monkeypatch):
    doc = tmp_path / "proto.md"
    doc.write_text("Estado: BORRADOR\n", encoding="utf-8")
    monkeypatch.setattr(run_trace_d, "PROTOCOL_DOC", doc)
    monkeypatch.setattr(run_trace_d, "OUT", tmp_path / "out")
    with pytest.raises(SystemExit):
        run_trace_d.main(["run", "--sha", "x"])                        # no aprobado
    doc.write_text("Estado: APROBADO\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        run_trace_d.main(["run", "--sha", "x"])                        # SHA-256 distinto
    import hashlib
    good = hashlib.sha256(doc.read_bytes()).hexdigest()
    with pytest.raises(SystemExit):
        run_trace_d.main(["run", "--sha", good])                       # falta G0
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "g0.json").write_text(json.dumps({"protocolo_sha256": "otro", "passed": True}), encoding="utf-8")
    with pytest.raises(SystemExit):
        run_trace_d.main(["run", "--sha", good])                       # G0 de otro protocolo
    (tmp_path / "out" / "g0.json").write_text(json.dumps({"protocolo_sha256": good, "passed": True}), encoding="utf-8")
    (tmp_path / "out" / "resultados.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        run_trace_d.main(["run", "--sha", good])                       # ya abierto una vez
    with pytest.raises(SystemExit):
        run_trace_d.main(["g0", "--sha", "x"])                         # G0 también exige el SHA aprobado


def test_run_reports_not_evaluable_when_g0_fails(tmp_path, monkeypatch):
    import hashlib
    doc = tmp_path / "proto.md"
    doc.write_text("Estado: APROBADO\n", encoding="utf-8")
    good = hashlib.sha256(doc.read_bytes()).hexdigest()
    monkeypatch.setattr(run_trace_d, "PROTOCOL_DOC", doc)
    monkeypatch.setattr(run_trace_d, "OUT", tmp_path / "out")
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "g0.json").write_text(json.dumps({"protocolo_sha256": good, "passed": False}), encoding="utf-8")
    monkeypatch.setattr(run_trace_d, "protocol_cases", lambda *a, **k: pytest.fail("no debe mirar datos"))
    assert run_trace_d.main(["run", "--sha", good]) == 0
    res = json.loads((tmp_path / "out" / "resultados.json").read_text(encoding="utf-8"))
    assert res["veredicto"].startswith("no evaluable") and "primaria" not in res
