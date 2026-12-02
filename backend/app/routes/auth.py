import sqlite3

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field

from app.auth import (
    COOKIE_NAME,
    TOKEN_TTL,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db import get_db

router = APIRouter()

# Used to keep sign-in timing similar when the email is unknown.
_DUMMY_HASH = hash_password("not-a-real-password")


class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    email: str


def _set_session_cookie(request: Request, response: Response, user_id: int) -> None:
    settings = request.app.state.settings
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_access_token(user_id, settings.jwt_secret),
        max_age=int(TOKEN_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def _normalise_email(email: str) -> str:
    return email.strip().lower()


@router.post("/signup", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def signup(
    body: SignUpRequest,
    request: Request,
    response: Response,
    db: sqlite3.Connection = Depends(get_db),
) -> UserOut:
    email = _normalise_email(body.email)
    try:
        cursor = db.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, hash_password(body.password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    user = UserOut(id=cursor.lastrowid, email=email)
    _set_session_cookie(request, response, user.id)
    return user


@router.post("/signin", response_model=UserOut)
def signin(
    body: SignInRequest,
    request: Request,
    response: Response,
    db: sqlite3.Connection = Depends(get_db),
) -> UserOut:
    email = _normalise_email(body.email)
    row = db.execute("SELECT id, email, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    password_hash = row["password_hash"] if row else _DUMMY_HASH
    if not verify_password(body.password, password_hash) or row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    user = UserOut(id=row["id"], email=row["email"])
    _set_session_cookie(request, response, user.id)
    return user


@router.post("/signout", status_code=status.HTTP_204_NO_CONTENT)
def signout(response: Response) -> Response:
    response.delete_cookie(key=COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


def get_current_user(
    request: Request,
    access_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: sqlite3.Connection = Depends(get_db),
) -> UserOut:
    unauthorised = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    if not access_token:
        raise unauthorised
    user_id = decode_access_token(access_token, request.app.state.settings.jwt_secret)
    if user_id is None:
        raise unauthorised
    row = db.execute("SELECT id, email FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise unauthorised
    return UserOut(id=row["id"], email=row["email"])


@router.get("/me", response_model=UserOut)
def me(user: UserOut = Depends(get_current_user)) -> UserOut:
    return user
