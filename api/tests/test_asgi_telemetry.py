"""Guard: FastAPI's own telemetry must work with the installed OpenTelemetry (it broke with opentelemetry-api 1.46.0)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_a_plain_request_is_served():
    app = FastAPI()

    @app.get("/ping")
    def ping():
        return {"ok": True}

    # raise_server_exceptions=True: a TypeError inside fastapi/telemetry/_asgi.py surfaces here, not as a 500.
    assert TestClient(app, raise_server_exceptions=True).get("/ping").json() == {"ok": True}
