from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from argon2 import PasswordHasher, exceptions as argon2_exceptions
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import ACCESS_TOKEN_MINUTES, JWT_SECRET_KEY
from app.database import get_db
from app.models import User

password_hash = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return password_hash.verify(hashed, password)
    except (argon2_exceptions.VerificationError, argon2_exceptions.InvalidHashError):
        return False


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expire}, JWT_SECRET_KEY, algorithm="HS256")


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    auth_error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Valid login required", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise auth_error
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET_KEY, algorithms=["HS256"],options={"require": ["exp", "sub"]})
        user_id = int(payload["sub"])
        if user_id < 1:
            raise ValueError("invalid id")
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise auth_error from None
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise auth_error
    return user
