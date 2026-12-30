"""Data models for candidate ranking."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Candidato:
	"""Candidate data prepared for the ranking table."""

	inscricao: str
	nome: str | None
	instituicao: str | None
	curso: str | None
	polo: str | None
	nota_objetiva: Decimal
	nota_redacao: Decimal
	nota_final: Decimal
	situacao: str | None
	posicao: int = 0
	total_concorrentes: int = 0
