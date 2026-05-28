"""Per-paper output package under ``outputs/<pdf_stem>/``."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# NTFS / portability: disallow Windows-forbidden chars and ASCII control chars.
_WINDOWS_FORBIDDEN = frozenset('<>:"/\\|?*')
_RESERVED_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)

EVIDENCE_JSON_NAME = "evidence.json"
REPORT_MD_NAME = "report.md"
REPORT_TEX_NAME = "report.tex"
REPORT_PDF_NAME = "report.pdf"
FIGURES_INDEX_NAME = "figures_index.json"
SOURCE_LINK_NAME = "source.link"


def sanitized_pdf_slug(pdf_path: Path, *, max_slug_len: int = 140) -> str:
    """Return slug from ``*.pdf`` basename (stem), sanitized for directory names."""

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


@dataclass(frozen=True)
class OutputPackage:
    """``outputs/<pdf_stem>/`` layout (see 学术PDF解析Skill-交付形态与MD-Tex流水线.md)."""

    package_dir: Path
    stem: str
    evidence_json: Path
    report_md: Path
    report_tex: Path
    report_pdf: Path
    figures_dir: Path
    figures_index_json: Path
    source_link: Path
    build_dir: Path

    def ensure_dirs(self) -> None:
        self.package_dir.mkdir(parents=True, exist_ok=True)
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self.build_dir.mkdir(parents=True, exist_ok=True)


def _package_in_use(package_dir: Path) -> bool:
    return (package_dir / EVIDENCE_JSON_NAME).exists() or (package_dir / REPORT_MD_NAME).exists()


def resolve_output_package(
    outputs_root: Path,
    *,
    pdf_slug: str,
    run_id: str,
) -> OutputPackage:
    """Return paths for ``outputs/<stem>/``; conflict → ``<pdf_slug>_<run_id>/``."""

    stem = pdf_slug
    package_dir = outputs_root / stem
    if _package_in_use(package_dir):
        stem = f"{pdf_slug}_{run_id}"
        package_dir = outputs_root / stem

    return OutputPackage(
        package_dir=package_dir,
        stem=stem,
        evidence_json=package_dir / EVIDENCE_JSON_NAME,
        report_md=package_dir / REPORT_MD_NAME,
        report_tex=package_dir / REPORT_TEX_NAME,
        report_pdf=package_dir / REPORT_PDF_NAME,
        figures_dir=package_dir / "figures",
        figures_index_json=package_dir / FIGURES_INDEX_NAME,
        source_link=package_dir / SOURCE_LINK_NAME,
        build_dir=package_dir / "build",
    )


# Backward-compatible alias (tests / old imports)
def deliverable_paths(
    outputs_root: Path,
    *,
    pdf_slug: str,
    run_id: str,
) -> tuple[Path, Path, str]:
    pkg = resolve_output_package(outputs_root, pdf_slug=pdf_slug, run_id=run_id)
    return pkg.evidence_json, pkg.report_md, pkg.stem
