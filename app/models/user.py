from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    skills: Mapped[str] = mapped_column(String(250), default="", nullable=False)
    bio: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    preferred_role: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    available: Mapped[bool] = mapped_column(default=False, nullable=False)

    projects = relationship("Project", back_populates="owner")
    applications = relationship("Application", back_populates="applicant")
