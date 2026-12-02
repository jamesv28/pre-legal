from app.auth import create_access_token, decode_access_token, hash_password, verify_password

EMAIL = "Alice@Example.com"
PASSWORD = "correct-horse"


def _signup(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/signup", json={"email": email, "password": password})


def test_password_hash_round_trip():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_verify_password_rejects_malformed_hash():
    assert not verify_password("secret123", "not-a-bcrypt-hash")


def test_token_round_trip_and_rejection():
    token = create_access_token(42, "s3cret-that-is-at-least-32-bytes-long!")
    assert decode_access_token(token, "s3cret-that-is-at-least-32-bytes-long!") == 42
    assert decode_access_token(token, "other-secret-that-is-also-32-bytes-long") is None
    assert decode_access_token("garbage", "s3cret-that-is-at-least-32-bytes-long!") is None


def test_signup_creates_user_and_sets_http_only_cookie(client):
    response = _signup(client)

    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "alice@example.com"}
    cookie = response.headers["set-cookie"]
    assert "access_token=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie


def test_signup_rejects_duplicate_email_case_insensitively(client):
    _signup(client)
    response = _signup(client, email="ALICE@example.com")
    assert response.status_code == 409


def test_signup_validates_input(client):
    assert _signup(client, email="not-an-email").status_code == 422
    assert _signup(client, password="short").status_code == 422


def test_signin_succeeds_with_correct_credentials(client):
    _signup(client)
    client.cookies.clear()

    response = client.post("/api/auth/signin", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
    assert "access_token=" in response.headers["set-cookie"]


def test_signin_rejects_wrong_password_and_unknown_email_identically(client):
    _signup(client)
    wrong_password = client.post("/api/auth/signin", json={"email": EMAIL, "password": "nope-nope"})
    unknown_email = client.post("/api/auth/signin", json={"email": "bob@example.com", "password": PASSWORD})

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_returns_current_user_when_signed_in(client):
    _signup(client)
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json() == {"id": 1, "email": "alice@example.com"}


def test_me_requires_a_session(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_tampered_token(client):
    _signup(client)
    client.cookies.set("access_token", "forged.token.value")
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_token_for_user_missing_from_fresh_db(settings, client):
    # A token signed with the right secret but for a user that does not exist (e.g. after a restart).
    client.cookies.set("access_token", create_access_token(999, settings.jwt_secret))
    assert client.get("/api/auth/me").status_code == 401


def test_signout_clears_session(client):
    _signup(client)
    response = client.post("/api/auth/signout")

    assert response.status_code == 204
    assert 'access_token=""' in response.headers["set-cookie"] or "Max-Age=0" in response.headers["set-cookie"]
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401
