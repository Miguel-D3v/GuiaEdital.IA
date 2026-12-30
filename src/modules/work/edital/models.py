"""Data models for edital indexing."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
	"""Text chunk associated with its source PDF page."""

	pagina: int | None
	conteudo: str
