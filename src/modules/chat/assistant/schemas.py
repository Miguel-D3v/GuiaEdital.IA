"""Pydantic schemas for the authenticated RAG chat endpoint."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated


QuestionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]


class ChatRequest(BaseModel):
	"""Question submitted to the assistant."""

	pergunta: QuestionText


class FonteSchema(BaseModel):
	"""Retrieved context excerpt used to answer the question."""

	model_config = ConfigDict(from_attributes=True)

	origem: str
	pagina: int | None = None
	trecho: str


class ChatResponse(BaseModel):
	"""Grounded assistant answer and its supporting sources."""

	model_config = ConfigDict(from_attributes=True)

	resposta: str
	fontes: list[FonteSchema]
