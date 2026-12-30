"""PostgreSQL persistence for candidate rankings."""

from __future__ import annotations

import time

import psycopg2
from psycopg2.extras import execute_values

from modules.work.ranking_worker.models import Candidato


def upsert_ranking(database_url: str, edition: str, candidates: list[Candidato]) -> float:
	"""Upsert the edition and all candidate rankings in one transaction."""
	started = time.perf_counter()
	with psycopg2.connect(database_url) as connection:
		with connection.cursor() as cursor:
			cursor.execute(
				"""
				INSERT INTO edicoes (codigo, descricao, ativa)
				VALUES (%s, %s, TRUE)
				ON CONFLICT (codigo) DO UPDATE SET descricao = EXCLUDED.descricao
				RETURNING id
				""",
				(edition, f"Vestibular CEDERJ {edition}"),
			)
			edition_id = cursor.fetchone()[0]
			if candidates:
				values = [
					(edition_id, candidate.inscricao, candidate.nome, candidate.instituicao,
					 candidate.curso, candidate.polo, candidate.situacao, candidate.nota_objetiva,
					 candidate.nota_redacao, candidate.nota_final, candidate.posicao,
					 candidate.total_concorrentes)
					for candidate in candidates
				]
				execute_values(
					cursor,
					"""
					INSERT INTO candidatos_ranking (
						edicao_id, inscricao, nome, instituicao, curso, polo, situacao,
						nota_objetiva, nota_redacao, nota_final, posicao, total_concorrentes
					) VALUES %s
					ON CONFLICT (edicao_id, inscricao) DO UPDATE SET
						nome = EXCLUDED.nome, instituicao = EXCLUDED.instituicao,
						curso = EXCLUDED.curso, polo = EXCLUDED.polo,
						nota_objetiva = EXCLUDED.nota_objetiva,
						nota_redacao = EXCLUDED.nota_redacao, nota_final = EXCLUDED.nota_final,
						situacao = EXCLUDED.situacao, posicao = EXCLUDED.posicao,
						total_concorrentes = EXCLUDED.total_concorrentes
					""",
					values,
					page_size=1000,
				)
	return time.perf_counter() - started
