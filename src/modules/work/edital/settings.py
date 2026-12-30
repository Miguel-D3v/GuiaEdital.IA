"""Load and validate runtime settings for edital indexing."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


DEFAULT_CONTAINER = "pdfs-brutos"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"


@dataclass(frozen=True)
class EditalSettings:
	"""Runtime configuration required to index an edital PDF."""

	container: str
	database_url: str
	connection_string: str | None
	account_url: str | None
	gemini_api_key: str
	embedding_model: str


def load_settings() -> EditalSettings:
	"""Load the root .env file and validate edital worker settings."""
	project_root = Path(__file__).resolve().parents[4]
	load_dotenv(project_root / ".env")
	connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
	account_url = os.getenv("AZURE_STORAGE_ACCOUNT_URL")
	container = os.getenv("AZURE_STORAGE_CONTAINER", DEFAULT_CONTAINER)
	database_url = os.getenv("DATABASE_URL")
	api_key = os.getenv("GEMINI_API_KEY")
	model = os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
	missing = []
	if not connection_string and not account_url:
		missing.append("AZURE_STORAGE_CONNECTION_STRING ou AZURE_STORAGE_ACCOUNT_URL")
	if not database_url:
		missing.append("DATABASE_URL")
	if not api_key:
		missing.append("GEMINI_API_KEY")
	if missing:
		raise ValueError(f"Variáveis ausentes no .env: {', '.join(missing)}")
	assert database_url is not None and api_key is not None
	return EditalSettings(container, database_url, connection_string, account_url, api_key, model)
