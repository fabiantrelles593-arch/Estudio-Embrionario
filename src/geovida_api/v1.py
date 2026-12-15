"""API v1 de GEOVIDA: trabajos asíncronos sobre las operaciones reales del laboratorio (Mandato V11 §4).

Las mismas operaciones que el portal ejecuta en el navegador con Pyodide (``geovida.weblab.OPS``) se ejecutan aquí
con CPython, en un hilo de trabajo, sin ninguna matemática propia: ``weblab.execute`` llama a los módulos de
``geovida``. Sirve para un equipo local o una instalación institucional; hoy solo escucha en 127.0.0.1.

Rutas (todas JSON salvo el informe):
* ``GET  /api/v1/engines``                    laboratorios y sus operaciones;
* ``GET  /api/v1/labs``                       igual, agrupado por laboratorio;
* ``GET  /api/v1/algorithms``                 registro de algoritmos generado del código;
* ``GET  /api/v1/studies``                    registro de estudios del portal;
* ``POST /api/v1/jobs``                       ``{"op", "params", "archivo_base64"?, "archivo_nombre"?}`` → trabajo;
* ``GET  /api/v1/jobs/<id>``                  estado (en_cola, ejecutando, completado, cancelado, error);
* ``POST /api/v1/jobs/<id>/cancel``           cancela si aún no empezó (un cálculo en curso no se interrumpe);
* ``GET  /api/v1/jobs/<id>/results``          registro y vista del motor;
* ``GET  /api/v1/jobs/<id>/report``           informe en Markdown;
* ``GET  /api/v1/certificates/<GV-CERT-…>``   certificado emitido por un trabajo de esta sesión;
* ``POST /api/v1/certificates/verify``        ``{"record", "archivo_base64"?}`` → ``weblab.verify``.

Decisiones de seguridad:
* solo se ejecutan las operaciones de ``weblab.OPS``; no hay forma de pedir un script ni una ruta del sistema;
* el archivo llega en el cuerpo y se procesa en memoria: no se escribe en disco ni se registra;
* los identificadores de trabajo son aleatorios (``uuid4``) y no hay listado de trabajos, así que un cliente no ve
  los de otro;
* cuerpo máximo ``MAX_BODY``; como mucho ``MAX_JOBS`` trabajos en memoria (se descartan los terminados más antiguos).
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_BODY = 96 * 1024 * 1024        # 64 MiB de archivo en base64, más el JSON
MAX_JOBS = 200
LAB_NAMES = {"2d": "GEOVIDA 2D Lab", "3d": "GEOVIDA 3D Lab", "4d": "GEOVIDA 4D Lab", "5d": "GEOVIDA 5D Lab",
             "cert": "GEOVIDA Reliability Lab"}


class V1Error(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z"


def _decode(b64):
    if b64 in (None, ""):
        return None
    if not isinstance(b64, str):
        raise V1Error(400, "archivo_base64 debe ser texto")
    try:
        return base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        raise V1Error(400, "archivo_base64 no es base64 válido")


class JobManager:
    def __init__(self, workers: int = 2, execute=None):
        from geovida import weblab
        self.weblab = weblab
        self.execute = execute or weblab.execute
        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="geovida-job")
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()

    # -- catálogo -------------------------------------------------------------------------------------------
    def labs(self) -> list[dict]:
        out = {}
        for op, fn in self.weblab.OPS.items():
            lab = op.split(".")[0]
            out.setdefault(lab, {"id": lab, "nombre": LAB_NAMES.get(lab, lab), "operaciones": []})
            out[lab]["operaciones"].append({"op": op, "descripcion": (fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else "",
                                            "admite_archivo": op in ("2d.mascara", "2d.acuerdo", "3d.mascara", "3d.acuerdo", "cert.volumen", "5d.escala")})
        return list(out.values())

    # -- trabajos -------------------------------------------------------------------------------------------
    def submit(self, payload: dict) -> dict:
        op = payload.get("op")
        if op not in self.weblab.OPS:
            raise V1Error(422, f"operación desconocida: {op!r}; ver /api/v1/engines")
        params = payload.get("params") or {}
        if not isinstance(params, dict):
            raise V1Error(400, "params debe ser un objeto")
        data = _decode(payload.get("archivo_base64"))
        name = payload.get("archivo_nombre")
        if name is not None and (not isinstance(name, str) or len(name) > 200):
            raise V1Error(400, "archivo_nombre no válido")
        jid = uuid.uuid4().hex
        job = {"id": jid, "op": op, "laboratorio": op.split(".")[0], "estado": "en_cola", "creado": _now(),
               "inicio": None, "fin": None, "duracion_s": None, "mensajes": [], "error": None, "_res": None}
        with self.lock:
            self._trim()
            self.jobs[jid] = job

        def work():
            with self.lock:
                if job["estado"] == "cancelado":
                    return
                job["estado"], job["inicio"] = "ejecutando", _now()
            t0 = time.perf_counter()
            try:
                res = self.execute(op, params, data, name)      # nunca lanza: los errores vienen en el registro
                st = res["record"]["status"]
                job["_res"] = res
                job["mensajes"] = list(res["record"].get("errors") or [])
                job["estado"] = "completado" if st in ("ok", "abstiene", "rechazada") else "error"
                if job["estado"] == "error":
                    job["error"] = "; ".join(job["mensajes"]) or st
                job["estado_motor"] = st
            except Exception as e:  # noqa: BLE001
                job["estado"], job["error"] = "error", f"{type(e).__name__}"
            job["fin"], job["duracion_s"] = _now(), round(time.perf_counter() - t0, 3)

        job["_future"] = self.pool.submit(work)
        return self.public(job)

    def _trim(self):
        if len(self.jobs) < MAX_JOBS:
            return
        done = [j for j in self.jobs.values() if j["estado"] in ("completado", "cancelado", "error")]
        for j in sorted(done, key=lambda j: j["creado"])[: len(self.jobs) - MAX_JOBS + 1]:
            self.jobs.pop(j["id"], None)

    def get(self, jid: str) -> dict:
        job = self.jobs.get(jid)
        if job is None:
            raise V1Error(404, "trabajo desconocido")
        return job

    @staticmethod
    def public(job: dict) -> dict:
        out = {k: v for k, v in job.items() if not k.startswith("_")}
        out["enlaces"] = {"estado": f"/api/v1/jobs/{job['id']}", "resultados": f"/api/v1/jobs/{job['id']}/results",
                          "informe": f"/api/v1/jobs/{job['id']}/report"}
        return out

    def cancel(self, jid: str) -> dict:
        job = self.get(jid)
        with self.lock:
            if job["estado"] == "en_cola" and job["_future"].cancel():
                job["estado"], job["fin"] = "cancelado", _now()
            elif job["estado"] == "en_cola":
                job["estado"], job["fin"] = "cancelado", _now()
        if job["estado"] == "ejecutando":
            job["mensajes"].append("el cálculo ya había empezado; no se interrumpe")
        return self.public(job)

    def results(self, jid: str) -> dict:
        job = self.get(jid)
        if job["_res"] is None:
            raise V1Error(409, f"el trabajo está «{job['estado']}»: aún no hay resultados")
        return {"trabajo": self.public(job), **job["_res"]}

    def report(self, jid: str) -> str:
        res = self.results(jid)
        rec = res["record"]
        lines = [f"# Informe GEOVIDA · {rec['module']}", "", f"- Trabajo: {jid}", f"- Registro: {rec['id']}",
                 f"- Estado del motor: {rec['status']}", f"- Fecha: {rec.get('time', '')}",
                 f"- Entrada: SHA-256 {rec['input'].get('sha256', '—')}"]
        if rec.get("certificado_id"):
            lines.append(f"- Certificado: {rec['certificado_id']}")
        lines += ["", "## Parámetros", "", "```json", json.dumps(rec.get("params"), ensure_ascii=False, indent=1), "```",
                  "", "## Resultado", "", "```json", json.dumps(rec.get("result"), ensure_ascii=False, indent=1), "```",
                  "", "## Código (huella de blob de git por módulo)", ""]
        lines += [f"- `{k}`: {v}" for k, v in (rec.get("version") or {}).items()]
        lines += ["", "## Entorno", "", "```json", json.dumps(rec.get("entorno"), ensure_ascii=False, indent=1), "```", "",
                  "Investigación y educación. No es un dispositivo médico ni una medida diagnóstica."]
        if rec.get("errors"):
            lines += ["", "## Avisos", ""] + [f"- {e}" for e in rec["errors"]]
        return "\n".join(lines) + "\n"

    def certificate(self, cid: str) -> dict:
        for job in list(self.jobs.values()):
            rec = (job.get("_res") or {}).get("record") or {}
            if rec.get("certificado_id") == cid:
                return {"trabajo": job["id"], "record": rec}
        raise V1Error(404, "certificado no emitido en esta sesión de la API (verifíquelo con POST /api/v1/certificates/verify)")

    def verify(self, payload: dict) -> dict:
        rec = payload.get("record")
        if not isinstance(rec, dict):
            raise V1Error(400, "falta record (el JSON del registro)")
        return self.weblab.verify(rec, _decode(payload.get("archivo_base64")))


def handle(mgr: JobManager, method: str, path: str, read_json) -> tuple[int, object, str]:
    """Devuelve (estado HTTP, cuerpo, tipo). ``read_json()`` lee y valida el cuerpo de la petición."""
    if path in ("/api/v1/engines", "/api/v1/labs") and method == "GET":
        return 200, {"laboratorios": mgr.labs()}, "json"
    if path == "/api/v1/algorithms" and method == "GET":
        p = ROOT / "docs" / "software" / "REGISTRO_ALGORITMOS.json"
        return 200, json.loads(p.read_text(encoding="utf-8")), "json"
    if path == "/api/v1/studies" and method == "GET":
        return 200, json.loads((ROOT / "portal" / "estudios.json").read_text(encoding="utf-8")), "json"
    if path == "/api/v1/jobs":
        if method != "POST":
            raise V1Error(405, "use POST")
        return 202, mgr.submit(read_json()), "json"
    if path == "/api/v1/certificates/verify":
        if method != "POST":
            raise V1Error(405, "use POST")
        return 200, mgr.verify(read_json()), "json"
    m = re.fullmatch(r"/api/v1/certificates/(GV-CERT-[0-9a-f]{20})", path)
    if m and method == "GET":
        return 200, mgr.certificate(m.group(1)), "json"
    m = re.fullmatch(r"/api/v1/jobs/([0-9a-f]{32})(/cancel|/results|/report)?", path)
    if m:
        jid, sub = m.group(1), m.group(2)
        if sub == "/cancel":
            if method != "POST":
                raise V1Error(405, "use POST")
            return 200, mgr.cancel(jid), "json"
        if method != "GET":
            raise V1Error(405, "use GET")
        if sub == "/results":
            return 200, mgr.results(jid), "json"
        if sub == "/report":
            return 200, mgr.report(jid), "markdown"
        return 200, mgr.public(mgr.get(jid)), "json"
    raise V1Error(404, "ruta desconocida en /api/v1")
