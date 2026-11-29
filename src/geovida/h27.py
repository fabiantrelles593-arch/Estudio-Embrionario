"""H27: el protocolo de luz por caso en ecografía 2D humana (HC18). Partición, medida de la elipse y guardia.

Preregistro: ``docs/h27/PREREGISTRO_H27_BORRADOR.md``. Datos según ``docs/adr/ADR-006-datos-humanos-publicos.md``: las
imágenes viven en ``data/hc18/`` y nunca entran en el repositorio. Solo investigación metodológica.

Convenciones:
* grupo de exploración = número inicial del archivo (``010_HC.png`` y ``010_2HC.png`` → 10);
* HC = perímetro de la elipse por la aproximación de Ramanujan con **semiejes** (``cv2.fitEllipse`` devuelve ejes
  completos: hay que dividirlos entre 2; la v1.0 de ACOUSLIC-AI cometió ese error).
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

SEED = 20261130
FRACTIONS = {"ajuste": 0.6, "calibracion": 0.2, "prueba": 0.2}
TAU = 0.05
RING_MM = 5.0
_NAME = re.compile(r"^(\d{3})_(\d?)HC\.png$")


# ------------------------------------------------------------------ datos
def group_of(filename: str) -> int:
    m = _NAME.match(Path(filename).name)
    if not m:
        raise ValueError(f"nombre inesperado: {filename}")
    return int(m.group(1))


def read_csv(path) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"filename": r["filename"], "pixel_mm": float(r["pixel size(mm)"]),
                         "hc_mm": float(r["head circumference (mm)"]), "group": group_of(r["filename"])})
    return rows


def partition(rows: list[dict], seed: int = SEED) -> dict:
    """Reparto por grupo de exploración, estratificado por terciles de la HC de referencia del grupo (la de su primera
    imagen por orden de nombre). Devuelve ``{grupo: conjunto}``."""
    first = {}
    for r in sorted(rows, key=lambda r: r["filename"]):
        first.setdefault(r["group"], r["hc_mm"])
    groups = sorted(first)
    hc = np.array([first[g] for g in groups])
    cuts = np.quantile(hc, [1 / 3, 2 / 3])
    stratum = np.digitize(hc, cuts)
    rng = np.random.default_rng(seed)
    out = {}
    for s in range(3):
        members = [g for g, st in zip(groups, stratum) if st == s]
        members = [members[i] for i in rng.permutation(len(members))]
        n = len(members)
        n_fit, n_cal = round(n * FRACTIONS["ajuste"]), round(n * FRACTIONS["calibracion"])
        for i, g in enumerate(members):
            out[g] = "ajuste" if i < n_fit else ("calibracion" if i < n_fit + n_cal else "prueba")
    return out


# ------------------------------------------------------------------ elipse
def ramanujan(a: float, b: float) -> float:
    """Perímetro de una elipse de semiejes a y b (segunda aproximación de Ramanujan)."""
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def fit_ellipse(points_xy: np.ndarray) -> dict:
    """Elipse por mínimos cuadrados (OpenCV) a puntos (x, y) en píxeles; semiejes en píxeles."""
    import cv2
    pts = np.asarray(points_xy, dtype=np.float32).reshape(-1, 1, 2)
    if len(pts) < 5:
        raise ValueError("hacen falta al menos 5 puntos")
    (cx, cy), (d1, d2), ang = cv2.fitEllipse(pts)
    return {"cx": cx, "cy": cy, "a": d1 / 2.0, "b": d2 / 2.0, "angle": ang}


def hc_from_outline(outline: np.ndarray, pixel_mm: float) -> dict:
    """HC (mm) de una anotación de HC18: imagen con el contorno de la elipse dibujado (píxeles > 0)."""
    ys, xs = np.nonzero(outline > 0)
    e = fit_ellipse(np.column_stack([xs, ys]))
    return {**e, "hc_mm": ramanujan(e["a"], e["b"]) * pixel_mm}


def filled_from_outline(outline: np.ndarray) -> np.ndarray:
    return ndi.binary_fill_holes(outline > 0)


def hc_from_mask(mask: np.ndarray, pixel_mm: float) -> dict:
    """HC (mm) de una máscara rellena: elipse ajustada a su contorno (componente mayor, huecos rellenos)."""
    import cv2
    m = np.asarray(mask, bool)
    lab, n = ndi.label(m)
    if n == 0:
        raise ValueError("máscara vacía")
    sizes = ndi.sum(m, lab, range(1, n + 1))
    m = ndi.binary_fill_holes(lab == (1 + int(np.argmax(sizes))))
    cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=len).reshape(-1, 2)
    e = fit_ellipse(c)
    return {**e, "hc_mm": ramanujan(e["a"], e["b"]) * pixel_mm, "mask": m}


def ellipse_mask(shape, e: dict) -> np.ndarray:
    import cv2
    img = np.zeros(shape, np.uint8)
    cv2.ellipse(img, ((e["cx"], e["cy"]), (2 * e["a"], 2 * e["b"]), e["angle"]), 1, -1)
    return img.astype(bool)


def s_fit(mask: np.ndarray, e: dict) -> float:
    """1 − IoU entre la máscara y su elipse ajustada rellena."""
    em = ellipse_mask(mask.shape, e)
    inter = np.logical_and(mask, em).sum()
    union = np.logical_or(mask, em).sum()
    return float(1.0 - inter / union) if union else float("nan")


# ------------------------------------------------------------------ guardia
def guard_indices(gray: np.ndarray, mask: np.ndarray, pixel_mm: float) -> dict:
    """Índices de la guardia (§6 del preregistro). NaN si no se pueden calcular."""
    g = np.asarray(gray, float)
    m = np.asarray(mask, bool)
    ring_px = max(1, int(round(RING_MM / pixel_mm)))
    ring = ndi.binary_dilation(m, iterations=ring_px) & ~m
    fan = g > 5
    ring &= fan
    if m.sum() == 0 or ring.sum() < 10 or fan.sum() == 0:
        return {"pixel_mm": pixel_mm, "contrast_abs": float("nan"), "fan_mean": float("nan")}
    sd = g[ring].std()
    contrast = abs(g[m].mean() - g[ring].mean()) / sd if sd > 0 else float("nan")
    return {"pixel_mm": pixel_mm, "contrast_abs": float(contrast), "fan_mean": float(g[fan].mean())}


# ------------------------------------------------------------------ red (fijada en el preregistro final)
NET_W, NET_H = 256, 176          # entrada de la red: 800×540 reducido (múltiplos de 16 para 4 reducciones)
CHANNELS = 16
EPOCHS = 40
BATCH = 8
LR = 1e-3
THREADS = 4
FLIPS = ((False, False), (True, False), (False, True), (True, True))   # (horizontal, vertical)


def _torch():
    import torch
    torch.set_num_threads(THREADS)
    return torch


def normalize(gray: np.ndarray) -> np.ndarray:
    """Percentiles 1–99 → [0, 1], como en H19 (la ganancia cambia entre exploraciones)."""
    g = np.asarray(gray, np.float32)
    lo, hi = np.percentile(g, [1, 99])
    return np.clip((g - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)


def to_net(gray: np.ndarray) -> np.ndarray:
    import cv2
    return cv2.resize(normalize(gray), (NET_W, NET_H), interpolation=cv2.INTER_AREA)


def target_to_net(mask: np.ndarray) -> np.ndarray:
    import cv2
    return (cv2.resize(mask.astype(np.float32), (NET_W, NET_H), interpolation=cv2.INTER_AREA) >= 0.5).astype(np.float32)


def UNet2D(c: int = CHANNELS):
    torch = _torch()
    nn = torch.nn

    def block(i, o):
        return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.InstanceNorm2d(o), nn.LeakyReLU(0.1),
                             nn.Conv2d(o, o, 3, padding=1), nn.InstanceNorm2d(o), nn.LeakyReLU(0.1))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.e1, self.e2, self.e3, self.e4 = block(1, c), block(c, 2 * c), block(2 * c, 4 * c), block(4 * c, 8 * c)
            self.b = block(8 * c, 16 * c)
            self.u4, self.d4 = nn.ConvTranspose2d(16 * c, 8 * c, 2, 2), block(16 * c, 8 * c)
            self.u3, self.d3 = nn.ConvTranspose2d(8 * c, 4 * c, 2, 2), block(8 * c, 4 * c)
            self.u2, self.d2 = nn.ConvTranspose2d(4 * c, 2 * c, 2, 2), block(4 * c, 2 * c)
            self.u1, self.d1 = nn.ConvTranspose2d(2 * c, c, 2, 2), block(2 * c, c)
            self.out = nn.Conv2d(c, 1, 1)
            self.pool = nn.MaxPool2d(2)

        def forward(self, x):
            e1 = self.e1(x)
            e2 = self.e2(self.pool(e1))
            e3 = self.e3(self.pool(e2))
            e4 = self.e4(self.pool(e3))
            b = self.b(self.pool(e4))
            d4 = self.d4(torch.cat([self.u4(b), e4], 1))
            d3 = self.d3(torch.cat([self.u3(d4), e3], 1))
            d2 = self.d2(torch.cat([self.u2(d3), e2], 1))
            return self.out(self.d1(torch.cat([self.u1(d2), e1], 1)))

    return Net()


def _loss(logits, target):
    torch = _torch()
    bce = torch.nn.functional.binary_cross_entropy_with_logits(logits, target)
    p = torch.sigmoid(logits)
    dice = 1 - (2 * (p * target).sum() + 1) / (p.sum() + target.sum() + 1)
    return bce + dice


def train(samples, epochs: int = EPOCHS, seed: int = SEED, log=None):
    """Pares (entrada [H, W], objetivo [H, W]) ya a NET_H × NET_W. Volteo al azar en cada eje (p = 0,5), lotes de BATCH."""
    torch = _torch()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = UNet2D()
    opt = torch.optim.Adam(net.parameters(), LR)
    for ep in range(epochs):
        net.train()
        order = rng.permutation(len(samples))
        total = 0.0
        for s in range(0, len(order), BATCH):
            xs, ys = [], []
            for k in order[s:s + BATCH]:
                x, y = samples[k]
                if rng.random() < 0.5:
                    x, y = x[:, ::-1], y[:, ::-1]
                if rng.random() < 0.5:
                    x, y = x[::-1, :], y[::-1, :]
                xs.append(np.ascontiguousarray(x)); ys.append(np.ascontiguousarray(y))
            xt = torch.from_numpy(np.stack(xs))[:, None]
            yt = torch.from_numpy(np.stack(ys))[:, None]
            opt.zero_grad()
            loss = _loss(net(xt), yt)
            loss.backward()
            opt.step()
            total += float(loss.detach()) * len(xs)
        if log:
            log(ep, total / len(samples))
    return net


def predict_flips(net, gray: np.ndarray) -> list[np.ndarray]:
    """Probabilidad en la rejilla original para cada volteo de FLIPS (deshecho el volteo)."""
    import cv2
    torch = _torch()
    x = to_net(gray)
    batch = []
    for h, v in FLIPS:
        a = x[:, ::-1] if h else x
        a = a[::-1, :] if v else a
        batch.append(np.ascontiguousarray(a))
    net.eval()
    with torch.no_grad():
        p = torch.sigmoid(net(torch.from_numpy(np.stack(batch))[:, None]))[:, 0].numpy()
    out = []
    H, W = gray.shape
    for (h, v), q in zip(FLIPS, p):
        q = q[:, ::-1] if h else q
        q = q[::-1, :] if v else q
        out.append(cv2.resize(np.ascontiguousarray(q), (W, H), interpolation=cv2.INTER_LINEAR))
    return out


def measure_case(net, gray: np.ndarray, pixel_mm: float) -> dict:
    """HC, señales y máscara de un caso. La HC del caso es la de la entrada sin voltear (primera de FLIPS)."""
    probs = predict_flips(net, gray)
    hcs, base = [], None
    for i, p in enumerate(probs):
        m = p >= 0.5
        if not m.any():
            hcs.append(float("nan"))
            continue
        r = hc_from_mask(m, pixel_mm)
        hcs.append(r["hc_mm"])
        if i == 0:
            base = r
    if base is None or any(h != h for h in hcs):
        return {"hc_mm": base["hc_mm"] if base else float("nan"), "s_flip": float("nan"), "s_fit": float("nan"),
                "mask": base["mask"] if base else None, "hc_flips": hcs}
    s_flip = (max(hcs) - min(hcs)) / float(np.median(hcs))
    return {"hc_mm": base["hc_mm"], "s_flip": float(s_flip), "s_fit": s_fit(base["mask"], base), "mask": base["mask"],
            "hc_flips": hcs}


def light(s_flip: float, s_fit_v: float, in_domain: bool, tau: float = TAU) -> str:
    """Regla del §5 del preregistro (derivada de τ). Un valor no calculable nunca da verde."""
    if s_flip != s_flip or s_fit_v != s_fit_v:
        return "roja"
    if s_flip > 2 * tau or s_fit_v > 3 * tau:
        return "roja"
    if in_domain and s_flip <= tau / 2 and s_fit_v <= tau:
        return "verde"
    return "amarilla"


# ------------------------------------------------------------------ análisis (§7–§8 del preregistro)
GUARD_KEYS = ("pixel_mm", "contrast_abs", "fan_mean")
MIN_GREEN_CAL, MAX_FAIL_CAL = 10, 0.10            # puerta C
MIN_GREEN, MIN_GROUPS_GREEN, MAX_FAIL = 20, 15, 0.10
SEP_MIN_EACH, SEP_MIN_FAIL_TOTAL, SEP_NO_MAX = 5, 10, 0.05   # S-1 del manuscrito
N_BOOT = 2000


def fails(rel_err) -> np.ndarray:
    """Fallo: |error relativo| > τ. Un error no calculable cuenta como fallo (conservador)."""
    e = np.abs(np.asarray(rel_err, float))
    return ~(e <= TAU)


def fit_envelope(rows: list[dict]) -> dict:
    """Percentiles 1–99 % de cada índice de la guardia (solo valores finitos)."""
    env = {}
    for k in GUARD_KEYS:
        v = np.array([r[k] for r in rows], float)
        v = v[np.isfinite(v)]
        env[k] = [float(np.percentile(v, 1)), float(np.percentile(v, 99))]
    return env


def inside(indices: dict, env: dict) -> bool:
    """Dentro del dominio si los tres índices son finitos y caen en la envolvente."""
    for k in GUARD_KEYS:
        v = indices.get(k)
        if v is None or not np.isfinite(v) or not (env[k][0] <= v <= env[k][1]):
            return False
    return True


def gate_c(cases: list[dict]) -> dict:
    g = [c for c in cases if c["light"] == "verde"]
    fail = float(fails([c["rel_err"] for c in g]).mean()) if g else float("nan")
    return {"n_green": len(g), "fail": fail,
            "passed": bool(len(g) >= MIN_GREEN_CAL and fail == fail and fail <= MAX_FAIL_CAL)}


def _boot_groups(cases, stat, n_boot: int, seed: int):
    rng = np.random.default_rng(seed)
    by = {}
    for c in cases:
        by.setdefault(c["group"], []).append(c)
    keys = list(by)
    vals = []
    for _ in range(n_boot):
        s = [c for k in rng.choice(len(keys), len(keys)) for c in by[keys[k]]]
        v = stat(s)
        if v == v:
            vals.append(v)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else [float("nan")] * 2


def green_failure(cases: list[dict], n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """H27b: fracción de verdes con |error| > τ; IC por grupo de exploración."""
    g = [c for c in cases if c["light"] == "verde"]
    out = {"n_green": len(g), "n_groups_green": len({c["group"] for c in g})}
    if out["n_green"] < MIN_GREEN or out["n_groups_green"] < MIN_GROUPS_GREEN:
        return {**out, "estimate": None, "ci": None, "verdict": "no evaluable"}
    est = float(fails([c["rel_err"] for c in g]).mean())
    ci = _boot_groups(g, lambda s: float(fails([c["rel_err"] for c in s]).mean()) if s else float("nan"), n_boot, seed)
    verdict = "apoyada" if est <= MAX_FAIL else ("no apoyada" if ci[0] > MAX_FAIL else "no concluyente")
    return {**out, "estimate": est, "ci": ci, "verdict": verdict}


def separation(cases: list[dict], n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """H27d con S-1: ≥ 5 verdes, ≥ 5 no verdes, ≥ 10 fallos en total y ≥ 1 en cada grupo; IC por exploración."""
    b = fails([c["rel_err"] for c in cases])
    g = np.array([c["light"] == "verde" for c in cases])
    out = {"n_green": int(g.sum()), "n_not_green": int((~g).sum()), "n_fail": int(b.sum()),
           "fail_green": int(b[g].sum()), "fail_not_green": int(b[~g].sum())}
    if (out["n_green"] < SEP_MIN_EACH or out["n_not_green"] < SEP_MIN_EACH or out["n_fail"] < SEP_MIN_FAIL_TOTAL
            or out["fail_green"] < 1 or out["fail_not_green"] < 1):
        return {**out, "difference": None, "ci": None, "verdict": "no evaluable"}

    def diff(s):
        bb = fails([c["rel_err"] for c in s])
        gg = np.array([c["light"] == "verde" for c in s])
        return float(bb[~gg].mean() - bb[gg].mean()) if gg.any() and (~gg).any() else float("nan")

    d = diff(cases)
    ci = _boot_groups(cases, diff, n_boot, seed)
    verdict = "separa" if ci[0] > 0 else ("no separa" if ci[1] <= SEP_NO_MAX else "no concluyente")
    return {**out, "difference": d, "ci": ci, "verdict": verdict}
