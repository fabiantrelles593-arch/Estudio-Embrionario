"""Perfil morfo-topológico (geovida.profile): fiabilidad por regla fija, derivados solo con medidas fiables y
comparación solo dentro de la especie y por estructura homóloga del catálogo."""
import math

import pytest

from geovida import profile


def scale(dv=0.01, ds=0.02, betti_same=True, vol=10.0, area=20.0):
    return {"niveles": [{"k": 1, "volumen_mm3": vol, "superficie_mm2": area, "betti_26_6": [1, 0, 0]},
                        {"k": 2, "deriva_volumen": dv, "deriva_superficie": ds, "betti_igual_nativo": betti_same}]}


QC_OK = {"estable_en_adyacencia": True}


def test_reliability_follows_tau_over_two():
    f = profile.structure_features(QC_OK, scale(dv=0.049, ds=0.051), tau=0.10)
    assert f["volumen_mm3"]["fiable"] and not f["superficie_mm2"]["fiable"]
    assert "τ/2" in f["superficie_mm2"]["motivo"]
    assert not profile.structure_features(QC_OK, scale(dv=0.049), tau=0.05)["volumen_mm3"]["fiable"]


def test_topology_needs_both_adjacency_and_scale_stability():
    assert profile.structure_features(QC_OK, scale())["betti_26_6"]["fiable"]
    f = profile.structure_features({"estable_en_adyacencia": False}, scale(betti_same=False))
    assert not f["betti_26_6"]["fiable"] and "adyacencia" in f["betti_26_6"]["motivo"] and "engrosar" in f["betti_26_6"]["motivo"]


def test_lost_object_is_not_reliable():
    f = profile.structure_features(QC_OK, scale(dv=float("nan")))
    assert not f["volumen_mm3"]["fiable"] and f["volumen_mm3"]["motivo"] == "objeto perdido al engrosar"


def test_ratio_only_when_both_volumes_reliable():
    good = profile.build_profile("SP-1", "Mus musculus", "E12", {
        "organismo": {"maskqc": QC_OK, "escala": scale(vol=80.0)},
        "ventriculos_cerebrales": {"maskqc": QC_OK, "escala": scale(vol=4.0)}})
    r = good["derivados"]["volumen_ventriculos_cerebrales_entre_organismo"]
    assert r["fiable"] and r["valor"] == pytest.approx(0.05)
    bad = profile.build_profile("SP-2", "Mus musculus", "E12", {
        "organismo": {"maskqc": QC_OK, "escala": scale(vol=80.0)},
        "ventriculos_cerebrales": {"maskqc": QC_OK, "escala": scale(vol=4.0, dv=0.2)}})
    assert bad["derivados"]["volumen_ventriculos_cerebrales_entre_organismo"]["valor"] is None
    assert 0 < bad["fraccion_fiable"] < 1


def test_unknown_structure_is_rejected():
    with pytest.raises(ValueError, match="catálogo"):
        profile.build_profile("SP", "Mus musculus", "E12", {"cola_magica": {"maskqc": QC_OK, "escala": scale()}})


def test_comparison_requires_same_species_and_reliable_shared_measures():
    a = profile.build_profile("A", "Mus musculus", "E11", {"organismo": {"maskqc": QC_OK, "escala": scale(vol=40.0)}})
    b = profile.build_profile("B", "Mus musculus", "E13", {"organismo": {"maskqc": {"estable_en_adyacencia": False}, "escala": scale(vol=130.0)}})
    c = profile.comparable(a, b)
    assert c["organismo.volumen_mm3"] == (40.0, 130.0) and "organismo.betti_26_6" not in c
    z = profile.build_profile("Z", "Danio rerio", "faringula", {"organismo": {"maskqc": QC_OK, "escala": scale()}})
    with pytest.raises(ValueError, match="especies distintas"):
        profile.comparable(a, z)


def test_propagated_labels_never_have_reliable_topology():
    """Atlas propagado por registro: la topología es del atlas; el volumen sigue la regla de escala."""
    f = profile.structure_features(QC_OK, scale(), label_origin="propagada_por_registro")
    assert not f["betti_26_6"]["fiable"] and "heredada del atlas" in f["betti_26_6"]["motivo"]
    assert f["volumen_mm3"]["fiable"]
    with pytest.raises(ValueError, match="origen"):
        profile.structure_features(QC_OK, scale(), label_origin="inventado")


def test_comparison_refuses_different_modality_or_label_origin():
    st = {"higado": {"maskqc": QC_OK, "escala": scale()}}
    us = profile.build_profile("U", "Mus musculus", "E14", st, ratios=(), modality="ecografia_3d")
    ct = profile.build_profile("C", "Mus musculus", "E15.5", st, ratios=(), modality="microtc_yodo")
    with pytest.raises(ValueError, match="modalidades"):
        profile.comparable(us, ct)
    man = profile.build_profile("M", "Mus musculus", "E15.5", st, ratios=(), modality="microtc_yodo")
    prop = profile.build_profile("P", "Mus musculus", "E15.5", st, ratios=(), modality="microtc_yodo",
                                 label_origin="propagada_por_registro")
    with pytest.raises(ValueError, match="orígenes"):
        profile.comparable(man, prop)
    old = {k: v for k, v in man.items() if k not in ("modalidad", "origen_etiquetas")}
    with pytest.raises(ValueError, match="modalidades"):          # sin campo = «desconocida»: no se mezcla
        profile.comparable(old, man)