"""Command-line orchestration for edital indexing."""

from __future__ import annotations

import argparse
import logging
import time
from collections.abc import Sequence

from google import genai

from modules.work.blob_storage import create_blob_service, download_blob_bytes
from modules.work.edital.chunking import chunk_pages
from modules.work.edital.embeddings import embed_chunks
from modules.work.edital.extraction import extract_page_text
from modules.work.edital.repository import replace_edital_chunks
from modules.work.edital.settings import load_settings


LOGGER = logging.getLogger("edital_worker")
DEFAULT_EDITION = "2026-2"
DEFAULT_BLOB = "Edital-de-Selecao-2026.2-Final_cópia.pdf"


def main(argv: Sequence[str] | None = None) -> int:
	"""Run the Azure-to-Gemini-to-pgvector edital indexing workflow."""
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--edicao", default=DEFAULT_EDITION)
	parser.add_argument("--blob-edital", default=DEFAULT_BLOB)
	args = parser.parse_args(argv)
	logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
	started = time.perf_counter()
	try:
		settings = load_settings()
	except ValueError as error:
		LOGGER.error("%s", error)
		return 2
	try:
		LOGGER.info("Baixando edital %s do container %s", args.blob_edital, settings.container)
		with create_blob_service(settings.connection_string, settings.account_url) as service:
			pdf_bytes = download_blob_bytes(service, settings.container, args.blob_edital)
		LOGGER.info("PDF %s baixado em memória", args.blob_edital)
		pages, physical_page_count = extract_page_text(pdf_bytes)
		LOGGER.info("Páginas extraídas com texto: %d/%d", len(pages), physical_page_count)
		chunks = chunk_pages(pages)
		LOGGER.info("Total de chunks gerados: %d", len(chunks))
		if not chunks:
			LOGGER.warning("O edital não contém texto; nenhum chunk será removido ou inserido.")
			LOGGER.info("Indexação concluída em %.2f s", time.perf_counter() - started)
			return 0
		with genai.Client(api_key=settings.gemini_api_key) as client:
			embeddings = embed_chunks(client, chunks, settings.embedding_model)
		inserted = replace_edital_chunks(settings.database_url, args.edicao, chunks, embeddings)
		LOGGER.info("Chunks persistidos: %d", inserted)
		LOGGER.info("Indexação concluída em %.2f s", time.perf_counter() - started)
		return 0
	except Exception:
		LOGGER.exception("Falha ao indexar o edital da edição %s", args.edicao)
		return 1
