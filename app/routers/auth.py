import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models.user import User
from app.schemas.auth import GoogleAuthRequest, LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])
password_hash = PasswordHash.recommended()


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=201,
    summary="Register a new user",
    description="Create a new user account with email and password. Returns a JWT access token on success.",
    responses={
        201: {"description": "User created; token issued"},
        400: {"description": "Email already registered"},
        422: {"description": "Validation error (invalid email, short password, etc.)"},
    },
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(name=payload.name, email=payload.email, password_hash=password_hash.hash(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.id))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password",
    description="Authenticate an existing user and return a JWT access token.",
    responses={
        200: {"description": "Login successful; token issued"},
        401: {"description": "Invalid email or password"},
        422: {"description": "Validation error"},
    },
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not password_hash.verify(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.id))


@router.post(
    "/google",
    response_model=TokenResponse,
    summary="Sign in with Google",
    description="Accepts a Google ID token from the frontend, verifies it, and logs the user in. "
                "If the email doesn't exist, creates a new user with auth_provider='google'.",
    responses={
        200: {"description": "Google login successful; token issued"},
        400: {"description": "Google account has no email"},
        401: {"description": "Invalid token or unverified email"},
        503: {"description": "Google sign-in not configured"},
    },
)
def google_auth(payload: GoogleAuthRequest, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        raise HTTPException(503, "Google sign-in not configured")

    try:
        id_info = google_id_token.verify_oauth2_token(
            payload.credential,
            google_requests.Request(),
            settings.google_client_id,
        )
    except ValueError:
        raise HTTPException(401, "Invalid or expired Google token")

    if not id_info.get("email_verified"):
        raise HTTPException(401, "Google email not verified")

    email = (id_info.get("email") or "").strip().lower()
    google_sub = id_info.get("sub")
    if not email or not google_sub:
        raise HTTPException(400, "Google account has no email")

    user = db.query(User).filter(User.email == email).first()

    if user is None:
        user = User(
            name=id_info.get("name") or email.split("@")[0],
            email=email,
            password_hash=password_hash.hash(secrets.token_hex(32)),
            auth_provider="google",
            avatar_url=id_info.get("picture"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if user.auth_provider != "google":
            user.auth_provider = "google"
        if not user.avatar_url and id_info.get("picture"):
            user.avatar_url = id_info.get("picture")
        db.commit()

    return TokenResponse(access_token=create_access_token(user.id))
