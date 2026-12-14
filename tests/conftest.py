"""Configuración común de pytest.

En GitHub Actions, cada prueba fallida se anuncia también como anotación (``::error``). Los registros completos de un
trabajo solo se pueden leer con sesión iniciada en GitHub; las anotaciones son públicas (API ``check-runs/<id>/
annotations``), así que el motivo de un fallo queda visible sin credenciales. Fuera de GitHub Actions no hace nada.
"""
import os

_MAX = 1800   # GitHub recorta los mensajes largos; basta con el final del error


def _escape(s: str) -> str:
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def pytest_runtest_logreport(report):
    if os.environ.get("GITHUB_ACTIONS") != "true" or not report.failed:
        return
    text = report.longreprtext or ""
    if len(text) > _MAX:
        text = "…" + text[-_MAX:]
    title = _escape(f"{report.nodeid} ({report.when})").replace(",", "%2C").replace(":", "%3A")
    print(f"\n::error title={title}::{_escape(text)}", flush=True)
