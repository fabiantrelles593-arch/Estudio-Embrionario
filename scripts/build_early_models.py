"""Modelos 3D conceptuales de la primera semana del desarrollo humano (estadios de Carnegie 1 a 3).

**Son modelos procedimentales, no reconstrucciones de datos.** Para estos estadios no se encontró ningún modelo 3D
con licencia abierta (los de NIH 3D empiezan en el estadio 12). En la primera semana el embrión es, en buena
aproximación, un conjunto de esferas: cigoto, blastómeros, mórula y blastocisto. Por eso se puede dibujar con
primitivas geométricas sin inventar anatomía, siempre que se rotule como ilustración conceptual.

Qué se fija y de dónde sale:
* el rasgo de cada estadio y el tamaño (0,1 a 0,2 mm) son los de la tabla de Carnegie de ``geovida.atlas``;
* el número de células de cada paso (2, 4, 8, 16) es el de la segmentación por divisiones sucesivas;
* las posiciones de las células, el grosor de la zona pelúcida y el tamaño de los pronúcleos son **esquemáticos**:
  no se midieron en ningún embrión y no deben usarse como medida.

Uso: python scripts/build_early_models.py   (escribe portal/models/early_conceptual.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "portal" / "models" / "early_conceptual.json"

# paleta: índice → (nombre de la estructura, color rgb base)
PALETTE = [("Zona pelúcida (corte)", [196, 204, 214]), ("Citoplasma y blastómeros", [64, 190, 180]),
           ("Pronúcleos", [150, 120, 230]), ("Cuerpos polares", [230, 180, 90]),
           ("Trofoblasto (corte)", [80, 160, 220]), ("Masa celular interna", [235, 150, 70])]


def icosphere(level: int):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(level):
        cache, nf = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = v[a] + v[b]
                v.append(m / np.linalg.norm(m))
                cache[k] = len(v) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(v), np.array(f)


class Model:
    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def sphere(self, center, r, color, level=2, cut=False, squash=(1, 1, 1)):
        """Esfera; ``cut`` quita el casquete que mira a la cámara en la vista inicial (z < -0,25 r) para ver el interior."""
        vv, ff = icosphere(level)
        vv = vv * r * np.array(squash) + np.array(center)
        if cut:
            cen = vv[ff].mean(axis=1) - np.array(center)
            ff = ff[cen[:, 2] > -0.25 * r]
        base = sum(len(x) for x in self.v)
        self.v.append(vv)
        self.f.append(ff + base)
        self.c += [color] * len(ff)
        return self

    def payload(self):
        v = np.concatenate(self.v)
        return {"v": np.round(v, 4).ravel().tolist(), "f": np.concatenate(self.f).ravel().astype(int).tolist(), "c": self.c}


def fib(n, radius):
    i = np.arange(n) + .5
    phi, th = np.arccos(1 - 2 * i / n), np.pi * (1 + 5 ** .5) * i
    return np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)] * radius


def zona(m):
    return m.sphere((0, 0, 0), 1.0, 0, level=3, cut=True)


def build() -> dict:
    from geovida.atlas import CARNEGIE, SOURCE
    st = {s.number: s for s in CARNEGIE}
    models = []

    m = zona(Model()).sphere((0, 0, 0), .80, 1, level=3, cut=True)
    m.sphere((-.17, .05, -.05), .17, 2).sphere((.17, -.03, -.05), .15, 2)     # pronúcleos (esquemáticos)
    m.sphere((0, .86, -.1), .07, 3, level=1).sphere((.08, .84, -.05), .06, 3, level=1)   # cuerpos polares
    models.append({"id": "cigoto", "stage": 1, "titulo": "Cigoto", "celulas": 1, **m.payload()})

    for n, pos, r in [(2, [(-.38, 0, 0), (.38, 0, 0)], .46),
                      (4, [(-.33, .2, -.2), (.33, .2, -.2), (0, -.3, -.25), (0, .05, .38)], .38),
                      (8, [(x, y, z) for x in (-.27, .27) for y in (-.27, .27) for z in (-.27, .27)], .32)]:
        m = zona(Model())
        for p in pos:
            m.sphere(p, r, 1, level=2)
        models.append({"id": f"{n}-celulas", "stage": 2, "titulo": f"Segmentación: {n} blastómeros", "celulas": n, **m.payload()})

    m = zona(Model())
    for p in fib(16, .5):
        m.sphere(p, .27, 1, level=1)
    models.append({"id": "morula", "stage": 2, "titulo": "Mórula (unas 16 células, compactada)", "celulas": 16, **m.payload()})

    m = Model().sphere((0, 0, 0), 1.0, 4, level=3, cut=True)
    m.sphere((0, 0, 0), .9, 4, level=3, cut=True)                              # pared fina del trofoblasto
    for p in fib(14, .22):
        m.sphere(np.array(p) + np.array([0, .6, 0]), .16, 5, level=1)          # masa celular interna en un polo
    models.append({"id": "blastocisto", "stage": 3, "titulo": "Blastocisto libre (sin zona pelúcida)", "celulas": None, **m.payload()})

    for mod in models:
        s = st.get(mod["stage"])
        mod["rasgo_atlas"] = s.features
        mod["dias"] = f"{s.age_days_lo}–{s.age_days_hi}" if s.age_days_lo != s.age_days_hi else str(s.age_days_lo)
        mod["tamano_mm"] = f"{s.length_mm_lo}–{s.length_mm_hi}"
    return {"_fuente": "Generado por scripts/build_early_models.py: modelo conceptual procedimental, no datos.",
            "tipo": "Modelo conceptual procedimental", "fuente_atlas": SOURCE, "paleta": PALETTE, "models": models,
            "escala": "Diámetro real de 0,1 a 0,2 mm según la tabla de Carnegie del atlas; el modelo no tiene unidades.",
            "esquematico": ["posición de las células", "grosor de la zona pelúcida", "tamaño de pronúcleos y cuerpos polares",
                            "número de células de la masa celular interna"]}


def main() -> int:
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(OUT, OUT.stat().st_size, "bytes;", ", ".join(f"{m['id']} {len(m['c'])} caras" for m in data["models"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
