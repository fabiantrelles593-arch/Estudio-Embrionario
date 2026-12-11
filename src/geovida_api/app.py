"""API HTTP del motor geovida, solo con la biblioteca estándar (WSGI). Sirve también el portal generado.

    python -m geovida_api.app [--port 8792]      # http://127.0.0.1:8792/  (portal)  y  /api/...  (motor)

Rutas:
* ``GET  /api/health``              estado y versión;
* ``GET  /api/capabilities``        operaciones disponibles, con módulo, función y estado de evidencia;
* ``GET  /api/demos``               muestras de demostración autorizadas presentes en esta máquina;
* ``POST /api/runs``                ``{"demo_id": ..., "operation": ...}``: ejecuta el motor y devuelve el registro;
* ``GET  /api/runs/<id>``           un registro de esta sesión;
* ``GET  /api/runs/<id>/report``    informe reproducible en Markdown;
* ``/api/v1/...``                    trabajos asíncronos sobre las operaciones del laboratorio web (ver ``geovida_api/v1.py``);
  esta versión sí admite un archivo, en base64 dentro del JSON, que se procesa en memoria y no se guarda.

Decisiones:
* **Sin carga de archivos.** Las entradas son identificadores de muestras con licencia que permite mostrarlas
  (HC18 y Qiu 2021, CC BY 4.0). Cualquier otro método o cuerpo se rechaza.
* El registro de cada ejecución es el de ``geovida.demo_runs.run`` y se añade a ``results/api/runs.jsonl``.
* Escucha solo en 127.0.0.1. Desplegarla en público exige alojamiento, HTTPS, límites y revisión
  (docs/portal/PUBLICACION_PUBLICA.md); no está hecho.
* Sin dependencias nuevas: FastAPI no está instalado y su instalación es una descarga que decide el autor. Las rutas
  y el contrato son los mismos que tendría una versión FastAPI.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:            # permite `python src/geovida_api/app.py` sin instalar el paquete
    sys.path.insert(0, str(ROOT / "src"))
SITE = ROOT / "portal" / "site_v2"
LOG = ROOT / "results" / "api" / "runs.jsonl"
HC_DIR = ROOT / "data" / "hc18" / "training_set"
HC_CSV = ROOT / "data" / "hc18" / "raw" / "training_set_pixel_size_and_HC.csv"
QIU = ROOT / "data" / "external" / "ieee_qiu2021" / "nii"
MAX_BODY = 4096
N_HC18 = 6

CAPABILITIES = [
    {"operation": "motor2d", "dataset": "HC18", "modulo": "geovida.demo_runs", "funcion": "run_2d_hc18",
     "usa": ["h27.measure_case", "h27.guard_indices", "h27.inside", "h27.light", "twod.measure_mask_2d"],
     "evidencia": "Evaluado con datos biológicos (H27, H28)", "prueba": "tests/test_demo_runs.py"},
    {"operation": "motor3d", "dataset": "Qiu 2021", "modulo": "geovida.demo_runs", "funcion": "run_3d_volume",
     "usa": ["realdata.load_pair", "calibcheck", "measure.measure_mask", "topology.betti_numbers"],
     "evidencia": "Contrastado con referencia independiente (P1/REF; implementaciones, no anatomía)", "prueba": "tests/test_demo_runs.py"},
    {"operation": "motor5d", "dataset": "Qiu 2021", "modulo": "geovida.demo_runs", "funcion": "run_scale",
     "usa": ["scaleaxis.block_mean", "measure.measure_mask"],
     "evidencia": "Validado con datos sintéticos (H10d); ejecución descriptiva con una máscara real", "prueba": "tests/test_demo_runs.py"},
]


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


class Engine:
    """Ejecuta operaciones del motor. ``executor`` se puede sustituir en las pruebas (no hacen falta datos)."""

    def __init__(self, executor=None):
        self.runs: dict[str, dict] = {}
        self._net = None
        self._lock = threading.Lock()
        self.executor = executor or self._execute

    # -- muestras ------------------------------------------------------------------------------------------
    def demos(self) -> list[dict]:
        out = []
        if HC_CSV.exists() and (ROOT / "results" / "h27" / "reparto.json").exists():
            from geovida import h27
            rep = json.loads((ROOT / "results" / "h27" / "reparto.json").read_text(encoding="utf-8"))
            rows = h27.read_csv(HC_CSV)
            test = sorted(r["filename"] for r in rows if rep["asignacion"][str(r["group"])] == "prueba")
            step = max(1, len(test) // N_HC18)
            for f in test[::step][:N_HC18]:
                out.append({"demo_id": "hc18:" + f.replace(".png", ""), "dataset": "HC18", "licencia": "CC BY 4.0",
                            "tipo": "Ecografía fetal 2D (cabeza)", "operaciones": ["motor2d"]})
        for split in ("nii_test", "nii_train"):
            base = QIU / split
            if not base.exists():
                continue
            for d in sorted(p for p in base.iterdir() if p.is_dir() and p.name.startswith("E")):
                bodies = sorted(d.glob("*_BODY_labels.nii"))
                if bodies:
                    out.append({"demo_id": f"qiu:{split}:{d.name}:{bodies[0].name.replace('_BODY_labels.nii', '')}",
                                "dataset": "Qiu 2021", "licencia": "CC BY 4.0", "estadio": d.name,
                                "tipo": "Ecografía 3D de embrión de ratón", "operaciones": ["motor3d", "motor5d"]})
        return out

    # -- ejecución -----------------------------------------------------------------------------------------
    def _net_and_frozen(self):
        from geovida import h27
        with self._lock:
            if self._net is None:
                torch = h27._torch()
                net = h27.UNet2D()
                net.load_state_dict(torch.load(str(ROOT / "results" / "h27" / "h27_net.pt"), map_location="cpu"))
                net.eval()
                self._net = net
        return self._net, json.loads((ROOT / "results" / "h27" / "h27_frozen.json").read_text(encoding="utf-8"))

    def _execute(self, demo: dict, operation: str) -> dict:
        from geovida import demo_runs, h11, h27
        kind, *rest = demo["demo_id"].split(":")
        if kind == "hc18":
            fn = rest[0] + ".png"
            meta = {r["filename"]: r for r in h27.read_csv(HC_CSV)}[fn]
            net, frozen = self._net_and_frozen()
            rec, _ = demo_runs.run_2d_hc18(HC_DIR / fn, HC_DIR / fn.replace(".png", "_Annotation.png"),
                                           meta["pixel_mm"], meta["hc_mm"], net, frozen)
            return rec
        split, stage, stem = rest
        img = QIU / split / stage / f"{stem}.nii"
        body = img.with_name(f"{stem}_BODY_labels.nii")
        rec, arts = demo_runs.run_3d_volume(img, body, declared_units=h11.QIU2021_UNITS, max_faces=2000,
                                            extra_input={"etapa": stage, "etapa_codigo": stage})
        if operation == "motor3d" or rec["status"] != "ok":
            return rec
        rec5, _ = demo_runs.run_scale(arts["mask"], arts["spacing"], {"archivo": rec["input"]["mascara"],
                                                                      "sha256": rec["input"]["sha256_mascara"], "origen": rec["id"],
                                                                      **demo_runs.QIU2021})
        return rec5

    def run(self, payload: dict) -> dict:
        demo_id, operation = payload.get("demo_id"), payload.get("operation")
        if not isinstance(demo_id, str) or not isinstance(operation, str):
            raise ApiError(400, "se esperan los campos de texto «demo_id» y «operation»")
        demo = next((d for d in self.demos() if d["demo_id"] == demo_id), None)
        if demo is None:
            raise ApiError(404, f"muestra desconocida o no disponible en esta máquina: {demo_id}")
        if operation not in demo["operaciones"]:
            raise ApiError(422, f"la operación {operation!r} no se aplica a {demo_id}; disponibles: {demo['operaciones']}")
        rec = self.executor(demo, operation)
        rec = {**rec, "api": {"demo_id": demo_id, "operation": operation}}
        self.runs[rec["id"]] = rec
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec


def report_markdown(rec: dict) -> str:
    """Informe reproducible de una ejecución: entrada, versión, parámetros, resultado, estado, errores y límites."""
    r = rec.get("result") or {}
    lines = [f"# Informe de ejecución `{rec['id']}`", "",
             f"- **Módulo:** {rec['module']} · **estado:** {rec['status']} · **inicio:** {rec['started']} · **duración:** {rec['elapsed_s']} s",
             f"- **Versión:** geovida {rec['version'].get('geovida')}; huellas de código: " +
             ", ".join(f"`{k}` {str(v)[:10]}" for k, v in rec["version"].items() if k != "geovida"),
             f"- **Entrada:** {rec['input'].get('archivo', '—')} (SHA-256 {str(rec['input'].get('sha256', '—'))[:16]}…), "
             f"{rec['input'].get('dataset', rec['input'].get('conjunto', ''))}, licencia {rec['input'].get('licencia', '—')}",
             f"- **Atribución:** {rec['input'].get('atribucion', '—')}", "", "## Parámetros", "",
             "```json", json.dumps(rec["params"], ensure_ascii=False, indent=1), "```", "", "## Resultado", "",
             "```json", json.dumps(r, ensure_ascii=False, indent=1)[:12000], "```", ""]
    if rec["errors"]:
        lines += ["## Errores", "", *[f"- {e.splitlines()[0]}" for e in rec["errors"]], ""]
    lines += ["## Alcance", "", "Ejecución de investigación metodológica sobre una muestra de demostración. La luz del "
              "certificado, si existe, habla de la fiabilidad de la medida, no de la salud de ningún embrión o feto. "
              "No es un resultado clínico.", ""]
    return "\n".join(lines)


def _json(start, status: int, obj) -> list[bytes]:
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    start(f"{status} {STATUS[status]}", [("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(body))),
                                         ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")])
    return [body]


STATUS = {200: "OK", 202: "Accepted", 409: "Conflict", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed", 413: "Payload Too Large",
          415: "Unsupported Media Type", 422: "Unprocessable Entity", 500: "Internal Server Error"}


def make_app(engine: Engine | None = None, site: Path = SITE, jobs=None):
    engine = engine or Engine()
    state = {"jobs": jobs}

    def app(environ, start):
        method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO", "/")
        try:
            if path.startswith("/api/v1/"):
                from geovida_api import v1
                if state["jobs"] is None:
                    state["jobs"] = v1.JobManager()

                def read_json():
                    if not environ.get("CONTENT_TYPE", "").startswith("application/json"):
                        raise ApiError(415, "solo se acepta application/json (el archivo va en base64 dentro del JSON)")
                    n = int(environ.get("CONTENT_LENGTH") or 0)
                    if n > v1.MAX_BODY:
                        raise ApiError(413, f"cuerpo mayor de {v1.MAX_BODY} bytes")
                    try:
                        obj = json.loads(environ["wsgi.input"].read(n) or b"{}")
                    except (ValueError, UnicodeDecodeError):
                        raise ApiError(400, "JSON no válido")
                    if not isinstance(obj, dict):
                        raise ApiError(400, "se esperaba un objeto JSON")
                    return obj
                try:
                    status, body, kind = v1.handle(state["jobs"], method, path, read_json)
                except v1.V1Error as e:
                    raise ApiError(e.status, e.message)
                if kind == "markdown":
                    raw = body.encode("utf-8")
                    start(f"{status} {STATUS[status]}", [("Content-Type", "text/markdown; charset=utf-8"), ("Content-Length", str(len(raw)))])
                    return [raw]
                return _json(start, status, body)
            if path == "/api/health" and method == "GET":
                from geovida import __version__
                return _json(start, 200, {"estado": "ok", "geovida": __version__, "carga_de_archivos": False})
            if path == "/api/capabilities" and method == "GET":
                return _json(start, 200, {"operaciones": CAPABILITIES})
            if path == "/api/demos" and method == "GET":
                return _json(start, 200, {"muestras": engine.demos()})
            if path == "/api/runs":
                if method != "POST":
                    raise ApiError(405, "use POST con JSON")
                if not environ.get("CONTENT_TYPE", "").startswith("application/json"):
                    raise ApiError(415, "solo se acepta application/json; no hay carga de archivos")
                n = int(environ.get("CONTENT_LENGTH") or 0)
                if n > MAX_BODY:
                    raise ApiError(413, f"cuerpo mayor de {MAX_BODY} bytes")
                try:
                    payload = json.loads(environ["wsgi.input"].read(n) or b"{}")
                except (ValueError, UnicodeDecodeError):
                    raise ApiError(400, "JSON no válido")
                if not isinstance(payload, dict):
                    raise ApiError(400, "se esperaba un objeto JSON")
                return _json(start, 200, engine.run(payload))
            m = re.fullmatch(r"/api/runs/([\w.\-]+)(/report)?", path)
            if m and method == "GET":
                rec = engine.runs.get(m.group(1))
                if rec is None:
                    raise ApiError(404, "ejecución desconocida en esta sesión")
                if m.group(2):
                    body = report_markdown(rec).encode("utf-8")
                    start("200 OK", [("Content-Type", "text/markdown; charset=utf-8"), ("Content-Length", str(len(body)))])
                    return [body]
                return _json(start, 200, rec)
            if path.startswith("/api/"):
                raise ApiError(404, "ruta desconocida")
            if method != "GET":
                raise ApiError(405, "método no permitido")
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            f = (site / rel).resolve()
            if site.resolve() not in f.parents and f != site.resolve() / "index.html" or not f.is_file():
                raise ApiError(404, "no encontrado")
            body = f.read_bytes()
            start("200 OK", [("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream"),
                             ("Content-Length", str(len(body)))])
            return [body]
        except ApiError as e:
            return _json(start, e.status, {"error": e.message})
        except Exception as e:  # noqa: BLE001 - error controlado, sin traza al cliente
            return _json(start, 500, {"error": f"error interno: {type(e).__name__}"})

    return app


def main(argv=None) -> int:
    from wsgiref.simple_server import make_server
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8792)
    a = ap.parse_args(argv)
    with make_server("127.0.0.1", a.port, make_app()) as srv:
        print(f"geovida_api en http://127.0.0.1:{a.port}/ (Ctrl+C para parar)", flush=True)
        srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
