"""API local (geovida_api.app): rutas, validación de entradas, sin carga de archivos, errores controlados e informe."""
import io
import json

import pytest

from geovida_api import app as api

DEMO = {"demo_id": "hc18:999_HC", "dataset": "HC18", "licencia": "CC BY 4.0", "operaciones": ["motor2d"]}


class FakeEngine(api.Engine):
    def demos(self):
        return [DEMO]


def fake_exec(demo, operation):
    from geovida import demo_runs
    rec, _ = demo_runs.run("motor2d.hc18", {"archivo": "999_HC.png", "sha256": "0" * 64, "licencia": "CC BY 4.0",
                                           "atribucion": "prueba", "dataset": "HC18"}, {"tau": 0.05}, ("h27",),
                           lambda: ({"hc_mm": 170.0, "luz": "verde"}, {}))
    return rec


def call(app, method, path, body=None, ctype="application/json"):
    raw = json.dumps(body).encode() if isinstance(body, (dict, list)) else (body or b"")
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "CONTENT_TYPE": ctype, "CONTENT_LENGTH": str(len(raw)),
           "wsgi.input": io.BytesIO(raw)}
    out = {}
    chunks = app(env, lambda s, h: out.update(status=int(s.split()[0]), headers=dict(h)))
    data = b"".join(chunks)
    ct = out["headers"].get("Content-Type", "")
    return out["status"], (json.loads(data) if ct.startswith("application/json") else data.decode("utf-8", "replace"))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "LOG", tmp_path / "runs.jsonl")
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<title>GEOVIDA</title>", encoding="utf-8")
    return api.make_app(FakeEngine(executor=fake_exec), site=site)


def test_health_and_no_uploads(app):
    s, b = call(app, "GET", "/api/health")
    assert s == 200 and b["estado"] == "ok" and b["carga_de_archivos"] is False and b["geovida"]


def test_capabilities_name_real_functions():
    from geovida import demo_runs
    for c in api.CAPABILITIES:
        assert hasattr(demo_runs, c["funcion"]) and c["evidencia"] and c["prueba"]


def test_run_returns_traceable_record_and_logs_it(app, tmp_path):
    s, rec = call(app, "POST", "/api/runs", {"demo_id": "hc18:999_HC", "operation": "motor2d"})
    assert s == 200 and rec["status"] == "ok" and rec["api"]["demo_id"] == "hc18:999_HC"
    assert json.loads((tmp_path / "runs.jsonl").read_text(encoding="utf-8").splitlines()[0])["id"] == rec["id"]
    s, again = call(app, "GET", f"/api/runs/{rec['id']}")
    assert s == 200 and again["id"] == rec["id"]
    s, md = call(app, "GET", f"/api/runs/{rec['id']}/report")
    assert s == 200 and "Informe de ejecución" in md and "no de la salud" in md and "licencia CC BY 4.0" in md


@pytest.mark.parametrize("body,ctype,status", [
    ({"demo_id": "hc18:nope", "operation": "motor2d"}, "application/json", 404),
    ({"demo_id": "hc18:999_HC", "operation": "motor3d"}, "application/json", 422),
    ({"demo_id": 3}, "application/json", 400),
    (b"{no json", "application/json", 400),
    (b"--x\r\nfile", "multipart/form-data; boundary=x", 415),
    ([1, 2], "application/json", 400),
])
def test_invalid_requests_are_rejected_with_clear_errors(app, body, ctype, status):
    s, b = call(app, "POST", "/api/runs", body, ctype)
    assert s == status and b["error"]


def test_oversize_body_is_rejected(app):
    s, b = call(app, "POST", "/api/runs", b"x" * (api.MAX_BODY + 1))
    assert s == 413


def test_wrong_method_unknown_routes_and_path_traversal(app):
    assert call(app, "GET", "/api/runs")[0] == 405
    assert call(app, "GET", "/api/nada")[0] == 404
    assert call(app, "GET", "/api/runs/inexistente")[0] == 404
    assert call(app, "GET", "/../../pyproject.toml")[0] == 404
    assert call(app, "DELETE", "/")[0] == 405


def test_serves_the_portal(app):
    s, html = call(app, "GET", "/")
    assert s == 200 and "<title>GEOVIDA</title>" in html


def test_internal_errors_do_not_leak_tracebacks(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "LOG", tmp_path / "r.jsonl")

    def boom(demo, op):
        raise RuntimeError("detalle interno /ruta/secreta")
    a = api.make_app(FakeEngine(executor=boom), site=tmp_path)
    s, b = call(a, "POST", "/api/runs", {"demo_id": "hc18:999_HC", "operation": "motor2d"})
    assert s == 500 and "secreta" not in b["error"]
