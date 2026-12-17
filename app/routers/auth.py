from datetime import datetime, timedelta, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import settings
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse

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


@router.get(
    "/google",
    summary="Google OAuth sign-in (stub)",
    description="Placeholder endpoint for Google OAuth. Currently returns a message; real implementation pending.",
    responses={
        200: {"description": "Stub response — Google OAuth not yet implemented"},
    },
)
def google_auth():
    return {"message": "Google OAuth endpoint — to be implemented by Waleed"}
