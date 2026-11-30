"""E3: comprobación del contenido imagen–máscara en MusMorph (docs/e3/PROTOCOLO_E3.md).

    python scripts/e3_contenido.py piloto          # 20 especímenes de data/external/musmorph/impc_e15_5
    python scripts/e3_contenido.py confirmatorio   # 60 de data/external/musmorph/impc_e15_5_confirm

Reanudable: cada espécimen se añade a ``results/e3/<conjunto>.jsonl`` al terminarlo. Al final imprime el resumen
frente a la referencia de P3 (``results/p3/memos*/memos_rigidity.json``). Solo lee datos locales; no escribe imágenes.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import contentcheck as cc  # noqa: E402

SETS = {"piloto": ("impc_e15_5", "memos"), "confirmatorio": ("impc_e15_5_confirm", "memos_confirm")}
CODE_SHA = "5ea2a28f71e0fb42da90a3f3757a6f059e99f4163fb6db54cf89ad15b8605e5a"   # PROTOCOLO_E3.md §2


def reference(sub: str) -> dict:
    d = json.loads((ROOT / "results" / "p3" / sub / "memos_rigidity.json").read_text(encoding="utf-8"))
    return {k: np.median([p["translation_vox"] for p in v["parts"]], axis=0).tolist() for k, v in d.items()}


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "piloto"
    folder, sub = SETS[name]
    sha = hashlib.sha256((ROOT / "src" / "geovida" / "contentcheck.py").read_bytes()).hexdigest()
    if sha != CODE_SHA:
        raise SystemExit(f"contentcheck.py cambió ({sha}); el protocolo fija {CODE_SHA}")
    out = ROOT / "results" / "e3" / f"{name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["specimen"] for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    data = ROOT / "data" / "external" / "musmorph" / folder
    for img in sorted(data.glob("*.mnc")):
        if img.stem.endswith("_Segs") or img.stem in done:
            continue
        seg = img.with_name(img.stem + "_Segs.mnc")
        t0 = time.time()
        r = cc.check_content(img, seg)
        r = {"specimen": img.stem, **r, "seconds": round(time.time() - t0, 1)}
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(img.stem, r["offset_vox"], r["offset_norm_vox"], r["flagged"], r["seconds"], flush=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
    ref = reference(sub)
    big = {k for k, v in ref.items() if np.linalg.norm(v) > 10}
    small = {k for k, v in ref.items() if np.linalg.norm(v) <= 4}
    flagged = {r["specimen"] for r in rows if r["flagged"]}
    summary = {"conjunto": name, "n": len(rows), "grandes": sorted(big), "grandes_marcados": sorted(big & flagged),
               "pequenos": len(small), "pequenos_marcados": sorted(small & flagged),
               "intermedios_marcados": sorted(flagged - big - small),
               "diferencia_por_eje_en_grandes": {r["specimen"]: [a - b for a, b in zip(r["offset_vox"], ref[r["specimen"]])]
                                                 for r in rows if r["specimen"] in big}}
    (out.with_suffix(".summary.json")).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
