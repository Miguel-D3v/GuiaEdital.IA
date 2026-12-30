"""Load and validate runtime settings for ranking imports."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class RankingSettings:
	"""Runtime configuration required by the ranking worker."""

	container: str
	database_url: str
	connection_string: str | None
	account_url: str | None


def load_settings() -> RankingSettings:
	"""Load the root .env file and validate ranking worker settings."""
	project_root = Path(__file__).resolve().parents[4]
	load_dotenv(project_root / ".env")
	connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
	account_url = os.getenv("AZURE_STORAGE_ACCOUNT_URL")
	container = os.getenv("AZURE_STORAGE_CONTAINER")
	database_url = os.getenv("DATABASE_URL")
	missing = [name for name, value in (
		("AZURE_STORAGE_CONTAINER", container), ("DATABASE_URL", database_url),
		*(([("AZURE_STORAGE_ACCOUNT_URL", account_url)] if not connection_string else [])),
	) if not value]
	if missing:
		raise ValueError(f"Variáveis ausentes no .env: {', '.join(missing)}")
	assert container is not None and database_url is not None
	return RankingSettings(container, database_url, connection_string, account_url)
