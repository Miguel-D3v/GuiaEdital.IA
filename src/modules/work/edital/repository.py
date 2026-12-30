"""PostgreSQL pgvector persistence for edital and system chunks."""

from __future__ import annotations

import psycopg2
from psycopg2.extras import execute_values

from modules.work.edital.models import TextChunk


def _validate_chunk_embeddings(chunks: list[TextChunk], embeddings: list[list[float]]) -> None:
	if len(chunks) != len(embeddings):
		raise ValueError("Quantidade de chunks e embeddings diferente.")


def _get_or_create_edition(cursor, edition: str) -> int:
	cursor.execute(
		"""
		INSERT INTO edicoes (codigo, descricao, ativa)
		VALUES (%s, %s, TRUE)
		ON CONFLICT (codigo) DO UPDATE SET descricao = EXCLUDED.descricao
		RETURNING id
		""",
		(edition, f"Vestibular CEDERJ {edition}"),
	)
	return cursor.fetchone()[0]


def _insert_chunks(
	cursor,
	edition_id: int,
	chunks: list[TextChunk],
	embeddings: list[list[float]],
	origem: str,
) -> None:
	if not chunks:
		return
	values = [
		(edition_id, chunk.pagina, chunk.conteudo,
		 "[" + ",".join(format(value, ".9g") for value in vector) + "]", origem)
		for chunk, vector in zip(chunks, embeddings, strict=True)
	]
	execute_values(
		cursor,
		"""
		INSERT INTO edital_chunks (edicao_id, pagina, conteudo, embedding, origem)
		VALUES %s
		""",
		values,
		template="(%s, %s, %s, %s::vector, %s)",
		page_size=500,
	)


def replace_edital_chunks(
	database_url: str,
	edition: str,
	chunks: list[TextChunk],
	embeddings: list[list[float]],
) -> int:
	"""Replace only the edital chunks, preserving system chunks."""
	_validate_chunk_embeddings(chunks, embeddings)
	with psycopg2.connect(database_url) as connection:
		with connection.cursor() as cursor:
			edition_id = _get_or_create_edition(cursor, edition)
			cursor.execute(
				"DELETE FROM edital_chunks WHERE edicao_id = %s AND origem = 'edital'",
				(edition_id,),
			)
			_insert_chunks(cursor, edition_id, chunks, embeddings, "edital")
	return len(chunks)


def replace_sistema_chunks(
	database_url: str,
	edition: str,
	chunks: list[TextChunk],
	embeddings: list[list[float]],
) -> int:
	"""Replace only the system guide chunks, preserving edital chunks."""
	_validate_chunk_embeddings(chunks, embeddings)
	with psycopg2.connect(database_url) as connection:
		with connection.cursor() as cursor:
			edition_id = _get_or_create_edition(cursor, edition)
			cursor.execute(
				"DELETE FROM edital_chunks WHERE edicao_id = %s AND origem = 'sistema'",
				(edition_id,),
			)
			_insert_chunks(cursor, edition_id, chunks, embeddings, "sistema")
	return len(chunks)

replace_system_chunks = replace_sistema_chunks
