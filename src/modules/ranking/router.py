"""REST endpoints for candidate lookup and class rankings."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from core.database import get_db
from modules.ranking import service
from modules.ranking.schemas import CandidatoResponse, RankingPageResponse


router = APIRouter(tags=["Ranking"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("/candidatos/{inscricao}", response_model=CandidatoResponse)
def read_candidate(
	session: DatabaseSession,
	inscricao: Annotated[str, Path(min_length=1, description="Número de inscrição, preservando zeros à esquerda")],
	edicao: Annotated[str, Query(description="Código da edição")]=service.DEFAULT_EDITION,
) -> CandidatoResponse:
	"""Get a candidate's complete ranking record for one edition."""
	return service.get_candidate(session, inscricao, edicao)


@router.get("/rankings", response_model=RankingPageResponse)
def read_rankings(
	session: DatabaseSession,
	instituicao: Annotated[str, Query(min_length=1)],
	curso: Annotated[str, Query(min_length=1)],
	polo: Annotated[str, Query(min_length=1)],
	edicao: Annotated[str, Query()]=service.DEFAULT_EDITION,
	limit: Annotated[int, Query(ge=1, le=20)] = 20,
	offset: Annotated[int, Query(ge=0)] = 0,
) -> RankingPageResponse:
	"""List candidates in a class with offset pagination."""
	return service.get_ranking_page(
		session,
		instituicao,
		curso,
		polo,
		edicao,
		limit,
		offset,
	)
