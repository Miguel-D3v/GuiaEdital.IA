"""Extract candidate result records from PDF bytes in memory."""

from __future__ import annotations

import io
import logging
import re
import unicodedata
from typing import TypeAlias

import pdfplumber


LOGGER = logging.getLogger("ranking_worker")
CandidateRecord: TypeAlias = dict[str, str | None]
OBJETIVA_FIELDS: tuple[str | None, ...] = (
	"inscricao", None, "nome", "curso", "polo", "instituicao", "nota_objetiva", "situacao",
)
REDACAO_FIELDS: tuple[str | None, ...] = (
	"inscricao", None, "nome", "curso", "polo", "instituicao", "nota_redacao", None, None, None,
)


def normalize_header(value: str | None) -> str:
	"""Normalize a table header for accent-insensitive comparisons."""
	text = unicodedata.normalize("NFKD", value or "")
	return "".join(char for char in text if not unicodedata.combining(char)).strip().upper()


def extract_pdf(
	pdf_bytes: io.BytesIO,
	fields: tuple[str | None, ...],
	label: str,
) -> list[CandidateRecord]:
	"""Extract records from a tabular result PDF held in memory."""
	records: list[CandidateRecord] = []
	invalid_rows = 0
	pdf_bytes.seek(0)
	with pdfplumber.open(pdf_bytes) as pdf:
		for page in pdf.pages:
			for table in page.extract_tables() or []:
				for row in table:
					values = [re.sub(r"\s+", " ", cell or "").strip() or None for cell in row]
					if not values or normalize_header(values[0]) == "INSCRICAO":
						continue
					if not re.fullmatch(r"\d+", values[0] or ""):
						continue
					if len(values) != len(fields):
						invalid_rows += 1
						continue
					records.append({
						field: value
						for field, value in zip(fields, values, strict=True)
						if field is not None
					})
	LOGGER.info("PDF %s: %d registros extraídos; %d linhas inválidas ignoradas", label, len(records), invalid_rows)
	return records
