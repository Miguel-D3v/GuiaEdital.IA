"""Split page text into overlapping, semantically bounded chunks."""

from __future__ import annotations

from modules.work.edital.models import TextChunk


CHUNK_TARGET = 1600
CHUNK_MIN = 1200
CHUNK_MAX = 1800
CHUNK_OVERLAP = 200


def _find_boundary(text: str, start: int, target_end: int) -> int:
	"""Find a paragraph or sentence boundary near the target chunk length."""
	minimum_end = min(start + CHUNK_MIN, len(text))
	maximum_end = min(start + CHUNK_MAX, len(text))
	preferred_end = min(max(target_end, minimum_end), maximum_end)
	window = text[start:preferred_end]
	for separator in ("\n\n", "\n", ". ", "; ", " "):
		boundary = window.rfind(separator)
		if boundary >= minimum_end - start:
			return start + boundary + len(separator)
	return preferred_end


def chunk_pages(pages: list[tuple[int, str]]) -> list[TextChunk]:
	"""Split each page into overlapping chunks near 1,600 characters."""
	chunks: list[TextChunk] = []
	for page_number, text in pages:
		start = 0
		while start < len(text):
			end = len(text) if len(text) - start <= CHUNK_MAX else _find_boundary(
				text, start, start + CHUNK_TARGET
			)
			content = text[start:end].strip()
			if content:
				chunks.append(TextChunk(pagina=page_number, conteudo=content))
			if end >= len(text):
				break
			start = max(start + 1, end - CHUNK_OVERLAP)
	return chunks
