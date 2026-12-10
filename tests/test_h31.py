"""H31 (geovida.h31), sin imágenes reales.

Qué haría fallar cada prueba: un umbral que no sea el percentil 5 de las cabezas de diseño; una envolvente que cambie
algo más que el límite inferior de rim_ratio; una luz nueva que pueda dar verde donde H27 no lo daba; una puerta D
que deje pasar con poca retención o poca retirada; un caso de prueba que comparta sujeto con H29; un veredicto con
pocas imágenes o con un IC por encima del umbral.
"""
import numpy as np
import pytest

from geovida import h31

ENV30 = {"rim_ratio": [0.89, 9.78], "axis_ratio": [0.69, 0.91]}


def case(rim, axis=0.8, s_flip=0.005, s_fit=0.01, dom=True, group="g", excl=None):
    return {"rim_ratio": rim, "axis_ratio": axis, "s_flip": s_flip, "s_fit": s_fit, "in_domain_h27": dom,
            "group": group, "excluida": excl}


def test_threshold_is_p5_and_envelope_changes_only_lower_rim():
    vals = [{"rim_ratio": float(x)} for x in range(1, 101)] + [{"rim_ratio": float("nan")}]
    t = h31.threshold(vals)
    assert t == pytest.approx(np.percentile(np.arange(1, 101), 5))
    env = h31.envelope(ENV30, 1.3)
    assert env == {"rim_ratio": [1.3, 9.78], "axis_ratio": [0.69, 0.91]}
    with pytest.raises(ValueError):
        h31.envelope(ENV30, 10.0)


def test_relight_never_adds_greens():
    env = h31.envelope(ENV30, 1.3)
    assert h31.relight(case(2.0), env)["light"] == "verde"
    low = h31.relight(case(1.1), env)
    assert low["light_h27"] == "verde" and low["light"] != "verde"
    for c in (case(2.0, s_flip=0.5), case(2.0, dom=False), case(2.0, axis=0.5)):
        r = h31.relight(c, env)
        assert not (r["light"] == "verde" and r["light_h27"] != "verde")


def test_gate_d():
    env = h31.envelope(ENV30, 1.3)
    heads = [case(2.0)] * 95 + [case(1.1)] * 5 + [case(1.0, excl="sin escala")]
    abd = [case(1.1)] * 60 + [case(1.5)] * 40
    g = h31.gate_d(heads, abd, env)
    assert g["retencion"] == pytest.approx(0.95) and g["retirada"] == pytest.approx(0.60) and g["passed"]
    g2 = h31.gate_d(heads, [case(1.1)] * 40 + [case(1.5)] * 60, env)
    assert g2["retirada"] == pytest.approx(0.40) and not g2["passed"]


def test_eligible_excludes_sample_and_shared_subjects():
    ann = [{"frame": 10}]
    cases = [{"uuid": "a", "subject": "1", "annotated": ann}, {"uuid": "b", "subject": "1", "annotated": ann},
             {"uuid": "c", "subject": "2", "annotated": ann}, {"uuid": "d", "subject": "3", "annotated": [{"frame": None}]},
             {"uuid": "e", "error": "sin máscara"}]
    assert [c["uuid"] for c in h31.eligible(cases, ["a"])] == ["c"]


def test_range_downloader_reads_zip_members(tmp_path, monkeypatch):
    """El lector del directorio central y la extracción por rangos, sobre un zip local (sin red)."""
    import importlib.util
    import zipfile
    import zlib
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("run_h31", Path(__file__).resolve().parents[1] / "scripts" / "run_h31.py")
    rh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rh)
    payload = bytes(range(256)) * 4000
    zp = tmp_path / "a.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("acouslic-ai-train-set/images/stacked_fetal_ultrasound/abc.mha", payload)
        z.writestr("acouslic-ai-train-set/masks/stacked_fetal_abdomen/abc.mha", b"x" * 100)
    blob = zp.read_bytes()
    monkeypatch.setattr(rh, "_get", lambda url, start=None, end=None, tries=6:
                        (blob[max(start, 0):end + 1] if start is not None else blob, {}))
    ent = rh._central_directory("local", len(blob))
    key = next(k for k in ent if k.endswith(rh.MEMBER.format("abc")))
    e = ent[key]
    head, _ = rh._get("local", e["off"], e["off"] + 29)
    import struct
    nlen, xlen = struct.unpack("<HH", head[26:30])
    start = e["off"] + 30 + nlen + xlen
    raw = blob[start:start + e["csize"]]
    out = tmp_path / "abc.mha.deflate"
    out.write_bytes(raw)
    assert rh._crc_of_deflate(out) == e["crc"] == zlib.crc32(payload)
    assert zlib.decompress(raw, -15) == payload


def test_analyse_rules():
    env = h31.envelope(ENV30, 1.3)
    rows = []
    for i in range(200):                                   # 200 imágenes de 120 casos
        rim = 1.5 if i < 6 else (1.1 if i < 40 else 1.0)
        c = case(rim, group=f"c{i % 120}")
        if i >= 40:
            c["s_flip"] = 0.5                                 # roja en las dos guardias
        rows.append({**c, **h31.relight(c, env)})
    res = h31.analyse(rows)
    assert res["H31a"]["h31"]["n_green"] == 6 and res["H31a"]["h27"]["n_green"] == 40
    assert res["H31a"]["verdict"] == "apoyada"              # 3 %, IC por debajo del 8 %
    assert res["H31b"]["cociente"] == pytest.approx(6 / 40) and res["H31b"]["verdict"] == "apoyada"
    assert h31.analyse(rows[:100])["H31a"]["verdict"] == "no evaluable"
