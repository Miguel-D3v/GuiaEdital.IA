"""Vector retrieval of edital and system knowledge from PostgreSQL."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class RetrievedChunk:
	"""A retrieved chunk and its cosine distance from the question."""

	origem: str
	pagina: int | None
	conteudo: str
	distancia: float


_SEARCH_SQL = text(
	"""
	SELECT origem, pagina, conteudo, embedding <=> CAST(:embedding AS vector) AS distancia
	FROM edital_chunks
	WHERE origem = :origem
	ORDER BY embedding <=> CAST(:embedding AS vector)
	LIMIT :top_k
	"""
)


def search_relevant_chunks(
	session: Session,
	query_embedding: list[float],
	top_k_per_origin: int = 5,
) -> list[RetrievedChunk]:
	"""Return the closest edital and sistema chunks by cosine distance."""
	if top_k_per_origin < 1:
		raise ValueError("top_k_per_origin deve ser maior que zero.")
	if len(query_embedding) != 1536:
		raise ValueError("O embedding da pergunta deve ter 1536 dimensões.")

	embedding_literal = "[" + ",".join(format(value, ".9g") for value in query_embedding) + "]"
	chunks: list[RetrievedChunk] = []
	for origem in ("edital", "sistema"):
		rows = session.execute(
			_SEARCH_SQL,
			{"embedding": embedding_literal, "origem": origem, "top_k": top_k_per_origin},
		).mappings()
		chunks.extend(
			RetrievedChunk(
				origem=str(row["origem"]),
				pagina=int(row["pagina"]) if row["pagina"] is not None else None,
				conteudo=str(row["conteudo"]),
				distancia=float(row["distancia"]),
			)
			for row in rows
		)

	return sorted(chunks, key=lambda chunk: chunk.distancia)
