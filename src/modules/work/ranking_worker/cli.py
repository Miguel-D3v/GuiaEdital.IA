"""Command-line orchestration for ranking candidate results."""

from __future__ import annotations

import argparse
import logging
import time
from collections.abc import Sequence

from modules.work.blob_storage import create_blob_service, download_blob_bytes
from modules.work.ranking_worker.calculations import merge_and_rank
from modules.work.ranking_worker.extraction import OBJETIVA_FIELDS, REDACAO_FIELDS, extract_pdf
from modules.work.ranking_worker.repository import upsert_ranking
from modules.work.ranking_worker.settings import load_settings


LOGGER = logging.getLogger("ranking_worker")


def main(argv: Sequence[str] | None = None) -> int:
	"""Run the Azure-to-PostgreSQL candidate ranking workflow."""
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--edicao", default="2026-2")
	parser.add_argument("--blob-objetiva", default="resultado_multipla_escolha.pdf")
	parser.add_argument("--blob-redacao", default="resultado_redacao.pdf")
	args = parser.parse_args(argv)
	logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
	started = time.perf_counter()
	try:
		settings = load_settings()
	except ValueError as error:
		LOGGER.error("%s", error)
		return 2
	try:
		with create_blob_service(settings.connection_string, settings.account_url) as service:
			LOGGER.info("Baixando blob %s", args.blob_objetiva)
			objective_pdf = download_blob_bytes(service, settings.container, args.blob_objetiva)
			LOGGER.info("Baixando blob %s", args.blob_redacao)
			essay_pdf = download_blob_bytes(service, settings.container, args.blob_redacao)
		objective_records = extract_pdf(objective_pdf, OBJETIVA_FIELDS, args.blob_objetiva)
		essay_records = extract_pdf(essay_pdf, REDACAO_FIELDS, args.blob_redacao)
		candidates, class_count = merge_and_rank(objective_records, essay_records)
		LOGGER.info("Total de registros unidos: %d; turmas: %d", len(candidates), class_count)
		insert_seconds = upsert_ranking(settings.database_url, args.edicao, candidates)
		LOGGER.info("Inserção/upsert concluído em %.2f s", insert_seconds)
		LOGGER.info("Worker de ranking concluído em %.2f s", time.perf_counter() - started)
		return 0
	except Exception:
		LOGGER.exception("Falha ao processar os resultados da edição %s", args.edicao)
		return 1
