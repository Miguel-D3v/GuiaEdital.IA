"""Indexar o conteúdo de sobre_guiaedital.md no pgvector."""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from dotenv import load_dotenv
from google import genai

SRC_ROOT = Path(__file__).resolve().parents[3]
if str(SRC_ROOT) not in sys.path:
	sys.path.insert(0, str(SRC_ROOT))

from modules.work.edital.chunking import chunk_pages
from modules.work.edital.embeddings import embed_chunks
from modules.work.edital.repository import replace_sistema_chunks


LOGGER = logging.getLogger("sistema_worker")
DEFAULT_EDITION = "2026-2"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DOC_RELATIVE_PATH = Path("docs") / "sobre_guiaedital.md"


def split_markdown_sections(markdown: str) -> list[str]:
	"""Split Markdown into H2 sections, keeping each heading with its content."""
	matches = list(re.finditer(r"(?m)^##\s+.+$", markdown))
	if not matches:
		text = markdown.strip()
		return [text] if text else []

	sections: list[str] = []
	preamble = markdown[:matches[0].start()].strip()
	if preamble:
		sections.append(preamble)

	for index, match in enumerate(matches):
		start = match.start()
		end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
		section = markdown[start:end].strip()
		if section:
			sections.append(section)
	return sections


def chunk_sistema_document(markdown: str):
	"""Reuse edital chunk sizing for each Markdown section."""
	pages = [(0, section) for section in split_markdown_sections(markdown)]
	return chunk_pages(pages)


def load_sistema_settings(project_root: Path) -> tuple[str, str, str]:
	"""Load PostgreSQL and Gemini settings for the local system document worker."""
	load_dotenv(project_root / ".env")
	database_url = os.getenv("DATABASE_URL")
	api_key = os.getenv("GEMINI_API_KEY")
	model = os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
	missing = []
	if not database_url:
		missing.append("DATABASE_URL")
	if not api_key:
		missing.append("GEMINI_API_KEY")
	if missing:
		raise ValueError(f"Variáveis ausentes no .env: {', '.join(missing)}")
	return database_url, api_key, model


def main(argv: Sequence[str] | None = None) -> int:
	"""Replace the system-guide chunks for an edition in PostgreSQL."""
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--edicao", default=DEFAULT_EDITION)
	args = parser.parse_args(argv)
	logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
	project_root = SRC_ROOT.parent
	started = time.perf_counter()

	try:
		database_url, api_key, model = load_sistema_settings(project_root)
	except ValueError as error:
		LOGGER.error("%s", error)
		return 2

	try:
		document_path = project_root / DOC_RELATIVE_PATH
		markdown = document_path.read_text(encoding="utf-8")
		chunks = chunk_sistema_document(markdown)
		LOGGER.info("Documento %s: %d chunks gerados", document_path, len(chunks))

		embeddings: list[list[float]] = []
		if chunks:
			with genai.Client(api_key=api_key) as client:
				embeddings = embed_chunks(client, chunks, model)

		inserted = replace_sistema_chunks(database_url, args.edicao, chunks, embeddings)
		LOGGER.info("Chunks de sistema persistidos: %d", inserted)
		LOGGER.info("Indexação do sistema concluída em %.2f s", time.perf_counter() - started)
		return 0
	except Exception:
		LOGGER.exception("Falha ao indexar o documento de sistema da edição %s", args.edicao)
		return 1


if __name__ == "__main__":
	raise SystemExit(main())
