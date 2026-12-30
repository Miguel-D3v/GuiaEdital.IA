"""Extract text from each page of the edital PDF."""

from __future__ import annotations

import io

import pdfplumber


def extract_page_text(pdf_bytes: io.BytesIO) -> tuple[list[tuple[int, str]], int]:
	"""Extract non-empty page text while preserving one-based page numbers."""
	pages: list[tuple[int, str]] = []
	pdf_bytes.seek(0)
	with pdfplumber.open(pdf_bytes) as pdf:
		page_count = len(pdf.pages)
		for page_number, page in enumerate(pdf.pages, start=1):
			text = (page.extract_text() or "").strip()
			if text:
				pages.append((page_number, text))
	return pages, page_count
