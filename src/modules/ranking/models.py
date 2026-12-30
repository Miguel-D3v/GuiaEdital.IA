"""SQLAlchemy models mapped to the existing ranking tables."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class Edicao(Base):
	"""Existing edition record."""

	__tablename__ = "edicoes"

	id: Mapped[int] = mapped_column(Integer, primary_key=True)
	codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
	descricao: Mapped[str | None] = mapped_column(String, nullable=True)
	ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

	candidatos: Mapped[list[CandidatoRanking]] = relationship(back_populates="edicao")


class CandidatoRanking(Base):
	"""Existing candidate ranking record."""

	__tablename__ = "candidatos_ranking"

	id: Mapped[int] = mapped_column(Integer, primary_key=True)
	edicao_id: Mapped[int] = mapped_column(ForeignKey("edicoes.id"), nullable=False)
	inscricao: Mapped[str] = mapped_column(String, nullable=False)
	nome: Mapped[str | None] = mapped_column(String, nullable=True)
	instituicao: Mapped[str | None] = mapped_column(String, nullable=True)
	curso: Mapped[str | None] = mapped_column(String, nullable=True)
	polo: Mapped[str | None] = mapped_column(String, nullable=True)
	situacao: Mapped[str | None] = mapped_column(String, nullable=True)
	nota_objetiva: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
	nota_redacao: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
	nota_final: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
	posicao: Mapped[int | None] = mapped_column(Integer, nullable=True)
	total_concorrentes: Mapped[int | None] = mapped_column(Integer, nullable=True)

	edicao: Mapped[Edicao] = relationship(back_populates="candidatos")
