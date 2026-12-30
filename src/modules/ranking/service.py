"""Business rules and not-found handling for ranking endpoints."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from modules.ranking import repository
from modules.ranking.models import CandidatoRanking
from modules.ranking.schemas import RankingPageResponse


DEFAULT_EDITION = "2026-2"


def get_candidate(
	session: Session,
	registration: str,
	edition_code: str = DEFAULT_EDITION,
) -> CandidatoRanking:
	"""Return a candidate or raise 404 for an unknown edition or registration."""
	edition = repository.get_edition(session, edition_code)
	if edition is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edição não encontrada.")

	candidate = repository.get_candidate_for_edition(session, edition_code, registration)
	if candidate is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inscrição não encontrada nesta edição.")
	return candidate


def get_ranking_page(
	session: Session,
	institution: str,
	course: str,
	campus: str,
	edition_code: str = DEFAULT_EDITION,
	limit: int = 20,
	offset: int = 0,
) -> RankingPageResponse:
	"""Return a page of rankings for one class and edition."""
	edition = repository.get_edition(session, edition_code)
	if edition is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edição não encontrada.")

	total = repository.count_ranked_candidates(session, edition.id, institution, course, campus)
	items = repository.list_ranked_candidates(
		session,
		edition.id,
		institution,
		course,
		campus,
		limit,
		offset,
	)
	return RankingPageResponse(
		edicao=edition.codigo,
		instituicao=institution,
		curso=course,
		polo=campus,
		total=total,
		limit=limit,
		offset=offset,
		has_next=offset + len(items) < total,
		items=items,
	)
