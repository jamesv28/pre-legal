import sqlite3

from fastapi.testclient import TestClient

from app.db import init_db
from app.main import create_app


def _user_count(path) -> int:
    conn = sqlite3.connect(path)
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()


def test_init_db_creates_users_table(tmp_path):
    path = tmp_path / "fresh.db"
    init_db(path)
    conn = sqlite3.connect(path)
    columns = [row[1] for row in conn.execute("PRAGMA table_info(users)")]
    conn.close()
    assert columns == ["id", "email", "password_hash", "created_at"]


def test_init_db_wipes_existing_data(tmp_path):
    path = tmp_path / "reset.db"
    init_db(path)
    conn = sqlite3.connect(path)
    conn.execute("INSERT INTO users (email, password_hash) VALUES ('a@example.com', 'x')")
    conn.commit()
    conn.close()
    assert _user_count(path) == 1

    init_db(path)

    assert _user_count(path) == 0


def test_database_is_recreated_on_app_startup(settings, client):
    # Write a user, then restart the app: the lifespan must wipe the database.
    client.post("/api/auth/signup", json={"email": "keep@example.com", "password": "password123"})
    assert _user_count(settings.database_path) == 1

    with TestClient(create_app(settings)):
        assert _user_count(settings.database_path) == 0
