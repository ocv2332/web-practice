from datetime import datetime

from sqlalchemy import BINARY, TIMESTAMP, ForeignKey, String
from sqlalchemy.dialects.mysql import INTEGER, ENUM
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(INTEGER(unsigned=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class ApiSession(Base):
    __tablename__ = "api_sessions"

    token_hash: Mapped[bytes] = mapped_column(BINARY(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("users.id", name="fk_api_sessions_user", ondelete="CASCADE"),
    )
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP)

class UserRole(Base):
    __tablename__ = "user_roles"

    user_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("users.id", name="fk_user_roles_user", ondelete="CASCADE"),
        primary_key=True,
    )
    role: Mapped[str] = mapped_column(ENUM("moderator", "admin"))