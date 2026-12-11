"""Servidor local de un sitio estático que aplica su archivo ``_headers`` como Netlify.

Sirve para probar en local las cabeceras de seguridad (CSP incluida) antes de publicar. Admite el subconjunto del
formato que genera scripts/portal_multipage.py: una ruta exacta o una ruta que termina en ``/*`` en una línea, y
debajo líneas sangradas ``Nombre: valor``. Si varias reglas coinciden, se envían todas, como hace Netlify.
Solo escucha en 127.0.0.1.

Uso: python scripts/serve_headers.py portal/site_multi --port 8795
"""
from __future__ import annotations

import argparse
import functools
import http.server
from pathlib import Path


def parse_headers(text: str) -> list[tuple[str, list[tuple[str, str]]]]:
    rules: list[tuple[str, list[tuple[str, str]]]] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            rules.append((line.strip(), []))
        elif rules:
            name, _, value = line.strip().partition(":")
            rules[-1][1].append((name.strip(), value.strip()))
    return rules


def matching(rules, path: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for pattern, hdrs in rules:
        if pattern == path or (pattern.endswith("/*") and path.startswith(pattern[:-1])):
            out += hdrs
    return out


class Handler(http.server.SimpleHTTPRequestHandler):
    rules: list = []

    def end_headers(self):
        for name, value in matching(self.rules, self.path.split("?", 1)[0].split("#", 1)[0]):
            self.send_header(name, value)
        super().end_headers()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site", type=Path)
    ap.add_argument("--port", type=int, default=8795)
    a = ap.parse_args()
    hf = a.site / "_headers"
    Handler.rules = parse_headers(hf.read_text(encoding="utf-8")) if hf.exists() else []
    Handler.extensions_map = {**Handler.extensions_map, ".js": "text/javascript", ".wasm": "application/wasm"}
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Handler, directory=str(a.site)))
    print(f"http://127.0.0.1:{a.port}/ ({len(Handler.rules)} reglas de {hf})", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
