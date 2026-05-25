"""Deliverable filenames: paired ``<pdf_stem>.json`` + ``<pdf_stem>.md``."""

from __future__ import annotations

import re
from pathlib import Path

# NTFS / portability: disallow Windows-forbidden chars and ASCII control chars.
_WINDOWS_FORBIDDEN = frozenset('<>:"/\\|?*')
_RESERVED_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)


def sanitized_pdf_slug(pdf_path: Path, *, max_slug_len: int = 140) -> str:
    """Return slug from ``*.pdf`` basename (stem), sanitized for filenames."""

    stem = pdf_path.expanduser().resolve(strict=False).stem
    slug = "".join("_" if c in _WINDOWS_FORBIDDEN or ord(c) < 32 else c for c in stem)
    slug = slug.replace("\u200b", "")
    slug = re.sub(r"\s+", " ", slug).strip(" ._/\\-")

    if not slug:
        slug = "pdf"

    stem_up = slug.split(".")[0].upper()
    if stem_up in _RESERVED_STEMS:
        slug = "doc_" + slug

    if len(slug) > max_slug_len:
        slug = slug[:max_slug_len].rstrip(" ._/\\-")
    if not slug:
        slug = "pdf"

    return slug


def _stem_in_use(reports_dir: Path, stem: str) -> bool:
    return (reports_dir / f"{stem}.json").exists() or (reports_dir / f"{stem}.md").exists()


def deliverable_paths(
    reports_dir: Path,
    *,
    pdf_slug: str,
    run_id: str,
) -> tuple[Path, Path, str]:
    """Return ``(json_path, md_path, stem)`` for the deliverable pair.

    Default stem matches input PDF. If either ``.json`` or ``.md`` exists, use
    ``<pdf_slug>_<run_id>``.
    """

    stem = pdf_slug
    if _stem_in_use(reports_dir, stem):
        stem = f"{pdf_slug}_{run_id}"
    return reports_dir / f"{stem}.json", reports_dir / f"{stem}.md", stem
