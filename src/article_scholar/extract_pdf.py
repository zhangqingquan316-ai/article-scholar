from __future__ import annotations

from pathlib import Path

import pymupdf  # noqa: N817 — package name deprecated alias “fitz”


def extract_plaintext_pages(pdf_path: Path) -> tuple[int, list[str]]:
    """Return (page_count, text_per_page stripped). Blank pages preserved as ''."""

    doc = pymupdf.open(pdf_path)
    try:
        n = doc.page_count
        texts = []
        for i in range(n):
            texts.append(doc.load_page(i).get_text().strip())
        return n, texts
    finally:
        doc.close()


def concatenate_pages(pages_text: list[str]) -> str:
    return "\n\n".join(pages_text)
