from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import User
from app.schemas.auth import RegisterIn
from app.security import hash_password, verify_password


DUMMY_HASH = hash_password("dummy-password-for-verification")


def register(db: Session, data: RegisterIn) -> User:
    email = str(data.email).strip().lower()

    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Email is already registered")

    user = User(
        full_name=data.full_name,
        email=email,
        password_hash=hash_password(data.password)
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email is already registered") from None

    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(
        select(User).where(User.email == email.strip().lower())
    )

    stored_hash = user.password_hash if user else DUMMY_HASH
    password_valid = verify_password(password, stored_hash)

    if user is None or not password_valid:
        raise HTTPException(401, "Incorrect email or password")

    return user