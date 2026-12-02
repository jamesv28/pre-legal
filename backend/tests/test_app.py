from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_serves_static_frontend_at_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "prelegal frontend" in response.text


def test_serves_static_assets(client):
    response = client.get("/_next/app.js")
    assert response.status_code == 200
    assert "console.log" in response.text


def test_unknown_api_path_is_not_served_as_frontend(client):
    assert client.get("/api/does-not-exist").status_code == 404


def test_api_only_when_frontend_build_missing(settings, tmp_path):
    settings_without_frontend = Settings(
        database_path=tmp_path / "x.db",
        static_dir=tmp_path / "missing",
        jwt_secret="s" * 32,
        cookie_secure=False,
    )
    with TestClient(create_app(settings_without_frontend)) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/").status_code == 404
