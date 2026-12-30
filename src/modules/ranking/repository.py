"""Read-only SQLAlchemy queries for editions and candidate rankings."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from modules.ranking.models import CandidatoRanking, Edicao


def get_edition(session: Session, code: str) -> Edicao | None:
	"""Return an edition by its public code."""
	return session.scalar(select(Edicao).where(Edicao.codigo == code))


def get_candidate_for_edition(
	session: Session,
	edition_code: str,
	registration: str,
) -> CandidatoRanking | None:
	"""Find one candidate using an explicit join to the requested edition."""
	statement = (
		select(CandidatoRanking)
		.join(Edicao, CandidatoRanking.edicao_id == Edicao.id)
		.where(Edicao.codigo == edition_code, CandidatoRanking.inscricao == registration)
	)
	return session.scalar(statement)


def count_ranked_candidates(
	session: Session,
	edition_id: int,
	institution: str,
	course: str,
	campus: str,
) -> int:
	"""Count candidates matching an edition and class tuple."""
	statement = (
		select(func.count())
		.select_from(CandidatoRanking)
		.where(
			CandidatoRanking.edicao_id == edition_id,
			CandidatoRanking.instituicao == institution,
			CandidatoRanking.curso == course,
			CandidatoRanking.polo == campus,
		)
	)
	return session.scalar(statement) or 0


def list_ranked_candidates(
	session: Session,
	edition_id: int,
	institution: str,
	course: str,
	campus: str,
	limit: int,
	offset: int,
) -> list[CandidatoRanking]:
	"""Return a page ordered by candidate position."""
	statement = (
		select(CandidatoRanking)
		.where(
			CandidatoRanking.edicao_id == edition_id,
			CandidatoRanking.instituicao == institution,
			CandidatoRanking.curso == course,
			CandidatoRanking.polo == campus,
		)
		.order_by(CandidatoRanking.posicao.asc())
		.limit(limit)
		.offset(offset)
	)
	return list(session.scalars(statement).all())
