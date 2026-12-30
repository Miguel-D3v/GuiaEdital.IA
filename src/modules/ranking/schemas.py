"""Pydantic response schemas for ranking endpoints."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class CandidatoResponse(BaseModel):	
	"""Candidate ranking returned by the API."""

	model_config = ConfigDict(from_attributes=True)

	id: int
	edicao_id: int
	inscricao: str
	nome: str | None
	instituicao: str | None
	curso: str | None
	polo: str | None
	situacao: str | None
	nota_objetiva: Decimal | None
	nota_redacao: Decimal | None
	nota_final: Decimal | None
	posicao: int | None
	total_concorrentes: int | None


class RankingPageResponse(BaseModel):
	"""Paginated ranking response with query context."""

	edicao: str
	instituicao: str
	curso: str
	polo: str
	total: int
	limit: int
	offset: int
	has_next: bool
	items: list[CandidatoResponse]
