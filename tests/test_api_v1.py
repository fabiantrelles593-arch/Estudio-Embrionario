"""API v1 (trabajos asíncronos sobre el motor real). Se llama a la aplicación WSGI en el propio proceso.

Si un trabajo diera un resultado distinto del que da ``weblab.execute`` con la misma entrada, si se pudiera pedir una
operación que no está en ``weblab.OPS``, si un archivo sin escala se midiera igual, o si la verificación del
certificado no detectara un cambio, estas pruebas fallarían.
"""
import base64
import io
import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geovida import weblab  # noqa: E402
from geovida_api.app import make_app  # noqa: E402
from geovida_api.v1 import JobManager  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return make_app(jobs=JobManager(workers=2))


def call(app, method, path, body=None, ctype="application/json"):
    raw = b"" if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "CONTENT_TYPE": ctype, "CONTENT_LENGTH": str(len(raw)),
           "wsgi.input": io.BytesIO(raw)}
    out = {}
    data = b"".join(app(env, lambda status, headers: out.update(status=int(status.split()[0]), headers=dict(headers))))
    return out["status"], (json.loads(data) if out["headers"]["Content-Type"].startswith("application/json") else data.decode())


def wait(app, jid, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st, job = call(app, "GET", f"/api/v1/jobs/{jid}")
        if job["estado"] not in ("en_cola", "ejecutando"):
            return job
        time.sleep(0.2)
    raise AssertionError("el trabajo no terminó")


def test_catalogue_lists_exactly_the_engine_operations(app):
    st, body = call(app, "GET", "/api/v1/engines")
    assert st == 200 and {o["op"] for lab in body["laboratorios"] for o in lab["operaciones"]} == set(weblab.OPS)
    st, alg = call(app, "GET", "/api/v1/algorithms")
    assert st == 200 and alg["resumen"]["modulos"] >= 90
    assert call(app, "GET", "/api/v1/studies")[1]["estudios"]


def test_a_job_returns_what_the_engine_returns(app):
    params = {"forma": "torus", "t": 1, "t_sobre_h": 6, "semilla": 1}
    st, job = call(app, "POST", "/api/v1/jobs", {"op": "3d.fantoma", "params": params})
    assert st == 202 and job["estado"] in ("en_cola", "ejecutando", "completado")
    job = wait(app, job["id"])
    assert job["estado"] == "completado" and job["duracion_s"] is not None
    st, res = call(app, "GET", f"/api/v1/jobs/{job['id']}/results")
    direct = weblab.execute("3d.fantoma", params)["record"]
    assert st == 200 and res["record"]["result"] == json.loads(json.dumps(direct["result"]))
    st, md = call(app, "GET", f"/api/v1/jobs/{job['id']}/report")
    assert st == 200 and res["record"]["input"]["sha256"] in md and "no es un dispositivo médico" in md.lower()


def test_uploaded_file_is_validated_and_never_given_a_made_up_scale(app):
    png, _ = weblab._case_bytes("png_elipse")
    b64 = base64.b64encode(png).decode()
    job = wait(app, call(app, "POST", "/api/v1/jobs", {"op": "2d.mascara", "params": {}, "archivo_base64": b64})[1]["id"])
    assert job["estado"] == "error" and job["estado_motor"] == "entrada_rechazada" and "escala" in job["error"]
    job = wait(app, call(app, "POST", "/api/v1/jobs", {"op": "2d.mascara", "params": {"pixel_mm": 0.1}, "archivo_base64": b64})[1]["id"])
    res = call(app, "GET", f"/api/v1/jobs/{job['id']}/results")[1]
    assert job["estado"] == "completado" and abs(res["record"]["result"]["eje_mayor_mm"] - 16.0) < 0.2


def test_only_engine_operations_and_json_are_accepted(app):
    assert call(app, "POST", "/api/v1/jobs", {"op": "os.system", "params": {"cmd": "dir"}})[0] == 422
    assert call(app, "POST", "/api/v1/jobs", {"op": "3d.fantoma", "params": "x"})[0] == 400
    assert call(app, "POST", "/api/v1/jobs", {"op": "2d.mascara", "archivo_base64": "%%%"})[0] == 400
    assert call(app, "POST", "/api/v1/jobs", b"op=3d.fantoma", ctype="application/x-www-form-urlencoded")[0] == 415
    assert call(app, "GET", "/api/v1/jobs/" + "0" * 32)[0] == 404
    assert call(app, "GET", "/api/v1/jobs/../../etc/passwd")[0] == 404
    assert call(app, "GET", "/api/v1/jobs")[0] == 405          # no hay listado de trabajos de otros clientes


def test_certificate_lookup_and_verification(app):
    job = wait(app, call(app, "POST", "/api/v1/jobs", {"op": "cert.fantoma", "params": {"forma": "ball", "t": 1, "t_sobre_h": 12, "semilla": 1}})[1]["id"])
    rec = call(app, "GET", f"/api/v1/jobs/{job['id']}/results")[1]["record"]
    st, got = call(app, "GET", f"/api/v1/certificates/{rec['certificado_id']}")
    assert st == 200 and got["record"]["certificado_id"] == rec["certificado_id"]
    v = call(app, "POST", "/api/v1/certificates/verify", {"record": rec})[1]
    assert v["certificado_id_coincide"] and v["resultado_identico"]
    rec["result"]["volume"]["value"] = 1.5
    v = call(app, "POST", "/api/v1/certificates/verify", {"record": rec})[1]
    assert not v["certificado_id_coincide"] and v["diferencias"]


def test_results_before_completion_are_refused_and_queued_jobs_can_be_cancelled():
    import threading
    gate = threading.Event()

    def slow(op, params, data, name):
        gate.wait(10)
        return weblab.execute(op, params, data, name)

    app = make_app(jobs=JobManager(workers=1, execute=slow))
    first = call(app, "POST", "/api/v1/jobs", {"op": "2d.fantoma", "params": {"forma": "ellipse", "t": 1, "t_sobre_h": 20, "semilla": 1}})[1]
    second = call(app, "POST", "/api/v1/jobs", {"op": "2d.fantoma", "params": {"forma": "ellipse", "t": 1, "t_sobre_h": 20, "semilla": 1}})[1]
    assert call(app, "GET", f"/api/v1/jobs/{first['id']}/results")[0] == 409
    assert call(app, "POST", f"/api/v1/jobs/{second['id']}/cancel")[1]["estado"] == "cancelado"
    gate.set()
    assert wait(app, first["id"])["estado"] == "completado"
    assert call(app, "GET", f"/api/v1/jobs/{second['id']}")[1]["estado"] == "cancelado"
