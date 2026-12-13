"""Fase 7 (validación): reproduce un estudio cerrado desde sus archivos originales y lo compara con su resultado guardado.

    python scripts/fase7_reproducir.py --data <carpeta con data/external>

Hoy reproduce H36 (docs/h36/PREREGISTRO_H36_BORRADOR.md): lee las 15 hojas de metadatos de SLICE-2, comprueba su md5
contra Zenodo, recalcula σ_s, el intervalo bootstrap (misma semilla del módulo) y el veredicto con ``geovida.h36``, y
compara cada número con ``results/h36/results.json``. No escribe en ``results/h36``: la medida preregistrada es única y
``run_h36.py measure`` se niega a repetirla. Escribe solo ``results/validacion/reproduccion_h36.json``.

Si falta una hoja o su md5 no coincide, lo dice y no compara: no se reproduce un estudio con entradas distintas.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geovida import h36  # noqa: E402
from geovida.provenance import git_state  # noqa: E402

OUT = ROOT / "results" / "validacion"


def _md5(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        key = f"{pre}{k}"
        if isinstance(v, dict):
            out.update(_flat(v, key + "."))
        else:
            out[key] = v
    return out


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and math.isclose(a, b, rel_tol=0, abs_tol=1e-12)
    return a == b


def reproduce_h36(data: Path) -> dict:
    raw = data / "external" / "slice2"
    files, bad = {}, []
    for ds, want in sorted(h36.ZENODO_MD5.items()):
        p = raw / h36.file_name(ds)
        got = _md5(p) if p.exists() else None
        files[ds] = {"md5": got, "coincide_con_zenodo": got == want}
        if got != want:
            bad.append(ds)
    rep = {"estudio": "H36", "guardado": "results/h36/results.json", "entradas": files}
    if bad:
        rep.update(estado="no_reproducible", motivo=f"hojas ausentes o con otro md5: {bad}")
        return rep
    rows = [h36.embryo_row(ds, h36.read_metadata(raw / h36.file_name(ds))) for ds in sorted(h36.ZENODO_MD5)]
    point = h36.sigma_s(rows)
    ci = h36.bootstrap(rows)
    verdict = h36.verdict(ci["lo"], ci["hi"]) if ci["undefined_ok"] and "lo" in ci else "no evaluable"
    now = {"evaluable": True, "n_embryos": len(rows), "point": point, "ci95": ci, "verdict": verdict}
    stored = json.loads((ROOT / "results" / "h36" / "results.json").read_text(encoding="utf-8"))
    a, b = _flat(stored), _flat(json.loads(json.dumps(now)))
    diffs = [{"campo": k, "guardado": a.get(k), "reproducido": b.get(k)}
             for k in sorted(set(a) | set(b)) if not _same(a.get(k), b.get(k))]
    rep.update(estado="reproducido" if not diffs else "difiere", campos_comparados=len(set(a) | set(b)),
               diferencias=diffs, veredicto_guardado=stored["verdict"], veredicto_reproducido=verdict)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=ROOT / "data", help="carpeta que contiene external/slice2")
    a = ap.parse_args(argv)
    rep = reproduce_h36(a.data)
    rep["codigo"] = git_state(ROOT)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reproduccion_h36.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"H36: {rep['estado']}" + (f" · {rep.get('campos_comparados')} campos, {len(rep.get('diferencias', []))} "
                                     f"diferencias · veredicto {rep.get('veredicto_reproducido')!r}"
                                     if "campos_comparados" in rep else f" · {rep.get('motivo')}"))
    return 0 if rep["estado"] == "reproducido" else 1


if __name__ == "__main__":
    sys.exit(main())
