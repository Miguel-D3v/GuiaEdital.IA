"""Merge exam records and calculate rankings per class."""

from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from modules.work.ranking_worker.extraction import CandidateRecord
from modules.work.ranking_worker.models import Candidato


CENTAVO = Decimal("0.01")
PESO_REDACAO = Decimal("0.37")


def parse_score(value: Any) -> Decimal:
	"""Convert a score using comma or dot decimals; missing scores become zero."""
	if value is None or not str(value).strip():
		return Decimal("0.00")
	text = re.sub(r"\s+", "", str(value)).replace(",", ".")
	try:
		return Decimal(text)
	except InvalidOperation as error:
		raise ValueError(f"Nota inválida: {value!r}") from error


def merge_and_rank(
	objective_records: list[CandidateRecord],
	essay_records: list[CandidateRecord],
) -> tuple[list[Candidato], int]:
	"""Join records by registration, calculate final scores, and rank each class."""
	by_registration: dict[str, CandidateRecord] = {}
	for category, records in (("objective", objective_records), ("essay", essay_records)):
		for record in records:
			registration = record.get("inscricao")
			if not registration:
				continue
			candidate = by_registration.setdefault(registration, {})
			for key, value in record.items():
				if key == "inscricao":
					continue
				if value is not None and (category == "objective" or candidate.get(key) is None):
					candidate[key] = value

	classes: dict[tuple[str | None, str | None, str | None], list[Candidato]] = defaultdict(list)
	for registration, record in by_registration.items():
		objective = parse_score(record.get("nota_objetiva"))
		essay = parse_score(record.get("nota_redacao"))
		final = (objective + essay * PESO_REDACAO).quantize(CENTAVO, rounding=ROUND_HALF_UP)
		candidate = Candidato(
			inscricao=registration, nome=record.get("nome"), instituicao=record.get("instituicao"),
			curso=record.get("curso"), polo=record.get("polo"),
			nota_objetiva=objective.quantize(CENTAVO, rounding=ROUND_HALF_UP),
			nota_redacao=essay.quantize(CENTAVO, rounding=ROUND_HALF_UP),
			nota_final=final, situacao=record.get("situacao"),
		)
		classes[(candidate.instituicao, candidate.curso, candidate.polo)].append(candidate)

	for members in classes.values():
		members.sort(key=lambda item: (-item.nota_final, -item.nota_redacao, -item.nota_objetiva, item.inscricao))
		for position, candidate in enumerate(members, start=1):
			candidate.posicao = position
			candidate.total_concorrentes = len(members)
	return [candidate for members in classes.values() for candidate in members], len(classes)
