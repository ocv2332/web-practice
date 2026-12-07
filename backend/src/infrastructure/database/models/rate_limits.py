from sqlalchemy import String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.models.base import Base


class ApiRateLimit(Base):
    __tablename__ = "api_rate_limits"

    scope: Mapped[str] = mapped_column(String(32), primary_key=True)
    subject: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[int] = mapped_column(mysql.BIGINT(unsigned=True))
    attempts: Mapped[int] = mapped_column(mysql.INTEGER(unsigned=True))