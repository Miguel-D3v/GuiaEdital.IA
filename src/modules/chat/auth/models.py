"""SQLAlchemy model for authenticated users."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Usuario(Base):
	"""Local application user linked to a Google account."""

	__tablename__ = "usuarios"

	id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
	google_sub: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
	email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
	nome: Mapped[str] = mapped_column(String, nullable=False)
	foto_url: Mapped[str | None] = mapped_column(String, nullable=True)
	criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	atualizado_em: Mapped[datetime] = mapped_column(
		DateTime(timezone=True),
		server_default=func.now(),
		onupdate=func.now(),
	)
