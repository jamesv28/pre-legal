from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "out"
    directory.mkdir()
    (directory / "index.html").write_text("<html><body>prelegal frontend</body></html>")
    (directory / "_next").mkdir()
    (directory / "_next" / "app.js").write_text("console.log('app');")
    return directory


@pytest.fixture
def settings(tmp_path: Path, static_dir: Path) -> Settings:
    return Settings(
        database_path=tmp_path / "db" / "test.db",
        static_dir=static_dir,
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        cookie_secure=False,
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    # Entering the context manager runs the lifespan, which creates the database.
    with TestClient(create_app(settings)) as test_client:
        yield test_client
