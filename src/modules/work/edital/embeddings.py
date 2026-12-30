"""Generate document embeddings through the Google Gemini API."""

from __future__ import annotations

import logging
import random
import re
import time

from google import genai
from google.genai import types

from modules.work.edital.models import TextChunk


LOGGER = logging.getLogger("edital_worker")
EMBEDDING_DIMENSIONS = 1536
BATCH_SIZE = 50
MIN_BATCH_INTERVAL_SECONDS = 62
MAX_ATTEMPTS = 5


def _is_rate_limit_error(error: Exception) -> bool:
	"""Return whether an SDK error represents HTTP 429 rate limiting."""
	status = getattr(error, "status_code", None)
	if status is None:
		status = getattr(error, "code", None)
	return str(status) == "429" or "429" in str(error).lower() or "resource_exhausted" in str(error).lower()


def _retry_delay_seconds(error: Exception, attempt: int) -> float:
	"""Read Gemini's RetryInfo delay, falling back to exponential backoff."""
	response_json = getattr(error, "response_json", None)
	if response_json is None:
		response_json = getattr(error, "details", None)
	if isinstance(response_json, dict):
		details = response_json.get("error", {}).get("details", [])
		for detail in details:
			if isinstance(detail, dict) and detail.get("@type", "").endswith("RetryInfo"):
				match = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(detail.get("retryDelay", "")))
				if match:
					return float(match.group(1)) + random.uniform(1, 3)

	message_match = re.search(r"retry in\s+(\d+(?:\.\d+)?)\s*s", str(error), re.IGNORECASE)
	if message_match:
		return float(message_match.group(1)) + random.uniform(1, 3)
	return min(2**attempt * 15 + random.uniform(1, 5), 120)


def embed_chunks(
	client: genai.Client,
	chunks: list[TextChunk],
	model: str,
	batch_size: int = BATCH_SIZE,
) -> list[list[float]]:
	"""Generate document embeddings in batches, retrying Gemini HTTP 429 errors."""
	if batch_size < 1:
		raise ValueError("batch_size deve ser maior que zero.")
	vectors: list[list[float]] = []
	last_request_at: float | None = None
	for batch_start in range(0, len(chunks), batch_size):
		batch = chunks[batch_start : batch_start + batch_size]
		for attempt in range(MAX_ATTEMPTS):
			if last_request_at is not None:
				remaining = MIN_BATCH_INTERVAL_SECONDS - (time.monotonic() - last_request_at)
				if remaining > 0:
					LOGGER.info("Aguardando %.1f s para respeitar a cota do Gemini", remaining)
					time.sleep(remaining)
			try:
				last_request_at = time.monotonic()
				response = client.models.embed_content(
					model=model,
					contents=[chunk.conteudo for chunk in batch],
					config=types.EmbedContentConfig(
						output_dimensionality=EMBEDDING_DIMENSIONS,
						task_type="RETRIEVAL_DOCUMENT",
					),
				)
				break
			except Exception as error:
				if not _is_rate_limit_error(error) or attempt == MAX_ATTEMPTS - 1:
					raise
				delay = _retry_delay_seconds(error, attempt)
				LOGGER.warning("Rate limit Gemini (429); aguardando %.1f s antes da nova tentativa", delay)
				time.sleep(delay)
		batch_embeddings = getattr(response, "embeddings", None) or []
		if len(batch_embeddings) != len(batch):
			raise RuntimeError(f"Gemini retornou {len(batch_embeddings)} embeddings para {len(batch)} chunks.")
		for embedding in batch_embeddings:
			values = getattr(embedding, "values", None)
			if values is None or len(values) != EMBEDDING_DIMENSIONS:
				raise RuntimeError("Resposta do Gemini sem vetor de 1536 dimensões.")
			vectors.append([float(value) for value in values])
		LOGGER.info("Embeddings gerados: %d/%d", len(vectors), len(chunks))
	return vectors
